import { useRef, useEffect, useCallback, useState } from "react";
import * as d3 from "d3";
import type { GraphNode, GraphEdge } from "../types";
import { AGENT_COLORS } from "../types";

/* ── Types ── */
interface SimNode extends GraphNode {
  x: number;
  y: number;
  vx: number;
  vy: number;
}

interface SimLink {
  source: SimNode;
  target: SimNode;
  weight: number;
}

interface TrailPoint {
  x: number;
  y: number;
  alpha: number;
  color: string;
}

interface ConvergenceGlow {
  nodeId: string;
  phase: number; // 0-1 pulse cycle
  scale: number;
  geneName: string;
  drugs: string[];
}

interface GraphCanvasProps {
  nodes: GraphNode[];
  edges: GraphEdge[];
  seedNodes: string[];
  agentPositions: Map<number, { node: string; type: string }>;
  convergenceNodes: Set<string>;
  convergenceInfo: Map<string, { gene: string; drugs: string[] }>;
  speed: number;
  paused: boolean;
  visibleTypes: Set<string>;
}

const TRAIL_MAX_LENGTH = 20;
const TRAIL_DECAY = 0.04;

export default function GraphCanvas({
  nodes,
  edges,
  seedNodes,
  agentPositions,
  convergenceNodes,
  convergenceInfo,
  speed,
  paused,
  visibleTypes,
}: GraphCanvasProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const simRef = useRef<d3.Simulation<SimNode, SimLink> | null>(null);
  const simNodesRef = useRef<SimNode[]>([]);
  const simLinksRef = useRef<SimLink[]>([]);
  const nodeMapRef = useRef<Map<string, SimNode>>(new Map());
  const trailsRef = useRef<Map<number, TrailPoint[]>>(new Map());
  const convergenceGlowRef = useRef<Map<string, ConvergenceGlow>>(new Map());
  const transformRef = useRef(d3.zoomIdentity);
  const animFrameRef = useRef<number>(0);
  const [dimensions, setDimensions] = useState({ width: 0, height: 0 });

  // Resize observer
  useEffect(() => {
    const wrapper = canvasRef.current?.parentElement;
    if (!wrapper) return;
    const obs = new ResizeObserver((entries) => {
      for (const entry of entries) {
        const { width, height } = entry.contentRect;
        setDimensions({ width, height });
      }
    });
    obs.observe(wrapper);
    return () => obs.disconnect();
  }, []);

  // Set canvas size
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas || dimensions.width === 0) return;
    const dpr = window.devicePixelRatio || 1;
    canvas.width = dimensions.width * dpr;
    canvas.height = dimensions.height * dpr;
    canvas.style.width = `${dimensions.width}px`;
    canvas.style.height = `${dimensions.height}px`;
    const ctx = canvas.getContext("2d");
    if (ctx) ctx.scale(dpr, dpr);
  }, [dimensions]);

  // Initialize D3 force simulation when graph data changes
  useEffect(() => {
    if (nodes.length === 0) return;

    const seedSet = new Set(seedNodes);
    const simNodes: SimNode[] = nodes.map((n) => ({
      ...n,
      x: n.x ?? dimensions.width / 2 + (Math.random() - 0.5) * 200,
      y: n.y ?? dimensions.height / 2 + (Math.random() - 0.5) * 200,
      vx: 0,
      vy: 0,
    }));

    const nodeMap = new Map<string, SimNode>();
    simNodes.forEach((n) => nodeMap.set(n.id, n));
    nodeMapRef.current = nodeMap;
    simNodesRef.current = simNodes;

    const simLinks: SimLink[] = [];
    for (const e of edges) {
      const src = typeof e.source === "string" ? e.source : e.source.id;
      const tgt = typeof e.target === "string" ? e.target : e.target.id;
      const sNode = nodeMap.get(src);
      const tNode = nodeMap.get(tgt);
      if (sNode && tNode) {
        simLinks.push({ source: sNode, target: tNode, weight: e.weight });
      }
    }
    simLinksRef.current = simLinks;

    // Clear old trails
    trailsRef.current.clear();
    convergenceGlowRef.current.clear();

    const sim = d3
      .forceSimulation<SimNode>(simNodes)
      .force(
        "link",
        d3
          .forceLink<SimNode, SimLink>(simLinks)
          .id((d) => d.id)
          .distance(60)
          .strength((l) => Math.min(l.weight * 0.5, 0.3))
      )
      .force("charge", d3.forceManyBody().strength(-80).distanceMax(300))
      .force("center", d3.forceCenter(dimensions.width / 2, dimensions.height / 2))
      .force(
        "collision",
        d3.forceCollide<SimNode>().radius((d) => nodeRadius(d, seedSet) + 2)
      )
      .alphaDecay(0.02)
      .velocityDecay(0.4);

    simRef.current = sim;

    return () => {
      sim.stop();
    };
  }, [nodes, edges, seedNodes, dimensions]);

  // Zoom / pan
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const zoomBehavior = d3
      .zoom<HTMLCanvasElement, unknown>()
      .scaleExtent([0.1, 8])
      .on("zoom", (event) => {
        transformRef.current = event.transform;
      });
    d3.select(canvas).call(zoomBehavior);

    // Drag behavior
    d3.select(canvas).on("mousedown.drag", null); // clear conflicts
    let dragNode: SimNode | null = null;

    function findNode(mx: number, my: number): SimNode | null {
      const t = transformRef.current;
      const x = (mx - t.x) / t.k;
      const y = (my - t.y) / t.k;
      const seedSet = new Set(seedNodes);
      for (const n of simNodesRef.current) {
        const r = nodeRadius(n, seedSet) + 4;
        if ((n.x - x) ** 2 + (n.y - y) ** 2 < r * r) return n;
      }
      return null;
    }

    function onMouseDown(e: MouseEvent) {
      const rect = canvas!.getBoundingClientRect();
      const node = findNode(e.clientX - rect.left, e.clientY - rect.top);
      if (node) {
        dragNode = node;
        dragNode.fx = dragNode.x;
        dragNode.fy = dragNode.y;
        simRef.current?.alphaTarget(0.3).restart();
        e.stopPropagation();
      }
    }
    function onMouseMove(e: MouseEvent) {
      if (!dragNode) return;
      const rect = canvas!.getBoundingClientRect();
      const t = transformRef.current;
      dragNode.fx = (e.clientX - rect.left - t.x) / t.k;
      dragNode.fy = (e.clientY - rect.top - t.y) / t.k;
    }
    function onMouseUp() {
      if (dragNode) {
        dragNode.fx = null;
        dragNode.fy = null;
        dragNode = null;
        simRef.current?.alphaTarget(0);
      }
    }

    canvas.addEventListener("mousedown", onMouseDown);
    canvas.addEventListener("mousemove", onMouseMove);
    canvas.addEventListener("mouseup", onMouseUp);
    canvas.addEventListener("mouseleave", onMouseUp);

    return () => {
      canvas.removeEventListener("mousedown", onMouseDown);
      canvas.removeEventListener("mousemove", onMouseMove);
      canvas.removeEventListener("mouseup", onMouseUp);
      canvas.removeEventListener("mouseleave", onMouseUp);
    };
  }, [seedNodes]);

  // Update agent trails when positions change
  useEffect(() => {
    if (paused) return;
    agentPositions.forEach((pos, agentId) => {
      if (!visibleTypes.has(pos.type)) return;
      const node = nodeMapRef.current.get(pos.node);
      if (!node) return;

      const trail = trailsRef.current.get(agentId) ?? [];
      trail.push({
        x: node.x,
        y: node.y,
        alpha: 1,
        color: AGENT_COLORS[pos.type] ?? "#ffffff",
      });
      // Keep trail length bounded
      if (trail.length > TRAIL_MAX_LENGTH) trail.shift();
      trailsRef.current.set(agentId, trail);
    });
  }, [agentPositions, paused, visibleTypes]);

  // Update convergence glows
  useEffect(() => {
    convergenceNodes.forEach((nodeId) => {
      if (!convergenceGlowRef.current.has(nodeId)) {
        const info = convergenceInfo.get(nodeId);
        convergenceGlowRef.current.set(nodeId, {
          nodeId,
          phase: 0,
          scale: 1,
          geneName: info?.gene ?? nodeId,
          drugs: info?.drugs ?? [],
        });
      }
    });
  }, [convergenceNodes, convergenceInfo]);

  // Canvas render loop
  const draw = useCallback(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const w = dimensions.width;
    const h = dimensions.height;
    const t = transformRef.current;
    const seedSet = new Set(seedNodes);

    // Clear
    ctx.save();
    ctx.clearRect(0, 0, w, h);

    // Apply transform
    ctx.translate(t.x, t.y);
    ctx.scale(t.k, t.k);

    // Draw edges
    ctx.lineWidth = 0.5;
    for (const link of simLinksRef.current) {
      const alpha = Math.min(link.weight * 0.6, 0.25);
      ctx.strokeStyle = `rgba(18, 25, 42, ${0.4 + alpha})`;
      ctx.beginPath();
      ctx.moveTo(link.source.x, link.source.y);
      ctx.lineTo(link.target.x, link.target.y);
      ctx.stroke();
    }

    // Draw agent trails (fading polylines)
    if (!paused) {
      trailsRef.current.forEach((trail) => {
        // Decay alpha
        for (const pt of trail) {
          pt.alpha = Math.max(0, pt.alpha - TRAIL_DECAY * speed);
        }
        // Draw trail segments
        if (trail.length >= 2) {
          for (let i = 1; i < trail.length; i++) {
            const prev = trail[i - 1];
            const curr = trail[i];
            if (curr.alpha <= 0) continue;
            ctx.strokeStyle = curr.color.replace(
              ")",
              ")" // already hex; use globalAlpha
            );
            ctx.globalAlpha = curr.alpha * 0.6;
            ctx.lineWidth = 2;
            ctx.beginPath();
            ctx.moveTo(prev.x, prev.y);
            ctx.lineTo(curr.x, curr.y);
            ctx.stroke();
          }
        }
        ctx.globalAlpha = 1;
        ctx.lineWidth = 0.5;
      });
    }

    // Draw convergence glow effects
    convergenceGlowRef.current.forEach((glow) => {
      const node = nodeMapRef.current.get(glow.nodeId);
      if (!node) return;

      glow.phase = (glow.phase + 0.02 * speed) % 1;
      const pulseScale = 1 + 0.5 * Math.sin(glow.phase * Math.PI * 2);
      glow.scale = pulseScale;

      const r = nodeRadius(node, seedSet) * 2 * pulseScale;

      // Outer glow ring
      ctx.beginPath();
      ctx.arc(node.x, node.y, r + 4, 0, Math.PI * 2);
      ctx.strokeStyle = `rgba(0, 255, 200, ${0.3 + 0.2 * Math.sin(glow.phase * Math.PI * 2)})`;
      ctx.lineWidth = 2;
      ctx.stroke();

      // Inner glow
      const gradient = ctx.createRadialGradient(node.x, node.y, 0, node.x, node.y, r + 8);
      gradient.addColorStop(0, "rgba(0, 255, 200, 0.3)");
      gradient.addColorStop(1, "rgba(0, 255, 200, 0)");
      ctx.fillStyle = gradient;
      ctx.beginPath();
      ctx.arc(node.x, node.y, r + 8, 0, Math.PI * 2);
      ctx.fill();

      // Gene name label
      ctx.fillStyle = "#c8d6e5";
      ctx.font = "bold 10px 'JetBrains Mono', monospace";
      ctx.textAlign = "center";
      ctx.fillText(glow.geneName, node.x, node.y - r - 8);

      // Drug labels (below node)
      if (glow.drugs.length > 0) {
        ctx.font = "9px 'JetBrains Mono', monospace";
        ctx.fillStyle = "#00ffc8";
        glow.drugs.forEach((drug, i) => {
          ctx.fillText(`💊 ${drug}`, node.x, node.y + r + 12 + i * 12);
        });
      }
    });

    // Draw nodes
    for (const node of simNodesRef.current) {
      const isSeed = seedSet.has(node.id);
      const isConvergence = convergenceGlowRef.current.has(node.id);
      const r = nodeRadius(node, seedSet);

      ctx.beginPath();
      ctx.arc(node.x, node.y, r, 0, Math.PI * 2);

      if (isSeed) {
        ctx.fillStyle = "#ffd700"; // gold for seeds
      } else if (isConvergence) {
        ctx.fillStyle = "#00ffc8";
      } else {
        ctx.fillStyle = `rgba(61, 90, 128, ${0.3 + Math.min(node.degree / 50, 0.5)})`;
      }
      ctx.fill();

      // Seed node border
      if (isSeed) {
        ctx.strokeStyle = "#FFA500";
        ctx.lineWidth = 1.5;
        ctx.stroke();
      }

      // Seed label
      if (isSeed) {
        ctx.fillStyle = "#ffd700";
        ctx.font = "bold 9px 'JetBrains Mono', monospace";
        ctx.textAlign = "center";
        ctx.fillText(node.label, node.x, node.y - r - 4);
      }
    }

    // Draw agent dots (moving markers)
    if (!paused) {
      agentPositions.forEach((pos, _agentId) => {
        if (!visibleTypes.has(pos.type)) return;
        const node = nodeMapRef.current.get(pos.node);
        if (!node) return;

        const color = AGENT_COLORS[pos.type] ?? "#ffffff";
        ctx.beginPath();
        ctx.arc(node.x, node.y, 4, 0, Math.PI * 2);
        ctx.fillStyle = color;
        ctx.fill();
        ctx.strokeStyle = "#ffffff";
        ctx.lineWidth = 0.5;
        ctx.stroke();
      });
    }

    ctx.restore();
  }, [dimensions, seedNodes, agentPositions, convergenceNodes, convergenceInfo, paused, speed, visibleTypes]);

  // Animation loop
  useEffect(() => {
    let running = true;
    function loop() {
      if (!running) return;
      draw();
      animFrameRef.current = requestAnimationFrame(loop);
    }
    loop();
    return () => {
      running = false;
      cancelAnimationFrame(animFrameRef.current);
    };
  }, [draw]);

  const hasGraph = nodes.length > 0;

  return (
    <div className="graph-canvas-wrapper">
      <canvas
        ref={canvasRef}
        className="graph-canvas"
        aria-label="Protein interaction network visualization"
      />
      {!hasGraph && (
        <div className="graph-placeholder">
          <p className="graph-placeholder-title">HELIX</p>
          <p className="graph-placeholder-tagline">
            Type a disease. Watch 50 agents find drugs nobody&apos;s tried.
          </p>
          <p className="graph-placeholder-sub">
            e.g. Alzheimer&apos;s Disease, BRCA1, Parkinson&apos;s...
          </p>
        </div>
      )}
      {hasGraph && (
        <div className="graph-stats">
          {nodes.length} nodes · {edges.length} edges
        </div>
      )}
    </div>
  );
}

function nodeRadius(node: SimNode | GraphNode, seedSet: Set<string>): number {
  if (seedSet.has(node.id)) return 8;
  return Math.max(3, Math.min(2 + Math.sqrt(node.degree), 10));
}
