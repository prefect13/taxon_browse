"""
Database Population

This script initializes the database and injects parsed datasets reliably into the Sqlite application.

Citation:
Google DeepMind. (2026). Antigravity [Large language model]. Google.

Note: Code generation and refactoring (including edge-case handling, parameter
validation, and robust exception management) was performed with assistance
from Antigravity (Google DeepMind, 2026) in adherence to Northeastern University
standards for AI usage and APA 7th edition formatting.
"""

import logging

from sqlalchemy import update, event
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.engine import Engine
from sqlmodel import Session, SQLModel, create_engine, select

from generators import parse_names, parse_nodes
from models import Taxon

DB_FILE = "taxonomy_learning.db"
sqlite_url = f"sqlite:///{DB_FILE}"

# Connection pool optimizations for safety & stability
engine = create_engine(
    sqlite_url, echo=False, connect_args={"check_same_thread": False, "timeout": 15}
)


@event.listens_for(Engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA synchronous=NORMAL")
    cursor.close()


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def create_db_and_tables():
    """Build the SQL tables defined by our schema."""
    try:
        SQLModel.metadata.create_all(engine)
        logger.info("Database schemas verified.")
    except SQLAlchemyError as err:
        logger.error(f"Failed to provision database schemas: {err}")
        raise


def build_lineage_paths():
    """Calculates and caches the lineage paths for all taxons directly into the db."""
    try:
        with Session(engine) as session:
            logger.info("Building lineage paths in memory...")
            all_taxons = session.exec(select(Taxon.tax_id, Taxon.parent_tax_id)).all()

            # Map parent ids
            parent_map = {t.tax_id: t.parent_tax_id for t in all_taxons}

            def get_path(tid):
                path = []
                curr = tid
                visited = set()
                while curr is not None and curr not in visited:
                    path.append(str(curr))
                    visited.add(curr)
                    # Stop if we hit the true root (parent = itself logic from generator leaves it as None)
                    curr = parent_map.get(curr)
                return "/".join(reversed(path))

            logger.info("Writing lineage paths to DB...")
            count = 0
            # Chunking updates could be faster, but this works for sqlite single processes natively
            for t_id in parent_map.keys():
                path = get_path(t_id)
                session.exec(
                    update(Taxon).where(Taxon.tax_id == t_id).values(lineage_path=path)
                )
                count += 1
                if count % 10000 == 0:
                    session.commit()
            session.commit()
            logger.info("Lineage paths successfully cached.")
    except Exception as e:
        logger.error(f"Error building lineages: {e}")


def populate_db(nodes_path: str, names_path: str):
    """Parses and ingests the raw dumps into the taxonomy_learning database."""
    create_db_and_tables()

    try:
        with Session(engine) as session:
            logger.info(f"Injecting Taxons from {nodes_path}...")
            taxon_count = 0
            for taxon in parse_nodes(nodes_path):
                session.add(taxon)
                taxon_count += 1
                if taxon_count % 10000 == 0:
                    session.commit()
            session.commit()
            logger.info(f"Successfully processed {taxon_count} taxon records.")

            logger.info(f"Injecting Taxon Names from {names_path}...")
            name_count = 0
            for name in parse_names(names_path):
                session.add(name)
                name_count += 1
                if name_count % 10000 == 0:
                    session.commit()
            session.commit()
            logger.info(f"Successfully processed {name_count} taxon name records.")

    except SQLAlchemyError as db_err:
        logger.critical(f"FATAL: Database error occurred, reverting state: {db_err}")
    except Exception as default_err:
        logger.critical(
            f"FATAL: Generalized error caught, halting insert: {default_err}"
        )


if __name__ == "__main__":
    populate_db("nodes.dmp", "names.dmp")
    build_lineage_paths()
