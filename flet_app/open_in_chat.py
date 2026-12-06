from __future__ import annotations

import flet as ft

from ai_elements.open_in_chat import PROVIDER_ORDER, build_url


class OpenInChatPanel(ft.Column):
    """Renders provider links for a prompt."""

    def __init__(self, query: str = "", providers: list[str] | None = None, **kwargs):
        super().__init__(spacing=6, **kwargs)
        self.query = query
        self.providers = providers or list(PROVIDER_ORDER[:5])
        self._buttons = ft.Row(wrap=True, spacing=8, run_spacing=8)
        self.controls = [ft.Text("Open in chat", size=13, weight=ft.FontWeight.W_600), self._buttons]
        self.refresh()

    def refresh(self) -> None:
        self._buttons.controls = [
            ft.OutlinedButton(p, on_click=lambda e, p=p: self._open(p)) for p in self.providers
        ]
        if self.page:
            self.update()

    def _open(self, provider: str):
        if self.page:
            self.page.launch_url(build_url(provider, self.query))

    def set_query(self, query: str) -> None:
        self.query = query
