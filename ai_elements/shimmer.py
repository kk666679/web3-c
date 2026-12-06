from __future__ import annotations


def dynamic_spread(text: str, spread: float = 2.0) -> float:
    """The `(children?.length ?? 0) * spread` bit — everything else is CSS."""
    return len(text) * spread
