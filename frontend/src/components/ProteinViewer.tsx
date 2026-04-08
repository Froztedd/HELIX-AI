import { useRef, useEffect, useState, useCallback } from "react";
import type { ConvergenceResult } from "../types";

/* $3Dmol loaded via CDN in index.html */
declare const $3Dmol: any;

/** Common buffer/solvent residues to exclude from ligand display */
const EXCLUDE_RESN = [
  "HOH", "WAT", "NA", "CL", "MG", "ZN", "CA", "K",
  "SO4", "PO4", "GOL", "EDO", "ACT", "DMS", "MPD",
  "IOD", "FMT", "BME", "PEG", "MES", "TRS", "EPE",
];

type ViewStyle = "cartoon" | "surface" | "stick" | "ballstick";

interface ProteinViewerProps {
  selectedCandidate: ConvergenceResult | null;
  isRunning: boolean;
  hasResults: boolean;
}

export default function ProteinViewer({
  selectedCandidate,
  isRunning,
  hasResults,
}: ProteinViewerProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const viewerRef = useRef<any>(null);
  const [pdbId, setPdbId] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [structureError, setStructureError] = useState<string | null>(null);
  const [ligands, setLigands] = useState<string[]>([]);
  const [spinning, setSpinning] = useState(true);
  const [viewStyle, setCurrentStyle] = useState<ViewStyle>("cartoon");

  const gene = selectedCandidate?.gene_symbol ?? null;
  const drugs = selectedCandidate?.drugs ?? [];

  /* ── Search RCSB PDB for gene ── */
  useEffect(() => {
    if (!gene) {
      setPdbId(null);
      setLigands([]);
      setStructureError(null);
      setLoading(false);
      return;
    }

    let cancelled = false;
    setPdbId(null);
    setLigands([]);
    setStructureError(null);
    setLoading(true);
    setCurrentStyle("cartoon");
    setSpinning(true);

    (async () => {
      try {
        const query = {
          query: {
            type: "group",
            logical_operator: "and",
            nodes: [
              {
                type: "terminal",
                service: "text",
                parameters: {
                  attribute:
                    "rcsb_entity_source_organism.rcsb_gene_name.value",
                  operator: "exact_match",
                  value: gene.toUpperCase(),
                },
              },
              {
                type: "terminal",
                service: "text",
                parameters: {
                  attribute: "entity_poly.rcsb_entity_polymer_type",
                  operator: "exact_match",
                  value: "Protein",
                },
              },
            ],
          },
          return_type: "entry",
          request_options: {
            results_content_type: ["experimental"],
            sort: [
              {
                sort_by: "rcsb_entry_info.resolution_combined",
                direction: "asc",
              },
            ],
            paginate: { start: 0, rows: 10 },
          },
        };

        const resp = await fetch(
          "https://search.rcsb.org/rcsbsearch/v2/query",
          {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(query),
          }
        );

        if (cancelled) return;

        if (resp.status === 204 || !resp.ok) {
          setStructureError(`No crystal structure found for ${gene}`);
          setLoading(false);
          return;
        }

        const data = await resp.json();
        const ids: string[] =
          data.result_set?.map((r: any) => r.identifier) ?? [];

        if (ids.length === 0) {
          setStructureError(`No crystal structure found for ${gene}`);
          setLoading(false);
          return;
        }

        if (!cancelled) {
          setPdbId(ids[0]);
        }
      } catch {
        if (!cancelled) {
          setStructureError("Failed to search PDB database");
          setLoading(false);
        }
      }
    })();

    return () => {
      cancelled = true;
    };
  }, [gene]);

  /* ── Load & render PDB structure ── */
  useEffect(() => {
    if (!pdbId || !containerRef.current) return;

    if (typeof $3Dmol === "undefined") {
      setStructureError("3D viewer library not loaded yet — please refresh");
      setLoading(false);
      return;
    }

    let cancelled = false;

    // Tear down previous viewer
    if (viewerRef.current) {
      viewerRef.current.clear();
      viewerRef.current = null;
    }
    if (containerRef.current) {
      containerRef.current.innerHTML = "";
    }

    const viewer = $3Dmol.createViewer(containerRef.current, {
      backgroundColor: "#06080f",
      antialias: true,
      cartoonQuality: 8,
    });
    viewerRef.current = viewer;

    (async () => {
      try {
        const resp = await fetch(
          `https://files.rcsb.org/download/${encodeURIComponent(pdbId)}.pdb`
        );
        if (!resp.ok) throw new Error("Download failed");
        const pdbData = await resp.text();

        if (cancelled) return;

        viewer.addModel(pdbData, "pdb");

        // Apply default style
        applyStyle(viewer, "cartoon");

        // Extract ligand names
        const model = viewer.getModel();
        const ligandSel = {
          hetflag: true,
          not: { resn: EXCLUDE_RESN },
        };
        const hetAtoms = model.selectedAtoms(ligandSel);
        const ligandSet = new Set<string>();
        const labeledResidues = new Set<string>();

        hetAtoms.forEach((atom: any) => {
          ligandSet.add(atom.resn);
          const key = `${atom.resn}_${atom.chain}_${atom.resi}`;
          if (!labeledResidues.has(key)) {
            labeledResidues.add(key);
            viewer.addLabel(atom.resn, {
              position: { x: atom.x, y: atom.y, z: atom.z },
              backgroundColor: "rgba(0, 255, 200, 0.85)",
              backgroundOpacity: 0.85,
              fontColor: "#06080f",
              fontSize: 12,
              borderThickness: 1,
              borderColor: "#00ffc8",
            });
          }
        });

        setLigands([...ligandSet]);
        viewer.zoomTo();
        viewer.render();
        viewer.spin("y", 0.5);
        setLoading(false);
      } catch {
        if (!cancelled) {
          setStructureError(`Failed to load structure ${pdbId}`);
          setLoading(false);
        }
      }
    })();

    return () => {
      cancelled = true;
    };
  }, [pdbId]);

  /* ── Resize handler ── */
  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;

    const obs = new ResizeObserver(() => {
      if (viewerRef.current) {
        viewerRef.current.resize();
        viewerRef.current.render();
      }
    });
    obs.observe(el);
    return () => obs.disconnect();
  }, []);

  /* ── Controls ── */
  const handleStyleChange = useCallback((style: ViewStyle) => {
    if (!viewerRef.current) return;
    setCurrentStyle(style);
    applyStyle(viewerRef.current, style);
  }, []);

  const handleSpinToggle = useCallback(() => {
    if (!viewerRef.current) return;
    setSpinning((prev) => {
      if (prev) viewerRef.current.spin(false);
      else viewerRef.current.spin("y", 0.5);
      return !prev;
    });
  }, []);

  const handleReset = useCallback(() => {
    if (!viewerRef.current) return;
    viewerRef.current.zoomTo();
    viewerRef.current.render();
  }, []);

  /* ── Render states ── */
  const showPlaceholder = !hasResults && !isRunning;
  const showSearching = isRunning && !gene;
  const showPrompt = hasResults && !gene;
  const showViewer = !!gene;

  return (
    <div className="protein-viewer-wrapper">
      {showPlaceholder && (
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

      {showSearching && (
        <div className="graph-placeholder">
          <div className="protein-searching-anim" />
          <p className="graph-placeholder-tagline">
            Swarm agents traversing protein network...
          </p>
        </div>
      )}

      {showPrompt && (
        <div className="graph-placeholder">
          <p className="graph-placeholder-tagline">
            Select a protein from the left panel to view its 3D structure
          </p>
        </div>
      )}

      {showViewer && (
        <>
          <div ref={containerRef} className="protein-3d-container" />

          {loading && (
            <div className="protein-loading">
              <div className="protein-loading-spinner" />
              <span>
                Loading {gene} structure{pdbId ? ` (${pdbId})` : ""}...
              </span>
            </div>
          )}

          {structureError && !loading && (
            <div className="protein-error">
              <span className="protein-error-icon">⚠</span>
              <span>{structureError}</span>
            </div>
          )}

          {pdbId && !loading && !structureError && (
            <>
              <div className="protein-info-overlay">
                <div className="protein-badge-row">
                  <span className="protein-pdb-badge">PDB: {pdbId}</span>
                  <span className="protein-gene-badge">{gene}</span>
                </div>
                {ligands.length > 0 && (
                  <div className="protein-ligand-row">
                    <span className="protein-ligand-label">Ligands:</span>
                    {ligands.map((l) => (
                      <span key={l} className="protein-ligand-tag">
                        {l}
                      </span>
                    ))}
                  </div>
                )}
                {drugs.length > 0 && (
                  <div className="protein-drug-row">
                    <span className="protein-drug-label">Known Drugs:</span>
                    {drugs.slice(0, 3).map((d) => (
                      <span key={d.drug_name} className="protein-drug-tag">
                        💊 {d.drug_name}
                        {d.fda_approved && <span className="fda-dot" />}
                      </span>
                    ))}
                  </div>
                )}
              </div>

              <div className="protein-controls">
                <button
                  className={`protein-ctrl-btn ${spinning ? "active" : ""}`}
                  onClick={handleSpinToggle}
                  title="Toggle spin"
                >
                  ⟳
                </button>
                <button
                  className={`protein-ctrl-btn ${viewStyle === "cartoon" ? "active" : ""}`}
                  onClick={() => handleStyleChange("cartoon")}
                  title="Cartoon view"
                >
                  Cartoon
                </button>
                <button
                  className={`protein-ctrl-btn ${viewStyle === "surface" ? "active" : ""}`}
                  onClick={() => handleStyleChange("surface")}
                  title="Surface view"
                >
                  Surface
                </button>
                <button
                  className={`protein-ctrl-btn ${viewStyle === "stick" ? "active" : ""}`}
                  onClick={() => handleStyleChange("stick")}
                  title="Stick view"
                >
                  Stick
                </button>
                <button
                  className={`protein-ctrl-btn ${viewStyle === "ballstick" ? "active" : ""}`}
                  onClick={() => handleStyleChange("ballstick")}
                  title="Ball & Stick view"
                >
                  Ball&amp;Stick
                </button>
                <button
                  className="protein-ctrl-btn"
                  onClick={handleReset}
                  title="Reset view"
                >
                  ⌖ Reset
                </button>
              </div>
            </>
          )}
        </>
      )}
    </div>
  );
}

/* ═══ Helpers ═══ */

function applyStyle(viewer: any, style: ViewStyle) {
  viewer.removeAllSurfaces();
  viewer.removeAllLabels();

  const ligandSel = {
    hetflag: true,
    not: { resn: EXCLUDE_RESN },
  };
  const waterSel = { resn: ["HOH", "WAT"] };

  switch (style) {
    case "cartoon":
      viewer.setStyle({}, { cartoon: { color: "spectrum", opacity: 0.9 } });
      viewer.setStyle(ligandSel, {
        stick: { colorscheme: "greenCarbon", radius: 0.15 },
        sphere: { scale: 0.3, colorscheme: "greenCarbon" },
      });
      viewer.setStyle(waterSel, {});
      break;

    case "surface":
      viewer.setStyle({}, { cartoon: { color: "spectrum", opacity: 0.4 } });
      viewer.setStyle(ligandSel, {
        stick: { colorscheme: "greenCarbon", radius: 0.15 },
        sphere: { scale: 0.3, colorscheme: "greenCarbon" },
      });
      viewer.setStyle(waterSel, {});
      viewer.addSurface($3Dmol.SurfaceType.MS, {
        opacity: 0.55,
        colorscheme: { prop: "chain", map: $3Dmol.builtinColorSchemes.ssJmol },
      });
      break;

    case "stick":
      viewer.setStyle({}, { stick: { colorscheme: "Jmol", radius: 0.12 } });
      viewer.setStyle(ligandSel, {
        stick: { colorscheme: "greenCarbon", radius: 0.2 },
        sphere: { scale: 0.35, colorscheme: "greenCarbon" },
      });
      viewer.setStyle(waterSel, {});
      break;

    case "ballstick":
      viewer.setStyle({}, {
        stick: { colorscheme: "Jmol", radius: 0.1 },
        sphere: { scale: 0.25, colorscheme: "Jmol" },
      });
      viewer.setStyle(ligandSel, {
        stick: { colorscheme: "greenCarbon", radius: 0.15 },
        sphere: { scale: 0.4, colorscheme: "greenCarbon" },
      });
      viewer.setStyle(waterSel, {});
      break;
  }

  // Re-label ligands
  const model = viewer.getModel();
  if (model) {
    const hetAtoms = model.selectedAtoms(ligandSel);
    const labeled = new Set<string>();
    hetAtoms.forEach((atom: any) => {
      const key = `${atom.resn}_${atom.chain}_${atom.resi}`;
      if (!labeled.has(key)) {
        labeled.add(key);
        viewer.addLabel(atom.resn, {
          position: { x: atom.x, y: atom.y, z: atom.z },
          backgroundColor: "rgba(0, 255, 200, 0.85)",
          backgroundOpacity: 0.85,
          fontColor: "#06080f",
          fontSize: 12,
          borderThickness: 1,
          borderColor: "#00ffc8",
        });
      }
    });
  }

  viewer.render();
}
