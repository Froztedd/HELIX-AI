"""
Pydantic request/response schemas for all HELIX API endpoints.
Covers Tier 1 (graph swarm) and Tier 2 (LangGraph agent) events.
"""
from pydantic import BaseModel
from typing import List, Optional


# ── Search ──────────────────────────────────────────────────────────────

class SearchRequest(BaseModel):
    query: str


class SearchResponse(BaseModel):
    query: str
    disease_id: Optional[str] = None    # EFO ID from Open Targets
    genes: List[str]
    source: str


# ── Graph ────────────────────────────────────────────────────────────────

class Node(BaseModel):
    id: str
    label: str
    degree: int
    pagerank: float
    is_seed: bool


class Edge(BaseModel):
    source: str
    target: str
    weight: float
    coexpression: float
    experimental: float
    database: float
    cooccurrence: float


class SubgraphRequest(BaseModel):
    seed_genes: List[str]
    max_hops: int = 2
    max_nodes: int = 500


class SubgraphResponse(BaseModel):
    nodes: List[Node]
    edges: List[Edge]


# ── Drugs ────────────────────────────────────────────────────────────────

class DrugHit(BaseModel):
    drug_name: str
    interaction_type: str
    fda_approved: bool
    evidence_pmids: List[str]


class DrugResponse(BaseModel):
    protein: str
    drugs: List[DrugHit]


# ── Tier 1: Swarm WebSocket events ───────────────────────────────────────

class AgentMoveEvent(BaseModel):
    type: str = "agent_move"
    agent_id: int
    agent_type: str
    node: str
    step: int


class ConvergenceEvent(BaseModel):
    type: str = "convergence"
    node: str
    gene_symbol: Optional[str] = None
    types_converged: int
    confidence: float
    drugs: List[DrugHit]


class SwarmCompleteEvent(BaseModel):
    type: str = "complete"
    total_candidates: int
    top_hits: List[dict]
    duration_seconds: float


# ── Tier 2: LangGraph SSE events ─────────────────────────────────────────

class AnalysisStartEvent(BaseModel):
    type: str = "analysis_start"
    candidate: str                      # "{protein}+{drug}"
    agent: str                          # "mechanism" | "safety" | "literature" | "synthesis"


class AnalysisChunkEvent(BaseModel):
    type: str = "analysis_chunk"
    candidate: str
    agent: str
    text: str                           # Streamed token chunk


class StructuredReport(BaseModel):
    summary: str
    details: dict


class AnalysisCompleteEvent(BaseModel):
    type: str = "analysis_complete"
    candidate: str
    agent: str
    report: StructuredReport


class FinalGrade(BaseModel):
    protein: str
    drug: str
    grade: str                          # A-F
    verdict: str
    key_strength: str
    key_risk: str
    next_step: str
    swarm_confidence: float


class AnalysisDoneEvent(BaseModel):
    type: str = "analysis_done"
    total: int
    ranked_results: List[FinalGrade]
    duration_seconds: float
