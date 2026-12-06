from __future__ import annotations
import flet as ft


class BaseExpansionTile(ft.ExpansionTile):
    """Shared scaffold for Flet ExpansionTile UI nodes.

    Used by FileTree, Reasoning, Tool, and similar interactive tiles.
    Provides common layout, icons, and expand/collapse wiring driven by
    the backing state model (e.g. ``FileTreeState``).
    """

    def __init__(self, state, path: str, name: str, children=None, formats=None, **kwargs):
        self.state = state
        self.path = path
        self.name = name
        super().__init__(
            title=ft.Row(
                controls=[
                    ft.Icon(ft.Icons.CHEVRON_RIGHT, size=14, color=ft.Colors.BLUE_400),
                    ft.Icon(ft.Icons.FOLDER, size=16, color=ft.Colors.BLUE_400),
                    ft.Text(
                        name,
                        size=12,
                        overflow=ft.TextOverflow.ELLIPSIS,
                    ),
                ],
                spacing=6,
            ),
            controls=children or [],
            initially_expanded=state.is_expanded(path) if hasattr(state, "is_expanded") else False,
            tile_padding=ft.padding.symmetric(horizontal=0, vertical=0),
            on_change=self._on_change,
            **kwargs,
        )

    def _on_change(self, e):
        # kept for compatibility; concrete components may override
        pass

    def _refresh_title(self):
        pass
