from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class SkillSpec:
    name: str
    title: str
    description: str
    tags: tuple[str, ...]
    instructions: tuple[str, ...]
    checklist: tuple[str, ...]
    references: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


_SKILLS: dict[str, SkillSpec] = {}


def _register(skill: SkillSpec) -> None:
    _SKILLS[skill.name] = skill


_register(SkillSpec(
    name="solidity-security-audit",
    title="Solidity Security Audit",
    description="Static audit workflow for Solidity contracts with actionable remediation.",
    tags=("solidity", "security", "audit", "evm"),
    instructions=(
        "Inspect access control, external calls, value transfer, and upgrade/ownership patterns.",
        "Check for reentrancy, tx.origin auth, unchecked calls, unsafe randomness, and oracle assumptions.",
        "Classify findings by severity and include a concrete fix for each issue.",
        "Recommend tests that reproduce or prevent each high/medium issue.",
    ),
    checklist=(
        "Access control enforced on privileged actions",
        "External call return values checked / SafeERC20 used",
        "Checks-effects-interactions or reentrancy guard applied",
        "Events emitted for critical state changes",
        "Inputs validated and failure modes explicit",
    ),
    references=("mcp_server/tools/web3_tools.py", "mcp_server/services/audit_service.py"),
))

_register(SkillSpec(
    name="shariah-compliance-review",
    title="Shariah Compliance Review (Technical)",
    description="Technical screening for common Shariah risk patterns in contract logic/specs.",
    tags=("shariah", "islamic-finance", "compliance", "web3"),
    instructions=(
        "Screen for riba/interest, guaranteed returns, gambling/maysir, and excessive uncertainty/gharar.",
        "For Murabaha/Ijarah flows, verify penalties are not retained as platform revenue.",
        "State assumptions and map each flag to a compliant design alternative.",
        "Always include disclaimer: technical reference only, not a fatwa; requires qualified Shariah review.",
    ),
    checklist=(
        "No interest/riba revenue mechanism",
        "No guaranteed fixed return detached from real asset/performance",
        "No gambling/speculative zero-sum mechanics",
        "Asset/price/delivery terms explicit",
        "Late-penalty handling compliant (waive/charity, not revenue)",
    ),
    references=("mcp_server/services/shariah_service.py", "prompts.py"),
))

_register(SkillSpec(
    name="dataset-retrieval",
    title="Dataset Retrieval",
    description="Find and load relevant local Web3Coders dataset contracts and metadata.",
    tags=("dataset", "search", "retrieval"),
    instructions=(
        "Search by keyword first; prefer specific protocol/contract names or vulnerability terms.",
        "Fetch the matched contract by path/id and summarize only relevant sections.",
        "Preserve source path references when reporting findings.",
    ),
    checklist=(
        "Query is specific",
        "Result path/id is verified",
        "Returned content is scoped/truncated safely",
    ),
    references=("mcp_server/services/dataset_service.py", "plugin/Web3-Dataset/"),
))

_register(SkillSpec(
    name="foundry-testing",
    title="Foundry Testing",
    description="Create focused Foundry tests for contract behavior and security regressions.",
    tags=("foundry", "testing", "solidity"),
    instructions=(
        "Add happy-path coverage for core business flow.",
        "Add revert/authorization tests for privileged or invalid actions.",
        "Add at least one edge/attack case (reentrancy, boundary, or accounting drift).",
        "Name tests by behavior and expected outcome.",
    ),
    checklist=(
        "Happy path test present",
        "Failure/revert path present",
        "Edge/attack case present",
        "Assumptions/setup minimal and explicit",
    ),
    references=("plugin/web3-platform/contracts/foundry/",),
))

_register(SkillSpec(
    name="mcp-ops",
    title="MCP Ops",
    description="Operate Web3Coders MCP data/vector/blob tools safely.",
    tags=("mcp", "ops", "storage", "vector"),
    instructions=(
        "Use data-root-safe keys only; never pass absolute paths or secrets.",
        "Prefer local deterministic embeddings for offline-safe indexing.",
        "Store provenance metadata (source path, contract id, timestamp) with vectors.",
        "Use list/status tools before destructive or bulk operations.",
    ),
    checklist=(
        "No secrets in payload/metadata",
        "Keys are within data root",
        "Vector dimension/model recorded",
        "Audit-sensitive operations attributable",
    ),
    references=("mcp_server/tools/blob.py", "mcp_server/tools/vector.py", "mcp_server/tools/embed.py"),
))

_register(SkillSpec(
    name="web3-product-spec",
    title="Web3 Product Spec",
    description="Turn a product request into an implementable Web3/MCP delivery plan.",
    tags=("planning", "product", "web3", "mcp"),
    instructions=(
        "Identify target surfaces (FastAPI app, MCP server, dataset/plugin, frontend).",
        "List risks, assumptions, and verification commands before coding.",
        "Prefer smallest safe change that satisfies the request.",
        "Call out deployment constraints (Vercel runtime, env vars, storage persistence).",
    ),
    checklist=(
        "Scope and non-goals explicit",
        "Verification commands identified",
        "Deployment/env constraints noted",
        "Security/compliance considerations included",
    ),
    references=("app.py", "mcp_server/server.py", "README.md"),
))


def list_skills() -> list[dict[str, Any]]:
    return [s.to_dict() for s in _SKILLS.values()]


def get_skill(name: str) -> dict[str, Any] | None:
    skill = _SKILLS.get((name or "").strip())
    return skill.to_dict() if skill else None
