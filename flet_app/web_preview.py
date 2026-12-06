from __future__ import annotations

import flet as ft

from ai_elements.web_preview import WebPreviewState


class WebPreviewPanel(ft.Column):
    """Simple Flet renderer for WebPreviewState (URL bar + log list)."""

    def __init__(self, state: WebPreviewState, logs: list[dict] | None = None, **kwargs):
        super().__init__(spacing=8, **kwargs)
        self.state = state
        self._logs = logs or []
        self._url = ft.Text(state.url, size=12, font_family="monospace", selectable=True)
        self._log_view = ft.Column(spacing=4, tight=True, scroll=ft.ScrollMode.AUTO)
        self.controls = [
            ft.Row(
                spacing=8,
                controls=[
                    ft.Icon(ft.Icons.PUBLIC, size=14, color=ft.Colors.OUTLINE),
                    ft.Container(self._url, expand=True, padding=ft.padding.symmetric(horizontal=8, vertical=6), border_radius=6, bgcolor=ft.Colors.with_opacity(0.04, ft.Colors.ON_SURFACE)),
                ],
            ),
            ft.Container(self._log_view, padding=ft.padding.all(8), border_radius=8, border=ft.border.all(1, ft.Colors.OUTLINE_VARIANT), height=140),
        ]
        self.refresh()

    def refresh(self) -> None:
        self._url.value = self.state.url
        self._log_view.controls = [
            ft.Text(f"[{l.get('ts','')}] {l.get('level','log')}: {l.get('message','')}", size=11, font_family="monospace")
            for l in self._logs[-20:]
        ] or [ft.Text("No logs", size=11, color=ft.Colors.OUTLINE)]
        if self.page:
            self.update()

    def set_logs(self, logs: list[dict]) -> None:
        self._logs = logs
        self.refresh()

    def navigate(self, url: str) -> None:
        self.state.set_url(url)
        self.refresh()
