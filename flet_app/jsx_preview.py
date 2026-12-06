from __future__ import annotations

import flet as ft

from ai_elements.jsx_preview import JSXPreviewState, complete_jsx_tag


class JsxPreviewPanel(ft.Column):
    """Renders JSX source/completed preview state (textual fallback)."""

    def __init__(self, source: str = "", state: JSXPreviewState | None = None, **kwargs):
        super().__init__(spacing=8, **kwargs)
        self.source = source
        self.state = state or JSXPreviewState()
        self._status = ft.Text("", size=10, color=ft.Colors.OUTLINE)
        self._code = ft.Markdown("", selectable=True, extension_set=ft.MarkdownExtensionSet.GITHUB_WEB)
        self.controls = [self._status, ft.Container(self._code, padding=10, border_radius=8, bgcolor=ft.Colors.with_opacity(0.04, ft.Colors.ON_SURFACE))]
        self.refresh()

    def refresh(self) -> None:
        processed = self.state.processed(self.source) if self.source else complete_jsx_tag(self.source)
        self._status.value = "streaming" if self.state.is_streaming else "complete"
        self._code.value = f"```jsx\n{processed}\n```"
        if self.page:
            self.update()

    def set_source(self, source: str, *, is_streaming: bool | None = None) -> None:
        self.source = source
        if is_streaming is not None:
            self.state.is_streaming = is_streaming
        self.refresh()
