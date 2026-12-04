from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class Transport(Protocol):
    """Minimal async transport contract for MCP message framing."""

    async def send(self, message: dict[str, Any]) -> None: ...

    def receive(self) -> AsyncIterator[dict[str, Any]]: ...

    async def close(self) -> None: ...