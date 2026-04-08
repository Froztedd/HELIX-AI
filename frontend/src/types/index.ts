/* ── Agent type colors ── */
export const AGENT_COLORS: Record<string, string> = {
  topological:  "#ff4757",
  coexpression: "#00ffc8",
  evolutionary: "#0088ff",
  pathway:      "#ffa07a",
  experimental: "#98d8c8",
};

/* ── Tier 1: Graph swarm WebSocket events ── */
export interface AgentMoveEvent {
  type: "agent_move";
  agent_id: number;
  agent_type: keyof typeof AGENT_COLORS;
  node: string;
  step: number;
}

export interface ConvergenceEvent {
  type: "convergence";
  node: string;
  gene_symbol?: string;
  types_converged: number;
  confidence: number;
  total_visits?: number;
  drugs: DrugHit[];
}

export interface SwarmCompleteEvent {
  type: "complete";
  total_candidates: number;
  top_hits: ConvergenceResult[];
  duration_seconds: number;
}

export interface SubgraphEvent {
  type: "subgraph";
  disease_id: string;
  genes: string[];
  seed_nodes: string[];
  nodes: GraphNode[];
  edges: GraphEdge[];
}

export interface SwarmErrorEvent {
  type: "error";
  message: string;
}

export type SwarmEvent =
  | AgentMoveEvent
  | ConvergenceEvent
  | SwarmCompleteEvent
  | SubgraphEvent
  | SwarmErrorEvent;

/* ── Tier 2: LangGraph SSE events ── */
export type AgentName = "mechanism" | "safety" | "literature" | "synthesis";

export interface AnalysisStartEvent {
  type: "analysis_start";
  candidate: string;
  agent: AgentName;
}

export interface AnalysisChunkEvent {
  type: "analysis_chunk";
  candidate: string;
  agent: AgentName;
  text: string;
}

export interface AnalysisCompleteEvent {
  type: "analysis_complete";
  candidate: string;
  agent: AgentName;
  report: Record<string, unknown>;
}

export interface FinalGrade {
  protein: string;
  drug: string;
  grade: string;
  verdict: string;
  key_strength: string;
  key_risk: string;
  next_step: string;
  swarm_confidence: number;
}

export interface AnalysisDoneEvent {
  type: "analysis_done";
  total: number;
  ranked_results: FinalGrade[];
  duration_seconds: number;
}

export type AnalysisEvent =
  | AnalysisStartEvent
  | AnalysisChunkEvent
  | AnalysisCompleteEvent
  | AnalysisDoneEvent;

/* ── Graph node / edge for D3 ── */
export interface GraphNode {
  id: string;
  label: string;
  degree: number;
  pagerank: number;
  is_seed: boolean;
  x?: number;
  y?: number;
  vx?: number;
  vy?: number;
  fx?: number | null;
  fy?: number | null;
}

export interface GraphEdge {
  source: string | GraphNode;
  target: string | GraphNode;
  weight: number;
  coexpression?: number;
  experimental?: number;
  database?: number;
  cooccurrence?: number;
}

/* ── Drug hit ── */
export interface DrugHit {
  drug_name: string;
  interaction_type: string;
  fda_approved: boolean;
  evidence_pmids: string[];
}

/* ── Convergence result ── */
export interface ConvergenceResult {
  node: string;
  gene_symbol?: string;
  types_converged: number;
  confidence: number;
  total_visits: number;
  drugs: DrugHit[];
}

/* ── Disease resolution ── */
export interface DiseaseInfo {
  id: string;
  name: string;
  genes: string[];
}
