from __future__ import annotations
import flet as ft

from ai_elements.file_tree import FileTreeState


class FileTree(ft.Column):
    """Flet mirror of <FileTree>. Nests FileTreeFolder / FileTreeFile."""

    def __init__(self, state: FileTreeState, children: list[ft.Control] | None = None, **kwargs):
        super().__init__(**kwargs)
        self.state = state
        self.controls = children or []
        self.spacing = 0
        self.tight = True


class FileTreeFolder(ft.ExpansionTile):
    def __init__(
        self,
        path: str,
        name: str,
        state: FileTreeState,
        children: list[ft.Control] | None = None,
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.path = path
        self.state = state
        self.controls = children or []
        self.initially_expanded = state.is_expanded(path)
        self.tile_padding = ft.padding.symmetric(horizontal=8, vertical=2)
        self.controls_padding = ft.padding.only(left=16)
        self.expand_icon = ft.Icons.CHEVRON_RIGHT
        self.collapsed_icon = ft.Icons.CHEVRON_RIGHT
        self.title = ft.Row(
            spacing=6,
            controls=[
                ft.Icon(ft.Icons.FOLDER, size=16, color=ft.Colors.BLUE_400),
                ft.Text(name, size=13, overflow=ft.TextOverflow.ELLIPSIS),
            ],
        )
        self.on_change = self._on_change

    def _on_change(self, e):
        self.state.toggle(self.path)


class FileTreeFile(ft.Container):
    def __init__(
        self,
        path: str,
        name: str,
        state: FileTreeState,
        *,
        icon=ft.Icons.INSERT_DRIVE_FILE,
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.path = path
        self.state = state
        self.padding = ft.padding.symmetric(horizontal=8, vertical=4)
        self.border_radius = 4
        self.content = ft.Row(
            spacing=6,
            controls=[
                ft.Container(width=16),
                ft.Icon(icon, size=16, color=ft.Colors.OUTLINE),
                ft.Text(name, size=13, overflow=ft.TextOverflow.ELLIPSIS),
            ],
        )
        self.on_click = self._on_click
        self._apply_selection()

    def _on_click(self, e):
        self.state.select(self.path)
        self._apply_selection()
        self.update()

    def _apply_selection(self):
        self.bgcolor = (
            ft.Colors.with_opacity(0.08, ft.Colors.ON_SURFACE)
            if self.state.is_selected(self.path)
            else None,
        )
