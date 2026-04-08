"""
Tests for SwarmAgent and SwarmOrchestrator.
"""
import pytest
import asyncio
import networkx as nx
from collections import Counter

from helix.core.agent import SwarmAgent
from helix.core.swarm_orchestrator import SwarmOrchestrator


def make_test_graph() -> nx.Graph:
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
    ]
    for src, dst, data in edges:
        G.add_edge(src, dst, **data)
    return G


@pytest.mark.asyncio
async def test_agent_walk_returns_counter():
    """Agent.walk() should return a Counter of {node: visit_count}."""
    G = make_test_graph()
    events = []

    async def callback(event):
        events.append(event)

    agent = SwarmAgent(0, "topological", G, "P1", "weight", max_steps=20)
    result = await agent.walk(callback)
    assert isinstance(result, Counter)
    assert sum(result.values()) == 20


@pytest.mark.asyncio
async def test_agent_walk_visits_exactly_max_steps():
    """Total visits == max_steps."""
    G = make_test_graph()
    agent = SwarmAgent(0, "coexpression", G, "P1", "coexpression", max_steps=30)
    result = await agent.walk(lambda e: asyncio.sleep(0))
    assert sum(result.values()) == 30


@pytest.mark.asyncio
async def test_agent_emits_move_events():
    """event_callback should be called exactly max_steps times."""
    G = make_test_graph()
    events = []

    async def callback(event):
        events.append(event)

    agent = SwarmAgent(0, "experimental", G, "P2", "experimental", max_steps=15)
    await agent.walk(callback)
    assert len(events) == 15
    assert all(e["type"] == "agent_move" for e in events)


@pytest.mark.asyncio
async def test_orchestrator_spawns_50_agents():
    """SwarmOrchestrator with default config spawns 50 agents total."""
    G = make_test_graph()
    orch = SwarmOrchestrator(G, ["P1", "P2"], lambda e: asyncio.sleep(0))
    orch.spawn_agents()
    assert len(orch.agents) == 50


@pytest.mark.asyncio
async def test_orchestrator_returns_convergence_dict():
    """SwarmOrchestrator.run() returns a dict with convergence key."""
    G = make_test_graph()
    events = []

    async def callback(event):
        events.append(event)

    orch = SwarmOrchestrator(G, ["P1"], callback, max_steps=10)
    result = await orch.run()
    assert "convergence" in result
    assert "duration_seconds" in result
    assert isinstance(result["convergence"], dict)
