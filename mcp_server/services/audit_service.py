from __future__ import annotations

from typing import Any

from mcp_server.services.shariah_service import check_shariah_compliance


def audit_solidity(code: str, profile: str = "default") -> dict[str, Any]:
    code = code or ""
    findings: list[dict[str, Any]] = []
    checks = [
        ("missing-spdx", "SPDX-License-Identifier" not in code, "low", "Missing SPDX license identifier.", "Add an SPDX-License-Identifier header."),
        ("floating-pragma", "pragma solidity ^" in code, "low", "Floating pragma detected.", "Pin an exact Solidity version for deployed contracts."),
        ("missing-access-control", "onlyOwner" not in code and "AccessControl" not in code and "owner" in code.lower(), "medium", "Possible privileged operations without clear access control.", "Use Ownable/AccessControl and protect privileged functions."),
        ("unchecked-call", ".call{" in code and "require(" not in code and "if (!" not in code, "medium", "Low-level call result may be unchecked.", "Check call return values and handle failures."),
        ("missing-events", "event " not in code and ("function " in code), "info", "No events detected.", "Emit events for state-changing operations."),
    ]
    for rule, hit, severity, message, recommendation in checks:
        if hit:
            findings.append({"rule": rule, "severity": severity, "message": message, "recommendation": recommendation})

    shariah = check_shariah_compliance(code)
    for f in shariah.get("findings", []):
        findings.append({"source": "shariah", **f})

    return {
        "profile": profile,
        "status": "pass" if not findings else "review_required",
        "findings": findings,
        "summary": {
            "total": len(findings),
            "critical": sum(1 for f in findings if f.get("severity") == "critical"),
            "high": sum(1 for f in findings if f.get("severity") == "high"),
            "medium": sum(1 for f in findings if f.get("severity") == "medium"),
            "low": sum(1 for f in findings if f.get("severity") in {"low", "info"}),
        },
        "disclaimer": shariah["disclaimer"],
    }
