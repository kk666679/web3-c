from __future__ import annotations

import flet as ft

from ai_elements.environment_variables import EnvVarsState, display_value


class EnvironmentVariablesPanel(ft.Column):
    """Flet renderer for environment variable display with masking toggle."""

    def __init__(self, state: EnvVarsState, values: dict[str, str] | None = None, **kwargs):
        super().__init__(spacing=8, **kwargs)
        self.state = state
        self.values = values or {}
        self._rows = ft.Column(spacing=4, tight=True)
        self.controls = [
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Text("Environment variables", size=13, weight=ft.FontWeight.W_600),
                    ft.TextButton("Show/Hide", on_click=self._toggle),
                ],
            ),
            self._rows,
        ]
        self.refresh()

    def refresh(self) -> None:
        show = self.state.values_visible
        self._rows.controls = [
            ft.Row(
                controls=[
                    ft.Text(k, size=11, font_family="monospace", width=180),
                    ft.Text(display_value(v, show=show), size=11, font_family="monospace", selectable=True, expand=True),
                ]
            )
            for k, v in self.values.items()
        ] or [ft.Text("No variables", size=12, color=ft.Colors.OUTLINE)]
        if self.page:
            self.update()

    def _toggle(self, _):
        self.state.set_show_values(not self.state.values_visible)
        self.refresh()
