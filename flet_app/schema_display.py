from __future__ import annotations

import flet as ft

from ai_elements.schema_display import SchemaDisplayData


class SchemaDisplayPanel(ft.Column):
    """Flet renderer for HTTP schema/request/response metadata."""

    def __init__(self, schema: SchemaDisplayData, **kwargs):
        super().__init__(spacing=8, **kwargs)
        self.schema = schema
        self._title = ft.Text("", size=13, weight=ft.FontWeight.W_600)
        self._desc = ft.Text("", size=11, color=ft.Colors.OUTLINE)
        self._params = ft.Column(spacing=4, tight=True)
        self._request = ft.Column(spacing=4, tight=True)
        self._response = ft.Column(spacing=4, tight=True)
        self.controls = [
            self._title,
            self._desc,
            ft.Text("Parameters", size=11, weight=ft.FontWeight.W_600),
            self._params,
            ft.Text("Request body", size=11, weight=ft.FontWeight.W_600),
            self._request,
            ft.Text("Response body", size=11, weight=ft.FontWeight.W_600),
            self._response,
        ]
        self.refresh()

    def _field_row(self, name: str, type_: str, required: bool = False, description: str | None = None):
        return ft.Row(
            spacing=8,
            controls=[
                ft.Text(name, size=11, font_family="monospace", width=140),
                ft.Text(type_, size=11, color=ft.Colors.OUTLINE, width=90),
                ft.Text("required" if required else "optional", size=10, color=ft.Colors.AMBER if required else ft.Colors.OUTLINE, width=70),
                ft.Text(description or "", size=11, color=ft.Colors.OUTLINE, expand=True),
            ],
        )

    def refresh(self) -> None:
        s = self.schema
        self._title.value = f"{s.method} {s.path}"
        self._desc.value = s.description or ""
        self._params.controls = [self._field_row(p.name, p.type, p.required, p.description) for p in s.parameters] or [ft.Text("None", size=11, color=ft.Colors.OUTLINE)]
        self._request.controls = [self._field_row(p.name, p.type, p.required, p.description) for p in s.request_body] or [ft.Text("None", size=11, color=ft.Colors.OUTLINE)]
        self._response.controls = [self._field_row(p.name, p.type, p.required, p.description) for p in s.response_body] or [ft.Text("None", size=11, color=ft.Colors.OUTLINE)]
        if self.page:
            self.update()
