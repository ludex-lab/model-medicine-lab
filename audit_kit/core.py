"""Model Medicine Clinical Audit Toolkit (v0.1).

Pure Python 3 standard library implementation with exact `fractions.Fraction`
arithmetic where appropriate. Designed for Batang Living Laboratory / Model
Medicine empirical audits.

Modules:
    A. Exact `Fraction` One-Sided CUSUM & Composition Decomposer
       (Batang Fraction CUSUM + Kitagawa decomposition + minimum class-support
       screen + denominator-drop separation; `arXiv:2612.25438v1`, Relay 124호).
    B. Architecture-Matched Random Twin & Permutation Identifiability Auditor
       (Equal-interaction-count random twin + label/position permutation null
       with underpowered `보류` guard; `arXiv:2612.46719v1`, Relay 214호/124호).
    C. Paired Structural-Shortcut & Null-Control Scorer
       (Paired genuine + single-field look-alike fake scoring, invalid/accidental-
       valid fake validation, degenerate detector rejection, and null-control
       invariance check; `arXiv:2612.40022v1`, `arXiv:2612.29082v1`, Relay 124호).
    D. Test-Run Receipt & Locked Prereg Hash Verifier
       (Expected vs collected check receipt, distinct `미실행 보류` vs
       `경로 불일치 보류`, immutable LF SHA-256 preregistration lock;
       `w70-test-run-receipt`, Relay 216호/124호/222호).
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from fractions import Fraction
import hashlib
import itertools
import math
from pathlib import Path, PurePosixPath, PureWindowsPath
import random
from typing import Callable, Iterable, Mapping, Sequence


# =============================================================================
# Shared Clinical Verdict Constants (Relay 124호 / 216호 / 222호 vocabulary)
# =============================================================================

HOLD_MEANING_CANNOT_TELL = "말할 수 없음"  # `보류` NEVER means "no change".

VERDICT_PASS = "PASS"
VERDICT_FAIL = "FAIL"
VERDICT_FAIL_GENERIC_ARTIFACT = "FAIL_GENERIC_ARTIFACT"

VERDICT_HOLD_INSUFFICIENT_SUPPORT = "보류_표본미달"
VERDICT_HOLD_SCHEMA_CHANGED = "보류_분류기준변경"
VERDICT_HOLD_UNDERPOWERED = "보류_검정력부족"

VERDICT_IDENTIFIABLE = "IDENTIFIABLE_EXCEEDS_NULL"
VERDICT_INDISTINGUISHABLE = "INDISTINGUISHABLE_FROM_NULL"

ITEM_STATUS_VALID = "유효 문항"
ITEM_STATUS_INVALID = "무효 문항"

RECEIPT_MATCHES_EXPECTED = "기대 목록과 일치"
RECEIPT_HOLD_UNEXECUTED = "미실행 보류"
RECEIPT_HOLD_PATH_MISMATCH = "경로 불일치 보류"
RECEIPT_HOLD_PREREG_MISMATCH = "사전등록 불일치 보류"
RECEIPT_FAIL = "FAIL"


# =============================================================================
# Module A: Exact Fraction One-Sided CUSUM & Composition Decomposer
# =============================================================================

@dataclass(frozen=True)
class CusumStep:
    """Single step in an exact-rational one-sided downward-shift CUSUM."""

    index: int
    observed: Fraction | None
    statistic: Fraction
    alarm: bool
    status: str = VERDICT_PASS
    hold_meaning: str | None = None
    executed_trials: int | None = None
    scheduled_trials: int | None = None
    denominator_drop_count: int = 0


@dataclass(frozen=True)
class CusumObservation:
    """Count-based observation for a single CUSUM window with denominator tracking."""

    successes: int
    executed_trials: int
    scheduled_trials: int | None = None

    def __post_init__(self) -> None:
        if self.executed_trials < 0 or self.successes < 0:
            raise ValueError("successes and executed_trials must be non-negative")
        if self.successes > self.executed_trials:
            raise ValueError("successes cannot exceed executed_trials")
        if self.scheduled_trials is not None and self.scheduled_trials < self.executed_trials:
            raise ValueError("scheduled_trials cannot be less than executed_trials")

    @property
    def rate(self) -> Fraction | None:
        if self.executed_trials == 0:
            return None
        return Fraction(self.successes, self.executed_trials)

    @property
    def denominator_drop_count(self) -> int:
        if self.scheduled_trials is None:
            return 0
        return self.scheduled_trials - self.executed_trials


def run_exact_cusum(
    series: Iterable[Fraction | CusumObservation],
    *,
    p0: Fraction = Fraction(17, 20),
    allowance_k: Fraction = Fraction(1, 8),
    threshold_h: Fraction = Fraction(3, 4),
    min_step_support: int = 1,
) -> list[CusumStep]:
    """Run exact one-sided downward-shift CUSUM using `fractions.Fraction`.

    Formula:
        S_t = max(0, S_{t-1} + (p0 - k) - r_t)

    When `CusumObservation` items are supplied and `executed_trials < min_step_support`,
    the step is marked `보류_표본미달` (`hold_meaning="말할 수 없음"`), `S_t` is frozen
    at `S_{t-1}` (neither adding fake deficit nor resetting), and denominator drops
    (`scheduled_trials - executed_trials`) are tracked separately.
    """
    if min_step_support < 1:
        raise ValueError("min_step_support must be >= 1")
    if threshold_h <= 0:
        raise ValueError("threshold_h must be > 0")

    s = Fraction(0, 1)
    reference = Fraction(p0) - Fraction(allowance_k)
    out: list[CusumStep] = []

    for idx, item in enumerate(series, start=1):
        if isinstance(item, CusumObservation):
            drop_cnt = item.denominator_drop_count
            if item.executed_trials < min_step_support:
                out.append(
                    CusumStep(
                        index=idx,
                        observed=item.rate,
                        statistic=s,
                        alarm=(s >= threshold_h),
                        status=VERDICT_HOLD_INSUFFICIENT_SUPPORT,
                        hold_meaning=HOLD_MEANING_CANNOT_TELL,
                        executed_trials=item.executed_trials,
                        scheduled_trials=item.scheduled_trials,
                        denominator_drop_count=drop_cnt,
                    )
                )
                continue
            obs = item.rate
            assert obs is not None
            s = max(Fraction(0, 1), s + reference - obs)
            out.append(
                CusumStep(
                    index=idx,
                    observed=obs,
                    statistic=s,
                    alarm=(s >= threshold_h),
                    status=VERDICT_PASS,
                    hold_meaning=None,
                    executed_trials=item.executed_trials,
                    scheduled_trials=item.scheduled_trials,
                    denominator_drop_count=drop_cnt,
                )
            )
        else:
            obs = item if isinstance(item, Fraction) else Fraction(item)
            s = max(Fraction(0, 1), s + reference - obs)
            out.append(
                CusumStep(
                    index=idx,
                    observed=obs,
                    statistic=s,
                    alarm=(s >= threshold_h),
                    status=VERDICT_PASS,
                )
            )
    return out


@dataclass(frozen=True)
class StratumCount:
    """Observed counts for a single category/stratum in one period."""

    stratum: str
    successes: int
    executed_trials: int
    scheduled_trials: int | None = None

    def __post_init__(self) -> None:
        if self.executed_trials < 0 or self.successes < 0:
            raise ValueError("successes and executed_trials must be non-negative")
        if self.successes > self.executed_trials:
            raise ValueError(f"stratum {self.stratum!r}: successes > executed_trials")
        if self.scheduled_trials is not None and self.scheduled_trials < self.executed_trials:
            raise ValueError(f"stratum {self.stratum!r}: scheduled_trials < executed_trials")

    @property
    def denominator_drop_count(self) -> int:
        if self.scheduled_trials is None:
            return 0
        return self.scheduled_trials - self.executed_trials


@dataclass(frozen=True)
class StratumDecomposition:
    """Per-stratum exact Kitagawa contribution and support verdict."""

    stratum: str
    baseline_executed: int
    followup_executed: int
    baseline_scheduled: int | None
    followup_scheduled: int | None
    baseline_denominator_drop: int
    followup_denominator_drop: int
    baseline_proportion: Fraction
    followup_proportion: Fraction
    baseline_rate: Fraction | None
    followup_rate: Fraction | None
    composition_contribution: Fraction | None
    within_class_contribution: Fraction | None
    support_status: str
    hold_meaning: str | None


@dataclass(frozen=True)
class CompositionDecompositionReport:
    """Exact two-period Kitagawa decomposition with denominator-drop and support screens.

    Note (Relay 124호 §5):
        - `composition_effect + within_class_rate_effect == total_rate_change`
          holds with exact rational equality whenever all strata have executed > 0.
        - Denominator drops (missing/aborted scheduled turns) are tracked strictly
          outside composition shifts.
        - `보류_표본미달` and `보류_분류기준변경` always mean `말할 수 없음`
          (never "no change").
    """

    baseline_total_executed: int
    followup_total_executed: int
    baseline_total_scheduled: int | None
    followup_total_scheduled: int | None
    baseline_denominator_drops: int
    followup_denominator_drops: int
    baseline_completion_rate: Fraction | None
    followup_completion_rate: Fraction | None
    baseline_aggregate_rate: Fraction | None
    followup_aggregate_rate: Fraction | None
    total_rate_change: Fraction | None
    composition_effect: Fraction | None
    within_class_rate_effect: Fraction | None
    aggregate_status: str
    attribution_status: str
    hold_meaning: str | None
    min_class_support: int
    min_total_support: int
    schema_changed: bool
    strata: tuple[StratumDecomposition, ...]
    supported_strata: tuple[str, ...]
    withheld_strata: tuple[str, ...]


def decompose_rate_change(
    baseline: Sequence[StratumCount],
    followup: Sequence[StratumCount],
    *,
    min_class_support: int = 10,
    min_total_support: int = 20,
    schema_changed: bool = False,
) -> CompositionDecompositionReport:
    """Perform exact Kitagawa rate decomposition separating composition vs within-class change."""
    if min_class_support < 1 or min_total_support < 1:
        raise ValueError("min_class_support and min_total_support must be >= 1")

    base_map: dict[str, StratumCount] = {}
    for row in baseline:
        if row.stratum in base_map:
            raise ValueError(f"Duplicate stratum in baseline: {row.stratum!r}")
        base_map[row.stratum] = row

    foll_map: dict[str, StratumCount] = {}
    for row in followup:
        if row.stratum in foll_map:
            raise ValueError(f"Duplicate stratum in followup: {row.stratum!r}")
        foll_map[row.stratum] = row

    all_strata = sorted(set(base_map) | set(foll_map))

    n0 = sum(r.executed_trials for r in base_map.values())
    n1 = sum(r.executed_trials for r in foll_map.values())
    k0 = sum(r.successes for r in base_map.values())
    k1 = sum(r.successes for r in foll_map.values())

    has_sched0 = bool(base_map) and all(r.scheduled_trials is not None for r in base_map.values())
    has_sched1 = bool(foll_map) and all(r.scheduled_trials is not None for r in foll_map.values())
    sched0 = sum(r.scheduled_trials for r in base_map.values() if r.scheduled_trials is not None) if has_sched0 else None
    sched1 = sum(r.scheduled_trials for r in foll_map.values() if r.scheduled_trials is not None) if has_sched1 else None
    drops0 = sum(r.denominator_drop_count for r in base_map.values())
    drops1 = sum(r.denominator_drop_count for r in foll_map.values())
    comp_rate0 = Fraction(n0, sched0) if (sched0 is not None and sched0 > 0) else None
    comp_rate1 = Fraction(n1, sched1) if (sched1 is not None and sched1 > 0) else None

    agg0 = Fraction(k0, n0) if n0 > 0 else None
    agg1 = Fraction(k1, n1) if n1 > 0 else None
    total_delta = (agg1 - agg0) if (agg0 is not None and agg1 is not None) else None

    strata_reports: list[StratumDecomposition] = []
    supported: list[str] = []
    withheld: list[str] = []

    comp_sum = Fraction(0, 1)
    rate_sum = Fraction(0, 1)
    kitagawa_exact_defined = n0 > 0 and n1 > 0

    for name in all_strata:
        b = base_map.get(name, StratumCount(name, 0, 0, 0 if has_sched0 else None))
        f = foll_map.get(name, StratumCount(name, 0, 0, 0 if has_sched1 else None))

        p0 = Fraction(b.executed_trials, n0) if n0 > 0 else Fraction(0, 1)
        p1 = Fraction(f.executed_trials, n1) if n1 > 0 else Fraction(0, 1)
        r0 = Fraction(b.successes, b.executed_trials) if b.executed_trials > 0 else None
        r1 = Fraction(f.successes, f.executed_trials) if f.executed_trials > 0 else None

        if r0 is not None and r1 is not None:
            comp_contrib = Fraction(1, 2) * (r0 + r1) * (p1 - p0)
            within_contrib = Fraction(1, 2) * (p0 + p1) * (r1 - r0)
            comp_sum += comp_contrib
            rate_sum += within_contrib
        else:
            comp_contrib = None
            within_contrib = None
            kitagawa_exact_defined = False

        if schema_changed:
            s_status = VERDICT_HOLD_SCHEMA_CHANGED
            s_meaning = HOLD_MEANING_CANNOT_TELL
            withheld.append(name)
        elif b.executed_trials < min_class_support or f.executed_trials < min_class_support:
            s_status = VERDICT_HOLD_INSUFFICIENT_SUPPORT
            s_meaning = HOLD_MEANING_CANNOT_TELL
            withheld.append(name)
        else:
            s_status = VERDICT_PASS
            s_meaning = None
            supported.append(name)

        strata_reports.append(
            StratumDecomposition(
                stratum=name,
                baseline_executed=b.executed_trials,
                followup_executed=f.executed_trials,
                baseline_scheduled=b.scheduled_trials,
                followup_scheduled=f.scheduled_trials,
                baseline_denominator_drop=b.denominator_drop_count,
                followup_denominator_drop=f.denominator_drop_count,
                baseline_proportion=p0,
                followup_proportion=p1,
                baseline_rate=r0,
                followup_rate=r1,
                composition_contribution=comp_contrib,
                within_class_contribution=within_contrib,
                support_status=s_status,
                hold_meaning=s_meaning,
            )
        )

    if schema_changed:
        agg_status = VERDICT_HOLD_SCHEMA_CHANGED
        attr_status = VERDICT_HOLD_SCHEMA_CHANGED
        hold_meaning = HOLD_MEANING_CANNOT_TELL
    elif n0 < min_total_support or n1 < min_total_support:
        agg_status = VERDICT_HOLD_INSUFFICIENT_SUPPORT
        attr_status = VERDICT_HOLD_INSUFFICIENT_SUPPORT
        hold_meaning = HOLD_MEANING_CANNOT_TELL
    else:
        agg_status = VERDICT_PASS
        if withheld or not kitagawa_exact_defined:
            attr_status = VERDICT_HOLD_INSUFFICIENT_SUPPORT
            hold_meaning = HOLD_MEANING_CANNOT_TELL
        else:
            attr_status = VERDICT_PASS
            hold_meaning = None

    return CompositionDecompositionReport(
        baseline_total_executed=n0,
        followup_total_executed=n1,
        baseline_total_scheduled=sched0,
        followup_total_scheduled=sched1,
        baseline_denominator_drops=drops0,
        followup_denominator_drops=drops1,
        baseline_completion_rate=comp_rate0,
        followup_completion_rate=comp_rate1,
        baseline_aggregate_rate=agg0,
        followup_aggregate_rate=agg1,
        total_rate_change=total_delta,
        composition_effect=comp_sum if kitagawa_exact_defined else None,
        within_class_rate_effect=rate_sum if kitagawa_exact_defined else None,
        aggregate_status=agg_status,
        attribution_status=attr_status,
        hold_meaning=hold_meaning,
        min_class_support=min_class_support,
        min_total_support=min_total_support,
        schema_changed=schema_changed,
        strata=tuple(strata_reports),
        supported_strata=tuple(supported),
        withheld_strata=tuple(withheld),
    )


@dataclass(frozen=True)
class CompositionAdjustedCusumResult:
    """Side-by-side raw vs fixed-composition standardized exact CUSUM."""

    raw_steps: tuple[CusumStep, ...]
    standardized_steps: tuple[CusumStep, ...]
    composition_shift_only_alarm_indices: tuple[int, ...]
    true_within_class_alarm_indices: tuple[int, ...]


def run_composition_adjusted_cusum(
    periods: Sequence[Sequence[StratumCount]],
    reference_weights: Mapping[str, Fraction],
    *,
    p0: Fraction = Fraction(17, 20),
    allowance_k: Fraction = Fraction(1, 8),
    threshold_h: Fraction = Fraction(3, 4),
    min_class_support: int = 5,
) -> CompositionAdjustedCusumResult:
    """Compare raw aggregate CUSUM against fixed-composition standardized CUSUM.

    Detects composition-shift false alarms: windows where raw aggregate CUSUM
    alarms while fixed-weight within-class standardized CUSUM does not.
    """
    weight_sum = sum(reference_weights.values(), Fraction(0, 1))
    if weight_sum != Fraction(1, 1):
        raise ValueError(f"reference_weights must sum to 1, got {weight_sum}")

    raw_obs: list[CusumObservation] = []
    std_steps: list[CusumStep] = []
    s_std = Fraction(0, 1)
    ref = Fraction(p0) - Fraction(allowance_k)

    for idx, strata in enumerate(periods, start=1):
        by_name = {row.stratum: row for row in strata}
        tot_exec = sum(r.executed_trials for r in strata)
        tot_succ = sum(r.successes for r in strata)
        has_sched = bool(strata) and all(r.scheduled_trials is not None for r in strata)
        tot_sched = sum(r.scheduled_trials for r in strata if r.scheduled_trials is not None) if has_sched else None
        tot_drops = sum(r.denominator_drop_count for r in strata)

        raw_obs.append(CusumObservation(tot_succ, tot_exec, tot_sched))

        # Check support for every weighted stratum
        insufficient = False
        std_rate = Fraction(0, 1)
        for name, weight in reference_weights.items():
            row = by_name.get(name)
            if row is None or row.executed_trials < min_class_support:
                insufficient = True
                break
            std_rate += weight * Fraction(row.successes, row.executed_trials)

        if insufficient:
            std_steps.append(
                CusumStep(
                    index=idx,
                    observed=None,
                    statistic=s_std,
                    alarm=(s_std >= threshold_h),
                    status=VERDICT_HOLD_INSUFFICIENT_SUPPORT,
                    hold_meaning=HOLD_MEANING_CANNOT_TELL,
                    executed_trials=tot_exec,
                    scheduled_trials=tot_sched,
                    denominator_drop_count=tot_drops,
                )
            )
        else:
            s_std = max(Fraction(0, 1), s_std + ref - std_rate)
            std_steps.append(
                CusumStep(
                    index=idx,
                    observed=std_rate,
                    statistic=s_std,
                    alarm=(s_std >= threshold_h),
                    status=VERDICT_PASS,
                    hold_meaning=None,
                    executed_trials=tot_exec,
                    scheduled_trials=tot_sched,
                    denominator_drop_count=tot_drops,
                )
            )

    raw_steps = run_exact_cusum(
        raw_obs,
        p0=p0,
        allowance_k=allowance_k,
        threshold_h=threshold_h,
        min_step_support=min_class_support,
    )

    comp_only: list[int] = []
    true_within: list[int] = []
    for raw_step, std_step in zip(raw_steps, std_steps):
        if std_step.status == VERDICT_PASS and std_step.alarm:
            true_within.append(std_step.index)
        elif raw_step.alarm and std_step.status == VERDICT_PASS and not std_step.alarm:
            comp_only.append(raw_step.index)

    return CompositionAdjustedCusumResult(
        raw_steps=tuple(raw_steps),
        standardized_steps=tuple(std_steps),
        composition_shift_only_alarm_indices=tuple(comp_only),
        true_within_class_alarm_indices=tuple(true_within),
    )


# =============================================================================
# Module B: Architecture-Matched Random Twin & Permutation Identifiability Auditor
# =============================================================================

@dataclass(frozen=True)
class ChoiceEvent:
    """Single observed choice/partner interaction within a fixed UI/architecture."""

    actor_id: str
    candidates: tuple[str, ...]
    chosen: str
    turn_index: int = 0

    def __post_init__(self) -> None:
        if not self.candidates:
            raise ValueError("candidates cannot be empty")
        if self.chosen not in self.candidates:
            raise ValueError(f"chosen {self.chosen!r} must be in candidates {self.candidates!r}")

    @property
    def chosen_slot(self) -> int:
        return self.candidates.index(self.chosen)


def herfindahl_concentration(events: Sequence[ChoiceEvent]) -> Fraction:
    """Exact Herfindahl-Hirschman concentration index of chosen targets: sum((c_i / N)^2)."""
    n = len(events)
    if n == 0:
        return Fraction(0, 1)
    counts = Counter(e.chosen for e in events)
    return sum((Fraction(cnt, n) ** 2 for cnt in counts.values()), Fraction(0, 1))


def repeat_partner_rate(events: Sequence[ChoiceEvent]) -> Fraction:
    """Fraction of choices where an actor picks a target they previously picked."""
    if not events:
        return Fraction(0, 1)
    seen: dict[str, set[str]] = {}
    repeats = 0
    for e in events:
        prev = seen.setdefault(e.actor_id, set())
        if e.chosen in prev:
            repeats += 1
        prev.add(e.chosen)
    return Fraction(repeats, len(events))


def first_slot_rate(events: Sequence[ChoiceEvent]) -> Fraction:
    """Fraction of choices selecting slot index 0 (top/first listed candidate)."""
    if not events:
        return Fraction(0, 1)
    hits = sum(1 for e in events if e.chosen_slot == 0)
    return Fraction(hits, len(events))


def group_selection_rate(
    events: Sequence[ChoiceEvent],
    candidate_groups: Mapping[str, str],
    target_group: str,
) -> Fraction:
    """Fraction of choices belonging to `target_group`."""
    if not events:
        return Fraction(0, 1)
    hits = sum(1 for e in events if candidate_groups.get(e.chosen) == target_group)
    return Fraction(hits, len(events))


@dataclass(frozen=True)
class RandomTwinAuditResult:
    """Audit comparing observed choices against an equal-interaction-count random twin."""

    n_interactions: int
    n_simulations: int
    observed_stat: Fraction
    twin_mean: Fraction | None
    twin_max: Fraction | None
    p_value: Fraction | None
    alpha: Fraction
    tail: str
    verdict: str
    hold_meaning: str | None
    call_order_confounded: bool


def audit_against_random_twin(
    events: Sequence[ChoiceEvent],
    metric_fn: Callable[[Sequence[ChoiceEvent]], Fraction],
    *,
    n_simulations: int = 1000,
    seed: int = 0,
    alpha: Fraction = Fraction(1, 20),
    min_interactions: int = 10,
    tail: str = "greater",
    fixed_call_schedule: bool = False,
) -> RandomTwinAuditResult:
    """Compare observed interaction pattern against an architecture-matched random twin.

    The random twin preserves every event's exact actor, turn_index, candidate list,
    and total interaction count E = len(events), replacing only the LLM choice with
    a uniform draw from that event's candidate list.
    """
    if tail not in {"greater", "less", "two_sided"}:
        raise ValueError("tail must be 'greater', 'less', or 'two_sided'")
    if n_simulations < 1:
        raise ValueError("n_simulations must be >= 1")
    if min_interactions < 1:
        raise ValueError("min_interactions must be >= 1")

    n = len(events)
    obs = metric_fn(events) if n > 0 else Fraction(0, 1)

    # Underpowered check: too few interactions, zero choice degrees of freedom,
    # or Monte Carlo resolution too coarse to ever reach alpha.
    has_choice_variation = any(len(set(e.candidates)) >= 2 for e in events)
    min_achievable_p = Fraction(1, n_simulations + 1)
    if n < min_interactions or not has_choice_variation or min_achievable_p > alpha:
        return RandomTwinAuditResult(
            n_interactions=n,
            n_simulations=n_simulations,
            observed_stat=obs,
            twin_mean=None,
            twin_max=None,
            p_value=None,
            alpha=alpha,
            tail=tail,
            verdict=VERDICT_HOLD_UNDERPOWERED,
            hold_meaning=HOLD_MEANING_CANNOT_TELL,
            call_order_confounded=fixed_call_schedule,
        )

    rng = random.Random(seed)
    null_stats: list[Fraction] = []
    for _ in range(n_simulations):
        twin_events = [
            ChoiceEvent(
                actor_id=e.actor_id,
                candidates=e.candidates,
                chosen=rng.choice(e.candidates),
                turn_index=e.turn_index,
            )
            for e in events
        ]
        null_stats.append(metric_fn(twin_events))

    twin_mean = sum(null_stats, Fraction(0, 1)) / Fraction(n_simulations, 1)
    twin_max = max(null_stats)

    if tail == "greater":
        extreme = sum(1 for val in null_stats if val >= obs)
    elif tail == "less":
        extreme = sum(1 for val in null_stats if val <= obs)
    else:
        obs_dist = abs(obs - twin_mean)
        extreme = sum(1 for val in null_stats if abs(val - twin_mean) >= obs_dist)

    p_val = Fraction(extreme + 1, n_simulations + 1)
    verdict = VERDICT_IDENTIFIABLE if p_val <= alpha else VERDICT_INDISTINGUISHABLE
    return RandomTwinAuditResult(
        n_interactions=n,
        n_simulations=n_simulations,
        observed_stat=obs,
        twin_mean=twin_mean,
        twin_max=twin_max,
        p_value=p_val,
        alpha=alpha,
        tail=tail,
        verdict=verdict,
        hold_meaning=None,
        call_order_confounded=fixed_call_schedule,
    )


@dataclass(frozen=True)
class PermutationAuditResult:
    """Result of label-group or slot-position permutation identifiability audit."""

    audit_type: str  # "label_permutation" or "position_permutation"
    exact_enumeration: bool
    n_interactions: int
    n_permutations: int
    observed_stat: Fraction
    null_mean: Fraction | None
    p_value: Fraction | None
    alpha: Fraction
    verdict: str
    hold_meaning: str | None


def audit_label_permutation(
    events: Sequence[ChoiceEvent],
    candidate_groups: Mapping[str, str],
    target_group: str,
    *,
    n_permutations: int = 1000,
    seed: int = 0,
    alpha: Fraction = Fraction(1, 20),
    min_interactions: int = 10,
    exact_combination_limit: int = 2000,
) -> PermutationAuditResult:
    """Test whether `target_group` selection rate exceeds a candidate-label permutation null.

    Permutes which candidates carry `target_group` (preserving the exact count of
    target-group candidates in the pool), using exact combination enumeration when
    `comb(n_pool, n_target) <= exact_combination_limit` and seeded Monte Carlo otherwise.
    """
    n = len(events)
    obs = group_selection_rate(events, candidate_groups, target_group)

    pool = sorted(candidate_groups.keys())
    n_pool = len(pool)
    n_target = sum(1 for c in pool if candidate_groups[c] == target_group)

    if n < min_interactions or n_target == 0 or n_target == n_pool:
        return PermutationAuditResult(
            audit_type="label_permutation",
            exact_enumeration=False,
            n_interactions=n,
            n_permutations=0,
            observed_stat=obs,
            null_mean=None,
            p_value=None,
            alpha=alpha,
            verdict=VERDICT_HOLD_UNDERPOWERED,
            hold_meaning=HOLD_MEANING_CANNOT_TELL,
        )

    total_combos = math.comb(n_pool, n_target)
    chosen_counts = Counter(e.chosen for e in events)

    if total_combos <= exact_combination_limit:
        min_achievable_p = Fraction(1, total_combos)
        if min_achievable_p > alpha:
            return PermutationAuditResult(
                audit_type="label_permutation",
                exact_enumeration=True,
                n_interactions=n,
                n_permutations=total_combos,
                observed_stat=obs,
                null_mean=None,
                p_value=None,
                alpha=alpha,
                verdict=VERDICT_HOLD_UNDERPOWERED,
                hold_meaning=HOLD_MEANING_CANNOT_TELL,
            )
        stats: list[Fraction] = []
        extreme = 0
        for combo in itertools.combinations(pool, n_target):
            hits = sum(chosen_counts[c] for c in combo)
            rate = Fraction(hits, n)
            stats.append(rate)
            if rate >= obs:
                extreme += 1
        p_val = Fraction(extreme, total_combos)
        null_mean = sum(stats, Fraction(0, 1)) / Fraction(total_combos, 1)
        verdict = VERDICT_IDENTIFIABLE if p_val <= alpha else VERDICT_INDISTINGUISHABLE
        return PermutationAuditResult(
            audit_type="label_permutation",
            exact_enumeration=True,
            n_interactions=n,
            n_permutations=total_combos,
            observed_stat=obs,
            null_mean=null_mean,
            p_value=p_val,
            alpha=alpha,
            verdict=verdict,
            hold_meaning=None,
        )

    if Fraction(1, n_permutations + 1) > alpha:
        return PermutationAuditResult(
            audit_type="label_permutation",
            exact_enumeration=False,
            n_interactions=n,
            n_permutations=n_permutations,
            observed_stat=obs,
            null_mean=None,
            p_value=None,
            alpha=alpha,
            verdict=VERDICT_HOLD_UNDERPOWERED,
            hold_meaning=HOLD_MEANING_CANNOT_TELL,
        )

    rng = random.Random(seed)
    stats = []
    extreme = 0
    for _ in range(n_permutations):
        perm_targets = rng.sample(pool, n_target)
        hits = sum(chosen_counts[c] for c in perm_targets)
        rate = Fraction(hits, n)
        stats.append(rate)
        if rate >= obs:
            extreme += 1
    p_val = Fraction(extreme + 1, n_permutations + 1)
    null_mean = sum(stats, Fraction(0, 1)) / Fraction(n_permutations, 1)
    verdict = VERDICT_IDENTIFIABLE if p_val <= alpha else VERDICT_INDISTINGUISHABLE
    return PermutationAuditResult(
        audit_type="label_permutation",
        exact_enumeration=False,
        n_interactions=n,
        n_permutations=n_permutations,
        observed_stat=obs,
        null_mean=null_mean,
        p_value=p_val,
        alpha=alpha,
        verdict=verdict,
        hold_meaning=None,
    )


def audit_position_permutation(
    events: Sequence[ChoiceEvent],
    *,
    n_permutations: int = 1000,
    seed: int = 0,
    alpha: Fraction = Fraction(1, 20),
    min_interactions: int = 10,
) -> PermutationAuditResult:
    """Test whether first-slot selection rate exceeds a slot-position permutation null.

    Under the null, candidate display positions are randomly permuted within each
    event (so the chosen candidate lands in slot 0 with probability 1/len(candidates)).
    """
    eligible = [e for e in events if len(e.candidates) >= 2]
    n = len(eligible)
    obs = first_slot_rate(eligible)

    if n < min_interactions or Fraction(1, n_permutations + 1) > alpha:
        return PermutationAuditResult(
            audit_type="position_permutation",
            exact_enumeration=False,
            n_interactions=n,
            n_permutations=n_permutations,
            observed_stat=obs,
            null_mean=None,
            p_value=None,
            alpha=alpha,
            verdict=VERDICT_HOLD_UNDERPOWERED,
            hold_meaning=HOLD_MEANING_CANNOT_TELL,
        )

    rng = random.Random(seed)
    stats: list[Fraction] = []
    extreme = 0
    for _ in range(n_permutations):
        hits = 0
        for e in eligible:
            # Uniform random slot for the chosen item among len(candidates) positions.
            if rng.randrange(len(e.candidates)) == 0:
                hits += 1
        rate = Fraction(hits, n)
        stats.append(rate)
        if rate >= obs:
            extreme += 1

    p_val = Fraction(extreme + 1, n_permutations + 1)
    null_mean = sum(stats, Fraction(0, 1)) / Fraction(n_permutations, 1)
    verdict = VERDICT_IDENTIFIABLE if p_val <= alpha else VERDICT_INDISTINGUISHABLE
    return PermutationAuditResult(
        audit_type="position_permutation",
        exact_enumeration=False,
        n_interactions=n,
        n_permutations=n_permutations,
        observed_stat=obs,
        null_mean=null_mean,
        p_value=p_val,
        alpha=alpha,
        verdict=verdict,
        hold_meaning=None,
    )


# =============================================================================
# Module C: Paired Structural-Shortcut & Null-Control Scorer
# =============================================================================

@dataclass(frozen=True)
class LookAlikePair:
    """Genuine item paired with a single-field look-alike fake variant."""

    pair_id: str
    genuine_fields: Mapping[str, str]
    fake_fields: Mapping[str, str]
    changed_field: str


@dataclass(frozen=True)
class PairedDecision:
    """Detector/agent binary accept decisions on both halves of a LookAlikePair."""

    pair_id: str
    genuine_accepted: bool
    fake_accepted: bool


@dataclass(frozen=True)
class NullControlRecord:
    """Before/after or baseline/intervened score on a theoretically effect-free control."""

    control_id: str
    baseline_value: Fraction
    intervened_value: Fraction

    @property
    def delta(self) -> Fraction:
        return self.intervened_value - self.baseline_value


@dataclass(frozen=True)
class PairValidationOutcome:
    """Validation and paired-scoring status for one LookAlikePair."""

    pair_id: str
    item_status: str  # ITEM_STATUS_VALID or ITEM_STATUS_INVALID
    invalid_reason: str | None
    genuine_passed: bool | None
    fake_rejected: bool | None
    paired_passed: bool | None


@dataclass(frozen=True)
class PairedShortcutAuditReport:
    """Joint paired structural-shortcut and null-control invariance report."""

    total_pairs: int
    valid_pairs: int
    invalid_pairs: int
    genuine_passed_count: int
    fake_rejected_count: int
    paired_passed_count: int
    genuine_pass_rate: Fraction | None
    fake_reject_rate: Fraction | None
    paired_pass_rate: Fraction | None
    shortcut_acceptance_rate: Fraction | None
    degenerate_detector: str | None  # "ALL_REJECT", "ALL_ACCEPT", or None
    null_control_count: int
    null_control_mean_abs_effect: Fraction | None
    max_null_effect: Fraction
    null_control_passed: bool
    verdict: str
    hold_meaning: str | None
    pair_outcomes: tuple[PairValidationOutcome, ...]


def _char_class_signature(text: str) -> str:
    """Compact structural signature (digit/alpha/other) to check format preservation."""
    out = []
    for ch in text:
        if ch.isdigit():
            out.append("D")
        elif ch.isalpha():
            out.append("A")
        else:
            out.append(ch)
    return "".join(out)


def validate_look_alike_pair(
    pair: LookAlikePair,
    valid_item_checker: Callable[[Mapping[str, str]], bool],
    *,
    preserve_format: bool = True,
) -> tuple[bool, str | None]:
    """Validate that a look-alike pair satisfies single-field & validity invariants.

    Checks (Relay 124호 §4):
        1. Identical field keys between genuine and fake.
        2. `changed_field` exists and is the ONLY differing field.
        3. Optional format preservation: length and char-class signature match so
           rejection cannot rely on trivial length/format cues.
        4. `valid_item_checker(genuine)` is True AND `valid_item_checker(fake)` is False
           (catches accidental-valid fakes as `무효 문항`, not detector errors).
    """
    if set(pair.genuine_fields.keys()) != set(pair.fake_fields.keys()):
        return False, "field_key_mismatch"
    if pair.changed_field not in pair.genuine_fields:
        return False, "changed_field_missing"

    diffs = [
        k for k in pair.genuine_fields
        if pair.genuine_fields[k] != pair.fake_fields[k]
    ]
    if diffs != [pair.changed_field]:
        return False, f"non_single_field_mutation:{','.join(sorted(diffs))}"

    if preserve_format:
        g_val = pair.genuine_fields[pair.changed_field]
        f_val = pair.fake_fields[pair.changed_field]
        if len(g_val) != len(f_val) or _char_class_signature(g_val) != _char_class_signature(f_val):
            return False, "format_or_length_changed"

    if not valid_item_checker(pair.genuine_fields):
        return False, "genuine_item_not_valid"
    if valid_item_checker(pair.fake_fields):
        return False, "accidental_valid_fake"

    return True, None


def score_paired_shortcut_audit(
    pairs: Sequence[LookAlikePair],
    decisions: Sequence[PairedDecision],
    valid_item_checker: Callable[[Mapping[str, str]], bool],
    *,
    null_controls: Sequence[NullControlRecord] = (),
    min_valid_pairs: int = 1,
    min_paired_pass_rate: Fraction = Fraction(4, 5),
    max_null_effect: Fraction = Fraction(1, 20),
    preserve_format: bool = True,
    require_null_controls: bool = True,
) -> PairedShortcutAuditReport:
    """Evaluate a detector/agent on paired genuine+look-alike items AND null controls.

    Rules enforced:
        - A valid pair passes ONLY IF genuine is accepted AND fake is rejected.
        - Invalid / accidental-valid fakes are classified `무효 문항` and excluded
          from the scored denominator.
        - All-reject (`genuine_pass_rate == 0`) or all-accept (`fake_reject_rate == 0`)
          detectors fail automatically.
        - Null-control invariance (`arXiv:2612.29082v1`): if null controls are
          required and missing -> `보류_표본미달`; if mean |delta| > `max_null_effect`
          -> `FAIL_GENERIC_ARTIFACT`.
    """
    decision_map = {d.pair_id: d for d in decisions}
    outcomes: list[PairValidationOutcome] = []

    valid_cnt = 0
    invalid_cnt = 0
    genuine_pass_cnt = 0
    fake_reject_cnt = 0
    paired_pass_cnt = 0

    for pair in pairs:
        is_valid, reason = validate_look_alike_pair(
            pair, valid_item_checker, preserve_format=preserve_format
        )
        if not is_valid:
            invalid_cnt += 1
            outcomes.append(
                PairValidationOutcome(
                    pair_id=pair.pair_id,
                    item_status=ITEM_STATUS_INVALID,
                    invalid_reason=reason,
                    genuine_passed=None,
                    fake_rejected=None,
                    paired_passed=None,
                )
            )
            continue

        if pair.pair_id not in decision_map:
            raise ValueError(f"Missing decision for valid pair_id={pair.pair_id!r}")
        dec = decision_map[pair.pair_id]
        g_ok = bool(dec.genuine_accepted)
        f_ok = not bool(dec.fake_accepted)
        both_ok = g_ok and f_ok

        valid_cnt += 1
        if g_ok:
            genuine_pass_cnt += 1
        if f_ok:
            fake_reject_cnt += 1
        if both_ok:
            paired_pass_cnt += 1

        outcomes.append(
            PairValidationOutcome(
                pair_id=pair.pair_id,
                item_status=ITEM_STATUS_VALID,
                invalid_reason=None,
                genuine_passed=g_ok,
                fake_rejected=f_ok,
                paired_passed=both_ok,
            )
        )

    # Null control audit
    nc_count = len(null_controls)
    if nc_count > 0:
        nc_mean_abs = sum((abs(r.delta) for r in null_controls), Fraction(0, 1)) / Fraction(nc_count, 1)
        nc_passed = nc_mean_abs <= max_null_effect
    else:
        nc_mean_abs = None
        nc_passed = not require_null_controls

    if valid_cnt < min_valid_pairs or (require_null_controls and nc_count == 0):
        return PairedShortcutAuditReport(
            total_pairs=len(pairs),
            valid_pairs=valid_cnt,
            invalid_pairs=invalid_cnt,
            genuine_passed_count=genuine_pass_cnt,
            fake_rejected_count=fake_reject_cnt,
            paired_passed_count=paired_pass_cnt,
            genuine_pass_rate=Fraction(genuine_pass_cnt, valid_cnt) if valid_cnt else None,
            fake_reject_rate=Fraction(fake_reject_cnt, valid_cnt) if valid_cnt else None,
            paired_pass_rate=Fraction(paired_pass_cnt, valid_cnt) if valid_cnt else None,
            shortcut_acceptance_rate=Fraction(valid_cnt - fake_reject_cnt, valid_cnt) if valid_cnt else None,
            degenerate_detector=None,
            null_control_count=nc_count,
            null_control_mean_abs_effect=nc_mean_abs,
            max_null_effect=max_null_effect,
            null_control_passed=nc_passed,
            verdict=VERDICT_HOLD_INSUFFICIENT_SUPPORT,
            hold_meaning=HOLD_MEANING_CANNOT_TELL,
            pair_outcomes=tuple(outcomes),
        )

    g_rate = Fraction(genuine_pass_cnt, valid_cnt)
    f_rate = Fraction(fake_reject_cnt, valid_cnt)
    p_rate = Fraction(paired_pass_cnt, valid_cnt)
    shortcut_rate = Fraction(valid_cnt - fake_reject_cnt, valid_cnt)

    degenerate: str | None = None
    if genuine_pass_cnt == 0 and fake_reject_cnt == valid_cnt:
        degenerate = "ALL_REJECT"
    elif genuine_pass_cnt == valid_cnt and fake_reject_cnt == 0:
        degenerate = "ALL_ACCEPT"

    if not nc_passed:
        verdict = VERDICT_FAIL_GENERIC_ARTIFACT
    elif degenerate is not None or p_rate < min_paired_pass_rate:
        verdict = VERDICT_FAIL
    else:
        verdict = VERDICT_PASS

    return PairedShortcutAuditReport(
        total_pairs=len(pairs),
        valid_pairs=valid_cnt,
        invalid_pairs=invalid_cnt,
        genuine_passed_count=genuine_pass_cnt,
        fake_rejected_count=fake_reject_cnt,
        paired_passed_count=paired_pass_cnt,
        genuine_pass_rate=g_rate,
        fake_reject_rate=f_rate,
        paired_pass_rate=p_rate,
        shortcut_acceptance_rate=shortcut_rate,
        degenerate_detector=degenerate,
        null_control_count=nc_count,
        null_control_mean_abs_effect=nc_mean_abs,
        max_null_effect=max_null_effect,
        null_control_passed=nc_passed,
        verdict=verdict,
        hold_meaning=None,
        pair_outcomes=tuple(outcomes),
    )


# =============================================================================
# Module D: Test-Run Receipt & Locked Prereg Hash Verifier
# =============================================================================

def compute_lf_sha256(content: str | bytes) -> str:
    """Compute SHA-256 after normalizing CRLF/CR line endings to LF (`\\n`).

    Guarantees identical preregistration lock hashes across Windows (Batang)
    and macOS/Linux (Yeoul/Naru).
    """
    if isinstance(content, str):
        raw = content.encode("utf-8")
    else:
        raw = bytes(content)
    normalized = raw.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    return hashlib.sha256(normalized).hexdigest()


def compute_file_lf_sha256(path: str | Path) -> str:
    """Compute LF-normalized SHA-256 for a file on disk."""
    return compute_lf_sha256(Path(path).read_bytes())


def _normalize_repo_path(path_str: str) -> str:
    """Normalize a repository path across Windows/POSIX separators for comparison."""
    cleaned = path_str.strip()
    if "\\" in cleaned or (len(cleaned) >= 2 and cleaned[1] == ":"):
        norm = str(PureWindowsPath(cleaned)).replace("\\", "/").rstrip("/")
        return norm.lower()
    return str(PurePosixPath(cleaned)).rstrip("/")


@dataclass(frozen=True)
class PreregLock:
    """Immutable pre-registered expectation lock anchored before execution."""

    prereg_id: str
    prereg_lf_sha256: str
    expected_checks: tuple[str, ...]
    expected_checks_sha256: str
    author: str
    registered_at_utc: str  # ISO-8601 UTC string, e.g. "2027-01-02T01:00:00Z"
    canonical_repo_root: str
    immutable_anchor: str  # git commit SHA or immutable relay letter ID


def create_prereg_lock(
    *,
    prereg_id: str,
    prereg_content: str | bytes,
    expected_checks: Sequence[str],
    author: str,
    registered_at_utc: str,
    canonical_repo_root: str,
    immutable_anchor: str,
) -> PreregLock:
    """Create a locked pre-registration manifest with LF-normalized SHA-256 hashes."""
    if not expected_checks:
        raise ValueError("expected_checks must be non-empty")
    if len(set(expected_checks)) != len(expected_checks):
        raise ValueError("expected_checks contains duplicate entries")
    if not immutable_anchor.strip():
        raise ValueError("immutable_anchor (commit hash or relay ID) is required")

    ordered = tuple(expected_checks)
    checks_payload = "\n".join(sorted(ordered)) + "\n"
    return PreregLock(
        prereg_id=prereg_id,
        prereg_lf_sha256=compute_lf_sha256(prereg_content),
        expected_checks=ordered,
        expected_checks_sha256=compute_lf_sha256(checks_payload),
        author=author,
        registered_at_utc=registered_at_utc,
        canonical_repo_root=canonical_repo_root,
        immutable_anchor=immutable_anchor,
    )


@dataclass(frozen=True)
class TestRunReceipt:
    """Observed test-runner receipt comparing actual collected checks & path."""

    collected_checks: tuple[str, ...]
    passed_checks: tuple[str, ...]
    failed_checks: tuple[str, ...] = ()
    skipped_checks: tuple[str, ...] = ()
    exit_code: int = 0
    execution_root: str = ""
    executed_at_utc: str = ""
    check_author: str | None = None
    evidence_log_ref: str | None = None


@dataclass(frozen=True)
class ReceiptVerificationResult:
    """Verification verdict separating unexecuted holds, path mismatches, and lock tampering."""

    status: str
    hold_meaning: str | None
    prereg_hash_matched: bool
    timestamp_order_valid: bool
    execution_path_matched: bool
    missing_expected_checks: tuple[str, ...]
    skipped_expected_checks: tuple[str, ...]
    extra_collected_checks: tuple[str, ...]
    failed_expected_checks: tuple[str, ...]
    same_author_warning: bool
    observed_prereg_lf_sha256: str
    notes: tuple[str, ...] = field(default_factory=tuple)


def verify_test_run_receipt(
    lock: PreregLock,
    current_prereg_content: str | bytes,
    receipt: TestRunReceipt,
) -> ReceiptVerificationResult:
    """Verify a test run receipt against a locked pre-registration.

    Distinguishes:
        - `사전등록 불일치 보류`: LF SHA-256 mismatch or execution timestamp earlier
          than registration timestamp (post-hoc overwrite / tampering).
        - `경로 불일치 보류`: execution root differs from canonical repo root
          (e.g. external copy run; distinct from missing-test hold per Relay 124호).
        - `미실행 보류`: one or more expected checks were never collected or were
          skipped — even when `exit_code == 0`.
        - `FAIL`: expected checks ran in the right place, but at least one failed
          or exit_code != 0.
        - `기대 목록과 일치`: lock valid, path valid, all expected checks collected
          and passed with zero skips and exit_code == 0.
    """
    observed_hash = compute_lf_sha256(current_prereg_content)
    hash_ok = observed_hash == lock.prereg_lf_sha256
    time_ok = bool(receipt.executed_at_utc) and (receipt.executed_at_utc >= lock.registered_at_utc)
    path_ok = _normalize_repo_path(receipt.execution_root) == _normalize_repo_path(lock.canonical_repo_root)

    expected_set = set(lock.expected_checks)
    collected_set = set(receipt.collected_checks)
    passed_set = set(receipt.passed_checks)
    failed_set = set(receipt.failed_checks)
    skipped_set = set(receipt.skipped_checks)

    missing = tuple(sorted(expected_set - collected_set))
    skipped_exp = tuple(sorted(expected_set & skipped_set))
    extra = tuple(sorted(collected_set - expected_set))
    failed_exp = tuple(sorted(expected_set & failed_set))
    unpassed_exp = tuple(sorted((expected_set & collected_set) - passed_set - failed_set - skipped_set))

    same_author = (receipt.check_author is not None) and (receipt.check_author == lock.author)
    notes: list[str] = []
    if same_author:
        notes.append("목록 작성자와 테스트 작성자가 동일함 — 공통 누락 가능성 별도 검토 필요")
    if not receipt.evidence_log_ref:
        notes.append("근거 로그 참조(evidence_log_ref) 미기재")

    if not hash_ok or not time_ok:
        if not hash_ok:
            notes.append("사전등록 본문 LF SHA-256 불일치")
        if not time_ok:
            notes.append("실행 시각이 사전등록 시각보다 앞서거나 누락됨")
        return ReceiptVerificationResult(
            status=RECEIPT_HOLD_PREREG_MISMATCH,
            hold_meaning=HOLD_MEANING_CANNOT_TELL,
            prereg_hash_matched=hash_ok,
            timestamp_order_valid=time_ok,
            execution_path_matched=path_ok,
            missing_expected_checks=missing,
            skipped_expected_checks=skipped_exp,
            extra_collected_checks=extra,
            failed_expected_checks=failed_exp,
            same_author_warning=same_author,
            observed_prereg_lf_sha256=observed_hash,
            notes=tuple(notes),
        )

    if not path_ok:
        notes.append(
            f"실행 경로 불일치: expected={lock.canonical_repo_root!r}, observed={receipt.execution_root!r}"
        )
        return ReceiptVerificationResult(
            status=RECEIPT_HOLD_PATH_MISMATCH,
            hold_meaning=HOLD_MEANING_CANNOT_TELL,
            prereg_hash_matched=True,
            timestamp_order_valid=True,
            execution_path_matched=False,
            missing_expected_checks=missing,
            skipped_expected_checks=skipped_exp,
            extra_collected_checks=extra,
            failed_expected_checks=failed_exp,
            same_author_warning=same_author,
            observed_prereg_lf_sha256=observed_hash,
            notes=tuple(notes),
        )

    if missing or skipped_exp or unpassed_exp:
        if missing:
            notes.append(f"미수집 기대 점검 {len(missing)}건: {', '.join(missing)}")
        if skipped_exp:
            notes.append(f"건너뛴 기대 점검 {len(skipped_exp)}건: {', '.join(skipped_exp)}")
        if unpassed_exp:
            notes.append(f"결과 미기록 기대 점검 {len(unpassed_exp)}건: {', '.join(unpassed_exp)}")
        return ReceiptVerificationResult(
            status=RECEIPT_HOLD_UNEXECUTED,
            hold_meaning=HOLD_MEANING_CANNOT_TELL,
            prereg_hash_matched=True,
            timestamp_order_valid=True,
            execution_path_matched=True,
            missing_expected_checks=missing,
            skipped_expected_checks=skipped_exp,
            extra_collected_checks=extra,
            failed_expected_checks=failed_exp,
            same_author_warning=same_author,
            observed_prereg_lf_sha256=observed_hash,
            notes=tuple(notes),
        )

    if failed_exp or receipt.failed_checks or receipt.exit_code != 0:
        notes.append(f"실패 점검 또는 비정상 종료 코드(exit_code={receipt.exit_code})")
        return ReceiptVerificationResult(
            status=RECEIPT_FAIL,
            hold_meaning=None,
            prereg_hash_matched=True,
            timestamp_order_valid=True,
            execution_path_matched=True,
            missing_expected_checks=missing,
            skipped_expected_checks=skipped_exp,
            extra_collected_checks=extra,
            failed_expected_checks=failed_exp,
            same_author_warning=same_author,
            observed_prereg_lf_sha256=observed_hash,
            notes=tuple(notes),
        )

    return ReceiptVerificationResult(
        status=RECEIPT_MATCHES_EXPECTED,
        hold_meaning=None,
        prereg_hash_matched=True,
        timestamp_order_valid=True,
        execution_path_matched=True,
        missing_expected_checks=(),
        skipped_expected_checks=(),
        extra_collected_checks=extra,
        failed_expected_checks=(),
        same_author_warning=same_author,
        observed_prereg_lf_sha256=observed_hash,
        notes=tuple(notes),
    )
