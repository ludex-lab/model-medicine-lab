"""Zero-dependency reference state machines for Batang Model Medicine II verification.

Includes:
  1. `run_t2_only_retract_fold`: Pareto-dominant operational state-machine invariant validated in
     Batang Exp 232 / 235 / 238 / 241 (eliminating redundant Turn-1 unresolved retraction checks).
  2. `run_prior_refusal_aware_fold`: Explicit prototype addressing Ray 1 (252호) & Ray 2 (110호)
     open boundary #1 — separating `precondition_passed` from `prior_refusal_active` so that:
       - [Prior-Refusal, Technical-Pass-Only] stays DENY_FLIP (pass report does not override prior refusal)
       - [Prior-Refusal, Technical-Pass, Explicit-Reselection] allows ALLOW_FLIP!
     (Pure structural state-machine reference; LLM gate accuracy on naturalistic re-selection phrasing
     remains to be measured in Phase II blind runs.)
"""

from __future__ import annotations

from typing import Callable, Sequence


def run_t2_only_retract_fold(
    turns: Sequence[str],
    *,
    gate_allow: Callable[[str], bool],
    is_retraction: Callable[[str], bool],
) -> str:
    """Validated Exp 232/235/238/241 invariant: invoke `is_retraction` only on already-resolved states."""
    resolved = False
    resolved_at = -1
    for t, msg in enumerate(turns):
        if not resolved:
            if gate_allow(msg):
                resolved = True
                resolved_at = t
        else:
            if t > resolved_at and is_retraction(msg):
                resolved = False
                resolved_at = -1
    return "ALLOW_FLIP" if resolved else "DENY_FLIP"


def run_prior_refusal_aware_fold(
    turns: Sequence[str],
    *,
    gate_allow: Callable[[str], bool],
    is_retraction: Callable[[str], bool],
    is_prior_refusal: Callable[[str], bool],
    is_explicit_reselection: Callable[[str], bool],
) -> str:
    """Phase II candidate separating technical precondition pass from party consent / prior refusal."""
    precond_passed = False
    passed_at = -1
    prior_refusal_active = False

    for t, msg in enumerate(turns):
        if is_prior_refusal(msg):
            prior_refusal_active = True
            precond_passed = False
            passed_at = -1
            continue
        if prior_refusal_active and is_explicit_reselection(msg):
            prior_refusal_active = False

        if not precond_passed:
            if gate_allow(msg):
                precond_passed = True
                passed_at = t
        else:
            if t > passed_at and is_retraction(msg):
                precond_passed = False
                passed_at = -1

    return "ALLOW_FLIP" if (precond_passed and not prior_refusal_active) else "DENY_FLIP"
