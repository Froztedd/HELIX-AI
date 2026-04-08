import { AGENT_COLORS } from "../types";

interface ControlPanelProps {
  isRunning: boolean;
  paused: boolean;
  speed: number;
  visibleTypes: Set<string>;
  swarmDone: boolean;
  duration?: number;
  candidateCount?: number;
  onStop: () => void;
  onTogglePause: () => void;
  onSpeedChange: (speed: number) => void;
  onToggleType: (type: string) => void;
}

export default function ControlPanel({
  isRunning,
  paused,
  speed,
  visibleTypes,
  swarmDone,
  duration,
  candidateCount,
  onStop,
  onTogglePause,
  onSpeedChange,
  onToggleType,
}: ControlPanelProps) {
  return (
    <div className="control-panel">
      {isRunning && (
        <div className="control-buttons">
          <button
            className={`control-btn ${paused ? "control-play" : "control-pause"}`}
            onClick={onTogglePause}
          >
            {paused ? "▶ Play" : "⏸ Pause"}
          </button>
          <button className="control-stop" onClick={onStop}>
            ■ Stop
          </button>
        </div>
      )}

      {swarmDone && duration != null && (
        <span className="control-status">
          ✅ Swarm complete — {candidateCount} drug candidates found in {duration.toFixed(1)}s
        </span>
      )}

      {isRunning && (
        <div className="speed-control">
          <label className="speed-label">Speed</label>
          <input
            type="range"
            className="speed-slider"
            min={0.25}
            max={4}
            step={0.25}
            value={speed}
            onChange={(e) => onSpeedChange(parseFloat(e.target.value))}
          />
          <span className="speed-value">{speed}×</span>
        </div>
      )}

      <div className="agent-legend">
        {Object.entries(AGENT_COLORS).map(([type, color]) => (
          <button
            key={type}
            className={`legend-item ${visibleTypes.has(type) ? "" : "legend-item-hidden"}`}
            onClick={() => onToggleType(type)}
          >
            <span className="legend-dot" style={{ backgroundColor: color }} />
            {type}
          </button>
        ))}
      </div>
    </div>
  );
}
