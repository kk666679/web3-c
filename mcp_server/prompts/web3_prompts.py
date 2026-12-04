from __future__ import annotations

from fastmcp import FastMCP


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
