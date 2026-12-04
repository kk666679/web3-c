"""ASGI export for running the Web3Coders MCP server directly.

Run:
    uvicorn mcp_server.asgi:app --host 0.0.0.0 --port 8001
"""

from mcp_server.server import mcp_app as app

__all__ = ["app"]
