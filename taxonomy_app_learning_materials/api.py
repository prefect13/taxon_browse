"""
Taxonomy API Endpoints

This program handles routing and search functionality for the Taxonomy API.

Citation:
Google DeepMind. (2026). Antigravity [Large language model]. Google.

Note: Code generation and refactoring (including edge-case handling, parameter
validation, and robust exception management) was performed with assistance
from Antigravity (Google DeepMind, 2026) in adherence to Northeastern University
standards for AI usage and APA 7th edition formatting.
"""

import concurrent.futures
import os
from typing import List

from fastapi import Body, FastAPI, HTTPException, Query
from sqlalchemy.exc import SQLAlchemyError
from sqlmodel import Session, select

from database import engine
from external_apis import (fetch_ena_samples, fetch_eol_traits,
                           fetch_europepmc_references, fetch_gbif_occurrences,
                           fetch_iucn_conservation, fetch_otol_phylogenetics,
                           fetch_uniprot_data, fetch_wikipedia_summary)
from models import Protein, Taxon, TaxonName

app = FastAPI(title="Taxonomy API")


def get_scientific_name(taxon: Taxon) -> str:
    """Helper function to extract the standard scientific name."""
    for name in taxon.names:
        if "scientific name" in name.name_class:
            return name.name_txt
    return None


@app.get("/search")
def search_taxa(
    keyword: str = Query("", description="Search keyword"),
    mode: str = Query(
        "contains", description="Search mode: 'contains', 'starts_with', or 'ends_with'"
    ),
    page: int = Query(1, ge=1, description="Page number"),
    items_per_page: int = Query(100000, ge=1, le=100000, description="Items per page"),
    accepted_only: bool = Query(
        False, description="Only return valid accepted names flag"
    ),
):
    """
    Search taxa names in the database safely with bounds limits.
    """
    try:
        with Session(engine) as session:
            statement = select(TaxonName, Taxon.rank, Taxon.parent_tax_id).join(
                Taxon, TaxonName.tax_id == Taxon.tax_id
            )

            # Preempt "weird" entries
            statement = statement.where(
                TaxonName.name_class.contains("misspelling").is_(False)
            )
            statement = statement.where(
                TaxonName.name_txt.ilike("%environmental samples%").is_(False)
            )
            statement = statement.where(
                TaxonName.name_txt.ilike("%unclassified%").is_(False)
            )
            statement = statement.where(Taxon.tax_id.notin_([1, 131567]))

            if accepted_only:
                statement = statement.where(TaxonName.is_accepted_name.is_(True))

            if mode == "contains":
                statement = statement.where(TaxonName.name_txt.contains(keyword))
            elif mode == "starts_with":
                statement = statement.where(TaxonName.name_txt.startswith(keyword))
            elif mode == "ends_with":
                statement = statement.where(TaxonName.name_txt.endswith(keyword))
            else:
                raise HTTPException(
                    status_code=400,
                    detail="Invalid mode. Allowed modes are 'contains', 'starts_with', or 'ends_with'.",
                )

            offset = (page - 1) * items_per_page
            results = session.exec(statement.offset(offset).limit(items_per_page)).all()

            if not results:
                return {
                    "results": [],
                    "message": "No taxa found matching the criteria.",
                }

            formatted_results = []
            for name_obj, rank, parent_id in results:
                formatted_results.append(
                    {
                        "tax_id": name_obj.tax_id,
                        "name_txt": name_obj.name_txt,
                        "name_class": (
                            name_obj.name_class.replace("\t|", "").strip()
                            if name_obj.name_class
                            else ""
                        ),
                        "category": rank.replace("\t|", "").strip() if rank else rank,
                        "parent_tax_id": parent_id,
                        "genome_link": f"[View Genomes](https://www.ncbi.nlm.nih.gov/genome/?term=txid{name_obj.tax_id})",
                    }
                )

            return {"results": formatted_results}

    except SQLAlchemyError:
        raise HTTPException(
            status_code=500,
            detail="A database error occurred while processing the request.",
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=500, detail="An unexpected internal server error occurred."
        )


@app.get("/taxa")
def get_taxon_details(
    tax_id: int = Query(..., description="Taxon ID to retrieve details for")
):
    """
    Fetch comprehensive details for a specific taxon, including a Wikipedia image + summary
    derived from its scientific name.
    """
    try:
        with Session(engine) as session:
            taxon = session.get(Taxon, tax_id)
            if not taxon:
                raise HTTPException(status_code=404, detail="Taxon not found")

            scientific_name = get_scientific_name(taxon)

            # Use cached URL first
            wikipedia_data = {
                "extract": "",
                "thumbnail": taxon.photo_url,
                "source_url": None,
            }

            children = session.exec(
                select(Taxon).where(Taxon.parent_tax_id == tax_id)
            ).all()

            # Extract names to payload before committing to prevent DetachedInstanceError or expired evaluation calls
            response_payload = {
                "tax_id": taxon.tax_id,
                "parent_tax_id": taxon.parent_tax_id,
                "rank": taxon.rank,
                "names": [
                    {"txt": n.name_txt, "class": n.name_class} for n in taxon.names
                ],
                "scientific_name": scientific_name,
                "children": [
                    {
                        "tax_id": c.tax_id,
                        "rank": c.rank,
                        "scientific_name": get_scientific_name(c),
                    }
                    for c in children
                ],
                "wikipedia": wikipedia_data,
            }

            if scientific_name and not taxon.photo_checked:
                # Delegate to streamlined external API module
                wikipedia_data = fetch_wikipedia_summary(
                    scientific_name, taxon.photo_url
                )
                response_payload["wikipedia"] = wikipedia_data

                # Commit any newly found photos to cache
                taxon.photo_checked = True
                taxon.photo_url = wikipedia_data.get("thumbnail")
                session.add(taxon)
                session.commit()
                session.refresh(taxon)

            if scientific_name and not taxon.advanced_data_cached:
                with concurrent.futures.ThreadPoolExecutor() as executor:
                    iucn_future = executor.submit(
                        fetch_iucn_conservation,
                        scientific_name,
                        os.getenv(
                            "IUCN_API_TOKEN", "JX8HpArobAC9Gc67HzhwBfA834foengAeXJ7"
                        ),
                    )
                    otol_future = executor.submit(
                        fetch_otol_phylogenetics, scientific_name
                    )
                    eol_future = executor.submit(fetch_eol_traits, scientific_name)
                    uniprot_future = executor.submit(
                        fetch_uniprot_data, scientific_name
                    )

                    iucn_data = iucn_future.result()
                    otol_data = otol_future.result()
                    eol_data = eol_future.result()
                    protein_records = uniprot_future.result()

                taxon.conservation_status = iucn_data.get("conservation_status")
                taxon.population_trend = iucn_data.get("population_trend")
                taxon.otol_id = otol_data.get("otol_id")
                taxon.habitat_type = eol_data.get("habitat_type")
                taxon.marine_flag = eol_data.get("marine_flag")
                taxon.terrestrial_flag = eol_data.get("terrestrial_flag")

                for pr in protein_records:
                    new_prot = Protein(
                        tax_id=taxon.tax_id,
                        uniprot_id=pr["uniprot_id"],
                        protein_name=pr["protein_name"],
                        function_description=pr["function_description"],
                    )
                    session.add(new_prot)

                # Commit advanced data to cache
                taxon.advanced_data_cached = True
                session.add(taxon)
                session.commit()
                session.refresh(taxon)

            # Embed newly structured fields
            response_payload.update(
                {
                    "lineage_path": taxon.lineage_path,
                    "conservation_status": taxon.conservation_status,
                    "population_trend": taxon.population_trend,
                    "habitat_type": taxon.habitat_type,
                    "marine_flag": taxon.marine_flag,
                    "terrestrial_flag": taxon.terrestrial_flag,
                    "otol_id": taxon.otol_id,
                    "proteins": [
                        {
                            "uniprot_id": p.uniprot_id,
                            "name": p.protein_name,
                            "function": p.function_description,
                        }
                        for p in taxon.proteins
                    ],
                }
            )

            return response_payload

    except HTTPException:
        raise
    except SQLAlchemyError:
        raise HTTPException(status_code=500, detail="Database access error")
    except Exception:
        raise HTTPException(
            status_code=500, detail="Unexpected error during details fetch"
        )


@app.get("/taxa/{tax_id}/lineage")
def get_taxon_lineage(tax_id: int):
    """
    Fetch the taxonomic lineage recursively up to the root,
    along with immediate children to display a branching network.
    """
    try:
        with Session(engine) as session:
            elements = []
            visited_nodes = set()

            def add_node(taxon, is_target=False):
                if taxon.tax_id in visited_nodes:
                    return
                visited_nodes.add(taxon.tax_id)
                sci_name = get_scientific_name(taxon)
                elements.append(
                    {
                        "data": {
                            "id": str(taxon.tax_id),
                            "label": sci_name or f"Taxon {taxon.tax_id}",
                            "rank": taxon.rank,
                            "is_target": is_target,
                            "photo_url": taxon.photo_url,
                        }
                    }
                )

            def add_edge(source_id, target_id):
                elements.append(
                    {"data": {"source": str(source_id), "target": str(target_id)}}
                )

            current_id = tax_id
            current_taxon = session.get(Taxon, current_id)
            if not current_taxon:
                return {"lineage": []}

            add_node(current_taxon, is_target=True)

            # 1. Lineage up to root (optimized via lineage_path fast batching)
            if current_taxon.lineage_path:
                path_ids = [int(i) for i in current_taxon.lineage_path.split("/") if i]
                fetch_ids = [i for i in path_ids if i != current_taxon.tax_id]
                if fetch_ids:
                    parents = session.exec(
                        select(Taxon).where(Taxon.tax_id.in_(fetch_ids))
                    ).all()
                    for p in parents:
                        add_node(p)
                for i in range(len(path_ids) - 1):
                    parent_id = path_ids[i]
                    child_id = path_ids[i + 1]
                    add_edge(child_id, parent_id)
            else:
                lineage_node = current_taxon
                depth = 0
                while (
                    lineage_node.parent_tax_id is not None
                    and lineage_node.parent_tax_id != lineage_node.tax_id
                    and depth < 10
                ):
                    parent = session.get(Taxon, lineage_node.parent_tax_id)
                    if not parent:
                        break
                    add_node(parent)
                    add_edge(lineage_node.tax_id, parent.tax_id)
                    lineage_node = parent
                    depth += 1

            # 2. Immediate children
            children = session.exec(
                select(Taxon).where(Taxon.parent_tax_id == tax_id).limit(15)
            ).all()
            for child in children:
                add_node(child)
                add_edge(child.tax_id, tax_id)

            # 3. Siblings (other children of the current node's parent)
            if (
                current_taxon.parent_tax_id
                and current_taxon.parent_tax_id != current_taxon.tax_id
            ):
                siblings = session.exec(
                    select(Taxon)
                    .where(Taxon.parent_tax_id == current_taxon.parent_tax_id)
                    .limit(15)
                ).all()
                for sib in siblings:
                    if sib.tax_id != tax_id:
                        add_node(sib)
                        add_edge(sib.tax_id, current_taxon.parent_tax_id)

            return {"lineage": elements}

    except Exception:
        raise HTTPException(status_code=500, detail="Error fetching lineage")


@app.post("/taxa/multi_lineage")
def get_multi_lineage(tax_ids: List[int] = Body(...)):
    """
    Fetch the taxonomic lineage up to root for a list of tax_ids,
    combining them into a single graph formatted for Cytoscape.
    """
    if not tax_ids:
        return {"lineage": []}

    # Cap the maximum number of initial nodes to prevent DOS attacks/overloads
    if len(tax_ids) > 150:
        tax_ids = tax_ids[:150]

    try:
        with Session(engine) as session:
            elements = []
            visited_nodes = set()
            added_edges = set()

            def add_node(taxon, is_target=False):
                if taxon.tax_id in visited_nodes:
                    return
                visited_nodes.add(taxon.tax_id)
                sci_name = get_scientific_name(taxon)
                elements.append(
                    {
                        "data": {
                            "id": str(taxon.tax_id),
                            "label": sci_name or f"Taxon {taxon.tax_id}",
                            "rank": taxon.rank,
                            "is_target": is_target,
                            "photo_url": taxon.photo_url,
                        }
                    }
                )

            def add_edge(source_id, target_id):
                edge_id = f"{source_id}-{target_id}"
                if edge_id in added_edges:
                    return
                added_edges.add(edge_id)
                elements.append(
                    {"data": {"source": str(source_id), "target": str(target_id)}}
                )

            # Phase 1: Bulk Fetch target taxons and their paths
            target_taxons = session.exec(
                select(Taxon).where(Taxon.tax_id.in_(tax_ids))
            ).all()

            all_path_ids = set()
            path_maps = []

            for taxon in target_taxons:
                add_node(taxon, is_target=True)
                if taxon.lineage_path:
                    ids = [int(i) for i in taxon.lineage_path.split("/") if i]
                    all_path_ids.update(ids)
                    path_maps.append(ids)

            # Do not re-fetch the target taxons
            all_path_ids.difference_update({t.tax_id for t in target_taxons})

            # Phase 2: Bulk fetch all ancestor nodes across all lineages
            if all_path_ids:
                ancestors = session.exec(
                    select(Taxon).where(Taxon.tax_id.in_(list(all_path_ids)))
                ).all()
                for anc in ancestors:
                    add_node(anc)

            # Phase 3: Construct unified edge map from paths
            for path_ids in path_maps:
                for i in range(len(path_ids) - 1):
                    parent_id = path_ids[i]
                    child_id = path_ids[i + 1]
                    add_edge(child_id, parent_id)

            return {"lineage": elements}

    except Exception:
        import traceback

        traceback.print_exc()
        raise HTTPException(
            status_code=500, detail="Error assembling multi-lineage graph"
        )


@app.get("/taxa/{tax_id}/references")
def get_taxon_references(tax_id: int):
    """Fetch a live feed of academic references related to the taxon from EuropePMC."""
    try:
        with Session(engine) as session:
            taxon = session.get(Taxon, tax_id)
            if not taxon:
                raise HTTPException(status_code=404, detail="Taxon not found")

            scientific_name = get_scientific_name(taxon)
            refs = fetch_europepmc_references(scientific_name)
            return {"references": refs}
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=500, detail="Error fetching academic references"
        )


@app.get("/taxa/{tax_id}/occurrences")
def get_taxon_occurrences(tax_id: int):
    """Fetches historical physical observation coordinates for a taxon from GBIF."""
    with Session(engine) as session:
        taxon = session.get(Taxon, tax_id)
        if not taxon:
            raise HTTPException(status_code=404, detail="Taxon not found")

        scientific_name = get_scientific_name(taxon)

    try:
        occurrences = fetch_gbif_occurrences(scientific_name)
        return {"occurrences": occurrences}
    except Exception:
        raise HTTPException(status_code=500, detail="Error fetching GBIF occurrences")


@app.get("/taxa/{tax_id}/samples")
def get_taxon_samples(tax_id: int):
    """Fetches genomic sequence sample locations from ENA."""
    with Session(engine) as session:
        taxon = session.get(Taxon, tax_id)
        if not taxon:
            raise HTTPException(status_code=404, detail="Taxon not found")

    try:
        samples = fetch_ena_samples(tax_id)
        return {"samples": samples}
    except Exception:
        raise HTTPException(status_code=500, detail="Error fetching ENA samples")
