"""
Convergence detection: a protein is a convergence candidate when agents
from ≥ min_types distinct types each visit it ≥ min_visits_per_type times.

Confidence score = (distinct types converged) / 5.0   →  range [0.6, 1.0]
"""
import logging
from collections import Counter, defaultdict
from typing import Dict, List

from helix.core.agent import SwarmAgent

logger = logging.getLogger(__name__)


def detect_convergence(
    agents: List[SwarmAgent],
    agent_results: List[Counter],
    min_types: int = 3,
    min_visits_per_type: int = 3,
    graph=None,
) -> Dict[str, dict]:
    """
    Identify proteins visited by multiple independent agent types.

    If 'graph' is provided, applies degree normalisation to suppress
    hub proteins (visit_count / node_degree).

    Returns:
        {
            protein_id: {
                "types_converged": int,
                "total_visits": int,
                "confidence": float,      # types_converged / 5.0
                "type_visits": {type: count, ...}
            },
            ...
        }
    """
    # Aggregate visit counts per (protein, agent_type)
    type_visits: Dict[str, Dict[str, int]] = defaultdict(lambda: defaultdict(int))

    for agent, counts in zip(agents, agent_results):
        for protein, visit_count in counts.items():
            type_visits[protein][agent.agent_type] += visit_count

    # Filter: require ≥ min_types distinct types each with ≥ min_visits_per_type
    # Uses RAW visit counts so thresholds remain meaningful regardless of degree
    convergence: Dict[str, dict] = {}
    for protein, by_type in type_visits.items():
        qualifying_types = {
            atype: count
            for atype, count in by_type.items()
            if count >= min_visits_per_type
        }
        if len(qualifying_types) >= min_types:
            total_visits = sum(by_type.values())

            # Degree-adjusted confidence: penalise hub proteins that attract
            # visits purely because of high connectivity
            degree = graph.degree(protein) if (graph is not None and protein in graph) else 1
            degree_factor = 1.0 / max(degree, 1)
            confidence = (len(qualifying_types) / 5.0) * min(1.0, total_visits * degree_factor)

            convergence[protein] = {
                "types_converged": len(qualifying_types),
                "total_visits": total_visits,
                "confidence": round(confidence, 4),
                "type_visits": dict(qualifying_types),
            }

    # Sort by confidence desc, then by total visits desc
    convergence = dict(
        sorted(
            convergence.items(),
            key=lambda x: (x[1]["confidence"], x[1]["total_visits"]),
            reverse=True,
        )
    )

    logger.info("Convergence detected: %d proteins (from %d total visited)",
                len(convergence), len(type_visits))
    return convergence
