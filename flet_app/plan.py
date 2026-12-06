from __future__ import annotations

import flet as ft

from ai_elements.plan import PlanState


class PlanPanel(ft.Container):
    """Simple interactive plan panel bound to PlanState."""

    def __init__(self, state: PlanState, title: str = "Plan", body: str = "", **kwargs):
        super().__init__(**kwargs)
        self.state = state
        self._title = ft.Text(title, size=13, weight=ft.FontWeight.W_600)
        self._body = ft.Text(body, size=12)
        self._meta = ft.Text("", size=10, color=ft.Colors.OUTLINE)
        self.padding = ft.padding.all(10)
        self.border_radius = 8
        self.border = ft.border.all(1, ft.Colors.OUTLINE_VARIANT)
        self.content = ft.Column(
            spacing=8,
            controls=[
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        self._title,
                        ft.IconButton(icon=ft.Icons.EXPAND_MORE, icon_size=16, on_click=self._toggle, tooltip="Toggle plan"),
                    ],
                ),
                self._meta,
                self._body,
            ],
        )
        self.refresh()

    def refresh(self) -> None:
        self._meta.value = f"{'streaming' if self.state.is_streaming else 'ready'} · {'open' if self.state.is_open else 'closed'}"
        self._body.visible = self.state.is_open
        if self.page:
            self.update()

    def _toggle(self, _):
        self.state.toggle()
        self.refresh()

    def set_body(self, text: str) -> None:
        self._body.value = text
        self.refresh()
