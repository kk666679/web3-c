from __future__ import annotations

import flet as ft

from ai_elements.confirmation import (
    Approval,
    accepted_visible,
    actions_visible,
    container_visible,
    rejected_visible,
    request_visible,
)


class ConfirmationPanel(ft.Container):
    """Flet renderer for tool approval/confirmation state."""

    def __init__(
        self,
        *,
        state: str,
        approval: Approval | None = None,
        message: str = "Action requires approval.",
        on_approve=None,
        on_reject=None,
        **kwargs,
    ):
        super().__init__(padding=12, border_radius=8, border=ft.border.all(1, ft.Colors.OUTLINE_VARIANT), **kwargs)
        self.state = state
        self.approval = approval
        self.message = message
        self.on_approve = on_approve
        self.on_reject = on_reject
        self._status = ft.Text("", size=12, weight=ft.FontWeight.W_600)
        self._body = ft.Text("", size=12, color=ft.Colors.OUTLINE)
        self._actions = ft.Row(spacing=8, visible=False)
        self.content = ft.Column(spacing=8, controls=[self._status, self._body, self._actions])
        self.refresh()

    def refresh(self) -> None:
        self.visible = container_visible(self.state, self.approval) or request_visible(self.state) or self.approval is not None
        self._status.value = f"State: {self.state}"
        if request_visible(self.state):
            self._body.value = self.message
        elif accepted_visible(self.state, self.approval):
            self._body.value = f"Approved{f': {self.approval.reason}' if self.approval and self.approval.reason else ''}"
        elif rejected_visible(self.state, self.approval):
            self._body.value = f"Rejected{f': {self.approval.reason}' if self.approval and self.approval.reason else ''}"
        else:
            self._body.value = self.message
        show_actions = actions_visible(self.state)
        self._actions.visible = show_actions
        self._actions.controls = [
            ft.ElevatedButton("Approve", on_click=lambda _: self.on_approve and self.on_approve()),
            ft.OutlinedButton("Reject", on_click=lambda _: self.on_reject and self.on_reject()),
        ]
        if self.page:
            self.update()

    def set_state(self, state: str, approval: Approval | None = None) -> None:
        self.state = state
        self.approval = approval
        self.refresh()
