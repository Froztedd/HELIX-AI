"""
Graph engine: loads the STRING PPI graph into NetworkX and provides
subgraph extraction utilities.
"""
import logging
from collections import defaultdict
from typing import Dict, List, Set

import networkx as nx

from helix.data.loaders import string_loader

logger = logging.getLogger(__name__)


def load_string_graph(filepath: str, score_threshold: int = 700) -> nx.Graph:
    """
    Load STRING protein links file into a NetworkX graph.
    Delegates to string_loader.load() for parsing.
    """
    return string_loader.load(filepath, score_threshold)


def extract_visual_subgraph(
    G: nx.Graph,
    seed_nodes: List[str],
    max_hops: int = 2,
    max_nodes: int = 500,
) -> nx.Graph:
    """
    Extract a subgraph centered on seed_nodes via BFS up to max_hops.
    At each hop, keep only the top-20 highest-weight neighbours per node
    to prevent hub explosion.  Caps total nodes at max_nodes.
    """
    visited: Set[str] = set()
    frontier: Set[str] = set()

    # Initialise with seed nodes present in the graph
    for s in seed_nodes:
        if s in G:
            visited.add(s)
            frontier.add(s)

    for _hop in range(max_hops):
        next_frontier: Set[str] = set()
        for node in frontier:
            # Get neighbours sorted by edge weight descending, take top 20
            neighbours = sorted(
                G[node].items(),
                key=lambda x: x[1].get("weight", 0),
                reverse=True,
            )[:20]
            for nbr, _ in neighbours:
                if nbr not in visited:
                    next_frontier.add(nbr)
                    visited.add(nbr)
                    if len(visited) >= max_nodes:
                        break
            if len(visited) >= max_nodes:
                break
        frontier = next_frontier
        if len(visited) >= max_nodes:
            break

    subG = G.subgraph(visited).copy()
    logger.info("Visual subgraph: %d nodes, %d edges (from %d seeds, %d hops)",
                subG.number_of_nodes(), subG.number_of_edges(), len(seed_nodes), max_hops)
    return subG


def precompute_pagerank(G: nx.Graph, alpha: float = 0.85) -> Dict[str, float]:
    """
    Compute PageRank on the full graph (used by topological agents as a
    prior for hub-protein weighting).
    """
    pr = nx.pagerank(G, alpha=alpha, weight="weight")
    logger.info("PageRank computed for %d nodes", len(pr))
    return pr


def graph_to_json(G: nx.Graph, seed_nodes: List[str], pagerank: Dict[str, float] | None = None) -> dict:
    """
    Serialise a graph to {nodes: [...], edges: [...]} for the frontend API.
    """
    pr = pagerank or {}
    seed_set = set(seed_nodes)
    nodes = []
    for n in G.nodes():
        nodes.append({
            "id": n,
            "label": n,
            "degree": G.degree(n),
            "pagerank": pr.get(n, 0.0),
            "is_seed": n in seed_set,
        })
    edges = []
    for u, v, data in G.edges(data=True):
        edges.append({
            "source": u,
            "target": v,
            "weight": data.get("weight", 0.0),
            "coexpression": data.get("coexpression", 0.0),
            "experimental": data.get("experimental", 0.0),
            "database": data.get("database", 0.0),
            "cooccurrence": data.get("cooccurrence", 0.0),
        })
    return {"nodes": nodes, "edges": edges}
