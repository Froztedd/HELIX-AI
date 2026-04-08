/**
 * useSwarm — WebSocket hook for streaming swarm events.
 */
import { useState, useRef, useCallback } from "react";
import type {
  SwarmEvent,
  ConvergenceResult,
  GraphNode,
  GraphEdge,
  AgentMoveEvent,
} from "../types";

export interface SwarmGraph {
  nodes: GraphNode[];
  edges: GraphEdge[];
  seedNodes: string[];
  genes: string[];
  diseaseId: string;
}

interface UseSwarmReturn {
  events: SwarmEvent[];
  convergenceResults: ConvergenceResult[];
  graph: SwarmGraph | null;
  isConnected: boolean;
  swarmDone: boolean;
  error: string | null;
  agentPositions: Map<number, { node: string; type: string }>;
  startSwarm: (disease: string) => void;
  stopSwarm: () => void;
}

const MAX_RECONNECT_ATTEMPTS = 3;
const RECONNECT_DELAY_MS = 2000;

export function useSwarm(): UseSwarmReturn {
  const [events, setEvents] = useState<SwarmEvent[]>([]);
  const [convergenceResults, setConvergenceResults] = useState<ConvergenceResult[]>([]);
  const [graph, setGraph] = useState<SwarmGraph | null>(null);
  const [isConnected, setIsConnected] = useState(false);
  const [swarmDone, setSwarmDone] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [agentPositions, setAgentPositions] = useState<Map<number, { node: string; type: string }>>(new Map());
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectAttempts = useRef(0);
  const diseaseRef = useRef("");
  const doneRef = useRef(false);
  const connectingRef = useRef(false);

  const connect = useCallback((disease: string) => {
    // Prevent duplicate connections (React StrictMode double-mount)
    if (connectingRef.current) return;
    connectingRef.current = true;

    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    const wsUrl = `${protocol}//${window.location.host}/api/swarm/start`;
    const ws = new WebSocket(wsUrl);
    wsRef.current = ws;

    ws.onopen = () => {
      setIsConnected(true);
      setError(null);
      reconnectAttempts.current = 0;
      ws.send(JSON.stringify({ disease }));
    };

    ws.onmessage = (event) => {
      let data: SwarmEvent;
      try {
        data = JSON.parse(event.data);
      } catch {
        return;
      }

      setEvents((prev) => [...prev, data]);

      switch (data.type) {
        case "subgraph":
          setGraph({
            nodes: data.nodes,
            edges: data.edges,
            seedNodes: data.seed_nodes,
            genes: data.genes,
            diseaseId: data.disease_id,
          });
          break;

        case "agent_move":
          setAgentPositions((prev) => {
            const next = new Map(prev);
            const move = data as AgentMoveEvent;
            next.set(move.agent_id, { node: move.node, type: move.agent_type });
            return next;
          });
          break;

        case "convergence":
          setConvergenceResults((prev) => {
            const existing = prev.findIndex((r) => r.node === data.node);
            const result: ConvergenceResult = {
              node: data.node,
              gene_symbol: data.gene_symbol,
              types_converged: data.types_converged,
              confidence: data.confidence,
              total_visits: data.total_visits ?? 0,
              drugs: data.drugs,
            };
            if (existing >= 0) {
              const next = [...prev];
              next[existing] = result;
              return next;
            }
            return [...prev, result];
          });
          break;

        case "complete":
          doneRef.current = true;
          setSwarmDone(true);
          setIsConnected(false);
          break;

        case "error":
          doneRef.current = true;
          setError(data.message);
          setIsConnected(false);
          break;
      }
    };

    ws.onerror = () => {
      setError("WebSocket connection error");
    };

    ws.onclose = () => {
      setIsConnected(false);
      connectingRef.current = false;
      // Reconnect only if swarm wasn't completed and we haven't exhausted retries
      if (!doneRef.current && reconnectAttempts.current < MAX_RECONNECT_ATTEMPTS) {
        reconnectAttempts.current++;
        setTimeout(() => connect(diseaseRef.current), RECONNECT_DELAY_MS);
      }
    };
  }, []);

  const startSwarm = useCallback((disease: string) => {
    // Mark done BEFORE closing to prevent onclose from reconnecting
    doneRef.current = true;
    // Close existing connection
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
    // Reset state
    setEvents([]);
    setConvergenceResults([]);
    setGraph(null);
    setSwarmDone(false);
    setError(null);
    setAgentPositions(new Map());
    reconnectAttempts.current = 0;
    connectingRef.current = false;
    doneRef.current = false;
    diseaseRef.current = disease;
    connect(disease);
  }, [connect]);

  const stopSwarm = useCallback(() => {
    doneRef.current = true;
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
    setIsConnected(false);
    setSwarmDone(true);
  }, []);

  return {
    events,
    convergenceResults,
    graph,
    isConnected,
    swarmDone,
    error,
    agentPositions,
    startSwarm,
    stopSwarm,
  };
}
