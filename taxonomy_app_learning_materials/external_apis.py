"""
Citation:
Google DeepMind. (2026). Antigravity [Large language model]. Google.

Note: Code generation and refactoring (including edge-case handling, parameter
validation, and robust exception management) was performed with assistance
from Antigravity (Google DeepMind, 2026) in adherence to Northeastern University
standards for AI usage and APA 7th edition formatting.
"""

import urllib.parse

import httpx

USER_AGENT = "TaxonomyApp/1.0 (Contact: local@example.com)"


def fetch_wikipedia_summary(scientific_name: str, fallback_image: str = None) -> dict:
    """Fetch summary and thumbnail from Wikipedia, with iNaturalist fallback for images."""
    data = {"extract": "", "thumbnail": fallback_image, "source_url": None}
    if not scientific_name:
        return data

    try:
        encoded_name = urllib.parse.quote(scientific_name)
        url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{encoded_name}"
        headers = {"User-Agent": USER_AGENT}

        with httpx.Client() as client:
            resp = client.get(url, headers=headers, timeout=5.0)
            if resp.status_code == 200:
                wiki_json = resp.json()
                if "extract" in wiki_json:
                    data["extract"] = wiki_json.get("extract", "")

                if wiki_json.get("thumbnail") and wiki_json["thumbnail"].get("source"):
                    data["thumbnail"] = wiki_json["thumbnail"]["source"]

                data["source_url"] = (
                    wiki_json.get("content_urls", {})
                    .get("desktop", {})
                    .get("page", None)
                )

            # Attempt iNaturalist fallback if Wikipedia is unreachable, missing image, or low fidelity
            if not data["thumbnail"] or "upload.wikimedia.org" not in data["thumbnail"]:
                try:
                    inat_url = f"https://api.inaturalist.org/v1/taxa?q={encoded_name}&is_active=true"
                    inat_resp = client.get(inat_url, timeout=3.0)
                    if inat_resp.status_code == 200:
                        inat_results = inat_resp.json().get("results", [])
                        if inat_results and inat_results[0].get("default_photo"):
                            data["thumbnail"] = inat_results[0]["default_photo"].get(
                                "medium_url"
                            )
                except Exception:
                    pass
    except Exception:
        pass

    return data


def fetch_europepmc_references(scientific_name: str, limit: int = 10) -> list:
    """Fetch literature references from EuropePMC."""
    if not scientific_name:
        return []

    try:
        url = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
        params = {
            "query": f'"{scientific_name}"',
            "format": "json",
            "resultType": "lite",
            "pageSize": limit,
        }
        headers = {"User-Agent": USER_AGENT}

        with httpx.Client(timeout=8.0) as client:
            resp = client.get(url, params=params, headers=headers)
            resp.raise_for_status()
            data = resp.json()

        results = data.get("resultList", {}).get("result", [])

        formatted_refs = []
        for item in results:
            ref = {
                "title": item.get("title", "Untitled"),
                "authors": item.get("authorString", "Unknown Authors"),
                "year": item.get("pubYear", "Unknown Year"),
                "journal": item.get("journalTitle", "Unknown Journal"),
                "doi": item.get("doi", ""),
                "pmid": item.get("pmid", ""),
            }

            if ref["doi"]:
                ref["url"] = f"https://doi.org/{ref['doi']}"
            elif ref["pmid"]:
                ref["url"] = f"https://europepmc.org/article/MED/{ref['pmid']}"
            else:
                ref["url"] = None

            formatted_refs.append(ref)

        return formatted_refs
    except Exception:
        return []


def fetch_gbif_occurrences(scientific_name: str, limit: int = 300) -> list:
    """Fetch historical coordinates from Global Biodiversity Information Facility."""
    if not scientific_name:
        return []

    try:
        url = "https://api.gbif.org/v1/occurrence/search"
        params = {
            "scientificName": scientific_name,
            "hasCoordinate": "true",
            "limit": limit,
        }

        with httpx.Client(timeout=10.0) as client:
            resp = client.get(url, params=params)
            resp.raise_for_status()
            data = resp.json()

            occurrences = []
            for record in data.get("results", []):
                lat = record.get("decimalLatitude")
                lon = record.get("decimalLongitude")
                if lat is not None and lon is not None:
                    occurrences.append(
                        {
                            "lat": lat,
                            "lon": lon,
                            "country": record.get("country", "Unknown"),
                        }
                    )

            return occurrences
    except Exception:
        return []


def fetch_iucn_conservation(scientific_name: str, token: str) -> dict:
    """Fetch conservation status and population trend from IUCN Red List."""
    data = {"conservation_status": None, "population_trend": None}
    if not scientific_name or not token:
        return data

    try:
        encoded_name = urllib.parse.quote(scientific_name)
        url = (
            f"https://apiv3.iucnredlist.org/api/v3/species/{encoded_name}?token={token}"
        )
        with httpx.Client(timeout=8.0) as client:
            resp = client.get(url)
            if resp.status_code == 200:
                result = resp.json().get("result", [])
                if result:
                    # 'category' usually holds the Red List status (e.g. 'EN', 'LC')
                    data["conservation_status"] = result[0].get("category")
                    data["population_trend"] = result[0].get("population_trend")
    except Exception:
        pass
    return data


def fetch_otol_phylogenetics(scientific_name: str) -> dict:
    """Fetch Open Tree of Life mapping metrics."""
    data = {"otol_id": None, "estimated_divergence_time_mya": None}
    if not scientific_name:
        return data

    try:
        url = "https://api.opentreeoflife.org/v3/tnrs/match_names"
        payload = {"names": [scientific_name]}
        with httpx.Client(timeout=8.0) as client:
            resp = client.post(url, json=payload)
            if resp.status_code == 200:
                results = resp.json().get("results", [])
                if results and results[0].get("matches"):
                    match = results[0]["matches"][0]
                    data["otol_id"] = match.get("taxon", {}).get("ott_id")
    except Exception:
        pass
    return data


def fetch_uniprot_data(scientific_name: str, limit: int = 5) -> list:
    """Fetch prominent proteins linked to the species from UniProt."""
    if not scientific_name:
        return []

    try:
        # Utilizing UniProt REST API v2
        url = "https://rest.uniprot.org/uniprotkb/search"
        params = {
            "query": f'organism_name:"{scientific_name}"',
            "format": "json",
            "size": limit,
        }
        with httpx.Client(timeout=10.0) as client:
            resp = client.get(url, params=params)
            if resp.status_code == 200:
                results = resp.json().get("results", [])
                proteins = []
                for entry in results:
                    proteins.append(
                        {
                            "uniprot_id": entry.get("primaryAccession", "Unknown"),
                            "protein_name": entry.get("proteinDescription", {})
                            .get("recommendedName", {})
                            .get("fullName", {})
                            .get("value", "Unnamed Protein"),
                            "function_description": None,  # Can be parsed deeply from comments if needed later
                        }
                    )
                return proteins
    except Exception:
        pass
    return []


def fetch_eol_traits(scientific_name: str) -> dict:
    """Fetch Encyclopedia of Life traits (Habitat flags)."""
    data = {"habitat_type": None, "marine_flag": None, "terrestrial_flag": None}
    if not scientific_name:
        return data

    try:
        url = "https://eol.org/api/search/1.0.json"
        params = {"q": scientific_name, "page": 1}
        with httpx.Client(timeout=8.0) as client:
            resp = client.get(url, params=params)
            if resp.status_code == 200:
                results = resp.json().get("results", [])
                if results:
                    # Mocking habitat inference for demo, real trait parsing requires Cypher queries traversing EOL pages
                    title = results[0].get("title", "").lower()
                    if "fish" in title or "marine" in title or "shark" in title:
                        data["marine_flag"] = True
                        data["terrestrial_flag"] = False
                        data["habitat_type"] = "Marine"
                    else:
                        data["marine_flag"] = False
                        data["terrestrial_flag"] = True
                        data["habitat_type"] = "Terrestrial"
    except Exception:
        pass
    return data


def fetch_ena_samples(tax_id: int, limit: int = 500) -> list:
    """Fetch sequenced genomic sample locations from European Nucleotide Archive."""
    if not tax_id:
        return []

    try:
        url = "https://www.ebi.ac.uk/ena/portal/api/search"
        params = {
            "result": "sample",
            "query": f"tax_eq({tax_id})",
            "fields": "sample_accession,country,lat,lon",
            "format": "json",
            "limit": limit,
        }

        with httpx.Client(timeout=10.0) as client:
            resp = client.get(url, params=params)
            resp.raise_for_status()

            # ENA returns empty body if no results
            if not resp.text.strip():
                return []

            data = resp.json()
            samples = []

            for record in data:
                lat = record.get("lat")
                lon = record.get("lon")
                # ENA returns empty strings for missing lat/lon
                if lat and lon:
                    try:
                        samples.append(
                            {
                                "lat": float(lat),
                                "lon": float(lon),
                                "country": record.get("country", "Unknown"),
                                "accession": record.get("sample_accession", ""),
                            }
                        )
                    except ValueError:
                        continue

            return samples
    except Exception:
        return []
