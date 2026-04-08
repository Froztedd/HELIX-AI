"""
PubMed RAG validation service (Phase 2).
Queries PubMed for literature evidence of a drug-disease association.

Phase 2 implementation tasks:
- search_pubmed(): drug + disease → PMIDs + abstracts
- summarize_evidence(): LangChain RAG summary of relevant abstracts
"""
from typing import List, Dict


async def search_pubmed(drug_name: str, disease_name: str, max_results: int = 10) -> List[Dict]:
    """
    Search PubMed for papers linking drug_name to disease_name.

    TODO (Phase 2): implement via NCBI E-utilities API
    """
    raise NotImplementedError("Phase 2: implement search_pubmed")


async def summarize_evidence(pmids: List[str], drug: str, disease: str) -> str:
    """
    Use LangChain + retrieved abstracts to generate a brief evidence summary.

    TODO (Phase 2): implement
    """
    raise NotImplementedError("Phase 2: implement summarize_evidence")
