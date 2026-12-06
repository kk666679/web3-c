from __future__ import annotations
import flet as ft

from ai_elements.chain_of_thought import ChainOfThoughtState, StepStatus


STEP_COLORS: dict[StepStatus, str] = {
    "active":   "onSurface",
    "complete": "onSurfaceVariant",
    "pending":  "outlineVariant",
}


class ChainOfThought(ft.ExpansionTile):
    def __init__(self, state: ChainOfThoughtState, *, header: str = "Chain of Thought", **kwargs):
        super().__init__(**kwargs)
        self.state = state
        self.initially_expanded = state.is_open
        self.expand_icon = ft.Icons.KEYBOARD_ARROW_DOWN
        self.collapsed_icon = ft.Icons.KEYBOARD_ARROW_DOWN
        self.tile_padding = ft.padding.symmetric(horizontal=4, vertical=4)
        self.title = ft.Row(
            spacing=8,
            controls=[
                ft.Icon(ft.Icons.PSYCHOLOGY, size=16, color=ft.Colors.ON_SURFACE_VARIANT),
                ft.Text(header, size=13, expand=True),
            ],
        )
        self._body = ft.Column(spacing=8, tight=True)
        self.controls = [ft.Container(self._body, padding=ft.padding.only(left=8, top=4))]
        self.on_change = self._on_change

    def _on_change(self, _e):
        self.state.set_open(self.initially_expanded)

    def add_step(
        self,
        label: str,
        *,
        description: str | None = None,
        status: StepStatus = "complete",
        icon: str = "circle",
    ) -> ft.Row:
        color = getattr(ft.Colors, STEP_COLORS[status].upper(), ft.Colors.ON_SURFACE)
        inner: list[ft.Control] = [ft.Text(label, size=13, color=color)]
        if description:
            inner.append(ft.Text(description, size=11, color=ft.Colors.OUTLINE))
        row = ft.Row(
            spacing=8,
            vertical_alignment=ft.CrossAxisAlignment.START,
            controls=[
                ft.Container(
                    width=16,
                    content=ft.Icon(icon, size=14, color=color),
                ),
                ft.Column(inner, spacing=2, expand=True),
            ],
        )
        self._body.controls.append(row)
        return row
