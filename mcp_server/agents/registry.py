from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class AgentSpec:
    name: str
    title: str
    description: str
    capabilities: tuple[str, ...]
    skills: tuple[str, ...]
    tools: tuple[str, ...]
    inputs: tuple[str, ...]
    outputs: tuple[str, ...]
    guardrails: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


_AGENTS: dict[str, AgentSpec] = {}


def _register(agent: AgentSpec) -> None:
    _AGENTS[agent.name] = agent


_register(AgentSpec(
    name="solidity-auditor",
    title="Solidity Auditor",
    description="Performs static security and Shariah-aware review of Solidity contracts.",
    capabilities=(
        "Detect common Solidity risk patterns",
        "Flag Shariah-compliance concerns (technical, not fatwa)",
        "Map findings to concrete remediations",
        "Recommend Foundry/Hardhat test cases",
    ),
    skills=("solidity-security-audit", "shariah-compliance-review", "foundry-testing"),
    tools=("audit_solidity_contract", "check_shariah_contract", "explain_solidity_contract"),
    inputs=("solidity_source", "optional_threat_model", "optional_profile"),
    outputs=("severity_ranked_findings", "remediation_steps", "test_suggestions"),
    guardrails=(
        "Never claim a formal audit or Shariah ruling/fatwa",
        "Prefer evidence from code patterns over speculation",
    ),
))

_register(AgentSpec(
    name="shariah-contract-architect",
    title="Shariah Contract Architect",
    description="Designs Shariah-aware smart contract structures with explicit constraints.",
    capabilities=(
        "Map product requirements to Islamic finance primitives",
        "Translate constraints into contract interfaces/state",
        "Identify riba/gharar/maysir risks in proposed flows",
    ),
    skills=("shariah-compliance-review", "web3-product-spec", "solidity-security-audit"),
    tools=("check_shariah_contract", "search_web3_contract_dataset", "get_web3_contract"),
    inputs=("business_requirement", "target_primitive", "chain_constraints"),
    outputs=("contract_outline", "constraint_checklist", "risk_notes"),
    guardrails=(
        "Include technical-reference-only disclaimer for Shariah matters",
        "Escalate ambiguous religious determinations to qualified scholars",
    ),
))

_register(AgentSpec(
    name="web3-dataset-researcher",
    title="Web3 Dataset Researcher",
    description="Finds and summarizes relevant contracts/examples from the local Web3Coders dataset.",
    capabilities=(
        "Search local dataset contracts/metadata",
        "Retrieve contract source by id/path",
        "Summarize patterns for reuse",
    ),
    skills=("dataset-retrieval", "web3-product-spec"),
    tools=("search_web3_contract_dataset", "get_web3_contract", "list_data_files"),
    inputs=("query", "contract_id_or_path"),
    outputs=("matching_contracts", "contract_source", "reuse_notes"),
    guardrails=("Only read from approved dataset/data roots",),
))

_register(AgentSpec(
    name="mcp-ops-agent",
    title="MCP Ops Agent",
    description="Manages runtime data, embeddings, and vector lookups for MCP workflows.",
    capabilities=(
        "Store/retrieve runtime artifacts",
        "Generate local embeddings",
        "Upsert/query/delete vectors for retrieval workflows",
    ),
    skills=("mcp-ops", "dataset-retrieval"),
    tools=("blob_upload", "blob_download", "blob_presign", "list_data_files", "embed_text", "embed_batch", "vector_upsert", "vector_query", "vector_delete"),
    inputs=("artifact_bytes_or_text", "vector", "metadata"),
    outputs=("storage_keys", "embeddings", "vector_matches"),
    guardrails=(
        "Do not store secrets in blobs or vector metadata",
        "Respect configured data root boundaries",
    ),
))

_register(AgentSpec(
    name="fullstack-web3-delivery",
    title="Fullstack Web3 Delivery Agent",
    description="Coordinates API, MCP, and contract-delivery tasks for Web3Coders.",
    capabilities=(
        "Plan cross-cutting changes across app/MCP/plugin directories",
        "Select the right specialist agent/skill for a task",
        "Produce deployment-ready checklists",
    ),
    skills=("web3-product-spec", "mcp-ops", "solidity-security-audit"),
    tools=("search_web3_contract_dataset", "audit_solidity_contract", "list_data_files"),
    inputs=("goal", "constraints", "target_directories"),
    outputs=("execution_plan", "risk_checklist", "deployment_notes"),
    guardrails=("Prefer minimal, verifiable changes; preserve existing behavior unless requested",),
))


def list_agents() -> list[dict[str, Any]]:
    return [a.to_dict() for a in _AGENTS.values()]


def get_agent(name: str) -> dict[str, Any] | None:
    agent = _AGENTS.get((name or "").strip())
    return agent.to_dict() if agent else None


def _score(agent: AgentSpec, task: str) -> int:
    t = task.lower()
    score = 0
    hay = " ".join([agent.name, agent.title, agent.description, *agent.capabilities, *agent.skills]).lower()
    for token in ("audit", "security", "reentrancy", "vulnerab", "shariah", "halal", "murabaha", "mudarabah", "musharakah", "ijarah", "dataset", "search", "contract", "embed", "vector", "blob", "deploy", "vercel", "mcp", "api"):
        if token in t and token in hay:
            score += 2
    for word in [w for w in t.replace("/", " ").replace("-", " ").split() if len(w) > 3]:
        if word in hay:
            score += 1
    return score


def plan_agent_task(task: str, *, preferred_agent: str | None = None) -> dict[str, Any]:
    task = (task or "").strip()
    if not task:
        return {"ok": False, "error": "task is required"}

    selected: AgentSpec | None = None
    if preferred_agent:
        selected = _AGENTS.get(preferred_agent.strip())
        if selected is None:
            return {"ok": False, "error": f"unknown agent: {preferred_agent}", "available_agents": sorted(_AGENTS)}

    if selected is None:
        ranked = sorted(_AGENTS.values(), key=lambda a: (_score(a, task), a.name), reverse=True)
        selected = ranked[0]

    steps = [
        {"step": 1, "action": "load_context", "detail": f"Load agent '{selected.name}' and skills {list(selected.skills)}."},
        {"step": 2, "action": "collect_inputs", "detail": f"Gather required inputs: {list(selected.inputs)}."},
        {"step": 3, "action": "execute_tools", "detail": f"Use MCP tools in order as needed: {list(selected.tools)}."},
        {"step": 4, "action": "return_result", "detail": f"Produce outputs: {list(selected.outputs)}."},
    ]
    return {
        "ok": True,
        "task": task,
        "agent": selected.to_dict(),
        "recommended_skills": list(selected.skills),
        "recommended_tools": list(selected.tools),
        "plan": steps,
        "disclaimer": "Technical planning output only. Shariah-related results require qualified scholarly review before deployment.",
    }
