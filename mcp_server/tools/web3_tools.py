from __future__ import annotations

from typing import Any

from fastmcp import FastMCP

from mcp_server.services.audit_service import audit_solidity
from mcp_server.services.dataset_service import (
    get_dataset_contract_async,
    search_contract_dataset_async,
)
from mcp_server.services.shariah_service import check_shariah_compliance


def register_tools(mcp: FastMCP) -> None:
    @mcp.tool
    async def search_web3_contract_dataset(query: str, limit: int = 10) -> dict[str, Any]:
        """Search local Web3Coders contract dataset metadata/source files by keyword."""
        return await search_contract_dataset_async(query=query, limit=limit)

    @mcp.tool
    async def get_web3_contract(contract_id: str) -> dict[str, Any]:
        """Read an approved local dataset contract/metadata file by relative id/path."""
        return await get_dataset_contract_async(contract_id)

    @mcp.tool
    def check_shariah_contract(text: str) -> dict[str, Any]:
        """Run rule-based Shariah/compliance checks on Solidity or design text."""
        return check_shariah_compliance(text)

    @mcp.tool
    def audit_solidity_contract(code: str, profile: str = "default") -> dict[str, Any]:
        """Run lightweight static + Shariah-aware audit checks on Solidity code."""
        return audit_solidity(code=code, profile=profile)

    @mcp.tool
    def explain_solidity_contract(code: str) -> dict[str, Any]:
        """Provide a deterministic structural summary of a Solidity contract."""
        imports = [line.strip() for line in code.splitlines() if line.strip().startswith("import ")]
        contracts = [
            line.strip()
            for line in code.splitlines()
            if line.strip().startswith(("contract ", "interface ", "library ", "abstract contract "))
        ]
        functions = [line.strip() for line in code.splitlines() if line.strip().startswith("function ")]
        events = [line.strip() for line in code.splitlines() if line.strip().startswith("event ")]
        return {
            "summary": {
                "imports": imports[:20],
                "contracts": contracts[:20],
                "functions": functions[:40],
                "events": events[:40],
            },
            "notes": [
                "Deterministic structural summary; use audit_solidity_contract for risk checks.",
                "Review access control, external calls, asset assumptions, and Shariah constraints before deployment.",
            ],
        }
