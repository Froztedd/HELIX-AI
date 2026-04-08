"""
Mechanism Analyst Agent (Tier 2).

Given a convergence protein + drug + disease, this agent uses Gemini
to reason about the biological mechanism by which the drug might treat the disease.
"""
import asyncio
import logging
from typing import List

from helix.agents.graph_definition import HelixState
from helix.agents.tools import protein_info_tool, drug_info_tool
from helix.services import llm_client

logger = logging.getLogger(__name__)


MECHANISM_SYSTEM_PROMPT = """You are a computational pharmacology expert.
Given a candidate protein that emerged from network analysis of a disease,
and a drug that may bind to this protein, explain the biological mechanism
by which this drug might treat the disease.

If the drug is listed as "No known drug" or "Unknown", focus on:
- The protein's function and disease relevance
- What kind of drug (inhibitor, activator, antibody) would be needed
- Known druggable pockets or domains on this protein

Structure your response as:
1. Protein Function: What does this protein do?
2. Disease Link: How is this protein connected to disease pathology?
3. Drug Mechanism: How does the drug affect this protein? (or what type of drug would work)
4. Therapeutic Hypothesis: Why might targeting this protein treat the disease?
5. Confidence: HIGH / MEDIUM / LOW with reasoning

Be concise but scientifically rigorous. Use specific molecular details.
"""


async def _analyze_one(candidate: dict, disease_name: str) -> dict:
    """Analyze mechanism for a single candidate."""
    protein = candidate.get("protein", candidate.get("gene_symbol", "Unknown"))
    drug = candidate.get("drug", candidate.get("drug_name", "Unknown"))

    # Enrich with tool data
    protein_func = await protein_info_tool.get_function(protein)
    pathways = await protein_info_tool.get_pathway_membership(protein)
    drug_info = await drug_info_tool.get_interactions(drug)

    context_parts = [
        f"Disease: {disease_name}",
        f"Target Protein: {protein}",
        f"Drug: {drug}",
    ]
    if protein_func:
        context_parts.append(f"Protein Function (UniProt): {protein_func}")
    if pathways:
        context_parts.append(f"Pathways: {'; '.join(pathways[:5])}")
    if drug_info:
        interactions_str = "; ".join(
            f"{d['gene_name']} ({d['interaction_type']})" for d in drug_info[:5]
        )
        context_parts.append(f"Known Drug Targets: {interactions_str}")

    user_message = "\n".join(context_parts)

    try:
        report = await llm_client.call(
            system_prompt=MECHANISM_SYSTEM_PROMPT,
            user_message=user_message,
            max_tokens=2048,
        )
    except Exception as e:
        logger.error("Mechanism analysis failed for %s+%s: %s", protein, drug, e)
        report = f"Analysis unavailable: {e}"

    return {"candidate": f"{protein}+{drug}", "protein": protein, "drug": drug, "report": report}


async def mechanism_agent(state: HelixState) -> dict:
    """LangGraph node: analyze mechanism for each candidate."""
    candidates = state.get("candidates", [])
    disease = state.get("disease_name", "")

    tasks = [_analyze_one(c, disease) for c in candidates]
    reports = await asyncio.gather(*tasks, return_exceptions=True)

    mechanism_reports = []
    for r in reports:
        if isinstance(r, Exception):
            logger.error("Mechanism agent exception: %s", r)
            mechanism_reports.append({"candidate": "unknown", "report": str(r)})
        else:
            mechanism_reports.append(r)

    return {"mechanism_reports": mechanism_reports}
