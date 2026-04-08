"""
DisGeNET REST service: queries the DisGeNET API to resolve a disease name
to a list of associated gene symbols.

Falls back to the local associations TSV when available
(preferred for demo/offline use).

Phase 1 implementation tasks:
- get_disease_genes(): disease name → gene symbols via API or local file
"""
import aiohttp
from typing import List, Optional


DISGENET_API_BASE = "https://www.disgenet.org/api"


async def get_disease_genes(
    disease_name: str,
    api_key: Optional[str] = None,
    max_genes: int = 15,
) -> List[str]:
    """
    Return up to max_genes gene symbols associated with the given disease name.
    Sorted by DisGeNET association score descending.

    TODO (Phase 1): implement — try local TSV first, fall back to API
    """
    raise NotImplementedError("Phase 1: implement get_disease_genes")
