"""
Safety Analyst Agent (Tier 2).

Checks contraindications, drug-drug interactions, and safety concerns
for each drug candidate against the target disease patient population.
"""
import asyncio
import logging
from typing import List

from helix.agents.graph_definition import HelixState
from helix.agents.tools import drug_info_tool
from helix.services import llm_client

logger = logging.getLogger(__name__)


SAFETY_SYSTEM_PROMPT = """You are a pharmacovigilance expert.
Assess the safety profile of repurposing this drug for this disease.
Consider the typical patient population (age, comorbidities).

If the drug is listed as "No known drug" or "Unknown", assess the general
safety considerations for targeting this protein, including:
- Risks of modulating this target (on-target toxicity)
- Likely side effect profile based on the protein's role
- Patient population vulnerabilities

Structure your response as:
1. Known Side Effects: List major adverse effects (or predicted effects if drug unknown)
2. Drug-Drug Interactions: Common medications in this patient population
3. Contraindications: Conditions that preclude use
4. Therapeutic Window: Is dosing feasible?
5. Population Concerns: Age, comorbidities of typical patients
6. Safety Rating: FAVORABLE / CAUTION / UNFAVORABLE with reasoning

Be concise but thorough. Flag serious safety signals clearly.
"""


async def _assess_one(candidate: dict, disease_name: str) -> dict:
    """Safety assessment for a single candidate."""
    protein = candidate.get("protein", candidate.get("gene_symbol", "Unknown"))
    drug = candidate.get("drug", candidate.get("drug_name", "Unknown"))

    # Enrich with DGIdb data
    interactions = await drug_info_tool.get_interactions(drug)
    approval = await drug_info_tool.get_approvals(drug)

    context_parts = [
        f"Disease: {disease_name}",
        f"Target Protein: {protein}",
        f"Drug: {drug}",
        f"FDA Approved: {approval.get('fda_approved', False)}",
    ]
    if approval.get("targets"):
        context_parts.append(f"Known Targets: {', '.join(approval['targets'][:10])}")
    if interactions:
        itypes = list({i["interaction_type"] for i in interactions if i["interaction_type"]})
        if itypes:
            context_parts.append(f"Interaction Types: {', '.join(itypes[:8])}")

    user_message = "\n".join(context_parts)

    try:
        report = await llm_client.call(
            system_prompt=SAFETY_SYSTEM_PROMPT,
            user_message=user_message,
            max_tokens=2048,
        )
    except Exception as e:
        logger.error("Safety analysis failed for %s+%s: %s", protein, drug, e)
        report = f"Analysis unavailable: {e}"

    return {"candidate": f"{protein}+{drug}", "protein": protein, "drug": drug, "report": report}


async def safety_agent(state: HelixState) -> dict:
    """LangGraph node: safety assessment for each candidate."""
    candidates = state.get("candidates", [])
    disease = state.get("disease_name", "")

    tasks = [_assess_one(c, disease) for c in candidates]
    reports = await asyncio.gather(*tasks, return_exceptions=True)

    safety_reports = []
    for r in reports:
        if isinstance(r, Exception):
            logger.error("Safety agent exception: %s", r)
            safety_reports.append({"candidate": "unknown", "report": str(r)})
        else:
            safety_reports.append(r)

    return {"safety_reports": safety_reports}
