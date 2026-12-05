from __future__ import annotations

from fastmcp import FastMCP

from mcp_server.agents.registry import get_agent as _get_agent
from mcp_server.agents.registry import list_agents as _list_agents
from mcp_server.skills.registry import get_skill as _get_skill
from mcp_server.skills.registry import list_skills as _list_skills


def register_prompts(mcp: FastMCP) -> None:
    @mcp.prompt
    def audit_solidity_contract(code: str, threat_model: str = "reentrancy, access control, oracle, Shariah constraints") -> str:
        """Prompt template for auditing a Solidity contract."""
        return f"""Audit this Solidity contract.

Threat model focus: {threat_model}

Return:
1. Critical/high/medium/low findings
2. Exploit path or failure mode
3. Concrete remediation
4. Shariah-compliance concerns (technical reference only, not a fatwa)

```solidity
{code}
```"""

    @mcp.prompt
    def design_shariah_contract(primitive: str, requirements: str) -> str:
        """Prompt template for designing a Shariah-aware smart contract."""
        return f"""Design a Shariah-aware smart contract primitive.

Primitive: {primitive}
Requirements: {requirements}

Constraints:
- No riba, gharar, or maysir.
- Disclose commercial terms clearly.
- Avoid guaranteed returns where prohibited.
- Include security notes and tests.
- Include brief disclaimer: technical reference only, not a fatwa; requires qualified Shariah review before deployment."""

    @mcp.prompt
    def generate_foundry_tests(contract_name: str, behavior: str) -> str:
        """Prompt template for generating Foundry tests."""
        return f"""Write Foundry tests for contract `{contract_name}`.

Behavior/invariants:
{behavior}

Include:
- happy path
- access control/revert case
- edge case or attack case
- clear test names
- minimal setup assumptions"""

    @mcp.prompt
    def use_web3_agent(task: str, agent: str = "") -> str:
        """Prompt template that instructs an LLM to use a Web3Coders MCP agent/skills plan."""
        selected = _get_agent(agent) if agent else None
        if selected is None:
            agents = _list_agents()
            selected = agents[0] if agents else {"name": "solidity-auditor", "skills": [], "tools": []}
        skills = [s for s in (_get_skill(name) for name in selected.get("skills", [])) if s]
        return f"""You are operating as the Web3Coders MCP agent: {selected.get('name')}.

Task:
{task}

Agent spec (JSON):
{selected}

Relevant skills (JSON):
{skills}

Instructions:
1. Follow the agent's guardrails and skill checklists.
2. Use only the listed MCP tools when tool calls are needed.
3. Return concrete outputs (findings/plan/code/tests) with assumptions.
4. For Shariah-related output include: technical reference only, not a fatwa; qualified Shariah review required before deployment."""
