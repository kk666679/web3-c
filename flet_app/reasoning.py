from __future__ import annotations
import flet as ft

from ai_elements.reasoning import ReasoningState


class Reasoning(ft.ExpansionTile):
    """Flet mirror of <Reasoning> — drives ReasoningState and re-renders on change."""

    def __init__(self, state: ReasoningState, content: str = "", **kwargs):
        super().__init__(**kwargs)
        self.state = state
        self._content_md = ft.Markdown(content, selectable=True)
        self.controls = [ft.Container(self._content_md, padding=ft.padding.only(top=8))]
        self.tile_padding = ft.padding.symmetric(horizontal=4, vertical=4)
        self.initially_expanded = state.is_open
        self.expand_icon = ft.Icons.KEYBOARD_ARROW_DOWN
        self.collapsed_icon = ft.Icons.KEYBOARD_ARROW_DOWN

        state.on_open_change = self._on_open_change  # subscribe
        self._refresh_title()

    def _on_open_change(self, open_: bool) -> None:
        self.initially_expanded = open_
        try:
            self.update()
        except Exception:
            pass

    def _refresh_title(self) -> None:
        self.title = ft.Row(
            spacing=8,
            controls=[
                ft.Icon(ft.Icons.PSYCHOLOGY, size=16, color=ft.Colors.OUTLINE),
                ft.Text(self.state.thinking_message(), size=13, color=ft.Colors.OUTLINE),
            ],
        )

    def set_streaming(self, is_streaming: bool) -> None:
        self.state.update_streaming(is_streaming)
        self._refresh_title()
        self.update()

    def set_content(self, content: str) -> None:
        self._content_md.value = content
        self.update()
