from __future__ import annotations

import flet as ft

from ai_elements.context import ContextState


class ContextPanel(ft.Container):
    """Flet renderer for ContextState (token usage/cost summary)."""

    def __init__(self, state: ContextState, **kwargs):
        super().__init__(padding=12, border_radius=8, border=ft.border.all(1, ft.Colors.OUTLINE_VARIANT), **kwargs)
        self.state = state
        self._summary = ft.Text("", size=12)
        self._bar = ft.ProgressBar(value=0, height=8, border_radius=999)
        self._details = ft.Text("", size=11, color=ft.Colors.OUTLINE)
        self.content = ft.Column(spacing=8, controls=[self._summary, self._bar, self._details])
        self.refresh()

    def refresh(self) -> None:
        used = self.state.used_tokens
        total = self.state.max_tokens or 0
        pct = (used / total * 100) if total else 0.0
        self._summary.value = f"{self.state.used_compact} / {self.state.total_compact} tokens ({self.state.used_percent})"
        self._bar.value = max(0.0, min(1.0, used / total)) if total else 0.0
        self._details.value = f"Cost: {self.state.cost_total()}"
        if self.page:
            self.update()
