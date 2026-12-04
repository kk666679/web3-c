from __future__ import annotations

import asyncio
import json
import sys
from collections.abc import AsyncIterator
from typing import Any, TextIO


class StdioTransport:
    """Newline-delimited JSON over stdin/stdout (MCP stdio transport)."""

    def __init__(
        self,
        reader: TextIO | None = None,
        writer: TextIO | None = None,
    ) -> None:
        self._reader = reader or sys.stdin
        self._writer = writer or sys.stdout

    async def send(self, message: dict[str, Any]) -> None:
        line = json.dumps(message, separators=(",", ":"), ensure_ascii=False)
        self._writer.write(line + "\n")
        self._writer.flush()

    async def receive(self) -> AsyncIterator[dict[str, Any]]:
        loop = asyncio.get_running_loop()
        while True:
            line = await loop.run_in_executor(None, self._reader.readline)
            if not line:
                return
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError as exc:
                yield {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {"code": -32700, "message": f"parse error: {exc.msg}"},
                }

    async def close(self) -> None:
        import contextlib

        with contextlib.suppress(Exception):
            self._writer.flush()