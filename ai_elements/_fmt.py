from __future__ import annotations


def js_round(x: float) -> int:
    return int(x + 0.5) if x >= 0 else -int(-x + 0.5)


def compact(n: int) -> str:
    """Match Intl.NumberFormat({notation:'compact'}) for en-US."""
    sign = "-" if n < 0 else ""
    n = abs(n)
    for unit, suffix in ((10**12, "T"), (10**9, "B"), (10**6, "M"), (10**3, "K")):
        if n >= unit:
            m = n / unit
            s = f"{m:.1f}".rstrip("0").rstrip(".") if m < 10 else f"{m:.0f}"
            return f"{sign}{s}{suffix}"
    return f"{sign}{n}"


def percent(x: float) -> str:
    """Intl.NumberFormat({style:'percent', maximumFractionDigits:1}) for 0..1 input."""
    v = x * 100
    return f"{f'{v:.1f}'.rstrip('0').rstrip('.')}%"


def currency(usd: float) -> str:
    return f"${usd:,.2f}"


def relative_day(days: int) -> str:
    """Intl.RelativeTimeFormat('en', {numeric:'auto'}) for day units."""
    if days == 0:
        return "today"
    if days == 1:
        return "tomorrow"
    if days == -1:
        return "yesterday"
    if days > 0:
        return f"in {days} days"
    return f"{-days} days ago"
