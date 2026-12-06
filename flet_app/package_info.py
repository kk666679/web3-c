from __future__ import annotations
import flet as ft

from ai_elements.package_info import CHANGE_TYPE_COLORS, CHANGE_TYPE_ICONS, PackageInfo


class PackageInfoCard(ft.Container):
    def __init__(self, info: PackageInfo, **kwargs):
        super().__init__(**kwargs)
        self.padding = 16
        self.border_radius = 8
        self.border = ft.border.all(1, ft.Colors.OUTLINE_VARIANT)

        header_items: list[ft.Control] = [
            ft.Icon(ft.Icons.INVENTORY_2, size=16, color=ft.Colors.OUTLINE),
            ft.Text(info.name, font_family="monospace", size=13,
                    weight=ft.FontWeight.W_500),
        ]
        if info.change_type:
            color = getattr(ft.Colors, CHANGE_TYPE_COLORS[info.change_type].upper(),
                            ft.Colors.ON_SURFACE)
            header_items.append(
                ft.Container(
                    padding=ft.padding.symmetric(horizontal=8, vertical=2),
                    border_radius=999,
                    bgcolor=ft.Colors.with_opacity(0.1, color),
                    content=ft.Row(
                        spacing=4,
                        controls=[
                            ft.Icon(CHANGE_TYPE_ICONS[info.change_type], size=12, color=color),
                            ft.Text(info.change_type, size=11, color=color),
                        ],
                    ),
                )
            )

        version_row: list[ft.Control] = []
        if info.current_version:
            version_row.append(ft.Text(info.current_version, font_family="monospace",
                                       size=12, color=ft.Colors.OUTLINE))
        if info.current_version and info.new_version:
            version_row.append(ft.Icon(ft.Icons.ARROW_FORWARD, size=12,
                                       color=ft.Colors.OUTLINE))
        if info.new_version:
            version_row.append(ft.Text(info.new_version, font_family="monospace",
                                       size=12, weight=ft.FontWeight.W_500))

        deps: list[ft.Control] = []
        if info.dependencies:
            deps.append(ft.Text("DEPENDENCIES", size=10, weight=ft.FontWeight.BOLD,
                                color=ft.Colors.OUTLINE))
            for d in info.dependencies:
                row_items: list[ft.Control] = [
                    ft.Text(d.name, font_family="monospace", size=12,
                            color=ft.Colors.ON_SURFACE_VARIANT, expand=True),
                ]
                if d.version:
                    row_items.append(ft.Text(d.version, font_family="monospace", size=11))
                deps.append(ft.Row(row_items, spacing=4))

        children: list[ft.Control] = [
            ft.Row(header_items, spacing=6, alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            ft.Row(version_row, spacing=6) if version_row else ft.Container(height=0),
        ]
        if info.description:
            children.append(ft.Text(info.description, size=12, color=ft.Colors.OUTLINE))
        if deps:
            children.append(ft.Divider(height=1))
            children.extend(deps)

        self.content = ft.Column(children, spacing=8, tight=True)
