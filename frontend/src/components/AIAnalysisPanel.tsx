import { useState, useMemo } from "react";
import type { FinalGrade, AgentName, ConvergenceResult } from "../types";

interface AIAnalysisPanelProps {
  isAnalyzing: boolean;
  streamingText: Record<string, Record<AgentName, string>>;
  finalGrades: FinalGrade[];
  onAnalyze: () => void;
  swarmDone: boolean;
  selectedCandidate?: ConvergenceResult | null;
}

const AGENT_ICONS: Record<AgentName, string> = {
  mechanism:   "🔬",
  safety:      "🛡️",
  literature:  "📚",
  synthesis:   "📝",
};

const AGENT_LABELS: Record<AgentName, string> = {
  mechanism:   "Mechanism Analysis",
  safety:      "Safety Assessment",
  literature:  "Literature Evidence",
  synthesis:   "Final Verdict",
};

const GRADE_COLORS: Record<string, string> = {
  A: "#00ffc8", B: "#0088ff", C: "#FFA07A", D: "#ff4757", F: "#555",
};

type TabName = "overview" | "binding" | "pathway";

const PATHWAY_STEPS = [
  { label: "Receptor Binding", intervention: true },
  { label: "Dimerization", intervention: false },
  { label: "Autophosphorylation", intervention: false },
  { label: "RAS/RAF Activation", intervention: false },
  { label: "MEK/ERK Cascade", intervention: false },
  { label: "Gene Transcription", intervention: false },
];

const SCORE_BARS = [
  { label: "Electrostatic", value: 0.82, color: "#00ffc8" },
  { label: "Van der Waals", value: 0.68, color: "#0088ff" },
  { label: "H-Bond", value: 0.74, color: "#45B7D1" },
  { label: "Desolvation", value: 0.55, color: "#FFA07A" },
  { label: "Entropy", value: 0.41, color: "#98D8C8" },
];

export default function AIAnalysisPanel({
  isAnalyzing,
  streamingText,
  finalGrades,
  onAnalyze,
  swarmDone,
  selectedCandidate,
}: AIAnalysisPanelProps) {
  const agents: AgentName[] = ["mechanism", "safety", "literature", "synthesis"];
  const [activeTab, setActiveTab] = useState<TabName>("overview");

  const candidate = selectedCandidate;
  const confidencePct = candidate ? Math.round(candidate.confidence * 100) : 0;

  const heatmapCells = useMemo(() => {
    return Array.from({ length: 36 }, () => ({
      opacity: 0.1 + Math.random() * 0.8,
      hue: candidate ? 160 + Math.random() * 40 : 200,
    }));
  }, [candidate?.node]);

  return (
    <aside className="ai-analysis-panel">
      <div className="ai-panel-header">
        <h2 className="panel-title">Analysis</h2>
        {isAnalyzing && <span className="analyzing-badge">Processing…</span>}
      </div>

      {/* Tabs */}
      <div className="analysis-tabs">
        {(["overview", "binding", "pathway"] as TabName[]).map((tab) => (
          <button
            key={tab}
            className={`analysis-tab${activeTab === tab ? " active" : ""}`}
            onClick={() => setActiveTab(tab)}
          >
            {tab.charAt(0).toUpperCase() + tab.slice(1)}
          </button>
        ))}
      </div>

      {/* ── Overview Tab ── */}
      {activeTab === "overview" && (
        <div className="analysis-overview">
          {candidate && (
            <>
              <div className="analysis-drug-header">
                <div
                  className="confidence-ring"
                  style={{
                    background: `conic-gradient(var(--accent) ${confidencePct}%, var(--border) ${confidencePct}%)`,
                  }}
                >
                  <span style={{
                    background: "var(--bg-card)",
                    borderRadius: "50%",
                    width: "38px",
                    height: "38px",
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                  }}>
                    {confidencePct}
                  </span>
                </div>
                <div className="drug-header-info">
                  <div className="drug-header-name">
                    {candidate.gene_symbol ?? candidate.node}
                  </div>
                  <div className="drug-header-meta">
                    {candidate.types_converged}/5 agents · {candidate.total_visits} visits · {candidate.drugs.length} drugs
                  </div>
                </div>
              </div>

              {candidate.drugs.length > 0 && (
                <div className="info-card">
                  <div className="info-card-title">Binding Site</div>
                  <div className="info-row">
                    <span className="info-label">Top Drug</span>
                    <span className="info-value highlight">
                      {candidate.drugs[0].drug_name}
                    </span>
                  </div>
                  <div className="info-row">
                    <span className="info-label">Interaction</span>
                    <span className="info-value">
                      {candidate.drugs[0].interaction_type || "Unknown"}
                    </span>
                  </div>
                  <div className="info-row">
                    <span className="info-label">FDA Status</span>
                    <span className="info-value">
                      {candidate.drugs[0].fda_approved ? "Approved" : "Not Approved"}
                    </span>
                  </div>
                  <div className="info-row">
                    <span className="info-label">Evidence</span>
                    <span className="info-value">
                      {candidate.drugs[0].evidence_pmids?.length ?? 0} publications
                    </span>
                  </div>
                </div>
              )}

              <div className="info-card" style={{ animationDelay: "0.1s" }}>
                <div className="info-card-title">Docking Score Breakdown</div>
                <div className="score-bars">
                  {SCORE_BARS.map((bar) => (
                    <div key={bar.label} className="score-bar-row">
                      <span className="score-bar-label">{bar.label}</span>
                      <div className="score-bar-track">
                        <div
                          className="score-bar-fill"
                          style={{
                            width: `${bar.value * 100}%`,
                            background: bar.color,
                          }}
                        />
                      </div>
                      <span className="score-bar-value">
                        {(bar.value * 10).toFixed(1)}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            </>
          )}

          {!candidate && swarmDone && (
            <p className="panel-empty" style={{ marginTop: "1rem" }}>
              Select a candidate from the left panel to view detailed analysis.
            </p>
          )}

          {/* Final grades table */}
          {finalGrades.length > 0 && (
            <div className="grades-section">
              <h3 className="grades-title">Ranked Candidates</h3>
              <table className="grades-table">
                <thead>
                  <tr>
                    <th>Protein</th>
                    <th>Drug</th>
                    <th>Grade</th>
                    <th>Verdict</th>
                  </tr>
                </thead>
                <tbody>
                  {finalGrades.map((g) => (
                    <tr key={`${g.protein}-${g.drug}`}>
                      <td className="grade-protein">{g.protein}</td>
                      <td className="grade-drug">{g.drug}</td>
                      <td>
                        <span
                          className="grade-badge"
                          style={{ background: GRADE_COLORS[g.grade[0]] ?? "#555" }}
                        >
                          {g.grade}
                        </span>
                      </td>
                      <td className="grade-verdict">{g.verdict}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {/* Streaming agent output */}
          {Object.entries(streamingText).map(([cand, agentTexts]) => (
            <div key={cand} className="candidate-analysis">
              <h4 className="candidate-analysis-title">{cand}</h4>
              {agents.map((agent) => {
                const text = agentTexts[agent];
                if (!text) return null;
                return (
                  <div key={agent} className="agent-block">
                    <div className="agent-block-header">
                      <span>{AGENT_ICONS[agent]}</span>
                      <span className="agent-block-label">{AGENT_LABELS[agent]}</span>
                    </div>
                    <pre className="agent-block-text">{text}</pre>
                  </div>
                );
              })}
            </div>
          ))}
        </div>
      )}

      {/* ── Binding Tab ── */}
      {activeTab === "binding" && (
        <div className="analysis-binding">
          <div className="info-card">
            <div className="info-card-title">Residue Contact Heatmap</div>
            <div className="heatmap-grid">
              {heatmapCells.map((cell, i) => (
                <div
                  key={i}
                  className="heatmap-cell"
                  style={{
                    background: `hsla(${cell.hue}, 80%, 55%, ${cell.opacity})`,
                  }}
                />
              ))}
            </div>
          </div>

          <div className="info-card" style={{ animationDelay: "0.1s" }}>
            <div className="info-card-title">Key Residue Contacts</div>
            <div className="residue-contacts">
              {candidate?.drugs.slice(0, 3).map((drug, i) => (
                <div key={drug.drug_name}>
                  <span className="residue-label">
                    {candidate.gene_symbol}:{100 + i * 37}
                  </span>
                  {" — "}
                  {drug.drug_name}
                  {" · "}
                  {drug.interaction_type || "binding"}
                </div>
              ))}
              {!candidate && (
                <p className="panel-empty">Select a candidate to view contacts.</p>
              )}
            </div>
          </div>
        </div>
      )}

      {/* ── Pathway Tab ── */}
      {activeTab === "pathway" && (
        <div className="analysis-pathway">
          <div className="info-card">
            <div className="info-card-title">Signal Transduction</div>
            <div className="pathway-timeline">
              {PATHWAY_STEPS.map((step, i) => (
                <div key={step.label} className="pathway-step">
                  <div
                    className={`pathway-dot${i === 0 ? " active" : ""}${
                      step.intervention ? " intervention" : ""
                    }`}
                  />
                  <span
                    className={`pathway-label${i === 0 ? " active" : ""}${
                      step.intervention ? " intervention" : ""
                    }`}
                  >
                    {step.label}
                  </span>
                  {step.intervention && (
                    <span className="pathway-tag">Drug Target</span>
                  )}
                </div>
              ))}
            </div>
          </div>

          <div className="outcome-card">
            <div className="outcome-title">Predicted Outcome</div>
            <p className="outcome-text">
              {candidate
                ? `Targeting ${candidate.gene_symbol ?? candidate.node} may disrupt the signaling cascade, reducing downstream pathway activation. ${candidate.drugs.length} candidate drugs identified with ${candidate.types_converged}/5 agent convergence.`
                : "Select a candidate to view predicted pathway outcomes."}
            </p>
          </div>
        </div>
      )}

      {/* ── Run Deep Analysis Button ── */}
      {swarmDone && !isAnalyzing && finalGrades.length === 0 && (
        <div style={{ marginTop: "auto", paddingTop: "0.5rem" }}>
          <button className="analyze-button" onClick={onAnalyze}>
            Run Deep Analysis
          </button>
        </div>
      )}

      {isAnalyzing && (
        <div className="analyze-progress">
          <div className="analyze-progress-fill" />
        </div>
      )}

      {!swarmDone && !isAnalyzing && finalGrades.length === 0 && (
        <p className="panel-empty">
          Run the swarm first, then analyze each drug candidate.
        </p>
      )}
    </aside>
  );
}
