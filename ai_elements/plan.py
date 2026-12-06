from dataclasses import dataclass


@dataclass
class PlanState:
    is_streaming: bool = False
    is_open: bool = True

    def toggle(self) -> None:
        self.is_open = not self.is_open
