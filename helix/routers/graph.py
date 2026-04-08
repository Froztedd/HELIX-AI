from fastapi import APIRouter, Request
from pydantic import BaseModel
from typing import List, Dict, Any

from helix.core.graph_engine import extract_visual_subgraph, graph_to_json

router = APIRouter()


class SubgraphRequest(BaseModel):
    seed_genes: List[str]
    max_hops: int = 2
    max_nodes: int = 500


@router.post("/graph/subgraph")
async def get_subgraph(request_body: SubgraphRequest, request: Request) -> Dict[str, Any]:
    """
    Extract a visualizable subgraph (nodes + edges) centered on seed genes.
    """
    ppi_graph = getattr(request.app.state, "ppi_graph", None)
    if ppi_graph is None:
        return {"nodes": [], "edges": [], "error": "PPI graph not loaded"}

    id_mapper = getattr(request.app.state, "id_mapper", None)
    pagerank = getattr(request.app.state, "pagerank", None)

    # Map gene symbols → STRING node IDs
    seed_nodes = []
    for gene in request_body.seed_genes:
        if id_mapper:
            string_ids = id_mapper.gene_to_string(gene)
            for sid in string_ids:
                if sid in ppi_graph:
                    seed_nodes.append(sid)
                    break
        if gene in ppi_graph and gene not in seed_nodes:
            seed_nodes.append(gene)

    if not seed_nodes:
        return {"nodes": [], "edges": [], "error": "No seed genes found in graph"}

    subgraph = extract_visual_subgraph(
        ppi_graph, seed_nodes,
        max_hops=request_body.max_hops,
        max_nodes=request_body.max_nodes,
    )
    return graph_to_json(subgraph, seed_nodes, pagerank)
