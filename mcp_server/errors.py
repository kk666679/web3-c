from __future__ import annotations

from typing import Any


class MCPError(Exception):
    """Base class for all MCP-level errors mapped to JSON-RPC error codes."""

    code: int = -32603  # internal error

    def __init__(self, message: str, *, code: int | None = None, data: Any = None) -> None:
        super().__init__(message)
        if code is not None:
            self.code = code
        self.data = data


class ToolNotFound(MCPError):
    code = -32601  # method not found


class ToolBlocked(MCPError):
    code = -32001  # custom: tool blocked by gate


class GateBlocked(ToolBlocked):
    """A specific gate (G1/G4/G5) blocked the call."""

    def __init__(self, tool: str, gate: str, status: str) -> None:
        super().__init__(f"tool {tool!r} blocked by gate {gate} ({status})")
        self.tool = tool
        self.gate = gate
        self.status = status
        self.data = {"tool": tool, "gate": gate, "status": status}


class AuthError(MCPError):
    code = -32002


class RateLimitExceeded(MCPError):
    code = -32003