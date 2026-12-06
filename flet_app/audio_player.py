from __future__ import annotations

import flet as ft

from ai_elements.audio_player import audio_src


class AudioPlayerPanel(ft.Column):
    """Lightweight Flet audio renderer (URL/source display + open action)."""

    def __init__(self, *, src: str | None = None, media_type: str | None = None, base64: str | None = None, **kwargs):
        super().__init__(spacing=8, **kwargs)
        self.src = audio_src(src=src, media_type=media_type, base64=base64)
        self._label = ft.Text("Audio source", size=11, color=ft.Colors.OUTLINE)
        self._value = ft.Text(self.src, size=11, font_family="monospace", selectable=True, max_lines=2, overflow=ft.TextOverflow.ELLIPSIS)
        self.controls = [
            self._label,
            self._value,
            ft.Row(spacing=8, controls=[
                ft.ElevatedButton("Open audio", icon=ft.Icons.OPEN_IN_NEW, on_click=self._open),
            ]),
        ]

    def _open(self, _):
        if self.page and self.src:
            self.page.launch_url(self.src)

    def set_source(self, *, src: str | None = None, media_type: str | None = None, base64: str | None = None) -> None:
        self.src = audio_src(src=src, media_type=media_type, base64=base64)
        self._value.value = self.src
        if self.page:
            self.update()
