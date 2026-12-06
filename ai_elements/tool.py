from __future__ import annotations
from typing import Literal, Optional, Union

ToolState = Literal[
    "approval-requested",
    "approval-responded",
    "input-available",
    "input-streaming",
    "output-available",
    "output-denied",
    "output-error",
]

STATUS_LABELS: dict[ToolState, str] = {
    "approval-requested": "Awaiting Approval",
    "approval-responded":  "Responded",
    "input-available":     "Running",
    "input-streaming":     "Pending",
    "output-available":    "Completed",
    "output-denied":       "Denied",
    "output-error":        "Error",
}

# Flet icon names — swap for whichever icon set your renderer uses.
STATUS_ICONS: dict[ToolState, str] = {
    "approval-requested": "schedule",
    "approval-responded":  "check_circle",
    "input-available":     "hourglass_empty",
    "input-streaming":     "radio_button_unchecked",
    "output-available":    "check_circle",
    "output-denied":       "cancel",
    "output-error":        "error",
}

STATUS_COLORS: dict[ToolState, str] = {
    "approval-requested": "yellow",
    "approval-responded":  "blue",
    "input-available":     "onSurface",
    "input-streaming":     "onSurface",
    "output-available":    "green",
    "output-denied":       "orange",
    "output-error":        "red",
}


def derive_tool_name(tool_type: str, tool_name: Optional[str] = None) -> str:
    """Mirror of the JS: `dynamic-tool` -> toolName, else `tool-<x>` -> `<x>`."""
    if tool_type == "dynamic-tool":
        return tool_name or ""
    parts = tool_type.split("-")
    return "-".join(parts[1:]) if len(parts) > 1 else tool_type
