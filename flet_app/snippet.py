from __future__ import annotations

import flet as ft

from ai_elements.snippet import SnippetState


class SnippetPanel(ft.Row):
    """Flet snippet renderer with copy action."""

    def __init__(self, state: SnippetState, on_copy: callable | None = None, **kwargs):
        super().__init__(spacing=8, **kwargs)
        self.state = state
        self.on_copy = on_copy
        self._code = ft.Text(self.state.display_text(), size=12, font_family="monospace", selectable=True, expand=True)
        self.controls = [
            ft.Container(
                expand=True,
                padding=ft.padding.symmetric(horizontal=10, vertical=8),
                border_radius=8,
                border=ft.border.all(1, ft.Colors.OUTLINE_VARIANT),
                content=self._code,
            ),
            ft.IconButton(icon=ft.Icons.COPY, icon_size=16, tooltip="Copy", on_click=self._copy),
        ]

    def refresh(self) -> None:
        self._code.value = self.state.display_text()
        if self.page:
            self.update()

    def _copy(self, _):
        value = self.state.copy_text()
        if self.on_copy:
            self.on_copy(value)
        if self.page:
            self.page.set_clipboard(value)
