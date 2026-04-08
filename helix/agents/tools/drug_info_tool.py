"""
Drug info tool: fetches drug details from the local DGIdb data.
"""
import csv
import logging
from pathlib import Path
from typing import List, Dict

from helix.config import settings

logger = logging.getLogger(__name__)

# Lazy-loaded in-memory index
_drug_index: Dict[str, List[Dict]] | None = None
_gene_index: Dict[str, List[Dict]] | None = None


def _load_index() -> None:
    global _drug_index, _gene_index
    if _drug_index is not None:
        return  # already loaded
    _drug_index = {}
    _gene_index = {}
    path = Path(settings.dgidb_interactions_path)
    if not path.exists():
        logger.warning("DGIdb file not found at %s", path)
        return
    with open(path, "r") as f:
        reader = csv.DictReader(f, delimiter="\t")
        for row in reader:
            drug = row.get("drug_name", "").upper()
            gene = row.get("gene_name", "").upper()
            entry = {
                "gene_name": row.get("gene_name", ""),
                "drug_name": row.get("drug_name", ""),
                "interaction_type": row.get("interaction_type", ""),
                "fda_approved": row.get("fda_approved", "false").lower() == "true",
                "pmids": row.get("pmids", ""),
            }
            _drug_index.setdefault(drug, []).append(entry)
            _gene_index.setdefault(gene, []).append(entry)


async def get_interactions(drug_name: str) -> List[Dict]:
    """Return known drug-gene interactions for a drug from local DGIdb data."""
    _load_index()
    return (_drug_index or {}).get(drug_name.upper(), [])


async def get_approvals(drug_name: str) -> Dict:
    """Return FDA approval status and known indications for a drug."""
    _load_index()
    interactions = (_drug_index or {}).get(drug_name.upper(), [])
    if not interactions:
        return {"drug": drug_name, "fda_approved": False, "targets": []}
    approved = any(i["fda_approved"] for i in interactions)
    targets = list({i["gene_name"] for i in interactions if i["gene_name"]})
    return {"drug": drug_name, "fda_approved": approved, "targets": targets}


async def get_gene_drugs(gene_name: str) -> List[Dict]:
    """Return all drugs that interact with a gene from local DGIdb data."""
    _load_index()
    return (_gene_index or {}).get(gene_name.upper(), [])
