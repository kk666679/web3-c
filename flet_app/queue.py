from __future__ import annotations

import flet as ft

from ai_elements.queue import QueueState, QueueTodo


class QueuePanel(ft.Column):
    """Renders QueueState (messages + todos) as an interactive Flet panel."""

    def __init__(self, state: QueueState, **kwargs):
        super().__init__(spacing=8, **kwargs)
        self.state = state
        self._messages = ft.Column(spacing=4, tight=True)
        self._todos = ft.Column(spacing=4, tight=True)
        self._summary = ft.Text("", size=11, color=ft.Colors.OUTLINE)
        self.controls = [
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Text("Queue", size=13, weight=ft.FontWeight.W_600),
                    self._summary,
                ],
            ),
            self._messages,
            ft.Text("Todos", size=11, color=ft.Colors.OUTLINE),
            self._todos,
        ]
        self.refresh()

    def refresh(self) -> None:
        self._summary.value = f"{len(self.state.messages)} queued"
        self._messages.controls = [
            ft.Container(
                padding=ft.padding.symmetric(horizontal=8, vertical=6),
                border_radius=6,
                bgcolor=ft.Colors.with_opacity(0.04, ft.Colors.ON_SURFACE),
                content=ft.Text("".join((p.text or "") for p in m.parts if p.type == "text") or "(empty)", size=12),
            )
            for m in self.state.messages
        ] or [ft.Text("No queued messages", size=12, color=ft.Colors.OUTLINE)]
        self._todos.controls = [self._todo_row(t, i) for i, t in enumerate(self.state.todos)]
        if self.page:
            self.update()

    def _todo_row(self, todo: QueueTodo, index: int) -> ft.Row:
        icon = {
            "completed": ft.Icons.CHECK_CIRCLE,
            "in_progress": ft.Icons.RADIO_BUTTON_CHECKED,
            "pending": ft.Icons.RADIO_BUTTON_UNCHECKED,
        }.get(todo.status, ft.Icons.RADIO_BUTTON_UNCHECKED)
        color = {
            "completed": ft.Colors.GREEN,
            "in_progress": ft.Colors.AMBER,
            "pending": ft.Colors.OUTLINE,
        }.get(todo.status, ft.Colors.OUTLINE)

        def _cycle(_):
            order = ["pending", "in_progress", "completed"]
            todo.status = order[(order.index(todo.status) + 1) % len(order)] if todo.status in order else "pending"
            self.refresh()

        return ft.Row(
            spacing=8,
            controls=[
                ft.IconButton(icon=icon, icon_color=color, icon_size=16, on_click=_cycle, tooltip="Cycle status"),
                ft.Text(todo.title, size=12, expand=True),
                ft.Text(todo.status, size=10, color=color),
            ],
        )
