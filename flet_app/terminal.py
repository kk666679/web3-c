from __future__ import annotations

import flet as ft

from ai_elements.terminal import TerminalState


class TerminalPanel(ft.Column):
    """Renders TerminalState with clear/copy-like controls."""

    def __init__(self, state: TerminalState, **kwargs):
        super().__init__(spacing=8, **kwargs)
        self.state = state
        self._output = ft.Text(value=state.output, selectable=True, font_family="monospace", size=11)
        self._status = ft.Text("idle", size=10, color=ft.Colors.OUTLINE)
        self.controls = [
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Row(spacing=8, controls=[ft.Icon(ft.Icons.TERMINAL, size=14), ft.Text("Terminal", size=13, weight=ft.FontWeight.W_600)]),
                    ft.Row(spacing=4, controls=[
                        self._status,
                        ft.IconButton(icon=ft.Icons.DELETE_OUTLINE, icon_size=16, tooltip="Clear", on_click=self._clear),
                    ]),
                ],
            ),
            ft.Container(
                padding=ft.padding.all(10),
                border_radius=8,
                bgcolor=ft.Colors.with_opacity(0.04, ft.Colors.ON_SURFACE),
                content=self._output,
            ),
        ]
        self.state.on_change = self.refresh
        self.refresh()

    def refresh(self) -> None:
        self._output.value = self.state.output or ""
        self._status.value = "streaming" if self.state.is_streaming else "idle"
        if self.page:
            self.update()

    def _clear(self, _):
        self.state.clear()
        self.refresh()
