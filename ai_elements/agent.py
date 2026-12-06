from __future__ import annotations
from typing import Any, Optional


def derive_tool_schema(tool: dict[str, Any]) -> Optional[dict[str, Any]]:
    """`('jsonSchema' in tool && tool.jsonSchema) ? tool.jsonSchema : tool.inputSchema`"""
    js = tool.get("jsonSchema")
    if js:
        return js
    return tool.get("inputSchema")
