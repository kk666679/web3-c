from __future__ import annotations

import flet as ft

from ai_elements.code_block import CodeHighlighter


class CodeBlockPanel(ft.Column):
    """Simple Flet code block renderer with copy action."""

    def __init__(
        self,
        code: str,
        *,
        language: str = "text",
        highlighter: CodeHighlighter | None = None,
        on_copy=None,
        **kwargs,
    ):
        super().__init__(spacing=6, **kwargs)
        self.code = code
        self.language = language
        self.highlighter = highlighter
        self.on_copy = on_copy
        self._code = ft.Markdown("", selectable=True, extension_set=ft.MarkdownExtensionSet.GITHUB_WEB)
        self._meta = ft.Text(language, size=10, color=ft.Colors.OUTLINE)
        self.controls = [
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    self._meta,
                    ft.IconButton(icon=ft.Icons.COPY, icon_size=16, tooltip="Copy code", on_click=self._copy),
                ],
            ),
            ft.Container(
                padding=ft.padding.all(10),
                border_radius=8,
                bgcolor=ft.Colors.with_opacity(0.04, ft.Colors.ON_SURFACE),
                content=self._code,
            ),
        ]
        self.refresh()

    def refresh(self) -> None:
        lang = self.language or "text"
        # Keep rendering deterministic and lightweight; highlighter hook reserved.
        self._meta.value = lang
        self._code.value = f"```{lang}\n{self.code}\n```"
        if self.page:
            self.update()

    def set_code(self, code: str, *, language: str | None = None) -> None:
        self.code = code
        if language is not None:
            self.language = language
        self.refresh()

    def _copy(self, _):
        if self.on_copy:
            self.on_copy(self.code)
        if self.page:
            self.page.set_clipboard(self.code)
