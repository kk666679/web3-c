from __future__ import annotations
from dataclasses import dataclass, field
from typing import Callable, Optional

from ._fmt import compact, currency, percent

PERCENT_MAX = 100.0
ICON_RADIUS = 10.0
ICON_VIEWBOX = 24.0
ICON_CENTER = 12.0
ICON_STROKE_WIDTH = 2.0


@dataclass
class Usage:
    input_tokens: int = 0
    output_tokens: int = 0
    reasoning_tokens: int = 0
    cached_input_tokens: int = 0


# User supplies pricing. Return total USD or None for "unknown".
CostFn = Callable[[str, Usage], Optional[float]]


def _no_cost(_model_id: str, _usage: Usage) -> Optional[float]:
    return None


@dataclass
class ContextState:
    used_tokens: int
    max_tokens: int
    usage: Usage = field(default_factory=Usage)
    model_id: Optional[str] = None
    cost_fn: CostFn = field(default=_no_cost)

    # ---- derived -------------------------------------------------------
    @property
    def used_fraction(self) -> float:
        return self.used_tokens / self.max_tokens if self.max_tokens else 0.0

    @property
    def used_percent(self) -> str:
        return percent(self.used_fraction)

    @property
    def used_compact(self) -> str:
        return compact(self.used_tokens)

    @property
    def total_compact(self) -> str:
        return compact(self.max_tokens)

    @property
    def progress_value(self) -> float:
        return self.used_fraction * PERCENT_MAX

    # ---- icon geometry -------------------------------------------------
    @property
    def icon_circumference(self) -> float:
        import math
        return 2 * math.pi * ICON_RADIUS

    @property
    def icon_dash_offset(self) -> float:
        return self.icon_circumference * (1 - self.used_fraction)

    # ---- cost ----------------------------------------------------------
    def cost_total(self) -> str:
        c = self._cost(self.usage)
        return currency(c if c is not None else 0.0)

    def cost_input(self) -> Optional[str]:
        if not self.usage.input_tokens:
            return None
        c = self._cost(Usage(input_tokens=self.usage.input_tokens))
        return currency(c if c is not None else 0.0)

    def cost_output(self) -> Optional[str]:
        if not self.usage.output_tokens:
            return None
        c = self._cost(Usage(output_tokens=self.usage.output_tokens))
        return currency(c if c is not None else 0.0)

    def cost_reasoning(self) -> Optional[str]:
        if not self.usage.reasoning_tokens:
            return None
        c = self._cost(Usage(reasoning_tokens=self.usage.reasoning_tokens))
        return currency(c if c is not None else 0.0)

    def cost_cache(self) -> Optional[str]:
        if not self.usage.cached_input_tokens:
            return None
        c = self._cost(Usage(cached_input_tokens=self.usage.cached_input_tokens))
        return currency(c if c is not None else 0.0)

    def _cost(self, usage: Usage) -> Optional[float]:
        if not self.model_id:
            return None
        return self.cost_fn(self.model_id, usage)
