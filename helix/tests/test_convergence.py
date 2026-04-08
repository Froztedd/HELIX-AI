"""
Tests for convergence detection logic.
"""
import pytest
from collections import Counter

from helix.core.agent import SwarmAgent
from helix.core.convergence import detect_convergence
import networkx as nx


def _make_graph():
    G = nx.Graph()
    G.add_edge("P1", "P2", weight=0.9, coexpression=0.8, experimental=0.7,
               database=0.6, cooccurrence=0.5)
    G.add_edge("P2", "P3", weight=0.75, coexpression=0.6, experimental=0.5,
               database=0.8, cooccurrence=0.7)
    return G


def _make_agents_and_results(type_visits_map):
    """
    type_visits_map: {agent_type: Counter({protein: count, ...})}
    Returns (agents_list, results_list) with mock agents.
    """
    G = _make_graph()
    agents = []
    results = []
    agent_id = 0
    for atype, counter in type_visits_map.items():
        agent = SwarmAgent(agent_id, atype, G, "P1", "weight")
        agents.append(agent)
        results.append(counter)
        agent_id += 1
    return agents, results


def test_convergence_requires_min_types():
    """Protein visited by < min_types should NOT appear in results."""
    agents, results = _make_agents_and_results({
        "topological": Counter({"X": 10}),
        "coexpression": Counter({"X": 10}),
        # Only 2 types → below default min_types=3
    })
    conv = detect_convergence(agents, results, min_types=3, min_visits_per_type=1)
    assert "X" not in conv


def test_convergence_confidence_is_types_over_five():
    """confidence == types_converged / 5.0"""
    agents, results = _make_agents_and_results({
        "topological": Counter({"X": 10}),
        "coexpression": Counter({"X": 10}),
        "evolutionary": Counter({"X": 10}),
    })
    conv = detect_convergence(agents, results, min_types=3, min_visits_per_type=1)
    assert "X" in conv
    assert conv["X"]["confidence"] == pytest.approx(3 / 5.0)


def test_convergence_excludes_low_visit_counts():
    """A type that visits a protein < min_visits_per_type times shouldn't count."""
    agents, results = _make_agents_and_results({
        "topological": Counter({"X": 10}),
        "coexpression": Counter({"X": 10}),
        "evolutionary": Counter({"X": 1}),  # Below min_visits_per_type=3
    })
    conv = detect_convergence(agents, results, min_types=3, min_visits_per_type=3)
    # Only 2 qualifying types, below min_types=3
    assert "X" not in conv


def test_convergence_full_agreement_confidence_is_one():
    """When all 5 agent types converge, confidence == 1.0"""
    agents, results = _make_agents_and_results({
        "topological": Counter({"X": 10}),
        "coexpression": Counter({"X": 10}),
        "evolutionary": Counter({"X": 10}),
        "pathway": Counter({"X": 10}),
        "experimental": Counter({"X": 10}),
    })
    conv = detect_convergence(agents, results, min_types=3, min_visits_per_type=1)
    assert "X" in conv
    assert conv["X"]["confidence"] == pytest.approx(1.0)
    assert conv["X"]["types_converged"] == 5
