"""
SwarmOrchestrator: spawns 50 async agents (10 per type × 5 types),
runs them concurrently, then triggers convergence detection.

Agent type → STRING edge channel mapping:
  topological  → combined_score  (weight)
  coexpression → coexpression
  evolutionary → cooccurrence
  pathway      → database
  experimental → experimental
"""
import asyncio
import logging
import time
from typing import Callable, Awaitable, Dict, List

import networkx as nx

from helix.core.agent import SwarmAgent
from helix.core.convergence import detect_convergence

logger = logging.getLogger(__name__)

AGENT_CONFIG = {
    "topological":   {"channel": "weight",        "count": 10},
    "coexpression":  {"channel": "coexpression",  "count": 10},
    "evolutionary":  {"channel": "cooccurrence",  "count": 10},
    "pathway":       {"channel": "database",      "count": 10},
    "experimental":  {"channel": "experimental",  "count": 10},
}


class SwarmOrchestrator:
    def __init__(
        self,
        graph: nx.Graph,
        seed_nodes: List[str],
        event_callback: Callable[[dict], Awaitable[None]],
        agents_per_type: int = 10,
        max_steps: int = 50,
        restart_prob: float = 0.15,
        min_convergence_types: int = 3,
        min_convergence_visits: int = 3,
    ):
        self.graph = graph
        self.seed_nodes = [s for s in seed_nodes if s in graph]
        self.event_callback = event_callback
        self.agents_per_type = agents_per_type
        self.max_steps = max_steps
        self.restart_prob = restart_prob
        self.min_convergence_types = min_convergence_types
        self.min_convergence_visits = min_convergence_visits
        self.agents: List[SwarmAgent] = []

        if not self.seed_nodes:
            logger.warning("No seed nodes found in graph!")

    def spawn_agents(self) -> None:
        """
        Instantiate all agents, distributing them round-robin across seed nodes.
        """
        self.agents.clear()
        agent_id = 0

        for agent_type, config in AGENT_CONFIG.items():
            count = min(config["count"], self.agents_per_type)
            for i in range(count):
                start_node = self.seed_nodes[i % len(self.seed_nodes)] if self.seed_nodes else ""
                agent = SwarmAgent(
                    agent_id=agent_id,
                    agent_type=agent_type,
                    graph=self.graph,
                    start_node=start_node,
                    weight_channel=config["channel"],
                    max_steps=self.max_steps,
                    restart_prob=self.restart_prob,
                )
                self.agents.append(agent)
                agent_id += 1

        logger.info("Spawned %d agents across %d seed nodes", len(self.agents), len(self.seed_nodes))

    async def run(self) -> Dict:
        """
        Run all agents concurrently with asyncio.gather.
        Returns convergence results dict from detect_convergence().
        """
        if not self.agents:
            self.spawn_agents()

        t0 = time.time()

        # Run all agents concurrently
        results = await asyncio.gather(
            *[agent.walk(self.event_callback) for agent in self.agents]
        )

        duration = time.time() - t0
        logger.info("Swarm completed in %.2fs", duration)

        # Detect convergence with degree normalisation
        convergence = detect_convergence(
            agents=self.agents,
            agent_results=results,
            min_types=self.min_convergence_types,
            min_visits_per_type=self.min_convergence_visits,
            graph=self.graph,
        )

        return {
            "convergence": convergence,
            "duration_seconds": round(duration, 2),
            "total_agents": len(self.agents),
        }
