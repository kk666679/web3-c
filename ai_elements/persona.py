from __future__ import annotations
from dataclasses import dataclass
from typing import Literal

PersonaState = Literal["idle", "listening", "thinking", "speaking", "asleep"]

STATE_MACHINE = "default"


@dataclass(frozen=True)
class PersonaSource:
    source: str
    dynamic_color: bool = True
    has_model: bool = True


PERSONA_SOURCES: dict[str, PersonaSource] = {
    "command":  PersonaSource("https://ejiidnob33g9ap1r.public.blob.vercel-storage.com/command-2.0.riv",  True,  True),
    "glint":    PersonaSource("https://ejiidnob33g9ap1r.public.blob.vercel-storage.com/glint-2.0.riv",    True,  True),
    "halo":     PersonaSource("https://ejiidnob33g9ap1r.public.blob.vercel-storage.com/halo-2.0.riv",     True,  True),
    "mana":     PersonaSource("https://ejiidnob33g9ap1r.public.blob.vercel-storage.com/mana-2.0.riv",     False, True),
    "obsidian": PersonaSource("https://ejiidnob33g9ap1r.public.blob.vercel-storage.com/obsidian-2.0.riv", True,  True),
    "opal":     PersonaSource("https://ejiidnob33g9ap1r.public.blob.vercel-storage.com/orb-1.2.riv",      False, False),
}


def state_to_inputs(state: PersonaState) -> dict[str, bool]:
    """The four Rive state-machine inputs driven by `state`."""
    return {
        "listening": state == "listening",
        "thinking":  state == "thinking",
        "speaking":  state == "speaking",
        "asleep":    state == "asleep",
    }


def dynamic_color_for(variant: str, theme: Literal["light", "dark"]) -> tuple[int, int, int]:
    """Port of the `theme === 'dark' ? [255,255,255] : [0,0,0]` viewModelColor set."""
    if not PERSONA_SOURCES[variant].dynamic_color:
        return (0, 0, 0)  # ignored by caller when dynamic_color=False
    return (255, 255, 255) if theme == "dark" else (0, 0, 0)
