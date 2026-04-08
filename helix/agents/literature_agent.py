"""
Literature RAG Validator Agent (Tier 2).

Full RAG pipeline:
  1. Search PubMed for "{drug} AND {disease}" → PMIDs
  2. Fetch top-20 abstracts
  3. Pass abstracts as context to Gemini for synthesis
"""
import asyncio
import logging
from typing import List

from helix.agents.graph_definition import HelixState
from helix.agents.tools import pubmed_tool
from helix.services import llm_client

logger = logging.getLogger(__name__)


LITERATURE_SYSTEM_PROMPT = """You are a systematic review expert in biomedical research.
Based ONLY on the provided PubMed abstracts, synthesize the evidence for
using this drug to treat this disease. Do NOT add information not in the abstracts.

Structure your response as:
1. Total papers found: X
2. Supporting evidence: (papers that support this use, with PMID citations)
3. Opposing evidence: (papers that refute or show no effect)
4. Clinical trial status: (any trials? what phase? outcomes?)
5. Evidence Strength: STRONG / MODERATE / WEAK / NONE with reasoning

If no relevant papers are found, state that clearly.
"""


async def _review_one(candidate: dict, disease_name: str) -> dict:
    """Literature review for a single candidate."""
    protein = candidate.get("protein", candidate.get("gene_symbol", "Unknown"))
    drug = candidate.get("drug", candidate.get("drug_name", "Unknown"))

    # PubMed RAG: search → fetch → synthesize
    # Use protein + disease query when drug is unknown
    if drug in ("No known drug", "Unknown", ""):
        query = f"{protein} AND {disease_name}"
    else:
        query = f"{drug} AND {disease_name}"
    pmids = await pubmed_tool.search(query, max_results=20)
    abstracts = await pubmed_tool.fetch_abstracts(pmids) if pmids else []

    context_parts = [
        f"Disease: {disease_name}",
        f"Drug: {drug}",
        f"Target Protein: {protein}",
        f"PubMed search query: \"{query}\"",
        f"Papers found: {len(pmids)}",
        "",
    ]

    if abstracts:
        context_parts.append("=== RETRIEVED ABSTRACTS ===")
        for i, ab in enumerate(abstracts[:15], 1):
            context_parts.append(
                f"\n[{i}] PMID: {ab['pmid']}\n"
                f"Title: {ab['title']}\n"
                f"Abstract: {ab['abstract'][:600]}"
            )
    else:
        context_parts.append("No PubMed abstracts were retrieved for this query.")

    user_message = "\n".join(context_parts)

    try:
        report = await llm_client.call(
            system_prompt=LITERATURE_SYSTEM_PROMPT,
            user_message=user_message,
            max_tokens=2048,
        )
    except Exception as e:
        logger.error("Literature analysis failed for %s+%s: %s", protein, drug, e)
        report = f"Analysis unavailable: {e}"

    return {
        "candidate": f"{protein}+{drug}",
        "protein": protein,
        "drug": drug,
        "report": report,
        "pmids": pmids,
    }


async def literature_agent(state: HelixState) -> dict:
    """LangGraph node: PubMed RAG validation for each candidate."""
    candidates = state.get("candidates", [])
    disease = state.get("disease_name", "")

    # Run sequentially to respect PubMed rate limits (3 req/s without key)
    literature_reports = []
    for c in candidates:
        try:
            report = await _review_one(c, disease)
            literature_reports.append(report)
        except Exception as e:
            logger.error("Literature agent exception: %s", e)
            literature_reports.append({"candidate": "unknown", "report": str(e)})
        await asyncio.sleep(0.4)  # rate limiting

    return {"literature_reports": literature_reports}
