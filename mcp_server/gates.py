from dataclasses import dataclass
from typing import Literal

GateId = Literal["G1", "G4", "G5"]
GateStatus = Literal["pass", "blocked"]


@dataclass(frozen=True)
class ToolGate:
    tool_name: str
    module: str
    status: GateStatus
    gates: dict[GateId, GateStatus]
    mutating: bool
    llm_backed: bool
    audit_target: str | None = None


GATE_MATRIX: dict[str, ToolGate] = {
    # Agent/skill catalog tools
    "list_web3_agents": ToolGate(
        tool_name="list_web3_agents",
        module="mcp_server.agents.registry",
        status="pass",
        gates={"G1": "pass", "G4": "pass", "G5": "pass"},
        mutating=False,
        llm_backed=False,
    ),
    "get_web3_agent": ToolGate(
        tool_name="get_web3_agent",
        module="mcp_server.agents.registry",
        status="pass",
        gates={"G1": "pass", "G4": "pass", "G5": "pass"},
        mutating=False,
        llm_backed=False,
    ),
    "plan_web3_agent_task": ToolGate(
        tool_name="plan_web3_agent_task",
        module="mcp_server.agents.registry",
        status="pass",
        gates={"G1": "pass", "G4": "pass", "G5": "pass"},
        mutating=False,
        llm_backed=False,
    ),
    "list_web3_skills": ToolGate(
        tool_name="list_web3_skills",
        module="mcp_server.skills.registry",
        status="pass",
        gates={"G1": "pass", "G4": "pass", "G5": "pass"},
        mutating=False,
        llm_backed=False,
    ),
    "get_web3_skill": ToolGate(
        tool_name="get_web3_skill",
        module="mcp_server.skills.registry",
        status="pass",
        gates={"G1": "pass", "G4": "pass", "G5": "pass"},
        mutating=False,
        llm_backed=False,
    ),
    # Web3/domain tools
    "search_web3_contract_dataset": ToolGate(
        tool_name="search_web3_contract_dataset",
        module="mcp_server.tools.web3_tools",
        status="pass",
        gates={"G1": "pass", "G4": "pass", "G5": "pass"},
        mutating=False,
        llm_backed=False,
    ),
    "get_web3_contract": ToolGate(
        tool_name="get_web3_contract",
        module="mcp_server.tools.web3_tools",
        status="pass",
        gates={"G1": "pass", "G4": "pass", "G5": "pass"},
        mutating=False,
        llm_backed=False,
    ),
    "check_shariah_contract": ToolGate(
        tool_name="check_shariah_contract",
        module="mcp_server.tools.web3_tools",
        status="pass",
        gates={"G1": "pass", "G4": "pass", "G5": "pass"},
        mutating=False,
        llm_backed=False,
    ),
    "audit_solidity_contract": ToolGate(
        tool_name="audit_solidity_contract",
        module="mcp_server.tools.web3_tools",
        status="pass",
        gates={"G1": "pass", "G4": "pass", "G5": "pass"},
        mutating=False,
        llm_backed=False,
    ),
    "explain_solidity_contract": ToolGate(
        tool_name="explain_solidity_contract",
        module="mcp_server.tools.web3_tools",
        status="pass",
        gates={"G1": "pass", "G4": "pass", "G5": "pass"},
        mutating=False,
        llm_backed=False,
    ),
    # LLM/embedding tools
    "chat_completion": ToolGate(
        tool_name="chat_completion",
        module="mcp_server.tools.llm",
        status="pass",
        gates={"G1": "pass", "G4": "pass", "G5": "pass"},
        mutating=False,
        llm_backed=True,
    ),
    "stream_completion": ToolGate(
        tool_name="stream_completion",
        module="mcp_server.tools.llm",
        status="pass",
        gates={"G1": "pass", "G4": "pass", "G5": "pass"},
        mutating=False,
        llm_backed=True,
    ),
    "embed_text": ToolGate(
        tool_name="embed_text",
        module="mcp_server.tools.llm",
        status="pass",
        gates={"G1": "pass", "G4": "pass", "G5": "pass"},
        mutating=False,
        llm_backed=False,
    ),
    "embed_batch": ToolGate(
        tool_name="embed_batch",
        module="mcp_server.tools.embed",
        status="pass",
        gates={"G1": "pass", "G4": "pass", "G5": "pass"},
        mutating=False,
        llm_backed=False,
    ),
    # Blob/data tools
    "blob_upload": ToolGate(
        tool_name="blob_upload",
        module="mcp_server.tools.blob",
        status="pass",
        gates={"G1": "pass", "G4": "pass", "G5": "pass"},
        mutating=True,
        llm_backed=False,
        audit_target="blob_upload",
    ),
    "blob_download": ToolGate(
        tool_name="blob_download",
        module="mcp_server.tools.blob",
        status="pass",
        gates={"G1": "pass", "G4": "pass", "G5": "pass"},
        mutating=False,
        llm_backed=False,
        audit_target="blob_download",
    ),
    "blob_presign": ToolGate(
        tool_name="blob_presign",
        module="mcp_server.tools.blob",
        status="pass",
        gates={"G1": "pass", "G4": "pass", "G5": "pass"},
        mutating=False,
        llm_backed=False,
    ),
    "list_data_files": ToolGate(
        tool_name="list_data_files",
        module="mcp_server.tools.blob",
        status="pass",
        gates={"G1": "pass", "G4": "pass", "G5": "pass"},
        mutating=False,
        llm_backed=False,
    ),
    # Vector tools
    "vector_upsert": ToolGate(
        tool_name="vector_upsert",
        module="mcp_server.tools.vector",
        status="pass",
        gates={"G1": "pass", "G4": "pass", "G5": "pass"},
        mutating=True,
        llm_backed=False,
    ),
    "vector_query": ToolGate(
        tool_name="vector_query",
        module="mcp_server.tools.vector",
        status="pass",
        gates={"G1": "pass", "G4": "pass", "G5": "pass"},
        mutating=False,
        llm_backed=False,
    ),
    "vector_delete": ToolGate(
        tool_name="vector_delete",
        module="mcp_server.tools.vector",
        status="pass",
        gates={"G1": "pass", "G4": "pass", "G5": "pass"},
        mutating=True,
        llm_backed=False,
    ),
}

PASSING_TOOLS = [g for g in GATE_MATRIX.values() if g.status == "pass"]
BLOCKED_TOOLS = [g for g in GATE_MATRIX.values() if g.status == "blocked"]
