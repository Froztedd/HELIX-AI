"""
HELIX MCP Server (Tier 3).

Exposes HELIX as a Model Context Protocol tool server so any LLM client
(Claude Desktop, Claude Code, custom apps) can call drug repurposing as a tool.

Tool exposed:
  find_repurposing_candidates(disease, top_k=5, include_analysis=True)

Usage (add to Claude Desktop MCP config):
  {
    "mcpServers": {
      "helix": {
        "command": "python",
        "args": ["-m", "helix.mcp.server"],
        "env": { "ANTHROPIC_API_KEY": "sk-ant-..." }
      }
    }
  }

Phase 3 implementation tasks:
- Implement list_tools() returning the find_repurposing_candidates tool definition
- Implement call_tool() to run Tier 1 (graph swarm) and optionally Tier 2 (LLM agents)
- Handle streaming output for long analyses
"""
from typing import Any


async def list_tools() -> list:
    """
    Return the MCP tool definitions for HELIX.

    TODO (Phase 3): implement using mcp.server.Server + mcp.types.Tool
    """
    raise NotImplementedError("Phase 3: implement MCP list_tools")


async def call_tool(name: str, arguments: dict) -> Any:
    """
    Dispatch an MCP tool call.

    Supported tools:
      - find_repurposing_candidates: disease → Tier 1 → (optionally) Tier 2 → report

    TODO (Phase 3): implement
    """
    raise NotImplementedError("Phase 3: implement MCP call_tool")


def run_server() -> None:
    """
    Entry point for running the MCP server via  python -m helix.mcp.server

    TODO (Phase 3): implement using mcp.server.Server and asyncio.run
    """
    raise NotImplementedError("Phase 3: implement run_server")


if __name__ == "__main__":
    run_server()
