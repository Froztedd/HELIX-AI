"""
LangGraph state definition and multi-agent workflow for Tier 2 analysis.

The fan-out/fan-in pattern:
  __start__ → mechanism_analyst ──┐
  __start__ → safety_analyst     ├──→ synthesizer → END
  __start__ → literature_validator┘
"""
from typing import TypedDict, Annotated, List
import operator

from langgraph.graph import StateGraph, START, END


class HelixState(TypedDict):
    disease_name: str
    disease_id: str
    candidates: List[dict]                             # From Tier 1 convergence
    mechanism_reports: Annotated[List[dict], operator.add]
    safety_reports: Annotated[List[dict], operator.add]
    literature_reports: Annotated[List[dict], operator.add]
    final_report: str


def build_helix_graph():
    """
    Construct and compile the LangGraph multi-agent workflow.
    Fan-out from START to 3 analyst agents, fan-in to synthesis.
    """
    from helix.agents.mechanism_agent import mechanism_agent
    from helix.agents.safety_agent import safety_agent
    from helix.agents.literature_agent import literature_agent
    from helix.agents.synthesis_agent import synthesis_agent

    graph = StateGraph(HelixState)

    # Add nodes
    graph.add_node("mechanism_analyst", mechanism_agent)
    graph.add_node("safety_analyst", safety_agent)
    graph.add_node("literature_validator", literature_agent)
    graph.add_node("synthesizer", synthesis_agent)

    # Fan-out: START → all three analysts
    graph.add_edge(START, "mechanism_analyst")
    graph.add_edge(START, "safety_analyst")
    graph.add_edge(START, "literature_validator")

    # Fan-in: all three → synthesizer
    graph.add_edge("mechanism_analyst", "synthesizer")
    graph.add_edge("safety_analyst", "synthesizer")
    graph.add_edge("literature_validator", "synthesizer")

    # Synthesizer → END
    graph.add_edge("synthesizer", END)

    return graph.compile()
