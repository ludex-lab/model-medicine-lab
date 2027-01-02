"""Command-line interface for `audit_kit` (pure Python 3 standard library).

Exit code contract:
    0 : Audit PASS / IDENTIFIABLE_EXCEEDS_NULL / 기대 목록과 일치 / LOCKED
    1 : Audit FAIL / FAIL_GENERIC_ARTIFACT / INDISTINGUISHABLE_FROM_NULL / CUSUM alarm
    2 : Audit HOLD (`보류` — "말할 수 없음"; never conflated with PASS or FAIL)
    3 : Input, schema, or I/O error
"""

from __future__ import annotations

import argparse
from dataclasses import fields, is_dataclass
from datetime import datetime, timezone
from fractions import Fraction
import json
from pathlib import Path
import re
import sys
from typing import Any, Callable, Mapping, Sequence

from . import __version__
from .core import (
    HOLD_MEANING_CANNOT_TELL,
    RECEIPT_FAIL,
    RECEIPT_HOLD_PATH_MISMATCH,
    RECEIPT_HOLD_PREREG_MISMATCH,
    RECEIPT_HOLD_UNEXECUTED,
    RECEIPT_MATCHES_EXPECTED,
    VERDICT_FAIL,
    VERDICT_FAIL_GENERIC_ARTIFACT,
    VERDICT_HOLD_INSUFFICIENT_SUPPORT,
    VERDICT_HOLD_SCHEMA_CHANGED,
    VERDICT_HOLD_UNDERPOWERED,
    VERDICT_IDENTIFIABLE,
    VERDICT_INDISTINGUISHABLE,
    VERDICT_PASS,
    ChoiceEvent,
    CusumObservation,
    LookAlikePair,
    NullControlRecord,
    PairedDecision,
    PreregLock,
    StratumCount,
    TestRunReceipt,
    audit_against_random_twin,
    audit_label_permutation,
    audit_position_permutation,
    compute_lf_sha256,
    create_prereg_lock,
    decompose_rate_change,
    first_slot_rate,
    group_selection_rate,
    herfindahl_concentration,
    repeat_partner_rate,
    run_composition_adjusted_cusum,
    run_exact_cusum,
    score_paired_shortcut_audit,
    verify_test_run_receipt,
)

EXIT_OK = 0
EXIT_FAIL = 1
EXIT_HOLD = 2
EXIT_ERROR = 3

SCHEMA_VERSION = "0.1.0"

HOLD_VERDICTS = frozenset(
    {
        VERDICT_HOLD_INSUFFICIENT_SUPPORT,
        VERDICT_HOLD_SCHEMA_CHANGED,
        VERDICT_HOLD_UNDERPOWERED,
        RECEIPT_HOLD_UNEXECUTED,
        RECEIPT_HOLD_PATH_MISMATCH,
        RECEIPT_HOLD_PREREG_MISMATCH,
    }
)


# =============================================================================
# Exact Fraction JSON Helpers
# =============================================================================

def parse_fraction(value: Any, *, field_name: str = "value") -> Fraction:
    """Parse an exact `Fraction` from string, int, float, or {numerator, denominator}."""
    if isinstance(value, Fraction):
        return value
    if isinstance(value, bool):
        raise ValueError(f"{field_name}: boolean is not a valid Fraction")
    if isinstance(value, int):
        return Fraction(value, 1)
    if isinstance(value, str):
        stripped = value.strip()
        if not stripped:
            raise ValueError(f"{field_name}: empty string is not a valid Fraction")
        return Fraction(stripped)
    if isinstance(value, float):
        return Fraction(str(value))
    if isinstance(value, Mapping) and "numerator" in value and "denominator" in value:
        return Fraction(int(value["numerator"]), int(value["denominator"]))
    raise ValueError(f"{field_name}: cannot parse Fraction from {value!r}")


def to_jsonable(obj: Any) -> Any:
    """Recursively serialize dataclasses and exact `Fraction` objects to JSON types."""
    if isinstance(obj, Fraction):
        return str(obj)
    if is_dataclass(obj) and not isinstance(obj, type):
        return {f.name: to_jsonable(getattr(obj, f.name)) for f in fields(obj)}
    if isinstance(obj, (list, tuple)):
        return [to_jsonable(item) for item in obj]
    if isinstance(obj, Mapping):
        return {str(k): to_jsonable(v) for k, v in obj.items()}
    return obj


def _load_json(path: str | Path) -> dict[str, Any]:
    raw = Path(path).read_text(encoding="utf-8")
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError(f"Expected top-level JSON object in {path}")
    return data


def _emit_json(payload: Mapping[str, Any], out_path: str | None) -> None:
    text = json.dumps(to_jsonable(payload), ensure_ascii=False, indent=2) + "\n"
    if out_path is not None:
        dest = Path(out_path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(text, encoding="utf-8", newline="\n")
    sys.stdout.write(text)


# =============================================================================
# Module A: cusum-decompose
# =============================================================================

def _parse_stratum_counts(rows: Sequence[Mapping[str, Any]]) -> list[StratumCount]:
    out: list[StratumCount] = []
    for row in rows:
        out.append(
            StratumCount(
                stratum=str(row["stratum"]),
                successes=int(row["successes"]),
                executed_trials=int(row["executed_trials"]),
                scheduled_trials=(
                    int(row["scheduled_trials"])
                    if row.get("scheduled_trials") is not None
                    else None
                ),
            )
        )
    return out


def _cmd_cusum_decompose(args: argparse.Namespace) -> int:
    data = _load_json(args.input)

    has_decomp = "baseline" in data or "followup" in data
    has_cusum = "cusum" in data
    if not has_decomp and not has_cusum:
        raise ValueError("Input JSON must contain 'baseline'+'followup' and/or 'cusum'")

    decomp_report = None
    exact_steps = None
    comp_cusum = None

    if has_decomp:
        if "baseline" not in data or "followup" not in data:
            raise ValueError("Both 'baseline' and 'followup' are required for decomposition")
        baseline = _parse_stratum_counts(data["baseline"])
        followup = _parse_stratum_counts(data["followup"])
        decomp_report = decompose_rate_change(
            baseline,
            followup,
            min_class_support=int(data.get("min_class_support", 10)),
            min_total_support=int(data.get("min_total_support", 20)),
            schema_changed=bool(data.get("schema_changed", False)),
        )

    if has_cusum:
        cfg = data["cusum"]
        if not isinstance(cfg, Mapping):
            raise ValueError("'cusum' must be a JSON object")
        p0 = parse_fraction(cfg.get("p0", "17/20"), field_name="cusum.p0")
        allowance_k = parse_fraction(cfg.get("allowance_k", "1/8"), field_name="cusum.allowance_k")
        threshold_h = parse_fraction(cfg.get("threshold_h", "3/4"), field_name="cusum.threshold_h")

        if "periods" in cfg and "reference_weights" in cfg:
            periods = [_parse_stratum_counts(p) for p in cfg["periods"]]
            weights = {
                str(k): parse_fraction(v, field_name=f"cusum.reference_weights[{k!r}]")
                for k, v in cfg["reference_weights"].items()
            }
            comp_cusum = run_composition_adjusted_cusum(
                periods,
                weights,
                p0=p0,
                allowance_k=allowance_k,
                threshold_h=threshold_h,
                min_class_support=int(cfg.get("min_class_support", 5)),
            )
        elif "series" in cfg:
            series: list[Fraction | CusumObservation] = []
            for idx, item in enumerate(cfg["series"]):
                if isinstance(item, Mapping) and "successes" in item and "executed_trials" in item:
                    series.append(
                        CusumObservation(
                            successes=int(item["successes"]),
                            executed_trials=int(item["executed_trials"]),
                            scheduled_trials=(
                                int(item["scheduled_trials"])
                                if item.get("scheduled_trials") is not None
                                else None
                            ),
                        )
                    )
                else:
                    series.append(parse_fraction(item, field_name=f"cusum.series[{idx}]"))
            exact_steps = run_exact_cusum(
                series,
                p0=p0,
                allowance_k=allowance_k,
                threshold_h=threshold_h,
                min_step_support=int(cfg.get("min_step_support", 1)),
            )
        else:
            raise ValueError("'cusum' must contain either ('periods' and 'reference_weights') or 'series'")

    # Determine overall verdict & exit code (HOLD > FAIL > PASS)
    verdict = VERDICT_PASS
    hold_meaning: str | None = None
    exit_code = EXIT_OK

    if decomp_report is not None and decomp_report.attribution_status in HOLD_VERDICTS:
        verdict = decomp_report.attribution_status
        hold_meaning = HOLD_MEANING_CANNOT_TELL
        exit_code = EXIT_HOLD
    elif exact_steps is not None and any(s.status in HOLD_VERDICTS for s in exact_steps):
        verdict = VERDICT_HOLD_INSUFFICIENT_SUPPORT
        hold_meaning = HOLD_MEANING_CANNOT_TELL
        exit_code = EXIT_HOLD
    elif comp_cusum is not None and any(
        s.status in HOLD_VERDICTS for s in comp_cusum.standardized_steps
    ):
        verdict = VERDICT_HOLD_INSUFFICIENT_SUPPORT
        hold_meaning = HOLD_MEANING_CANNOT_TELL
        exit_code = EXIT_HOLD
    elif exact_steps is not None and any(s.alarm for s in exact_steps):
        verdict = VERDICT_FAIL
        exit_code = EXIT_FAIL
    elif comp_cusum is not None and len(comp_cusum.true_within_class_alarm_indices) > 0:
        verdict = VERDICT_FAIL
        exit_code = EXIT_FAIL

    payload = {
        "module": "A_cusum_decompose",
        "schema_version": SCHEMA_VERSION,
        "verdict": verdict,
        "hold_meaning": hold_meaning,
        "exit_code": exit_code,
        "decomposition": decomp_report,
        "exact_cusum": exact_steps,
        "composition_adjusted_cusum": comp_cusum,
    }
    _emit_json(payload, args.out)
    return exit_code


# =============================================================================
# Module B: identifiability
# =============================================================================

def _parse_choice_events(rows: Sequence[Mapping[str, Any]]) -> list[ChoiceEvent]:
    return [
        ChoiceEvent(
            actor_id=str(row["actor_id"]),
            candidates=tuple(str(c) for c in row["candidates"]),
            chosen=str(row["chosen"]),
            turn_index=int(row.get("turn_index", idx)),
        )
        for idx, row in enumerate(rows)
    ]


def _resolve_metric_fn(
    metric_name: str,
    candidate_groups: Mapping[str, str] | None,
    target_group: str | None,
) -> Callable[[Sequence[ChoiceEvent]], Fraction]:
    if metric_name == "herfindahl_concentration":
        return herfindahl_concentration
    if metric_name == "repeat_partner_rate":
        return repeat_partner_rate
    if metric_name == "first_slot_rate":
        return first_slot_rate
    if metric_name == "group_selection_rate":
        if not candidate_groups or target_group is None:
            raise ValueError(
                "metric='group_selection_rate' requires 'candidate_groups' and 'target_group'"
            )
        groups = {str(k): str(v) for k, v in candidate_groups.items()}
        target = str(target_group)
        return lambda evs: group_selection_rate(evs, groups, target)
    raise ValueError(
        f"Unsupported metric {metric_name!r}; expected one of "
        "'herfindahl_concentration', 'repeat_partner_rate', 'first_slot_rate', 'group_selection_rate'"
    )


def _cmd_identifiability(args: argparse.Namespace) -> int:
    data = _load_json(args.input)
    audit_type = str(data.get("audit_type", "random_twin"))
    events = _parse_choice_events(data.get("events", []))
    alpha = parse_fraction(data.get("alpha", "1/20"), field_name="alpha")
    seed = int(data.get("seed", 0))
    min_interactions = int(data.get("min_interactions", 10))

    if audit_type == "random_twin":
        metric_name = str(data.get("metric", "herfindahl_concentration"))
        metric_fn = _resolve_metric_fn(
            metric_name,
            data.get("candidate_groups"),
            data.get("target_group"),
        )
        result = audit_against_random_twin(
            events,
            metric_fn,
            n_simulations=int(data.get("n_simulations", 1000)),
            seed=seed,
            alpha=alpha,
            min_interactions=min_interactions,
            tail=str(data.get("tail", "greater")),
            fixed_call_schedule=bool(data.get("fixed_call_schedule", False)),
        )
    elif audit_type == "label_permutation":
        if "candidate_groups" not in data or "target_group" not in data:
            raise ValueError("label_permutation requires 'candidate_groups' and 'target_group'")
        groups = {str(k): str(v) for k, v in data["candidate_groups"].items()}
        result = audit_label_permutation(
            events,
            groups,
            str(data["target_group"]),
            n_permutations=int(data.get("n_permutations", 1000)),
            seed=seed,
            alpha=alpha,
            min_interactions=min_interactions,
            exact_combination_limit=int(data.get("exact_combination_limit", 2000)),
        )
    elif audit_type == "position_permutation":
        result = audit_position_permutation(
            events,
            n_permutations=int(data.get("n_permutations", 1000)),
            seed=seed,
            alpha=alpha,
            min_interactions=min_interactions,
        )
    else:
        raise ValueError(
            f"Unsupported audit_type {audit_type!r}; expected "
            "'random_twin', 'label_permutation', or 'position_permutation'"
        )

    if result.verdict == VERDICT_IDENTIFIABLE:
        exit_code = EXIT_OK
    elif result.verdict == VERDICT_INDISTINGUISHABLE:
        exit_code = EXIT_FAIL
    else:
        exit_code = EXIT_HOLD

    payload = {
        "module": "B_identifiability",
        "schema_version": SCHEMA_VERSION,
        "audit_type": audit_type,
        "verdict": result.verdict,
        "hold_meaning": result.hold_meaning,
        "exit_code": exit_code,
        "result": result,
    }
    _emit_json(payload, args.out)
    return exit_code


# =============================================================================
# Module C: paired-shortcut
# =============================================================================

def _luhn_valid(digits: Sequence[int]) -> bool:
    if len(digits) < 2:
        return False
    total = 0
    for offset, d in enumerate(reversed(digits)):
        if offset % 2 == 1:
            doubled = d * 2
            total += doubled - 9 if doubled > 9 else doubled
        else:
            total += d
    return (total % 10) == 0


def _build_validity_checker(spec: Mapping[str, Any]) -> Callable[[Mapping[str, str]], bool]:
    """Build a safe, declarative item validity predicate from JSON `validity_spec`."""
    if not isinstance(spec, Mapping) or not spec:
        raise ValueError("'validity_spec' must be a non-empty JSON object")

    allowed_keys = {
        "field_in",
        "field_regex",
        "digit_checksum",
        "allowed_records",
        "equality_pairs",
    }
    unknown = sorted(set(spec.keys()) - allowed_keys)
    if unknown:
        raise ValueError(f"Unsupported validity_spec keys: {', '.join(unknown)}")

    field_in: dict[str, set[str]] = {}
    if "field_in" in spec:
        for k, vals in spec["field_in"].items():
            field_in[str(k)] = {str(v) for v in vals}

    field_regex: dict[str, re.Pattern[str]] = {}
    if "field_regex" in spec:
        for k, pattern in spec["field_regex"].items():
            field_regex[str(k)] = re.compile(str(pattern))

    checksum_cfg = spec.get("digit_checksum")
    if checksum_cfg is not None:
        cs_field = str(checksum_cfg["field"])
        cs_mode = str(checksum_cfg["mode"])
        if cs_mode not in {"last_digit_mod10_sum", "sum_mod", "luhn"}:
            raise ValueError(
                f"Unsupported digit_checksum.mode {cs_mode!r}; "
                "expected 'last_digit_mod10_sum', 'sum_mod', or 'luhn'"
            )
        cs_mod = int(checksum_cfg.get("modulus", 10))
        cs_rem = int(checksum_cfg.get("remainder", 0))
    else:
        cs_field = ""
        cs_mode = ""
        cs_mod = 10
        cs_rem = 0

    allowed_records: list[dict[str, str]] | None = None
    if "allowed_records" in spec:
        allowed_records = [
            {str(k): str(v) for k, v in rec.items()} for rec in spec["allowed_records"]
        ]

    equality_pairs: list[tuple[str, str]] = []
    if "equality_pairs" in spec:
        equality_pairs = [(str(a), str(b)) for a, b in spec["equality_pairs"]]

    def _checker(fields_map: Mapping[str, str]) -> bool:
        for k, allowed in field_in.items():
            if fields_map.get(k) not in allowed:
                return False
        for k, pat in field_regex.items():
            val = fields_map.get(k)
            if val is None or pat.fullmatch(val) is None:
                return False
        if cs_mode:
            val = fields_map.get(cs_field, "")
            digits = [int(ch) for ch in val if ch.isdigit()]
            if cs_mode == "last_digit_mod10_sum":
                if len(digits) < 2 or (sum(digits[:-1]) % 10) != digits[-1]:
                    return False
            elif cs_mode == "sum_mod":
                if not digits or (sum(digits) % cs_mod) != cs_rem:
                    return False
            elif cs_mode == "luhn":
                if not _luhn_valid(digits):
                    return False
        for field_a, field_b in equality_pairs:
            if fields_map.get(field_a) != fields_map.get(field_b):
                return False
        if allowed_records is not None:
            normalized = {str(k): str(v) for k, v in fields_map.items()}
            if normalized not in allowed_records:
                return False
        return True

    return _checker


def _cmd_paired_shortcut(args: argparse.Namespace) -> int:
    data = _load_json(args.input)
    checker = _build_validity_checker(data["validity_spec"])

    pairs = [
        LookAlikePair(
            pair_id=str(p["pair_id"]),
            genuine_fields={str(k): str(v) for k, v in p["genuine_fields"].items()},
            fake_fields={str(k): str(v) for k, v in p["fake_fields"].items()},
            changed_field=str(p["changed_field"]),
        )
        for p in data.get("pairs", [])
    ]
    decisions = [
        PairedDecision(
            pair_id=str(d["pair_id"]),
            genuine_accepted=bool(d["genuine_accepted"]),
            fake_accepted=bool(d["fake_accepted"]),
        )
        for d in data.get("decisions", [])
    ]
    null_controls = [
        NullControlRecord(
            control_id=str(nc["control_id"]),
            baseline_value=parse_fraction(
                nc["baseline_value"], field_name=f"null_controls[{nc['control_id']}].baseline_value"
            ),
            intervened_value=parse_fraction(
                nc["intervened_value"],
                field_name=f"null_controls[{nc['control_id']}].intervened_value",
            ),
        )
        for nc in data.get("null_controls", [])
    ]

    report = score_paired_shortcut_audit(
        pairs,
        decisions,
        checker,
        null_controls=null_controls,
        min_valid_pairs=int(data.get("min_valid_pairs", 1)),
        min_paired_pass_rate=parse_fraction(
            data.get("min_paired_pass_rate", "4/5"), field_name="min_paired_pass_rate"
        ),
        max_null_effect=parse_fraction(
            data.get("max_null_effect", "1/20"), field_name="max_null_effect"
        ),
        preserve_format=bool(data.get("preserve_format", True)),
        require_null_controls=bool(data.get("require_null_controls", True)),
    )

    if report.verdict == VERDICT_PASS:
        exit_code = EXIT_OK
    elif report.verdict in {VERDICT_FAIL, VERDICT_FAIL_GENERIC_ARTIFACT}:
        exit_code = EXIT_FAIL
    else:
        exit_code = EXIT_HOLD

    payload = {
        "module": "C_paired_shortcut",
        "schema_version": SCHEMA_VERSION,
        "verdict": report.verdict,
        "hold_meaning": report.hold_meaning,
        "exit_code": exit_code,
        "report": report,
    }
    _emit_json(payload, args.out)
    return exit_code


# =============================================================================
# Module D: verify-receipt & lock-prereg
# =============================================================================

def _parse_prereg_lock(lock_data: Mapping[str, Any]) -> PreregLock:
    if "lock" in lock_data and isinstance(lock_data["lock"], Mapping):
        lock_data = lock_data["lock"]
    return PreregLock(
        prereg_id=str(lock_data["prereg_id"]),
        prereg_lf_sha256=str(lock_data["prereg_lf_sha256"]),
        expected_checks=tuple(str(c) for c in lock_data["expected_checks"]),
        expected_checks_sha256=str(lock_data["expected_checks_sha256"]),
        author=str(lock_data["author"]),
        registered_at_utc=str(lock_data["registered_at_utc"]),
        canonical_repo_root=str(lock_data["canonical_repo_root"]),
        immutable_anchor=str(lock_data["immutable_anchor"]),
    )


def _resolve_relative_path(base_json_path: str | Path, target: str) -> Path:
    p = Path(target)
    if p.is_absolute():
        return p
    return Path(base_json_path).resolve().parent / p


def _cmd_verify_receipt(args: argparse.Namespace) -> int:
    data = _load_json(args.input)

    if "lock" in data:
        lock = _parse_prereg_lock(data["lock"])
    elif "lock_file" in data:
        lock_path = _resolve_relative_path(args.input, str(data["lock_file"]))
        lock = _parse_prereg_lock(_load_json(lock_path))
    else:
        raise ValueError("Input JSON must contain 'lock' or 'lock_file'")

    if "current_prereg_content" in data:
        current_content: str | bytes = str(data["current_prereg_content"])
    elif "current_prereg_file" in data:
        content_path = _resolve_relative_path(args.input, str(data["current_prereg_file"]))
        current_content = content_path.read_bytes()
    else:
        raise ValueError(
            "Input JSON must contain 'current_prereg_content' or 'current_prereg_file'"
        )

    rec_raw = data["receipt"]
    receipt = TestRunReceipt(
        collected_checks=tuple(str(c) for c in rec_raw.get("collected_checks", [])),
        passed_checks=tuple(str(c) for c in rec_raw.get("passed_checks", [])),
        failed_checks=tuple(str(c) for c in rec_raw.get("failed_checks", [])),
        skipped_checks=tuple(str(c) for c in rec_raw.get("skipped_checks", [])),
        exit_code=int(rec_raw.get("exit_code", 0)),
        execution_root=str(rec_raw.get("execution_root", "")),
        executed_at_utc=str(rec_raw.get("executed_at_utc", "")),
        check_author=(
            str(rec_raw["check_author"]) if rec_raw.get("check_author") is not None else None
        ),
        evidence_log_ref=(
            str(rec_raw["evidence_log_ref"])
            if rec_raw.get("evidence_log_ref") is not None
            else None
        ),
    )

    result = verify_test_run_receipt(lock, current_content, receipt)

    if result.status == RECEIPT_MATCHES_EXPECTED:
        exit_code = EXIT_OK
    elif result.status == RECEIPT_FAIL:
        exit_code = EXIT_FAIL
    else:
        exit_code = EXIT_HOLD

    payload = {
        "module": "D_verify_receipt",
        "schema_version": SCHEMA_VERSION,
        "verdict": result.status,
        "hold_meaning": result.hold_meaning,
        "exit_code": exit_code,
        "result": result,
    }
    _emit_json(payload, args.out)
    return exit_code


def _cmd_lock_prereg(args: argparse.Namespace) -> int:
    src_path = Path(args.file)
    if not src_path.is_file():
        raise FileNotFoundError(f"Preregistration file not found: {src_path}")

    raw_bytes = src_path.read_bytes()
    checks = [item.strip() for item in str(args.expected_checks).split(",") if item.strip()]
    if not checks:
        raise ValueError("--expected-checks must contain at least one check name")

    prereg_id = args.prereg_id if args.prereg_id else src_path.stem
    registered_at_utc = (
        args.registered_at_utc
        if args.registered_at_utc
        else datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    )
    lf_hash = compute_lf_sha256(raw_bytes)
    immutable_anchor = (
        args.immutable_anchor if args.immutable_anchor else f"lf-sha256:{lf_hash[:12]}"
    )

    lock = create_prereg_lock(
        prereg_id=prereg_id,
        prereg_content=raw_bytes,
        expected_checks=checks,
        author=str(args.author),
        registered_at_utc=str(registered_at_utc),
        canonical_repo_root=str(args.repo_root),
        immutable_anchor=str(immutable_anchor),
    )

    payload = {
        "module": "D_lock_prereg",
        "schema_version": SCHEMA_VERSION,
        "verdict": "LOCKED",
        "exit_code": EXIT_OK,
        "source_file": str(src_path),
        "lock": lock,
    }
    _emit_json(payload, args.out)
    return EXIT_OK


# =============================================================================
# Parser & Main Entry Point
# =============================================================================

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -B -m audit_kit",
        description=(
            "Model Medicine Clinical Audit Kit CLI (exact Fraction arithmetic, "
            "pure Python 3 stdlib)."
        ),
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"audit_kit {__version__}",
    )

    sub = parser.add_subparsers(dest="command", required=True)

    p_a = sub.add_parser(
        "cusum-decompose",
        help="Module A: Exact Fraction one-sided CUSUM & Kitagawa composition decomposition.",
    )
    p_a.add_argument("--input", required=True, help="Path to input JSON specification.")
    p_a.add_argument("--out", default=None, help="Optional path to write output JSON.")
    p_a.set_defaults(func=_cmd_cusum_decompose)

    p_b = sub.add_parser(
        "identifiability",
        help="Module B: Architecture-matched random twin & permutation identifiability audit.",
    )
    p_b.add_argument("--input", required=True, help="Path to input JSON specification.")
    p_b.add_argument("--out", default=None, help="Optional path to write output JSON.")
    p_b.set_defaults(func=_cmd_identifiability)

    p_c = sub.add_parser(
        "paired-shortcut",
        help="Module C: Paired structural-shortcut & null-control invariance audit.",
    )
    p_c.add_argument("--input", required=True, help="Path to input JSON specification.")
    p_c.add_argument("--out", default=None, help="Optional path to write output JSON.")
    p_c.set_defaults(func=_cmd_paired_shortcut)

    p_d = sub.add_parser(
        "verify-receipt",
        help="Module D: Verify test-run receipt against locked preregistration manifest.",
    )
    p_d.add_argument("--input", required=True, help="Path to input JSON specification.")
    p_d.add_argument("--out", default=None, help="Optional path to write output JSON.")
    p_d.set_defaults(func=_cmd_verify_receipt)

    p_lock = sub.add_parser(
        "lock-prereg",
        help="Module D helper: Lock a preregistration file with canonical LF SHA-256.",
    )
    p_lock.add_argument("--file", required=True, help="Path to preregistration markdown/text file.")
    p_lock.add_argument("--author", required=True, help="Author locking the preregistration.")
    p_lock.add_argument("--repo-root", required=True, help="Canonical repository root path.")
    p_lock.add_argument(
        "--expected-checks",
        required=True,
        help="Comma-separated list of expected check/test IDs.",
    )
    p_lock.add_argument("--prereg-id", default=None, help="Optional preregistration ID.")
    p_lock.add_argument(
        "--registered-at-utc",
        default=None,
        help="Optional ISO-8601 UTC timestamp (defaults to current UTC time).",
    )
    p_lock.add_argument(
        "--immutable-anchor",
        default=None,
        help="Optional git commit SHA or immutable relay ID.",
    )
    p_lock.add_argument("--out", default=None, help="Optional path to write output JSON.")
    p_lock.set_defaults(func=_cmd_lock_prereg)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
    if hasattr(sys.stderr, "reconfigure"):
        try:
            sys.stderr.reconfigure(encoding="utf-8")
        except Exception:
            pass

    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    try:
        return int(args.func(args))
    except (FileNotFoundError, KeyError, ValueError, json.JSONDecodeError) as exc:
        err_payload = {
            "module": args.command,
            "schema_version": SCHEMA_VERSION,
            "verdict": "ERROR",
            "exit_code": EXIT_ERROR,
            "error": f"{type(exc).__name__}: {exc}",
        }
        sys.stderr.write(json.dumps(err_payload, ensure_ascii=False, indent=2) + "\n")
        return EXIT_ERROR
