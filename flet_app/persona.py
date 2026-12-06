from __future__ import annotations

import flet as ft

from ai_elements.persona import PERSONA_SOURCES, PersonaState, state_to_inputs


class PersonaPanel(ft.Container):
    """Flet renderer for persona variant/state."""

    def __init__(self, variant: str = "halo", state: PersonaState = "idle", **kwargs):
        super().__init__(padding=12, border_radius=8, border=ft.border.all(1, ft.Colors.OUTLINE_VARIANT), **kwargs)
        self.variant = variant if variant in PERSONA_SOURCES else "halo"
        self.state: PersonaState = state
        self._title = ft.Text("", size=13, weight=ft.FontWeight.W_600)
        self._subtitle = ft.Text("", size=11, color=ft.Colors.OUTLINE)
        self._chips = ft.Row(wrap=True, spacing=6, run_spacing=6)
        self.content = ft.Column(spacing=8, controls=[self._title, self._subtitle, self._chips])
        self.refresh()

    def refresh(self) -> None:
        source = PERSONA_SOURCES[self.variant]
        inputs = state_to_inputs(self.state)
        self._title.value = f"Persona: {self.variant}"
        self._subtitle.value = f"state={self.state} · dynamic_color={source.dynamic_color} · model={source.has_model}"
        self._chips.controls = [
            ft.Container(
                padding=ft.padding.symmetric(horizontal=8, vertical=4),
                border_radius=999,
                bgcolor=ft.Colors.with_opacity(0.12, ft.Colors.BLUE if active else ft.Colors.ON_SURFACE),
                content=ft.Text(f"{name}:{'on' if active else 'off'}", size=10),
            )
            for name, active in inputs.items()
        ]
        if self.page:
            self.update()

    def set_state(self, *, variant: str | None = None, state: PersonaState | None = None) -> None:
        if variant and variant in PERSONA_SOURCES:
            self.variant = variant
        if state:
            self.state = state
        self.refresh()
