from __future__ import annotations

import flet as ft

from ai_elements.model_selector import provider_logo_url


class ModelSelectorPanel(ft.Container):
    """Flet renderer for model/provider selection display."""

    def __init__(self, provider: str, model: str, on_next=None, **kwargs):
        super().__init__(padding=10, border_radius=8, border=ft.border.all(1, ft.Colors.OUTLINE_VARIANT), **kwargs)
        self.provider = provider
        self.model = model
        self.on_next = on_next
        self._provider = ft.Text(provider, size=11, color=ft.Colors.OUTLINE)
        self._model = ft.Text(model, size=13, weight=ft.FontWeight.W_600)
        self._logo = ft.Image(src=provider_logo_url(provider), width=20, height=20, fit=ft.ImageFit.CONTAIN)
        self.content = ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            controls=[
                ft.Row(spacing=10, controls=[self._logo, ft.Column(spacing=2, controls=[self._model, self._provider])]),
                ft.IconButton(icon=ft.Icons.SWAP_HORIZ, tooltip="Next model", on_click=lambda _: self.on_next() if self.on_next else None),
            ],
        )

    def set_model(self, provider: str, model: str) -> None:
        self.provider = provider
        self.model = model
        self._provider.value = provider
        self._model.value = model
        self._logo.src = provider_logo_url(provider)
        if self.page:
            self.update()
