"""Run Web3Coders MCP server over stdio.

Usage:
    python -m mcp_server
"""

from __future__ import annotations

from mcp_server.server import mcp


def main() -> None:
    # FastMCP provides stdio runner; fall back to run() which selects stdio by default in CLI contexts.
    run = getattr(mcp, "run", None)
    if callable(run):
        run()
    else:
        raise SystemExit("FastMCP run() is unavailable; use mcp_server.asgi:app with uvicorn")


if __name__ == "__main__":
    main()
