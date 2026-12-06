from __future__ import annotations
import flet as ft

from ai_elements.message import MessageBranchState


class MessageBranchSelector(ft.Row):
    """Prev / 'N of M' / Next — hides itself when only one branch exists."""

    def __init__(self, state: MessageBranchState, on_change=None, **kwargs):
        super().__init__(**kwargs)
        self.state = state
        self.on_change = on_change
        self._page = ft.Text(state.page_label, size=11, color=ft.Colors.OUTLINE)
        self._prev = ft.IconButton(icon=ft.Icons.CHEVRON_LEFT, icon_size=14,
                                   on_click=self._prev_click, disabled=not state.selector_visible)
        self._next = ft.IconButton(icon=ft.Icons.CHEVRON_RIGHT, icon_size=14,
                                   on_click=self._next_click, disabled=not state.selector_visible)
        self.controls = [self._prev, self._page, self._next]
        self.visible = state.selector_visible
        self.spacing = 4

    def set_total(self, total: int) -> None:
        self.state.set_total(total)
        self.visible = self.state.selector_visible
        self._prev.disabled = not self.state.selector_visible
        self._next.disabled = not self.state.selector_visible
        self._page.value = self.state.page_label
        self.update()

    def _prev_click(self, _e):
        self.state.prev()
        self._page.value = self.state.page_label
        self.update()
        if self.on_change:
            self.on_change(self.state.current)

    def _next_click(self, _e):
        self.state.next()
        self._page.value = self.state.page_label
        self.update()
        if self.on_change:
            self.on_change(self.state.current)


class MessageBranch(ft.Column):
    """Container that swaps the visible branch content on selector change."""

    def __init__(self, branches: list[ft.Control], **kwargs):
        super().__init__(**kwargs)
        self.branches = branches
        self.state = MessageBranchState(total=len(branches))
        self._selector = MessageBranchSelector(self.state, on_change=self._switch)
        self._body = ft.Container(branches[0] if branches else ft.Text(""))
        self.controls = [self._selector, self._body]

    def _switch(self, index: int) -> None:
        self._body.content = self.branches[index]
        self.update()
