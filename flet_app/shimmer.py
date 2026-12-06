from __future__ import annotations

import flet as ft

from ai_elements.shimmer import dynamic_spread


class ShimmerPanel(ft.Container):
    """Simple shimmer-like status indicator (non-animated fallback)."""

    def __init__(self, text: str = "Loading...", spread: float = 2.0, **kwargs):
        super().__init__(padding=10, border_radius=8, bgcolor=ft.Colors.with_opacity(0.04, ft.Colors.ON_SURFACE), **kwargs)
        self.text = text
        self.spread = spread
        self._label = ft.Text("", size=12, italic=True)
        self.content = ft.Row(spacing=8, controls=[ft.ProgressRing(width=14, height=14, stroke_width=2), self._label])
        self.refresh()

    def refresh(self) -> None:
        width = dynamic_spread(self.text, self.spread)
        self._label.value = f"{self.text} ({width:.0f}px spread)"
        if self.page:
            self.update()

    def set_text(self, text: str) -> None:
        self.text = text
        self.refresh()
