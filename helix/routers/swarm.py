import json
import logging
import time

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from helix.core.graph_engine import extract_visual_subgraph, graph_to_json
from helix.core.swarm_orchestrator import SwarmOrchestrator
from helix.services import open_targets

logger = logging.getLogger(__name__)

router = APIRouter()


@router.websocket("/swarm/start")
async def swarm_start(websocket: WebSocket):
    """
    WebSocket endpoint for running a swarm traversal.

    Client sends:  {"disease": "Alzheimer's Disease"}
    Server streams: agent_move, convergence, and complete events.
    """
    await websocket.accept()
    try:
        data = await websocket.receive_json()
        disease = data.get("disease", "")
        logger.info("Swarm request: %s", disease)

        # Access shared state loaded at startup
        app = websocket.app
        ppi_graph = getattr(app.state, "ppi_graph", None)
        drug_mapper = getattr(app.state, "drug_mapper", None)
        id_mapper = getattr(app.state, "id_mapper", None)

        if ppi_graph is None:
            await websocket.send_json({
                "type": "error",
                "message": "PPI graph not loaded. Run download_data + preprocess first.",
            })
            return

        # 1. Resolve disease → gene symbols via Open Targets
        result = await open_targets.resolve_disease(disease)
        gene_symbols = result.get("gene_symbols", [])
        disease_id = result.get("disease_id")

        if not gene_symbols:
            await websocket.send_json({
                "type": "error",
                "message": f"No genes found for disease: {disease}",
            })
            return

        # 2. Map gene symbols → STRING node IDs
        seed_nodes = []
        for sym in gene_symbols:
            if id_mapper:
                string_ids = id_mapper.gene_to_string(sym)
                for sid in string_ids:
                    if sid in ppi_graph:
                        seed_nodes.append(sid)
                        break
            # Fallback: check if the symbol itself is a node
            if sym in ppi_graph and sym not in seed_nodes:
                seed_nodes.append(sym)

        if not seed_nodes:
            await websocket.send_json({
                "type": "error",
                "message": f"None of the disease genes found in the PPI graph. Genes: {gene_symbols}",
            })
            return

        # 3. Send subgraph for visualisation
        subgraph = extract_visual_subgraph(ppi_graph, seed_nodes)
        pagerank = getattr(app.state, "pagerank", None)
        subgraph_json = graph_to_json(subgraph, seed_nodes, pagerank)
        await websocket.send_json({
            "type": "subgraph",
            "disease_id": disease_id,
            "genes": gene_symbols,
            "seed_nodes": seed_nodes,
            **subgraph_json,
        })

        # 4. Run swarm with streaming events
        async def event_callback(event: dict):
            await websocket.send_json(event)

        settings = app.state.settings
        orchestrator = SwarmOrchestrator(
            graph=ppi_graph,
            seed_nodes=seed_nodes,
            event_callback=event_callback,
            agents_per_type=settings.swarm_agents_per_type,
            max_steps=settings.agent_max_steps,
            restart_prob=settings.agent_restart_prob,
            min_convergence_types=settings.convergence_min_types,
            min_convergence_visits=settings.convergence_min_visits,
        )

        swarm_result = await orchestrator.run()
        convergence = swarm_result["convergence"]

        # 5. Enrich with drug data and emit convergence events
        top_hits = []
        for protein_id, conv_data in convergence.items():
            gene_sym = protein_id
            if id_mapper:
                gene_sym = id_mapper.string_to_gene(protein_id) or protein_id

            drugs = []
            if drug_mapper:
                drug_records = drug_mapper.lookup(gene_sym)
                drugs = [
                    {
                        "drug_name": d["drug_name"],
                        "interaction_type": d["interaction_type"],
                        "fda_approved": d["fda_approved"],
                        "evidence_pmids": d.get("pmids", []),
                    }
                    for d in drug_records[:5]  # Top 5 drugs per protein
                ]

            await websocket.send_json({
                "type": "convergence",
                "node": protein_id,
                "gene_symbol": gene_sym,
                "types_converged": conv_data["types_converged"],
                "confidence": conv_data["confidence"],
                "total_visits": conv_data["total_visits"],
                "drugs": drugs,
            })

            top_hits.append({
                "protein": protein_id,
                "gene_symbol": gene_sym,
                "confidence": conv_data["confidence"],
                "types_converged": conv_data["types_converged"],
                "drugs": drugs,
            })

        # 6. Send completion event
        await websocket.send_json({
            "type": "complete",
            "total_candidates": len(top_hits),
            "top_hits": top_hits,
            "duration_seconds": swarm_result["duration_seconds"],
        })

        # Close after completion
        await websocket.close()

    except WebSocketDisconnect:
        logger.info("WebSocket client disconnected")
    except Exception as e:
        logger.exception("Swarm error: %s", e)
        try:
            await websocket.send_json({"type": "error", "message": str(e)})
        except Exception:
            pass
