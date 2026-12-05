"""Agent catalog for Web3Coders MCP."""

from .registry import (
    AgentSpec,
    get_agent,
    list_agents,
    plan_agent_task,
)

__all__ = ["AgentSpec", "get_agent", "list_agents", "plan_agent_task"]
