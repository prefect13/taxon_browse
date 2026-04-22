"""
Taxonomy API Models

This program handles schema definitions for the SQLModel database.

Citation:
Google DeepMind. (2026). Antigravity [Large language model]. Google.

Note: Code generation and refactoring (including edge-case handling, parameter
validation, and robust exception management) was performed with assistance
from Antigravity (Google DeepMind, 2026) in adherence to Northeastern University
standards for AI usage and APA 7th edition formatting.
"""

from typing import List, Optional

from sqlmodel import Field, Relationship, SQLModel


class Protein(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    tax_id: int = Field(foreign_key="taxon.tax_id", index=True)
    uniprot_id: str = Field(index=True)
    protein_name: str
    function_description: Optional[str] = Field(default=None)

    # Relationships
    taxon: "Taxon" = Relationship(back_populates="proteins")


class Taxon(SQLModel, table=True):
    tax_id: int = Field(primary_key=True)
    parent_tax_id: Optional[int] = Field(default=None, foreign_key="taxon.tax_id")
    rank: str = Field(default="unknown")
    photo_url: Optional[str] = Field(default=None)
    photo_checked: bool = Field(default=False)

    # Fast API Querying Optimization
    lineage_path: Optional[str] = Field(default=None, index=True)
    advanced_data_cached: bool = Field(default=False)

    # Environmental & Ecological
    conservation_status: Optional[str] = Field(default=None)
    population_trend: Optional[str] = Field(default=None)
    habitat_type: Optional[str] = Field(default=None)
    marine_flag: Optional[bool] = Field(default=None)
    terrestrial_flag: Optional[bool] = Field(default=None)

    # Phylogenetics
    otol_id: Optional[int] = Field(default=None)
    estimated_divergence_time_mya: Optional[float] = Field(default=None)

    # Relationships
    parent: Optional["Taxon"] = Relationship(
        back_populates="children",
        sa_relationship_kwargs=dict(remote_side="Taxon.tax_id"),
    )
    children: List["Taxon"] = Relationship(back_populates="parent")
    names: List["TaxonName"] = Relationship(
        back_populates="taxon", sa_relationship_kwargs={"cascade": "all, delete-orphan"}
    )
    proteins: List["Protein"] = Relationship(
        back_populates="taxon", sa_relationship_kwargs={"cascade": "all, delete-orphan"}
    )


class TaxonName(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    tax_id: int = Field(foreign_key="taxon.tax_id", index=True)
    name_txt: str = Field(index=True)
    name_class: str = Field(index=True)
    is_accepted_name: bool = Field(default=False, index=True)

    # Relationships
    taxon: "Taxon" = Relationship(back_populates="names")
