from __future__ import annotations

import flet as ft

from ai_elements.stack_trace import ParsedStackTrace, format_frame


class StackTracePanel(ft.Column):
    """Flet renderer for a parsed stack trace."""

    def __init__(self, trace: ParsedStackTrace, show_internal: bool = False, **kwargs):
        super().__init__(spacing=6, **kwargs)
        self.trace = trace
        self.show_internal = show_internal
        self._frames = ft.Column(spacing=2, tight=True)
        self.controls = [
            ft.Text(f"{trace.error_type or 'Error'}: {trace.error_message}", color=ft.Colors.ERROR, size=12, weight=ft.FontWeight.W_600),
            self._frames,
            ft.TextButton("Toggle internal frames", on_click=self._toggle),
        ]
        self.refresh()

    def refresh(self) -> None:
        frames = self.trace.frames if self.show_internal else [f for f in self.trace.frames if not f.is_internal]
        self._frames.controls = [
            ft.Text(format_frame(f), size=11, font_family="monospace", color=ft.Colors.OUTLINE if f.is_internal else ft.Colors.ON_SURFACE)
            for f in frames
        ] or [ft.Text("No frames", size=11, color=ft.Colors.OUTLINE)]
        if self.page:
            self.update()

    def _toggle(self, _):
        self.show_internal = not self.show_internal
        self.refresh()
