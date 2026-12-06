from __future__ import annotations

import json

import flet as ft

from ai_elements.agent import derive_tool_schema


class AgentPanel(ft.Column):
    """Flet renderer for agent/tool schema summary."""

    def __init__(self, tool: dict | None = None, **kwargs):
        super().__init__(spacing=8, **kwargs)
        self.tool = tool or {}
        self._title = ft.Text("Agent", size=13, weight=ft.FontWeight.W_600)
        self._body = ft.Markdown("", selectable=True)
        self.controls = [self._title, ft.Container(self._body, padding=10, border_radius=8, bgcolor=ft.Colors.with_opacity(0.04, ft.Colors.ON_SURFACE))]
        self.refresh()

    def refresh(self) -> None:
        schema = derive_tool_schema(self.tool) or {}
        payload = {"tool": self.tool.get("name") or self.tool.get("tool") or "unknown", "schema": schema}
        self._body.value = f"```json\n{json.dumps(payload, indent=2)}\n```"
        if self.page:
            self.update()

    def set_tool(self, tool: dict) -> None:
        self.tool = tool
        self.refresh()
