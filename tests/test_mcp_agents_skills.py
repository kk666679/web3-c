from __future__ import annotations

from mcp_server.server import mcp
from mcp_server.agents.registry import get_agent, list_agents, plan_agent_task
from mcp_server.skills.registry import get_skill, list_skills


def test_agents_catalog():
    agents = list_agents()
    names = {a["name"] for a in agents}
    assert "solidity-auditor" in names
    assert "shariah-contract-architect" in names
    assert get_agent("solidity-auditor")["name"] == "solidity-auditor"
    assert get_agent("missing") is None


def test_skills_catalog():
    skills = list_skills()
    names = {s["name"] for s in skills}
    assert "solidity-security-audit" in names
    assert "shariah-compliance-review" in names
    skill = get_skill("solidity-security-audit")
    assert skill and "checklist" in skill
    assert get_skill("missing") is None


def test_plan_agent_task_selects_relevant_agent():
    plan = plan_agent_task("audit solidity contract for reentrancy and access control")
    assert plan["ok"] is True
    assert plan["agent"]["name"] == "solidity-auditor"
    assert "audit_solidity_contract" in plan["recommended_tools"]


def test_web3coders_mcp_shim_exposes_server():
    assert mcp is not None
    assert mcp.name == "Web3Coders MCP"
