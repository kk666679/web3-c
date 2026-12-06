from __future__ import annotations
import flet as ft

from ai_elements.inline_citation import (
    CitationCarouselState, citation_host, citation_trigger_text,
)


class InlineCitationBadge(ft.Text):
    """The `host +N` badge; wrap in ft.Tooltip for the hover-card equivalent."""

    def __init__(self, sources: list[str], **kwargs):
        super().__init__(citation_trigger_text(sources), size=11, **kwargs)
        self.sources = sources


class InlineCitationCarousel(ft.Column):
    def __init__(self, pages: list[ft.Control], **kwargs):
        super().__init__(**kwargs)
        self.state = CitationCarouselState(total=len(pages))
        self._pages = pages
        self._index_label = ft.Text(self.state.label, size=11, color=ft.Colors.OUTLINE)
        self._body = ft.Container(pages[0] if pages else ft.Text(""))

        self.controls = [
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.IconButton(
                        icon=ft.Icons.ARROW_BACK, icon_size=14,
                        on_click=self._prev,
                    ),
                    self._index_label,
                    ft.IconButton(
                        icon=ft.Icons.ARROW_FORWARD, icon_size=14,
                        on_click=self._next,
                    ),
                ],
            ),
            self._body,
        ]

    def _refresh(self) -> None:
        self._body.content = self._pages[self.state.current] if self._pages else ft.Text("")
        self._index_label.value = self.state.label
        self.update()

    def _prev(self, _e):
        self.state.prev()
        self._refresh()

    def _next(self, _e):
        self.state.next()
        self._refresh()
