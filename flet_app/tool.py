from __future__ import annotations
import json
import flet as ft

from ai_elements.tool import STATUS_COLORS, STATUS_ICONS, STATUS_LABELS, ToolState, derive_tool_name


class Tool(ft.ExpansionTile):
    def __init__(
        self,
        *,
        type: str,
        state: ToolState,
        input_data: object = None,
        output: object = None,
        error_text: str | None = None,
        title: str | None = None,
        tool_name: str | None = None,
        **kwargs,
    ):
        super().__init__(**kwargs)
        self._state = state
        self.tile_padding = ft.padding.symmetric(horizontal=8, vertical=6)
        self.expand_icon = ft.Icons.KEYBOARD_ARROW_DOWN
        self.collapsed_icon = ft.Icons.KEYBOARD_ARROW_DOWN
        self.title = ft.Row(
            spacing=8,
            controls=[
                ft.Icon(ft.Icons.BUILD, size=16, color=ft.Colors.OUTLINE),
                ft.Text(title or derive_tool_name(type, tool_name), size=13),
                self._badge(state),
            ],
        )

        body: list[ft.Control] = []
        if input_data is not None:
            body.append(ft.Text("PARAMETERS", size=11, weight=ft.FontWeight.BOLD,
                                color=ft.Colors.OUTLINE))
            body.append(self._code(json.dumps(input_data, indent=2)))
        if output is not None or error_text:
            body.append(ft.Text("ERROR" if error_text else "RESULT",
                                size=11, weight=ft.FontWeight.BOLD,
                                color=ft.Colors.OUTLINE))
            if error_text:
                body.append(ft.Text(error_text, color=ft.Colors.ERROR, size=12))
            elif isinstance(output, (dict, list)):
                body.append(self._code(json.dumps(output, indent=2)))
            else:
                body.append(self._code(str(output)))
        self.controls = [ft.Container(ft.Column(body, spacing=8), padding=ft.padding.all(8))]

    def _badge(self, state: ToolState) -> ft.Container:
        color_name = STATUS_COLORS[state]
        color = getattr(ft.Colors, color_name.upper(), ft.Colors.ON_SURFACE) \
            if color_name not in ("onSurface",) else ft.Colors.ON_SURFACE
        return ft.Container(
            padding=ft.padding.symmetric(horizontal=8, vertical=2),
            border_radius=999,
            bgcolor=ft.Colors.with_opacity(0.1, color),
            content=ft.Row(
                spacing=4,
                controls=[
                    ft.Icon(STATUS_ICONS[state], size=12, color=color),
                    ft.Text(STATUS_LABELS[state], size=11, color=color),
                ],
            ),
        )

    def _code(self, text: str) -> ft.Container:
        return ft.Container(
            padding=ft.padding.all(8),
            border_radius=6,
            bgcolor=ft.Colors.with_opacity(0.04, ft.Colors.ON_SURFACE),
            content=ft.Markdown(f"```json\n{text}\n```", selectable=True),
        )
