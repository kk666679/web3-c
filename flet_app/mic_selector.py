from __future__ import annotations

import flet as ft

from ai_elements.mic_selector import MicSelectorState, format_mic_label


class MicSelectorPanel(ft.Column):
    """Flet selector for microphone devices from MicSelectorState."""

    def __init__(self, state: MicSelectorState, on_select=None, **kwargs):
        super().__init__(spacing=8, **kwargs)
        self.state = state
        self.on_select = on_select
        self._dropdown = ft.Dropdown(label="Microphone", width=420, on_change=self._changed)
        self._status = ft.Text("", size=11, color=ft.Colors.OUTLINE)
        self.controls = [self._dropdown, self._status]
        self.refresh()

    def refresh(self) -> None:
        self._dropdown.options = [
            ft.dropdown.Option(key=d.device_id, text=format_mic_label(d.label)) for d in self.state.devices
        ]
        self._dropdown.value = self.state.value
        self._status.value = self.state.error or ("Loading..." if self.state.loading else self.state.display_value())
        if self.page:
            self.update()

    def _changed(self, e):
        value = e.control.value
        if value:
            self.state.select(value)
            if self.on_select:
                self.on_select(value)
        self.refresh()
