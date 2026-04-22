"""
Data Parsing Generators

This component is responsible for parsing taxonomy dump files efficiently using Python generators.

Citation:
Google DeepMind. (2026). Antigravity [Large language model]. Google.

Note: Code generation and refactoring (including edge-case handling, parameter
validation, and robust exception management) was performed with assistance
from Antigravity (Google DeepMind, 2026) in adherence to Northeastern University
standards for AI usage and APA 7th edition formatting.
"""

import logging
import os
from typing import Generator

from models import Taxon, TaxonName

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def parse_nodes(file_path: str) -> Generator[Taxon, None, None]:
    if not os.path.exists(file_path):
        logger.error(f"Error: {file_path} not found.")
        return

    try:
        with open(file_path, "r", encoding="utf-8") as file:
            for line_idx, line in enumerate(file, 1):
                parts = line.split("\t|\t")
                if len(parts) >= 3:
                    try:
                        tax_id = int(parts[0].strip())
                        parent_tax_id = int(parts[1].strip())
                        rank = parts[2].removesuffix("\t|").strip()

                        # Root nodes set their parent as themselves, resolve to None for schema adherence
                        if tax_id == parent_tax_id:
                            parent_tax_id = None

                        yield Taxon(
                            tax_id=tax_id, parent_tax_id=parent_tax_id, rank=rank
                        )
                    except ValueError as ve:
                        logger.warning(
                            f"Parse error on line {line_idx} in {file_path}: {ve}"
                        )
    except IOError as e:
        logger.error(f"IOError reading {file_path}: {e}")


def parse_names(file_path: str) -> Generator[TaxonName, None, None]:
    if not os.path.exists(file_path):
        logger.error(f"Error: {file_path} not found.")
        return

    try:
        with open(file_path, "r", encoding="utf-8") as file:
            for line_idx, line in enumerate(file, 1):
                parts = line.split("\t|\t")
                if len(parts) >= 4:
                    try:
                        tax_id = int(parts[0].strip())
                        name_txt = parts[1].strip()
                        name_class = parts[3].removesuffix("\t|").strip()
                        is_accepted_name = name_class == "scientific name"

                        yield TaxonName(
                            tax_id=tax_id,
                            name_txt=name_txt,
                            name_class=name_class,
                            is_accepted_name=is_accepted_name,
                        )
                    except ValueError as ve:
                        logger.warning(
                            f"Parse error on line {line_idx} in {file_path}: {ve}"
                        )
    except IOError as e:
        logger.error(f"IOError reading {file_path}: {e}")
