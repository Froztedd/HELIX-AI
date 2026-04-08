import { useState, useMemo, useCallback } from "react";
import SearchBar from "./components/SearchBar";
import GraphCanvas from "./components/GraphCanvas";
import ProteinViewer from "./components/ProteinViewer";
import ConvergencePanel from "./components/ConvergencePanel";
import AIAnalysisPanel from "./components/AIAnalysisPanel";
import ControlPanel from "./components/ControlPanel";
import { useSwarm } from "./hooks/useSwarm";
import { AGENT_COLORS } from "./types";
import type { FinalGrade, AgentName, SwarmCompleteEvent } from "./types";
import "./App.css";

export default function App() {
  const {
    events,
    convergenceResults,
    graph,
    isConnected,
    swarmDone,
    error,
    agentPositions,
    startSwarm,
    stopSwarm,
  } = useSwarm();

  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [finalGrades, setFinalGrades] = useState<FinalGrade[]>([]);
  const [streamingText, setStreamingText] = useState<
    Record<string, Record<AgentName, string>>
  >({});
  const [paused, setPaused] = useState(false);
  const [speed, setSpeed] = useState(1);
  const [visibleTypes, setVisibleTypes] = useState<Set<string>>(
    () => new Set(Object.keys(AGENT_COLORS))
  );
  const [selectedNode, setSelectedNode] = useState<string | null>(null);
  const [centerView, setCenterView] = useState<"network" | "3d">("network");
  const [searchedDisease, setSearchedDisease] = useState("");

  // Derive convergence node set and info map for GraphCanvas
  const convergenceNodes = useMemo(
    () => new Set(convergenceResults.map((r) => r.node)),
    [convergenceResults]
  );

  const convergenceInfo = useMemo(() => {
    const m = new Map<string, { gene: string; drugs: string[] }>();
    convergenceResults.forEach((r) => {
      m.set(r.node, {
        gene: r.gene_symbol ?? r.node,
        drugs: r.drugs.map((d) => d.drug_name),
      });
    });
    return m;
  }, [convergenceResults]);

  // Extract duration and candidate count from complete event
  const completeEvent = useMemo(() => {
    const evt = events.find((e) => e.type === "complete") as SwarmCompleteEvent | undefined;
    return evt;
  }, [events]);

  // Selected candidate for right panel
  const selectedCandidate = useMemo(() => {
    if (!selectedNode) return convergenceResults[0] ?? null;
    return convergenceResults.find((r) => r.node === selectedNode) ?? null;
  }, [selectedNode, convergenceResults]);

  // Agent move count for status bar
  const agentMoveCount = useMemo(
    () => events.filter((e) => e.type === "agent_move").length,
    [events]
  );

  function handleSearch(disease: string) {
    setPaused(false);
    setSpeed(1);
    setFinalGrades([]);
    setStreamingText({});
    setIsAnalyzing(false);
    setSelectedNode(null);
    setCenterView("network"); // Auto-switch to graph view on new search
    setSearchedDisease(disease);
    startSwarm(disease);
  }

  function handleAnalyze() {
    if (!convergenceResults.length) return;
    setIsAnalyzing(true);
    setStreamingText({});
    setFinalGrades([]);

    // Prioritize candidates that have known drugs, then take top 5
    const sorted = [...convergenceResults].sort((a, b) => {
      const aHasDrug = a.drugs.length > 0 ? 1 : 0;
      const bHasDrug = b.drugs.length > 0 ? 1 : 0;
      if (bHasDrug !== aHasDrug) return bHasDrug - aHasDrug;
      return b.confidence - a.confidence;
    });
    const candidates = sorted.slice(0, 5).map((r) => ({
      protein: r.gene_symbol ?? r.node,
      drug: r.drugs[0]?.drug_name ?? "No known drug",
      confidence: r.confidence,
    }));

    const diseaseId = graph?.diseaseId ?? "";
    const diseaseName = searchedDisease || "Unknown Disease";

    const params = new URLSearchParams({
      disease_name: diseaseName,
      disease_id: diseaseId,
      candidates: JSON.stringify(candidates),
    });

    const evtSource = new EventSource(`/api/analysis?${params.toString()}`);

    evtSource.onmessage = (event) => {
      let data: Record<string, unknown>;
      try {
        data = JSON.parse(event.data);
      } catch {
        return;
      }

      switch (data.type) {
        case "analysis_chunk": {
          const candidate = data.candidate as string;
          const agent = data.agent as AgentName;
          const text = data.text as string;
          if (candidate !== "all") {
            setStreamingText((prev) => ({
              ...prev,
              [candidate]: {
                ...(prev[candidate] ?? {}),
                [agent]: ((prev[candidate] ?? {})[agent] ?? "") + text,
              } as Record<AgentName, string>,
            }));
          }
          break;
        }
        case "analysis_done": {
          const results = (data.ranked_results ?? []) as FinalGrade[];
          setFinalGrades(results);
          setIsAnalyzing(false);
          evtSource.close();
          break;
        }
        case "analysis_error": {
          console.error("Analysis error:", data.message);
          setIsAnalyzing(false);
          evtSource.close();
          break;
        }
      }
    };

    evtSource.onerror = () => {
      console.error("SSE connection error");
      setIsAnalyzing(false);
      evtSource.close();
    };
  }

  const handleTogglePause = useCallback(() => setPaused((p) => !p), []);
  const handleSpeedChange = useCallback((s: number) => setSpeed(s), []);
  const handleToggleType = useCallback(
    (type: string) =>
      setVisibleTypes((prev) => {
        const next = new Set(prev);
        if (next.has(type)) next.delete(type);
        else next.add(type);
        return next;
      }),
    []
  );
  const handleSelectNode = useCallback((node: string) => {
    setSelectedNode((prev) => (prev === node ? null : node));
    setCenterView("3d"); // Automatically switch to structure view when candidate selected
  }, []);

  return (
    <div className="app-layout">
      <header className="app-header">
        <h1 className="app-title">HELIX</h1>
        <p className="app-subtitle">Drug Repurposing via Graph Swarm + AI</p>
        <SearchBar onSearch={handleSearch} disabled={isConnected} />
      </header>

      {error && (
        <div className="app-error">
          <span>⚠️ {error}</span>
        </div>
      )}

      <main className="app-main">
        <ConvergencePanel
          results={convergenceResults}
          onSelect={handleSelectNode}
          selectedNode={selectedNode}
        />
        
        <div className="center-panel-wrapper">
          <div className="center-view-toggle">
            <button
              className={centerView === "network" ? "active" : ""}
              onClick={() => setCenterView("network")}
            >
              Network Swarm
            </button>
            <button
              className={centerView === "3d" ? "active" : ""}
              onClick={() => setCenterView("3d")}
            >
              3D Structure
            </button>
          </div>
          
          <div className="center-view-content">
            {centerView === "network" ? (
              <GraphCanvas
                nodes={graph?.nodes ?? []}
                edges={graph?.edges ?? []}
                seedNodes={graph?.seedNodes ?? []}
                agentPositions={agentPositions}
                convergenceNodes={convergenceNodes}
                convergenceInfo={convergenceInfo}
                speed={speed}
                paused={paused}
                visibleTypes={visibleTypes}
              />
            ) : (
              <ProteinViewer
                selectedCandidate={selectedCandidate}
                isRunning={isConnected}
                hasResults={convergenceResults.length > 0}
              />
            )}
          </div>
        </div>

        <AIAnalysisPanel
          isAnalyzing={isAnalyzing}
          streamingText={streamingText}
          finalGrades={finalGrades}
          onAnalyze={handleAnalyze}
          swarmDone={swarmDone}
          selectedCandidate={selectedCandidate}
        />
      </main>

      <footer className="app-footer">
        <ControlPanel
          isRunning={isConnected}
          paused={paused}
          speed={speed}
          visibleTypes={visibleTypes}
          swarmDone={swarmDone}
          duration={completeEvent?.duration_seconds}
          candidateCount={completeEvent?.total_candidates}
          onStop={stopSwarm}
          onTogglePause={handleTogglePause}
          onSpeedChange={handleSpeedChange}
          onToggleType={handleToggleType}
        />
      </footer>

      {/* Status bar */}
      <div className="status-bar">
        <div className={`status-indicator ${isConnected ? "active" : "idle"}`} />
        <div className="status-stats">
          <span className="status-stat">
            <span className="label">NODES</span>
            <span className="value">{graph?.nodes.length ?? 0}</span>
          </span>
          <span className="status-stat">
            <span className="label">EDGES</span>
            <span className="value">{graph?.edges.length ?? 0}</span>
          </span>
          <span className="status-stat">
            <span className="label">AGENTS</span>
            <span className="value">50</span>
          </span>
          <span className="status-stat">
            <span className="label">MOVES</span>
            <span className="value">{agentMoveCount}</span>
          </span>
          <span className="status-stat">
            <span className="label">HITS</span>
            <span className="value">{convergenceResults.length}</span>
          </span>
        </div>
        <div className="status-ticker">
          <span className="status-ticker-text">
            HELIX v1.0 · STRING v12.0 · DGIdb v5 · Open Targets · {graph?.genes?.join(" · ") ?? "Ready"}
          </span>
        </div>
      </div>
    </div>
  );
}
