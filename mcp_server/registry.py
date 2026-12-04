from __future__ import annotations

import importlib
from collections.abc import Callable
from typing import Any

from mcp_server.errors import ToolBlocked, ToolNotFound
from mcp_server.gates import GATE_MATRIX, ToolGate

_REQUIRED_GATES = tuple(
    dict.fromkeys(gate_id for gate in GATE_MATRIX.values() for gate_id in gate.gates)
)


class ToolRegistry:
    """Resolves tool names to callables, enforcing gate status before dispatch."""

    def __init__(self, matrix: dict[str, ToolGate] | None = None) -> None:
        self._matrix = matrix if matrix is not None else GATE_MATRIX
        self._loaded: dict[str, Callable[..., Any]] = {}

    def names(self) -> list[str]:
        return list(self._matrix.keys())

    def passing_names(self) -> list[str]:
        return [
            name
            for name, gate in self._matrix.items()
            if gate.status == "pass"
            and all(gate.gates.get(g) == "pass" for g in _REQUIRED_GATES)
        ]

    def get(self, name: str) -> ToolGate:
        try:
            return self._matrix[name]
        except KeyError as exc:
            raise ToolNotFound(f"unknown tool {name!r}") from exc

    def assert_allowed(self, name: str) -> ToolGate:
        gate = self.get(name)
        if gate.status != "pass":
            raise ToolBlocked(f"tool {name!r} is {gate.status}")
        for gate_id in _REQUIRED_GATES:
            status = gate.gates.get(gate_id)
            if status != "pass":
                raise ToolBlocked(
                    f"tool {name!r} blocked by gate {gate_id} ({status or 'missing'})"
                )
        return gate

    def resolve(self, name: str) -> Callable[..., Any]:
        if name in self._loaded:
            return self._loaded[name]
        gate = self.assert_allowed(name)
        module = importlib.import_module(gate.module)
        fn = getattr(module, name, None)
        if fn is None:
            raise ToolNotFound(f"{gate.module}.{name} not found")
        if not callable(fn):
            raise ToolNotFound(f"{gate.module}.{name} is not callable")
        self._loaded[name] = fn
        return fn

    def describe(self) -> list[dict[str, Any]]:
        return [
            {
                "name": g.tool_name,
                "module": g.module,
                "status": g.status,
                "gates": g.gates,
                "mutating": g.mutating,
                "llm_backed": g.llm_backed,
                "audit_target": g.audit_target,
            }
            for g in self._matrix.values()
        ]


# Module-level singleton used by the server by default.
registry = ToolRegistry()
default_registry = registry
MCPToolRegistry = ToolRegistry
