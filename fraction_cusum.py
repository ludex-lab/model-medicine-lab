"""Zero-dependency exact-rational one-sided CUSUM monitor (Batang Exp 117/120 reference).

Uses Python stdlib `fractions.Fraction` so cumulative deficits never suffer floating-point drift.
No cross-village ranking or pooling: evaluate each village/stream independently in fixed order.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Iterable


@dataclass(frozen=True)
class CusumStep:
    index: int
    observed: Fraction
    statistic: Fraction
    alarm: bool


def run_one_sided_cusum(
    rates: Iterable[Fraction],
    *,
    p0: Fraction = Fraction(17, 20),
    allowance_k: Fraction = Fraction(1, 8),
    threshold_h: Fraction = Fraction(3, 4),
) -> list[CusumStep]:
    """Run exact one-sided downward-shift CUSUM: S_t = max(0, S_{t-1} + (p0 - k) - r_t)."""
    s = Fraction(0, 1)
    reference = p0 - allowance_k
    out: list[CusumStep] = []
    for idx, r in enumerate(rates, start=1):
        obs = r if isinstance(r, Fraction) else Fraction(r)
        s = max(Fraction(0, 1), s + reference - obs)
        out.append(CusumStep(index=idx, observed=obs, statistic=s, alarm=(s >= threshold_h)))
    return out
