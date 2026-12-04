from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Finding:
    rule: str
    severity: str
    message: str
    recommendation: str


_RULES: tuple[tuple[str, re.Pattern[str], str, str, str], ...] = (
    (
        "riba-interest",
        re.compile(r"\b(interest|apr|apy|usury|lend\s*\w*\s*for\s*interest)\b", re.I),
        "high",
        "Possible interest/riba pattern detected.",
        "Remove guaranteed interest. Use asset-backed sale, lease, or profit/loss sharing with disclosed terms.",
    ),
    (
        "guaranteed-return",
        re.compile(r"\bguaranteed\s+(return|profit|yield)\b", re.I),
        "high",
        "Guaranteed return language may conflict with Shariah profit/loss sharing principles.",
        "Avoid guaranteed returns; tie returns to actual profit/loss and disclose ratios upfront.",
    ),
    (
        "gambling-maysir",
        re.compile(r"\b(bet|gambl|lottery|casino|roulette|dice)\b", re.I),
        "high",
        "Possible maysir/gambling pattern detected.",
        "Remove zero-sum speculative mechanics; use real asset/service-backed flows.",
    ),
    (
        "gharar-uncertainty",
        re.compile(r"\b(random\s+price|undefined\s+asset|tbd\s+delivery|future\s+token\s*sale)\b", re.I),
        "medium",
        "Possible excessive uncertainty (gharar) detected.",
        "Specify asset, price, delivery, and obligations clearly before execution.",
    ),
    (
        "late-fee-revenue",
        re.compile(r"\blate\s*fee\b.*\b(retain|revenue|owner|protocol)\b|\b(retain|revenue|owner|protocol)\b.*\blate\s*fee\b", re.I),
        "high",
        "Late fee retained as revenue may conflict with Murabaha/Ijarah constraints.",
        "Waive late penalties or route them to charity; never retain as lender/protocol revenue.",
    ),
    (
        "tx-origin",
        re.compile(r"\btx\.origin\b", re.I),
        "critical",
        "tx.origin authorization is unsafe.",
        "Use msg.sender with explicit access control.",
    ),
    (
        "reentrancy-risk",
        re.compile(r"\.call\{value:.*\}\(\"\"\)|\.call\{value:", re.I),
        "medium",
        "External ETH transfer pattern detected; verify reentrancy protections.",
        "Follow checks-effects-interactions and use ReentrancyGuard where appropriate.",
    ),
)


def check_shariah_compliance(text: str) -> dict[str, Any]:
    findings = []
    for rule, pattern, severity, message, recommendation in _RULES:
        if pattern.search(text or ""):
            findings.append(
                Finding(
                    rule=rule,
                    severity=severity,
                    message=message,
                    recommendation=recommendation,
                ).__dict__
            )
    status = "pass" if not findings else "review_required"
    return {
        "status": status,
        "findings": findings,
        "disclaimer": (
            "Technical implementation reference only. Not a fatwa or Shariah ruling. "
            "Qualified Shariah scholars or a certified Shariah advisory board must review before deployment."
        ),
    }
