from __future__ import annotations
import flet as ft

from ai_elements.commit import STATUS_COLORS as COMMIT_STATUS_COLORS, STATUS_LABELS as COMMIT_STATUS_LABELS, CommitData


class Commit(ft.ExpansionTile):
    def __init__(self, data: CommitData, **kwargs):
        super().__init__(**kwargs)
        self.data = data
        self.initially_expanded = False
        self.expand_icon = ft.Icons.KEYBOARD_ARROW_DOWN
        self.collapsed_icon = ft.Icons.KEYBOARD_ARROW_DOWN
        self.tile_padding = ft.padding.all(10)
        self.title = ft.Row(
            spacing=10,
            controls=[
                ft.CircleAvatar(
                    radius=14,
                    content=ft.Text(data.author_initials, size=11),
                ),
                ft.Column(
                    spacing=2,
                    expand=True,
                    controls=[
                        ft.Row(spacing=6, controls=[
                            ft.Icon(ft.Icons.COMMIT, size=12, color=ft.Colors.OUTLINE),
                            ft.Text(data.hash[:7], font_family="monospace", size=11,
                                    color=ft.Colors.OUTLINE),
                            ft.Text(data.message, size=13, weight=ft.FontWeight.W_500,
                                    overflow=ft.TextOverflow.ELLIPSIS, expand=True),
                        ]),
                        ft.Text(data.relative_time(), size=11, color=ft.Colors.OUTLINE),
                    ],
                ),
            ],
        )
        self.controls = [ft.Container(self._files_column(), padding=ft.padding.only(top=8))]

    def _files_column(self) -> ft.Column:
        rows: list[ft.Control] = []
        for f in self.data.files:
            color = getattr(ft.Colors, COMMIT_STATUS_COLORS[f.status].upper(), ft.Colors.ON_SURFACE)
            stats: list[ft.Control] = []
            if f.additions > 0:
                stats.append(ft.Text(f"+{f.additions}", size=11, color=ft.Colors.GREEN))
            if f.deletions > 0:
                stats.append(ft.Text(f"-{f.deletions}", size=11, color=ft.Colors.RED))
            rows.append(
                ft.Container(
                    padding=ft.padding.symmetric(horizontal=8, vertical=4),
                    border_radius=4,
                    content=ft.Row(
                        spacing=8,
                        controls=[
                            ft.Text(COMMIT_STATUS_LABELS[f.status], size=11,
                                    weight=ft.FontWeight.BOLD, color=color,
                                    width=12),
                            ft.Icon(ft.Icons.INSERT_DRIVE_FILE, size=12, color=ft.Colors.OUTLINE),
                            ft.Text(f.path, font_family="monospace", size=11,
                                    overflow=ft.TextOverflow.ELLIPSIS, expand=True),
                            *stats,
                        ],
                    ),
                )
            )
        return ft.Column(rows, spacing=2, tight=True)
