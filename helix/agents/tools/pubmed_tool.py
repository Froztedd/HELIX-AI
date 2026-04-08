"""
PubMed tool for Literature RAG Agent.
Wraps PubMed E-Utilities API: search + fetch abstracts.
"""
import logging
from typing import List, Dict

from helix.services import pubmed_client

logger = logging.getLogger(__name__)


async def search(query: str, max_results: int = 20) -> List[str]:
    """Search PubMed for query string, return list of PMIDs."""
    return await pubmed_client.search(query, max_results=max_results)


async def fetch_abstracts(pmids: List[str]) -> List[Dict]:
    """Fetch abstracts for a list of PMIDs. Returns [{pmid, title, abstract}, ...]."""
    return await pubmed_client.fetch_abstracts(pmids)
