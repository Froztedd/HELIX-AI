"""
SSE (Server-Sent Events) endpoint for Tier 2 LangGraph analysis.

Client connects to  GET /api/analysis?disease=...&candidates=[...]
Server streams status events and final results from the LangGraph pipeline.
"""
import json
import asyncio
import logging
import time
from typing import List

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from helix.agents.graph_definition import build_helix_graph

logger = logging.getLogger(__name__)

router = APIRouter()


class AnalysisRequest(BaseModel):
    disease_name: str
    disease_id: str
    candidates: List[dict]


async def _event_stream(disease_name: str, disease_id: str, candidates: list):
    """Async generator that runs the LangGraph workflow and yields SSE events."""
    start_time = time.time()

    # Emit start event for each candidate
    for c in candidates:
        protein = c.get("protein", c.get("gene_symbol", "Unknown"))
        drug = c.get("drug", c.get("drug_name", "Unknown"))
        yield _sse({"type": "analysis_start", "candidate": f"{protein}+{drug}", "agent": "mechanism"})

    await asyncio.sleep(0)

    # Build and run the LangGraph graph
    try:
        graph = build_helix_graph()

        # Normalize candidates to consistent format
        normalized = []
        for c in candidates:
            normalized.append({
                "protein": c.get("protein", c.get("gene_symbol", "Unknown")),
                "drug": c.get("drug", c.get("drug_name", "Unknown")),
                "confidence": c.get("confidence", 0.0),
            })

        initial_state = {
            "disease_name": disease_name,
            "disease_id": disease_id,
            "candidates": normalized,
            "mechanism_reports": [],
            "safety_reports": [],
            "literature_reports": [],
            "final_report": "",
        }

        # Stream node completions
        agents_done = set()
        final_state = None

        async for event in graph.astream(initial_state, stream_mode="updates"):
            for node_name, node_output in event.items():
                # Emit agent completion events
                agent_name = _node_to_agent(node_name)

                if node_name in ("mechanism_analyst", "safety_analyst", "literature_validator"):
                    agents_done.add(node_name)
                    # Emit reports as chunks
                    reports_key = {
                        "mechanism_analyst": "mechanism_reports",
                        "safety_analyst": "safety_reports",
                        "literature_validator": "literature_reports",
                    }[node_name]

                    reports = node_output.get(reports_key, [])
                    for report in reports:
                        candidate_key = report.get("candidate", "unknown")
                        yield _sse({
                            "type": "analysis_chunk",
                            "candidate": candidate_key,
                            "agent": agent_name,
                            "text": report.get("report", ""),
                        })
                        yield _sse({
                            "type": "analysis_complete",
                            "candidate": candidate_key,
                            "agent": agent_name,
                            "report": {"summary": report.get("report", "")[:200], "details": report},
                        })

                    # Emit progress
                    yield _sse({
                        "type": "analysis_chunk",
                        "candidate": "all",
                        "agent": agent_name,
                        "text": f"[{agent_name} complete — {len(reports)} candidates analyzed]",
                    })

                elif node_name == "synthesizer":
                    final_report_str = node_output.get("final_report", "[]")
                    try:
                        ranked_results = json.loads(final_report_str)
                    except json.JSONDecodeError:
                        ranked_results = [{
                            "protein": "Error", "drug": "Error", "grade": "F",
                            "verdict": "Failed to parse synthesis output",
                            "key_strength": "N/A", "key_risk": "N/A",
                            "next_step": "Retry", "swarm_confidence": 0.0,
                        }]

                    yield _sse({
                        "type": "analysis_chunk",
                        "candidate": "all",
                        "agent": "synthesis",
                        "text": final_report_str,
                    })

                    duration = round(time.time() - start_time, 1)
                    yield _sse({
                        "type": "analysis_done",
                        "total": len(ranked_results),
                        "ranked_results": ranked_results,
                        "duration_seconds": duration,
                    })

    except Exception as e:
        logger.exception("LangGraph analysis failed")
        yield _sse({
            "type": "analysis_error",
            "message": str(e),
        })
        yield _sse({
            "type": "analysis_done",
            "total": 0,
            "ranked_results": [],
            "duration_seconds": round(time.time() - start_time, 1),
        })


def _node_to_agent(node_name: str) -> str:
    return {
        "mechanism_analyst": "mechanism",
        "safety_analyst": "safety",
        "literature_validator": "literature",
        "synthesizer": "synthesis",
    }.get(node_name, node_name)


def _sse(data: dict) -> str:
    return f"data: {json.dumps(data)}\n\n"


@router.get("/analysis")
async def analysis_stream(disease_name: str, disease_id: str, candidates: str = "[]"):
    """SSE endpoint: streams LangGraph multi-agent analysis for the given candidates."""
    parsed_candidates = json.loads(candidates)
    return StreamingResponse(
        _event_stream(disease_name, disease_id, parsed_candidates),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
