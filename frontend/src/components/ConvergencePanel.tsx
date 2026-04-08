import { useState } from "react";
import type { ConvergenceResult } from "../types";

interface ConvergencePanelProps {
  results: ConvergenceResult[];
  onSelect?: (node: string) => void;
  selectedNode?: string | null;
}

const INTERACTION_ICONS: { icon: string; label: string }[] = [
  { icon: "···", label: "Direct" },
  { icon: "≋",  label: "Coexpr" },
  { icon: "⊕⊖", label: "Genetic" },
  { icon: "⊡",  label: "Physical" },
  { icon: "○",  label: "Pathway" },
];

export default function ConvergencePanel({
  results,
  onSelect,
  selectedNode,
}: ConvergencePanelProps) {
  const sorted = [...results].sort((a, b) => b.confidence - a.confidence);
  const [hoveredNode, setHoveredNode] = useState<string | null>(null);

  return (
    <aside className="convergence-panel">
      <h2 className="panel-title">Drug Candidates</h2>

      {sorted.length === 0 ? (
        <p className="panel-empty">
          Candidates will appear here as agents converge on protein targets.
        </p>
      ) : (
        <ul className="candidate-list">
          {sorted.map((result, idx) => {
            const isSelected = selectedNode === result.node;
            const confidencePct = Math.round(result.confidence * 100);
            const statusColor =
              confidencePct >= 80
                ? "rgba(0, 255, 200, 0.8)"
                : confidencePct >= 50
                ? "rgba(0, 136, 255, 0.8)"
                : "rgba(255, 167, 38, 0.8)";

            return (
              <li
                key={result.node}
                className={`candidate-card${isSelected ? " selected" : ""}`}
                style={{ animationDelay: `${idx * 0.06}s` }}
                onClick={() => onSelect?.(result.node)}
                onMouseEnter={() => setHoveredNode(result.node)}
                onMouseLeave={() => setHoveredNode(null)}
              >
                <div className="candidate-header">
                  <span className="candidate-gene">
                    {result.gene_symbol ?? result.node}
                  </span>
                  <span
                    className="candidate-status"
                    style={{
                      background: `${statusColor}20`,
                      color: statusColor,
                      border: `1px solid ${statusColor}40`,
                    }}
                  >
                    {confidencePct}%
                  </span>
                </div>

                <div className="candidate-id">
                  {result.node}
                </div>

                <div className="confidence-bar">
                  <div
                    className="confidence-fill"
                    style={{ width: `${confidencePct}%` }}
                  />
                </div>

                <div className="candidate-meta">
                  <span>{result.types_converged}/5 agents</span>
                  <span>{result.total_visits} visits</span>
                  <span>{result.drugs.length} drugs</span>
                </div>

                {result.drugs.length > 0 && (
                  <ul className="drug-list">
                    {result.drugs.slice(0, 3).map((drug) => (
                      <li key={drug.drug_name} className="drug-item">
                        <span className="drug-name">{drug.drug_name}</span>
                        {drug.fda_approved && (
                          <span className="drug-badge">FDA</span>
                        )}
                        {drug.interaction_type && (
                          <span className="drug-interaction">
                            {drug.interaction_type}
                          </span>
                        )}
                      </li>
                    ))}
                    {result.drugs.length > 3 && (
                      <li className="drug-item" style={{ color: "var(--text-muted)" }}>
                        +{result.drugs.length - 3} more
                      </li>
                    )}
                  </ul>
                )}

                {(isSelected || hoveredNode === result.node) && (
                  <div className="interaction-types">
                    {INTERACTION_ICONS.map((it, i) => (
                      <span key={it.label} className="interaction-icon">
                        <span className="icon">{it.icon}</span>
                        {result.types_converged > i ? "1" : "0"}
                      </span>
                    ))}
                  </div>
                )}
              </li>
            );
          })}
        </ul>
      )}
    </aside>
  );
}
