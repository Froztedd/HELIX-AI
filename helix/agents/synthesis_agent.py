"""
Synthesis Agent (Tier 2).

Receives structured outputs from Mechanism, Safety, and Literature agents.
Produces a final ranked report card with letter grades (A-F) for each candidate.
"""
import json
import logging

from helix.agents.graph_definition import HelixState
from helix.services import llm_client

logger = logging.getLogger(__name__)


SYNTHESIS_SYSTEM_PROMPT = """You are a drug repurposing strategist. You MUST respond with ONLY a valid JSON array.

Rules:
- Output a JSON array of objects, one per candidate, ranked best to worst.
- Each object MUST have exactly these keys: "protein", "drug", "grade", "verdict", "key_strength", "key_risk", "next_step"
- "grade" must be one of: "A", "B", "C", "D", "F"
- "verdict" must be at most 15 words
- "key_strength", "key_risk", "next_step" must each be one sentence
- Do NOT include markdown, code fences, or any text outside the JSON array
- Keep strings SHORT to avoid truncation. No multi-paragraph values.

Example output format:
[{"protein":"TP53","drug":"Nutlin-3a","grade":"B","verdict":"Promising MDM2 inhibitor restoring p53 tumor suppression","key_strength":"Strong preclinical evidence of target engagement.","key_risk":"Narrow therapeutic window with known GI toxicity.","next_step":"Phase II trial in BRCA1-mutant cancers."}]
"""


def _build_synthesis_context(state: HelixState) -> str:
    """Combine all agent reports into a single context string."""
    parts = [f"Disease: {state.get('disease_name', 'Unknown')}"]

    # Group reports by candidate
    candidates = {}
    for report in state.get("mechanism_reports", []):
        key = report.get("candidate", "unknown")
        candidates.setdefault(key, {})["mechanism"] = report.get("report", "")
        candidates[key]["protein"] = report.get("protein", "")
        candidates[key]["drug"] = report.get("drug", "")

    for report in state.get("safety_reports", []):
        key = report.get("candidate", "unknown")
        candidates.setdefault(key, {})["safety"] = report.get("report", "")

    for report in state.get("literature_reports", []):
        key = report.get("candidate", "unknown")
        candidates.setdefault(key, {})["literature"] = report.get("report", "")

    for key, data in candidates.items():
        parts.append(f"\n{'='*60}")
        parts.append(f"CANDIDATE: {key}")
        parts.append(f"{'='*60}")
        if data.get("mechanism"):
            parts.append(f"\n--- MECHANISM ANALYSIS ---\n{data['mechanism']}")
        if data.get("safety"):
            parts.append(f"\n--- SAFETY ASSESSMENT ---\n{data['safety']}")
        if data.get("literature"):
            parts.append(f"\n--- LITERATURE EVIDENCE ---\n{data['literature']}")

    return "\n".join(parts)


async def synthesis_agent(state: HelixState) -> dict:
    """LangGraph node: final synthesis and ranking of all candidates."""
    context = _build_synthesis_context(state)

    try:
        response = await llm_client.call(
            system_prompt=SYNTHESIS_SYSTEM_PROMPT,
            user_message=context,
            max_tokens=4096,
        )

        # Robustly extract JSON array from response
        text = response.strip()
        # Strip markdown fences if present
        if text.startswith("```"):
            text = text.split("\n", 1)[1] if "\n" in text else text
            text = text.rsplit("```", 1)[0].strip()
        # Find the JSON array boundaries
        start = text.find("[")
        end = text.rfind("]")
        if start != -1 and end != -1 and end > start:
            text = text[start:end + 1]
        grades = json.loads(text)

        # Attach swarm confidence from original candidates
        confidence_map = {}
        for c in state.get("candidates", []):
            protein = c.get("protein", c.get("gene_symbol", ""))
            drug = c.get("drug", c.get("drug_name", ""))
            confidence_map[f"{protein}+{drug}"] = c.get("confidence", 0.0)

        for g in grades:
            key = f"{g.get('protein', '')}+{g.get('drug', '')}"
            g["swarm_confidence"] = confidence_map.get(key, 0.0)

        final_report = json.dumps(grades, indent=2)
    except Exception as e:
        logger.error("Synthesis agent failed: %s", e)
        final_report = json.dumps([{
            "protein": "Error", "drug": "Error", "grade": "F",
            "verdict": f"Synthesis failed: {e}",
            "key_strength": "N/A", "key_risk": "N/A",
            "next_step": "Retry analysis",
            "swarm_confidence": 0.0,
        }])

    return {"final_report": final_report}
