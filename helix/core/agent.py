"""
SwarmAgent: performs a biased random walk on the PPI graph according to
one of the five traversal strategies (topological, coexpression, evolutionary,
pathway, experimental).
"""
import asyncio
import random
from collections import Counter
from typing import Callable, Awaitable

import networkx as nx
import numpy as np


class SwarmAgent:
    """
    A single swarm agent that walks the PPI graph using a channel-specific
    edge weight (drawn from STRING sub-scores).
    """

    def __init__(
        self,
        agent_id: int,
        agent_type: str,
        graph: nx.Graph,
        start_node: str,
        weight_channel: str,
        max_steps: int = 50,
        restart_prob: float = 0.15,
    ):
        self.agent_id = agent_id
        self.agent_type = agent_type
        self.graph = graph
        self.current_node = start_node
        self.start_node = start_node
        self.weight_channel = weight_channel
        self.max_steps = max_steps
        self.restart_prob = restart_prob
        self.visited: list[str] = []
        self.visit_counts: Counter = Counter()

    async def walk(self, event_callback: Callable[[dict], Awaitable[None]]) -> Counter:
        """
        Execute the biased random walk, emitting agent_move events at each step.
        Returns a Counter of {protein_id: visit_count}.
        """
        self.current_node = self.start_node
        self.visit_counts.clear()
        self.visited.clear()

        for step in range(self.max_steps):
            # Record visit
            self.visit_counts[self.current_node] += 1
            self.visited.append(self.current_node)

            # Emit move event
            await event_callback({
                "type": "agent_move",
                "agent_id": self.agent_id,
                "agent_type": self.agent_type,
                "node": self.current_node,
                "step": step,
            })

            # Restart with probability α → jump back to a random seed
            if random.random() < self.restart_prob:
                self.current_node = self.start_node
                continue

            # Get neighbours and weights for this agent's channel
            neighbours = list(self.graph.neighbors(self.current_node))
            if not neighbours:
                # Dead-end → restart
                self.current_node = self.start_node
                continue

            # Build probability distribution from the channel-specific weights
            weights = []
            for nbr in neighbours:
                edge_data = self.graph[self.current_node][nbr]
                w = edge_data.get(self.weight_channel, edge_data.get("weight", 0.1))
                weights.append(max(w, 1e-6))  # Avoid zero weights

            # Normalise to probabilities
            total = sum(weights)
            probs = [w / total for w in weights]

            # Biased random choice
            self.current_node = np.random.choice(neighbours, p=probs)

            # Pace the walk so the UI can animate agent movement
            await asyncio.sleep(0.03)

        return self.visit_counts
