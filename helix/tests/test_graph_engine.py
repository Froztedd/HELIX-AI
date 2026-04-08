"""
Tests for graph_engine.py
"""
import pytest
import networkx as nx

from helix.core.graph_engine import extract_visual_subgraph, precompute_pagerank


def make_test_graph() -> nx.Graph:
    """Small synthetic PPI graph for unit tests."""
    G = nx.Graph()
    edges = [
        ("P1", "P2", {"weight": 0.9, "coexpression": 0.8, "experimental": 0.7,
                       "database": 0.6, "cooccurrence": 0.5}),
        ("P1", "P3", {"weight": 0.85, "coexpression": 0.3, "experimental": 0.9,
                       "database": 0.4, "cooccurrence": 0.6}),
        ("P2", "P3", {"weight": 0.75, "coexpression": 0.6, "experimental": 0.5,
                       "database": 0.8, "cooccurrence": 0.7}),
        ("P3", "P4", {"weight": 0.7,  "coexpression": 0.9, "experimental": 0.4,
                       "database": 0.3, "cooccurrence": 0.5}),
        ("P4", "P5", {"weight": 0.6,  "coexpression": 0.5, "experimental": 0.3,
                       "database": 0.2, "cooccurrence": 0.4}),
        ("P5", "P6", {"weight": 0.55, "coexpression": 0.4, "experimental": 0.2,
                       "database": 0.1, "cooccurrence": 0.3}),
    ]
    for src, dst, data in edges:
        G.add_edge(src, dst, **data)
    return G


def test_extract_visual_subgraph_respects_max_nodes():
    G = make_test_graph()
    sub = extract_visual_subgraph(G, ["P1"], max_hops=3, max_nodes=3)
    assert len(sub.nodes) <= 3


def test_extract_visual_subgraph_includes_seeds():
    G = make_test_graph()
    sub = extract_visual_subgraph(G, ["P1", "P3"], max_hops=1, max_nodes=100)
    assert "P1" in sub.nodes
    assert "P3" in sub.nodes


def test_extract_visual_subgraph_respects_hops():
    G = make_test_graph()
    sub = extract_visual_subgraph(G, ["P1"], max_hops=1, max_nodes=100)
    # P1 connects to P2 and P3 (1-hop). P4 is 2-hop away → should not be included.
    assert "P1" in sub.nodes
    assert "P2" in sub.nodes
    assert "P4" not in sub.nodes


def test_precompute_pagerank_sums_to_one():
    G = make_test_graph()
    pr = precompute_pagerank(G)
    assert abs(sum(pr.values()) - 1.0) < 1e-6


def test_precompute_pagerank_all_nodes_present():
    G = make_test_graph()
    pr = precompute_pagerank(G)
    for node in G.nodes():
        assert node in pr
