from __future__ import annotations

import flet as ft

from ai_elements.attachments import AttachmentData, get_attachment_label, get_media_category


class AttachmentsPanel(ft.Column):
    """Flet renderer for attachment chips/list."""

    def __init__(self, attachments: list[AttachmentData] | None = None, **kwargs):
        super().__init__(spacing=6, **kwargs)
        self.attachments = attachments or []
        self._list = ft.Column(spacing=4, tight=True)
        self.controls = [ft.Text("Attachments", size=13, weight=ft.FontWeight.W_600), self._list]
        self.refresh()

    def refresh(self) -> None:
        self._list.controls = [
            ft.Container(
                padding=ft.padding.symmetric(horizontal=8, vertical=6),
                border_radius=6,
                bgcolor=ft.Colors.with_opacity(0.04, ft.Colors.ON_SURFACE),
                content=ft.Row(
                    spacing=8,
                    controls=[
                        ft.Icon(ft.Icons.ATTACH_FILE, size=14, color=ft.Colors.OUTLINE),
                        ft.Text(get_attachment_label(a), size=12, expand=True),
                        ft.Text(get_media_category(a), size=10, color=ft.Colors.OUTLINE),
                    ],
                ),
            )
            for a in self.attachments
        ] or [ft.Text("No attachments", size=12, color=ft.Colors.OUTLINE)]
        if self.page:
            self.update()

    def set_attachments(self, attachments: list[AttachmentData]) -> None:
        self.attachments = attachments
        self.refresh()
