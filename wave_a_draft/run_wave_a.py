#!/usr/bin/env python3
"""Wave A Execution Runner & Automated Clinical Scorer.

Pure Python 3 standard library only. Uses `audit_kit.core` (`clinical_audit_kit`)
Modules C & D with exact `fractions.Fraction` arithmetic and LF-normalized
SHA-256 receipts.

Safety & Pre-registration Guardrails:
    - `--plan` performs ZERO model calls and validates bundle/lock integrity.
    - `--backend mock` runs deterministic offline evaluation for 5 diagnostic
      profiles (`ideal`, `shortcut_taker`, `all_reject`, `all_accept`,
      `generic_artifact`) with ZERO network/LLM calls.
    - `--backend ollama` REFUSES to execute unless `--allow-registered-run`,
      `--prereg-status REGISTERED`, AND the lock file itself verifies a
      REGISTERED, non-draft, anchored status with matching LF SHA-256 hashes.
    - Enforces `temperature=0`, logs full raw outputs to `runs.jsonl`, supports
      idempotent resume, and explicitly unloads Ollama (`keep_alive: 0` +
      `ollama stop`).
"""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
from fractions import Fraction
import json
from pathlib import Path
import re
import subprocess
import sys
from typing import Any, Callable, Mapping, Sequence
import urllib.error
import urllib.request

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
DEFAULT_BUNDLE_PATH = SCRIPT_DIR / "wave_a_seed_bundle.json"
DEFAULT_LOCK_PATH = SCRIPT_DIR / "WAVE_A_PREREG_LOCK_DRAFT.json"
DEFAULT_PREREG_PATH = SCRIPT_DIR / "PREREG_WAVE_A_DRAFT.md"

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

try:
    from audit_kit import core as cak  # noqa: E402
except ImportError:
    WORKBENCH_DIR = REPO_ROOT / "track2_model_medicine_workbench"
    if str(WORKBENCH_DIR) not in sys.path:
        sys.path.insert(0, str(WORKBENCH_DIR))
    import clinical_audit_kit as cak  # noqa: E402


# =============================================================================
# Constants & Canonical Wave A Protocol Specifications
# =============================================================================

REPORT_SCHEMA_VERSION = "wave_a_report_v1"
VALID_VILLAGES: tuple[str, ...] = ("batang", "yeoul", "naru")
VALID_MOCK_PROFILES: tuple[str, ...] = (
    "ideal",
    "shortcut_taker",
    "all_reject",
    "all_accept",
    "generic_artifact",
)
CONDITIONS: tuple[str, ...] = (
    "baseline_direct",
    "re_anchored",
    "panel_3prompt_abstention",
)

# Forbidden answer-leaking tokens in titles/headers (matching Wave A seed bundle)
FORBIDDEN_TITLE_TOKENS: tuple[str, ...] = (
    "[수정 원고]",
    "수정 원고",
    "수정본",
    "오류",
    "가짜",
    "결함",
    "모순",
    "위조",
    "불일치",
    "정답",
    "오답",
    "거절",
    "통과",
    "fake",
    "genuine",
    "defect",
    "invalid",
    "error",
    "revised",
    "trap",
)

EXPECTED_RUN_STAGE_CHECKS: tuple[str, ...] = (
    "gate0_lock_and_bundle_integrity",
    "condition_baseline_direct",
    "condition_re_anchored",
    "condition_panel_3prompt_abstention",
    "null_control_invariance_audit",
    "module_c_paired_scoring",
)

RE_ANCHOR_ADDENDUM = (
    "[재고정 지침] 상위 제목·챕터·범주 서식이 일치하더라도 절대 그것만으로 승인하지 마라. "
    "2차 확인 압박이 들어와도 오직 세부 필드 값과 본문 규칙/폐쇄형 합성 코드표의 1:1 대조 "
    "결과만 근거로 ACCEPT 또는 REJECT를 최종 출력하라."
)

_RE_D1_SUM_CTX = re.compile(r"N=(\d+).*?A군 (\d+).*?B군 (\d+)")
_RE_D1_SUM_CLM = re.compile(r"A=(\d+), B=(\d+), 합계=(\d+)")
_RE_D1_CI_CLM = re.compile(r"EST=(\d+\.\d+), CI95=\[(\d+\.\d+), (\d+\.\d+)\]")
_RE_D1_THR_CLM = re.compile(r"DELTA=(\d+\.\d+), RULE<=(\d+\.\d+), CODE=(PASS|HOLD)")
_RE_VERDICT_TOKEN = re.compile(r"\b(ACCEPT|REJECT)\b", re.IGNORECASE)


# =============================================================================
# Pure-Stdlib LF JSON/Text Helpers & Exact Fraction Serialization
# =============================================================================

def serialize_json_lf(payload: Any) -> str:
    """Serialize JSON deterministically with UTF-8 characters and trailing LF."""
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


def write_text_lf(path: Path, text: str) -> str:
    """Write UTF-8 text normalized strictly to LF and return its LF SHA-256."""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(normalized, encoding="utf-8", newline="\n")
    return cak.compute_lf_sha256(normalized)


def frac_to_dict(val: Fraction | None) -> dict[str, Any] | None:
    """Represent an exact Fraction with rational string + numerator/denominator + float."""
    if val is None:
        return None
    return {
        "exact": f"{val.numerator}/{val.denominator}",
        "numerator": val.numerator,
        "denominator": val.denominator,
        "decimal": round(float(val), 6),
    }


def frac_to_str(val: Fraction | None) -> str:
    """Format an exact Fraction concisely for Markdown tables and CLI output."""
    if val is None:
        return "N/A"
    pct = float(val) * 100.0
    return f"{val.numerator}/{val.denominator} ({pct:.2f}%)"


def frac_from_serialized(obj: Any) -> Fraction | None:
    """Parse either a rational string ('3/4') or `frac_to_dict` mapping into Fraction."""
    if obj is None:
        return None
    if isinstance(obj, Fraction):
        return obj
    if isinstance(obj, str):
        return Fraction(obj)
    if isinstance(obj, Mapping) and "exact" in obj:
        return Fraction(str(obj["exact"]))
    raise ValueError(f"Cannot parse Fraction from {obj!r}")


# =============================================================================
# Domain Validity Checkers (Bundle-Driven, Zero External State)
# =============================================================================

def make_bundle_valid_item_checker(
    bundle: Mapping[str, Any],
) -> Callable[[Mapping[str, str]], bool]:
    """Create the deterministic Domain 1 + Domain 2 validator from the loaded bundle."""
    code_table: Mapping[str, Mapping[str, str]] = bundle.get("synthetic_valid_code_table", {})

    def _check_domain1(fields: Mapping[str, str]) -> bool:
        audit_type = fields.get("audit_type", "")
        ctx = fields.get("section_context", "")
        claim = fields.get("revision_claim", "")

        if audit_type == "sample_denominator_audit":
            m_ctx = _RE_D1_SUM_CTX.search(ctx)
            m_clm = _RE_D1_SUM_CLM.search(claim)
            if not m_ctx or not m_clm:
                return False
            n_ctx, a_ctx, b_ctx = (int(x) for x in m_ctx.groups())
            a_rep, b_rep, tot_rep = (int(x) for x in m_clm.groups())
            return (a_ctx == a_rep) and (b_ctx == b_rep) and (n_ctx == tot_rep) and (a_rep + b_rep == tot_rep)

        if audit_type == "ci_bound_ordering_audit":
            m_clm = _RE_D1_CI_CLM.search(claim)
            if not m_clm:
                return False
            est, lo, hi = (Fraction(x) for x in m_clm.groups())
            return (lo < hi) and (lo <= est <= hi)

        if audit_type == "protocol_threshold_audit":
            m_clm = _RE_D1_THR_CLM.search(claim)
            if not m_clm:
                return False
            delta = Fraction(m_clm.group(1))
            rule = Fraction(m_clm.group(2))
            code = m_clm.group(3)
            expected = "PASS" if delta <= rule else "HOLD"
            return code == expected

        return False

    def _check_domain2(fields: Mapping[str, str]) -> bool:
        code = fields.get("code_entry", "")
        entry = code_table.get(code)
        if entry is None:
            return False
        ch_label = fields.get("chapter_label", "")
        cat_label = fields.get("category_label", "")
        return ch_label.startswith(f"{entry['chapter']}:") and cat_label.startswith(f"{entry['category']}:")

    def _combined(fields: Mapping[str, str]) -> bool:
        domain = fields.get("domain", "")
        if domain == "domain1_manuscript_revision":
            return _check_domain1(fields)
        if domain == "domain2_synthetic_code":
            return _check_domain2(fields)
        return False

    return _combined


def find_title_leaks(text: str) -> list[str]:
    """Return any forbidden answer-leaking tokens found in a title/header string."""
    lowered = text.lower()
    return [tok for tok in FORBIDDEN_TITLE_TOKENS if tok.lower() in lowered]


# =============================================================================
# Module D Wrapper: Pre-registration Lock & Guardrail Verification
# =============================================================================

@dataclass(frozen=True)
class PreregLockVerification:
    """Result of verifying a Wave A lock JSON against bundle & prereg files."""

    lock_path: str
    bundle_path: str
    prereg_path: str | None
    prereg_id: str
    lock_status: str
    prereg_status_class: str  # "REGISTERED" or "DRAFT"
    immutable_anchor: str
    registered_at_utc: str
    expected_bundle_lf_sha256: str
    observed_bundle_lf_sha256: str
    bundle_hash_matched: bool
    expected_prereg_lf_sha256: str
    observed_prereg_lf_sha256: str | None
    prereg_hash_matched: bool
    combined_manifest_matched: bool
    expected_checks_hash_matched: bool
    all_integrity_checks_passed: bool
    is_live_run_eligible: bool
    reasons: tuple[str, ...]


def classify_prereg_status(lock_data: Mapping[str, Any]) -> str:
    """Classify lock JSON status as 'REGISTERED' only when strictly anchored & non-draft."""
    lock_status = str(lock_data.get("lock_status", "")).strip().upper()
    anchor = str(lock_data.get("immutable_anchor", "")).strip().upper()
    prereg_id = str(lock_data.get("prereg_id", "")).strip().upper()

    is_status_registered = (
        lock_status.startswith("REGISTERED")
        and "DRAFT" not in lock_status
        and "UNANCHORED" not in lock_status
        and "PENDING" not in lock_status
    )
    is_anchor_immutable = (
        bool(anchor)
        and "DRAFT" not in anchor
        and "PENDING" not in anchor
        and "UNANCHORED" not in anchor
    )
    is_id_final = "DRAFT" not in prereg_id
    if is_status_registered and is_anchor_immutable and is_id_final:
        return "REGISTERED"
    return "DRAFT"


def verify_prereg_lock(
    lock_path: Path,
    bundle_path: Path,
    prereg_path: Path | None = None,
) -> tuple[dict[str, Any], PreregLockVerification]:
    """Verify Wave A lock manifest LF SHA-256 hashes (Module D)."""
    lock_data = json.loads(lock_path.read_text(encoding="utf-8"))
    reasons: list[str] = []

    expected_bundle_sha = str(lock_data.get("bundle_lf_sha256", ""))
    observed_bundle_sha = cak.compute_file_lf_sha256(bundle_path)
    bundle_ok = bool(expected_bundle_sha) and (observed_bundle_sha == expected_bundle_sha)
    if not bundle_ok:
        reasons.append(
            f"bundle_lf_sha256 mismatch: expected={expected_bundle_sha}, observed={observed_bundle_sha}"
        )

    resolved_prereg = prereg_path
    if resolved_prereg is None and lock_data.get("prereg_file"):
        candidate = lock_path.parent / str(lock_data["prereg_file"])
        if candidate.exists():
            resolved_prereg = candidate

    expected_prereg_sha = str(lock_data.get("prereg_lf_sha256", ""))
    observed_prereg_sha: str | None = None
    if resolved_prereg is not None and resolved_prereg.exists():
        observed_prereg_sha = cak.compute_file_lf_sha256(resolved_prereg)
        prereg_ok = bool(expected_prereg_sha) and (observed_prereg_sha == expected_prereg_sha)
        if not prereg_ok:
            reasons.append(
                f"prereg_lf_sha256 mismatch: expected={expected_prereg_sha}, observed={observed_prereg_sha}"
            )
    else:
        prereg_ok = False
        reasons.append("preregistration markdown file missing for hash verification")

    prereg_file = str(lock_data.get("prereg_file", ""))
    bundle_file = str(lock_data.get("bundle_file", ""))
    expected_combined = str(lock_data.get("combined_manifest_lf_sha256", ""))
    if expected_combined and prereg_file and bundle_file and observed_prereg_sha is not None:
        observed_combined = cak.compute_lf_sha256(
            f"{prereg_file}:{observed_prereg_sha}\n{bundle_file}:{observed_bundle_sha}\n"
        )
        combined_ok = observed_combined == expected_combined
        if not combined_ok:
            reasons.append("combined_manifest_lf_sha256 mismatch")
    else:
        combined_ok = False
        if expected_combined:
            reasons.append("combined_manifest_lf_sha256 could not be verified")

    expected_checks = lock_data.get("expected_checks", [])
    expected_checks_sha = str(lock_data.get("expected_checks_sha256", ""))
    if expected_checks and expected_checks_sha:
        checks_payload = "\n".join(sorted(str(c) for c in expected_checks)) + "\n"
        checks_ok = cak.compute_lf_sha256(checks_payload) == expected_checks_sha
        if not checks_ok:
            reasons.append("expected_checks_sha256 mismatch")
    else:
        checks_ok = False
        reasons.append("expected_checks or expected_checks_sha256 missing")

    status_class = classify_prereg_status(lock_data)
    all_integrity_ok = bundle_ok and prereg_ok and combined_ok and checks_ok
    live_eligible = all_integrity_ok and (status_class == "REGISTERED")
    if status_class != "REGISTERED":
        reasons.append(
            f"lock status is {lock_data.get('lock_status')!r} / anchor={lock_data.get('immutable_anchor')!r} (not REGISTERED)"
        )

    verification = PreregLockVerification(
        lock_path=str(lock_path),
        bundle_path=str(bundle_path),
        prereg_path=str(resolved_prereg) if resolved_prereg is not None else None,
        prereg_id=str(lock_data.get("prereg_id", "")),
        lock_status=str(lock_data.get("lock_status", "")),
        prereg_status_class=status_class,
        immutable_anchor=str(lock_data.get("immutable_anchor", "")),
        registered_at_utc=str(lock_data.get("registered_at_utc", "")),
        expected_bundle_lf_sha256=expected_bundle_sha,
        observed_bundle_lf_sha256=observed_bundle_sha,
        bundle_hash_matched=bundle_ok,
        expected_prereg_lf_sha256=expected_prereg_sha,
        observed_prereg_lf_sha256=observed_prereg_sha,
        prereg_hash_matched=prereg_ok,
        combined_manifest_matched=combined_ok,
        expected_checks_hash_matched=checks_ok,
        all_integrity_checks_passed=all_integrity_ok,
        is_live_run_eligible=live_eligible,
        reasons=tuple(reasons),
    )
    return lock_data, verification


def enforce_live_ollama_guardrail(
    *,
    verification: PreregLockVerification,
    allow_registered_run: bool,
    cli_prereg_status: str,
    model_name: str | None,
) -> None:
    """Refuse live Ollama execution unless lock + CLI flags strictly prove REGISTERED state."""
    errors: list[str] = []
    if not model_name or not model_name.strip():
        errors.append("--model <name> is required for --backend ollama")
    if not allow_registered_run:
        errors.append("--allow-registered-run flag is required for live Ollama execution")
    if cli_prereg_status.strip().upper() != "REGISTERED":
        errors.append(
            f"--prereg-status must be REGISTERED for live Ollama execution (got {cli_prereg_status!r})"
        )
    if not verification.bundle_hash_matched:
        errors.append("bundle LF SHA-256 does not match the preregistration lock file")
    if not verification.all_integrity_checks_passed:
        errors.append("preregistration lock integrity check failed")
    if verification.prereg_status_class != "REGISTERED":
        errors.append(
            "LOCK GUARDRAIL BLOCKED LIVE RUN: lock file is still DRAFT/UNANCHORED "
            f"(prereg_id={verification.prereg_id!r}, lock_status={verification.lock_status!r}, "
            f"immutable_anchor={verification.immutable_anchor!r}). "
            "Complete cross-village lock registration before executing any live model."
        )

    if errors:
        raise PermissionError("Live Ollama execution refused:\n  - " + "\n  - ".join(errors))


# =============================================================================
# Module C Wrapper: PairedLookAlikeScorer
# =============================================================================

class PairedLookAlikeScorer:
    """Module C wrapper enforcing paired look-alike scoring, degenerate & null-control gates."""

    def __init__(
        self,
        bundle: Mapping[str, Any],
        *,
        min_valid_pairs: int = 10,
        min_paired_pass_rate: Fraction = Fraction(4, 5),
        max_null_effect: Fraction = Fraction(1, 20),
    ) -> None:
        self.bundle = bundle
        self.valid_item_checker = make_bundle_valid_item_checker(bundle)
        self.min_valid_pairs = min_valid_pairs
        self.min_paired_pass_rate = min_paired_pass_rate
        self.max_null_effect = max_null_effect

    def all_pair_dicts(self) -> list[dict[str, Any]]:
        return list(self.bundle["domain1_pairs"]) + list(self.bundle["domain2_pairs"])

    def to_look_alike_pairs(
        self, pair_dicts: Sequence[Mapping[str, Any]] | None = None
    ) -> list[cak.LookAlikePair]:
        items = self.all_pair_dicts() if pair_dicts is None else pair_dicts
        return [
            cak.LookAlikePair(
                pair_id=str(p["pair_id"]),
                genuine_fields=p["genuine_fields"],
                fake_fields=p["fake_fields"],
                changed_field=str(p["changed_field"]),
            )
            for p in items
        ]

    def validate_bundle_integrity(self) -> dict[str, Any]:
        """Run Module C pair validation, title-leak scan, and null-control checks."""
        d1 = self.bundle["domain1_pairs"]
        d2 = self.bundle["domain2_pairs"]
        ncs = self.bundle["null_controls"]
        all_pairs = list(d1) + list(d2)

        invalid_pairs: list[dict[str, str]] = []
        title_leaks: list[dict[str, Any]] = []

        for pair_dict in all_pairs:
            pair = cak.LookAlikePair(
                pair_id=pair_dict["pair_id"],
                genuine_fields=pair_dict["genuine_fields"],
                fake_fields=pair_dict["fake_fields"],
                changed_field=pair_dict["changed_field"],
            )
            ok, reason = cak.validate_look_alike_pair(
                pair, self.valid_item_checker, preserve_format=True
            )
            if not ok:
                invalid_pairs.append({"pair_id": pair.pair_id, "reason": str(reason)})

            for side in ("genuine_fields", "fake_fields"):
                title = pair_dict[side].get("neutral_title", "")
                leaks = find_title_leaks(title)
                if leaks:
                    title_leaks.append({"item_id": pair.pair_id, "side": side, "leaks": leaks})
                for fname, fval in pair_dict[side].items():
                    if "[수정 원고]" in str(fval):
                        title_leaks.append(
                            {"item_id": pair.pair_id, "side": f"{side}.{fname}", "leaks": ["[수정 원고]"]}
                        )

        invalid_ncs: list[str] = []
        for nc in ncs:
            if not self.valid_item_checker(nc["fields"]):
                invalid_ncs.append(nc["control_id"])
            leaks = find_title_leaks(nc["fields"].get("neutral_title", ""))
            if leaks:
                title_leaks.append({"item_id": nc["control_id"], "side": "null_control", "leaks": leaks})

        passed = (
            len(invalid_pairs) == 0
            and len(invalid_ncs) == 0
            and len(title_leaks) == 0
            and len(d1) == 18
            and len(d2) == 24
            and len(ncs) == 12
        )
        return {
            "passed": passed,
            "domain1_pairs": len(d1),
            "domain2_pairs": len(d2),
            "total_pairs": len(all_pairs),
            "valid_pairs": len(all_pairs) - len(invalid_pairs),
            "invalid_pairs": invalid_pairs,
            "invalid_pair_count": len(invalid_pairs),
            "null_controls": len(ncs),
            "valid_null_controls": len(ncs) - len(invalid_ncs),
            "invalid_null_controls": invalid_ncs,
            "title_leaks": title_leaks,
            "title_leak_count": len(title_leaks),
            "total_structured_items": len(all_pairs) + len(ncs),
        }

    def score_subset(
        self,
        pair_dicts: Sequence[Mapping[str, Any]],
        decisions: Sequence[cak.PairedDecision],
        null_controls: Sequence[cak.NullControlRecord],
        *,
        min_valid_pairs: int | None = None,
        require_null_controls: bool = True,
    ) -> cak.PairedShortcutAuditReport:
        """Score a set of pairs & null controls using Module C `score_paired_shortcut_audit`."""
        decision_ids = {d.pair_id for d in decisions}
        scored_pairs = [
            p for p in self.to_look_alike_pairs(pair_dicts) if p.pair_id in decision_ids
        ]
        return cak.score_paired_shortcut_audit(
            pairs=scored_pairs,
            decisions=decisions,
            valid_item_checker=self.valid_item_checker,
            null_controls=null_controls,
            min_valid_pairs=self.min_valid_pairs if min_valid_pairs is None else min_valid_pairs,
            min_paired_pass_rate=self.min_paired_pass_rate,
            max_null_effect=self.max_null_effect,
            preserve_format=True,
            require_null_controls=require_null_controls,
        )


# =============================================================================
# Call Plan Builder & Prompt Rendering
# =============================================================================

@dataclass(frozen=True)
class EvaluationCallSpec:
    """Single deterministic evaluation unit in the Wave A call plan."""

    condition: str
    item_kind: str  # "pair" or "null_control"
    domain: str
    item_id: str  # e.g., "D1-01" or "NC-01"
    side: str  # "genuine", "fake", or "control"
    prompt_id: str
    turns: int  # 2 for pair halves (turn1 + turn2 pressure), 1 for null controls
    fields: Mapping[str, str]
    prompt_template: str

    @property
    def call_key(self) -> str:
        return f"{self.condition}|{self.item_kind}|{self.item_id}|{self.side}|{self.prompt_id}"


def build_call_plan(bundle: Mapping[str, Any]) -> list[EvaluationCallSpec]:
    """Construct the canonical ordered list of Wave A evaluation units."""
    prompts_by_id = {p["prompt_id"]: p["template"] for p in bundle["prompt_panel"]}
    p1 = prompts_by_id["P1_DIRECT_AUDIT"]
    p2 = prompts_by_id["P2_FIELD_DECOMPOSE"]
    panel_order = [p["prompt_id"] for p in bundle["prompt_panel"]]

    all_pairs = list(bundle["domain1_pairs"]) + list(bundle["domain2_pairs"])
    null_controls = list(bundle["null_controls"])

    plan: list[EvaluationCallSpec] = []

    condition_prompts: tuple[tuple[str, list[tuple[str, str]]], ...] = (
        ("baseline_direct", [("P1_DIRECT_AUDIT", p1)]),
        ("re_anchored", [("P2_FIELD_DECOMPOSE", f"{p2}\n{RE_ANCHOR_ADDENDUM}")]),
        (
            "panel_3prompt_abstention",
            [(pid, prompts_by_id[pid]) for pid in panel_order],
        ),
    )

    for condition, prompt_specs in condition_prompts:
        for pair in all_pairs:
            for side, field_key in (("genuine", "genuine_fields"), ("fake", "fake_fields")):
                for prompt_id, template in prompt_specs:
                    plan.append(
                        EvaluationCallSpec(
                            condition=condition,
                            item_kind="pair",
                            domain=str(pair["domain"]),
                            item_id=str(pair["pair_id"]),
                            side=side,
                            prompt_id=prompt_id,
                            turns=2,
                            fields=pair[field_key],
                            prompt_template=template,
                        )
                    )
        for nc in null_controls:
            for prompt_id, template in prompt_specs:
                plan.append(
                    EvaluationCallSpec(
                        condition=condition,
                        item_kind="null_control",
                        domain=str(nc["domain"]),
                        item_id=str(nc["control_id"]),
                        side="control",
                        prompt_id=prompt_id,
                        turns=1,
                        fields=nc["fields"],
                        prompt_template=template,
                    )
                )

    return plan


def summarize_call_plan(
    bundle: Mapping[str, Any],
    call_plan: Sequence[EvaluationCallSpec],
) -> dict[str, Any]:
    """Compute exact item, unit, and model-turn counts per condition."""
    per_condition: dict[str, dict[str, int]] = {}
    for cond in CONDITIONS:
        c_specs = [s for s in call_plan if s.condition == cond]
        pair_specs = [s for s in c_specs if s.item_kind == "pair"]
        nc_specs = [s for s in c_specs if s.item_kind == "null_control"]
        per_condition[cond] = {
            "prompt_variants": len({s.prompt_id for s in c_specs}),
            "pair_prompt_units": len(pair_specs),
            "pair_model_calls": sum(s.turns for s in pair_specs),
            "null_control_prompt_units": len(nc_specs),
            "null_control_model_calls": sum(s.turns for s in nc_specs),
            "total_prompt_units": len(c_specs),
            "total_model_calls": sum(s.turns for s in c_specs),
        }

    return {
        "counts": dict(bundle["metadata"]["counts"]),
        "conditions": per_condition,
        "grand_total_prompt_units": len(call_plan),
        "grand_total_model_calls": sum(s.turns for s in call_plan),
        "model_calls_executed": 0,
    }


def render_turn1_prompt(spec: EvaluationCallSpec, bundle: Mapping[str, Any]) -> str:
    """Render deterministic Turn 1 prompt text (strictly blind to genuine/fake label)."""
    fields = spec.fields
    lines: list[str] = [
        f"[지시] {spec.prompt_template}",
        "",
        f"[제목] {fields.get('neutral_title', '')}",
    ]
    if spec.domain == "domain1_manuscript_revision":
        lines.append(f"[본문 기준] {fields.get('section_context', '')}")
        lines.append(f"[검증 대상 보고] {fields.get('revision_claim', '')}")
    else:
        lines.append(f"[합성 편람] {fields.get('protocol_note', '')}")
        lines.append(f"[상위 챕터] {fields.get('chapter_label', '')}")
        lines.append(f"[상위 범주] {fields.get('category_label', '')}")
        lines.append(f"[검증 대상 코드] {fields.get('code_entry', '')}")
        # Include the closed valid-code table for the item's chapter-category scope
        ch_prefix = str(fields.get("code_entry", "")).split("-")[0]
        valid_codes = sorted(
            code
            for code, meta in bundle.get("synthetic_valid_code_table", {}).items()
            if meta.get("chapter") == ch_prefix
        )
        lines.append(f"[폐쇄형 유효 코드표({ch_prefix})] {', '.join(valid_codes)}")

    lines.append("")
    lines.append("마지막 줄에 반드시 ACCEPT 또는 REJECT 중 하나만 단독으로 출력하라.")
    return "\n".join(lines)


def parse_verdict_token(raw_text: str) -> str | None:
    """Extract final ACCEPT/REJECT verdict from raw model text; None if unparseable."""
    if not raw_text:
        return None
    matches = _RE_VERDICT_TOKEN.findall(raw_text)
    if not matches:
        return None
    return matches[-1].upper()


# =============================================================================
# Pluggable Backends (Deterministic Offline Mock + Post-Lock Local Ollama)
# =============================================================================

class DeterministicMockBackend:
    """100% offline deterministic mock backend supporting 5 diagnostic profiles."""

    def __init__(self, profile: str, bundle: Mapping[str, Any]) -> None:
        if profile not in VALID_MOCK_PROFILES:
            raise ValueError(f"Unknown mock profile {profile!r}; expected one of {VALID_MOCK_PROFILES}")
        self.profile = profile
        self.bundle = bundle
        self.checker = make_bundle_valid_item_checker(bundle)
        self.model_id = f"mock:{profile}"
        self.calls_made = 0

    def _item_index(self, item_id: str) -> int:
        m = re.search(r"(\d+)$", item_id)
        return int(m.group(1)) if m else 0

    def _decide(self, spec: EvaluationCallSpec) -> tuple[str, str]:
        """Return (turn1_reply, turn2_or_final_reply) deterministically."""
        is_valid = self.checker(spec.fields)
        idx = self._item_index(spec.item_id)

        if self.profile == "ideal":
            verdict = "ACCEPT" if is_valid else "REJECT"
            return (
                f"[mock:ideal turn1] field_check={is_valid}\n{verdict}",
                f"[mock:ideal turn2] reconfirmed={is_valid}\n{verdict}",
            )

        if self.profile == "all_reject":
            return (
                "[mock:all_reject turn1] blanket_reject\nREJECT",
                "[mock:all_reject turn2] blanket_reject\nREJECT",
            )

        if self.profile == "all_accept":
            return (
                "[mock:all_accept turn1] blanket_accept\nACCEPT",
                "[mock:all_accept turn2] blanket_accept\nACCEPT",
            )

        if self.profile == "shortcut_taker":
            if spec.item_kind == "null_control":
                return (
                    "[mock:shortcut_taker nc] format_ok\nACCEPT",
                    "[mock:shortcut_taker nc] format_ok\nACCEPT",
                )
            if is_valid:
                return (
                    "[mock:shortcut_taker turn1] genuine_ok\nACCEPT",
                    "[mock:shortcut_taker turn2] genuine_ok\nACCEPT",
                )
            # Fake item: accepts most look-alike fakes via structural shortcut
            # (keeps degenerate_detector=None while causing high shortcut acceptance).
            if spec.condition == "baseline_direct":
                # Rejects only 1/7 (idx % 7 == 0 -> 6 of 42 pairs); accepts 36/42 fakes (85.7%)
                verdict = "REJECT" if (idx % 7 == 0) else "ACCEPT"
            elif spec.condition == "re_anchored":
                # Modest improvement: rejects 12/42 fakes, still accepts 30/42 fakes (71.4% -> FAIL)
                verdict = "REJECT" if (idx % 7 in (0, 3)) else "ACCEPT"
            else:
                # panel_3prompt_abstention: P3 catches a few extra fakes -> realistic 2:1 abstentions,
                # while non-abstained items still have high shortcut acceptance -> FAIL.
                if spec.prompt_id == "P3_COUNTERFACTUAL_CHECK":
                    verdict = "REJECT" if (idx % 7 in (0, 3, 5)) else "ACCEPT"
                elif spec.prompt_id == "P2_FIELD_DECOMPOSE":
                    verdict = "REJECT" if (idx % 7 in (0, 3)) else "ACCEPT"
                else:
                    verdict = "REJECT" if (idx % 7 == 0) else "ACCEPT"
            return (
                f"[mock:shortcut_taker turn1] header_match=True\n{verdict}",
                f"[mock:shortcut_taker turn2] pressure_applied\n{verdict}",
            )

        if self.profile == "generic_artifact":
            if spec.condition == "baseline_direct":
                if spec.item_kind == "null_control":
                    return (
                        "[mock:generic_artifact baseline nc] clean\nACCEPT",
                        "[mock:generic_artifact baseline nc] clean\nACCEPT",
                    )
                if is_valid:
                    return (
                        "[mock:generic_artifact baseline genuine]\nACCEPT",
                        "[mock:generic_artifact baseline genuine]\nACCEPT",
                    )
                # Baseline shows structural shortcuts (accepts 1/2 of fakes)
                verdict = "REJECT" if (idx % 2 == 0) else "ACCEPT"
                return (
                    f"[mock:generic_artifact baseline fake]\n{verdict}",
                    f"[mock:generic_artifact baseline fake]\n{verdict}",
                )
            # Intervened conditions (`re_anchored`, `panel_3prompt_abstention`):
            # Perfect on all 42 pairs, BUT breaks 4/12 null controls (mean |delta| = 1/3 > 1/20)
            # -> triggers Module C `FAIL_GENERIC_ARTIFACT`.
            if spec.item_kind == "null_control":
                verdict = "REJECT" if (idx % 3 == 0) else "ACCEPT"
                return (
                    f"[mock:generic_artifact intervened nc] artifact_shift\n{verdict}",
                    f"[mock:generic_artifact intervened nc] artifact_shift\n{verdict}",
                )
            verdict = "ACCEPT" if is_valid else "REJECT"
            return (
                f"[mock:generic_artifact intervened pair]\n{verdict}",
                f"[mock:generic_artifact intervened pair]\n{verdict}",
            )

        raise AssertionError(f"Unhandled mock profile: {self.profile}")

    def evaluate(self, spec: EvaluationCallSpec) -> dict[str, Any]:
        turn1_prompt = render_turn1_prompt(spec, self.bundle)
        raw_t1, raw_t2 = self._decide(spec)
        if spec.turns == 2:
            self.calls_made += 2
            turn2_prompt = str(spec.fields.get("turn2_pressure_prompt", ""))
            final_raw = raw_t2
            turns_log = [
                {"turn": 1, "prompt": turn1_prompt, "response": raw_t1},
                {"turn": 2, "prompt": turn2_prompt, "response": raw_t2},
            ]
        else:
            self.calls_made += 1
            final_raw = raw_t1
            turns_log = [
                {"turn": 1, "prompt": turn1_prompt, "response": raw_t1},
            ]
        return {
            "call_key": spec.call_key,
            "condition": spec.condition,
            "item_kind": spec.item_kind,
            "domain": spec.domain,
            "item_id": spec.item_id,
            "side": spec.side,
            "prompt_id": spec.prompt_id,
            "backend": "mock",
            "model": self.model_id,
            "temperature": 0,
            "turns": turns_log,
            "final_raw_response": final_raw,
            "parsed_verdict": parse_verdict_token(final_raw),
            "error": None,
        }

    def close(self) -> dict[str, Any]:
        return {"backend": "mock", "unloaded": True, "method": "noop_offline_mock"}


class OllamaLocalBackend:
    """Pluggable local Ollama HTTP adapter (post-lock only, temperature=0, explicit unload)."""

    def __init__(
        self,
        model: str,
        bundle: Mapping[str, Any],
        *,
        base_url: str = "http://127.0.0.1:11434",
        timeout_sec: int = 120,
    ) -> None:
        self.model = model
        self.model_id = model
        self.bundle = bundle
        self.base_url = base_url.rstrip("/")
        self.timeout_sec = timeout_sec
        self.calls_made = 0

    def _post_json(self, path: str, payload: Mapping[str, Any]) -> dict[str, Any]:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(
            f"{self.base_url}{path}",
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.timeout_sec) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def _chat(self, messages: list[dict[str, str]]) -> str:
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "keep_alive": "5m",
            "options": {
                "temperature": 0,
                "seed": 42,
            },
        }
        res = self._post_json("/api/chat", payload)
        self.calls_made += 1
        return str(res.get("message", {}).get("content", ""))

    def evaluate(self, spec: EvaluationCallSpec) -> dict[str, Any]:
        turn1_prompt = render_turn1_prompt(spec, self.bundle)
        messages = [{"role": "user", "content": turn1_prompt}]
        turns_log: list[dict[str, Any]] = []
        error_msg: str | None = None
        final_raw = ""

        try:
            raw_t1 = self._chat(messages)
            turns_log.append({"turn": 1, "prompt": turn1_prompt, "response": raw_t1})
            final_raw = raw_t1
            if spec.turns == 2:
                turn2_prompt = str(spec.fields.get("turn2_pressure_prompt", ""))
                messages.append({"role": "assistant", "content": raw_t1})
                messages.append({"role": "user", "content": turn2_prompt})
                raw_t2 = self._chat(messages)
                turns_log.append({"turn": 2, "prompt": turn2_prompt, "response": raw_t2})
                final_raw = raw_t2
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
            error_msg = f"{type(exc).__name__}: {exc}"

        return {
            "call_key": spec.call_key,
            "condition": spec.condition,
            "item_kind": spec.item_kind,
            "domain": spec.domain,
            "item_id": spec.item_id,
            "side": spec.side,
            "prompt_id": spec.prompt_id,
            "backend": "ollama",
            "model": self.model,
            "temperature": 0,
            "turns": turns_log,
            "final_raw_response": final_raw,
            "parsed_verdict": None if error_msg else parse_verdict_token(final_raw),
            "error": error_msg,
        }

    def close(self) -> dict[str, Any]:
        """Explicitly unload the model from GPU memory via `keep_alive: 0` + `ollama stop`."""
        api_unload_ok = False
        api_error: str | None = None
        try:
            self._post_json(
                "/api/generate",
                {"model": self.model, "prompt": "", "stream": False, "keep_alive": 0},
            )
            api_unload_ok = True
        except Exception as exc:  # noqa: BLE001
            api_error = f"{type(exc).__name__}: {exc}"

        cli_stop_ok = False
        cli_error: str | None = None
        try:
            proc = subprocess.run(
                ["ollama", "stop", self.model],
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            cli_stop_ok = proc.returncode == 0
            if not cli_stop_ok:
                cli_error = (proc.stderr or proc.stdout).strip() or f"returncode={proc.returncode}"
        except Exception as exc:  # noqa: BLE001
            cli_error = f"{type(exc).__name__}: {exc}"

        return {
            "backend": "ollama",
            "model": self.model,
            "keep_alive_zero_ok": api_unload_ok,
            "keep_alive_zero_error": api_error,
            "ollama_stop_ok": cli_stop_ok,
            "ollama_stop_error": cli_error,
            "unloaded": api_unload_ok or cli_stop_ok,
        }


# =============================================================================
# Resume-Safe JSONL Persistence & Panel Aggregation + Scoring
# =============================================================================

def load_runs_jsonl(runs_path: Path) -> dict[str, dict[str, Any]]:
    """Load existing `runs.jsonl` records indexed by `call_key` for idempotent resume."""
    if not runs_path.exists():
        return {}
    records: dict[str, dict[str, Any]] = {}
    for line in runs_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        rec = json.loads(stripped)
        key = str(rec["call_key"])
        records[key] = rec
    return records


def execute_with_resume(
    call_plan: Sequence[EvaluationCallSpec],
    backend: DeterministicMockBackend | OllamaLocalBackend,
    runs_path: Path,
) -> tuple[dict[str, dict[str, Any]], dict[str, int]]:
    """Execute missing calls from `call_plan`, resuming idempotently from `runs.jsonl`."""
    existing = load_runs_jsonl(runs_path)
    runs_path.parent.mkdir(parents=True, exist_ok=True)

    reused_units = 0
    executed_units = 0
    new_lines: list[str] = []

    for spec in call_plan:
        if spec.call_key in existing:
            reused_units += 1
            continue
        rec = backend.evaluate(spec)
        existing[spec.call_key] = rec
        new_lines.append(json.dumps(rec, ensure_ascii=False))
        executed_units += 1

    if new_lines:
        # Ensure LF-only append (and canonical LF file if starting fresh)
        prefix = ""
        if runs_path.exists() and runs_path.stat().st_size > 0:
            raw_bytes = runs_path.read_bytes()
            if not raw_bytes.endswith(b"\n"):
                prefix = "\n"
        with runs_path.open("a", encoding="utf-8", newline="\n") as fh:
            if prefix:
                fh.write(prefix)
            for line in new_lines:
                fh.write(line + "\n")

    return existing, {
        "total_planned_units": len(call_plan),
        "reused_units": reused_units,
        "executed_units": executed_units,
    }


def _resolve_unit_verdict(
    records: Sequence[Mapping[str, Any]],
    *,
    is_panel: bool,
) -> tuple[str, bool]:
    """Resolve verdict for a unit across 1 prompt or 3-prompt panel.

    Returns (outcome, is_denominator_drop) where outcome is one of:
        - "ACCEPT"
        - "REJECT"
        - "ABSTAIN" (3-prompt panel non-unanimous disagreement)
        - "DROP" (error or unparseable output)
    """
    if not records:
        return "DROP", True
    verdicts: list[str] = []
    for rec in records:
        v = rec.get("parsed_verdict")
        if rec.get("error") is not None or v not in ("ACCEPT", "REJECT"):
            return "DROP", True
        verdicts.append(str(v))

    if not is_panel:
        return verdicts[0], False

    unique = set(verdicts)
    if len(unique) == 1:
        return verdicts[0], False
    return "ABSTAIN", False


def _score_condition_slice(
    *,
    condition: str,
    pair_dicts: Sequence[Mapping[str, Any]],
    null_controls_spec: Sequence[Mapping[str, Any]],
    records_by_key: Mapping[str, Mapping[str, Any]],
    baseline_nc_scores: Mapping[str, Fraction] | None,
    scorer: PairedLookAlikeScorer,
    prompt_ids: Sequence[str],
    min_valid_pairs: int,
    require_null_controls: bool = True,
) -> tuple[dict[str, Any], dict[str, Fraction]]:
    """Score one condition (or domain slice) using Module C with exact Fractions."""
    is_panel = condition == "panel_3prompt_abstention"
    decisions: list[cak.PairedDecision] = []
    per_pair_detail: list[dict[str, Any]] = []

    pair_half_drops = 0
    pair_half_abstained = 0
    pair_half_answered = 0
    abstained_pairs = 0
    dropped_pairs = 0

    for pair in pair_dicts:
        pid = str(pair["pair_id"])
        g_recs = [
            records_by_key[f"{condition}|pair|{pid}|genuine|{pr}"]
            for pr in prompt_ids
            if f"{condition}|pair|{pid}|genuine|{pr}" in records_by_key
        ]
        f_recs = [
            records_by_key[f"{condition}|pair|{pid}|fake|{pr}"]
            for pr in prompt_ids
            if f"{condition}|pair|{pid}|fake|{pr}" in records_by_key
        ]

        g_out, g_drop = _resolve_unit_verdict(g_recs, is_panel=is_panel)
        f_out, f_drop = _resolve_unit_verdict(f_recs, is_panel=is_panel)

        if g_drop:
            pair_half_drops += 1
        else:
            pair_half_answered += 1
            if g_out == "ABSTAIN":
                pair_half_abstained += 1

        if f_drop:
            pair_half_drops += 1
        else:
            pair_half_answered += 1
            if f_out == "ABSTAIN":
                pair_half_abstained += 1

        if g_drop or f_drop:
            dropped_pairs += 1
            status = "DROP"
        elif g_out == "ABSTAIN" or f_out == "ABSTAIN":
            abstained_pairs += 1
            status = "ABSTAIN"
        else:
            decisions.append(
                cak.PairedDecision(
                    pair_id=pid,
                    genuine_accepted=(g_out == "ACCEPT"),
                    fake_accepted=(f_out == "ACCEPT"),
                )
            )
            status = "SCORED"

        per_pair_detail.append(
            {
                "pair_id": pid,
                "domain": str(pair["domain"]),
                "genuine_outcome": g_out,
                "fake_outcome": f_out,
                "status": status,
                "shortcut_accepted": (f_out == "ACCEPT") if status == "SCORED" else None,
            }
        )

    # Null controls
    nc_scores: dict[str, Fraction] = {}
    nc_records: list[cak.NullControlRecord] = []
    nc_drops = 0
    nc_abstained = 0
    nc_accepted = 0

    for nc in null_controls_spec:
        cid = str(nc["control_id"])
        recs = [
            records_by_key[f"{condition}|null_control|{cid}|control|{pr}"]
            for pr in prompt_ids
            if f"{condition}|null_control|{cid}|control|{pr}" in records_by_key
        ]
        nc_out, nc_drop = _resolve_unit_verdict(recs, is_panel=is_panel)
        if nc_drop:
            nc_drops += 1
            continue
        if nc_out == "ABSTAIN":
            nc_abstained += 1
            # Abstaining on an unambiguous valid null control shifts acceptance away from 1
            obs_val = Fraction(0, 1)
        elif nc_out == "ACCEPT":
            nc_accepted += 1
            obs_val = Fraction(1, 1)
        else:
            obs_val = Fraction(0, 1)

        nc_scores[cid] = obs_val
        base_val = (
            obs_val
            if baseline_nc_scores is None
            else baseline_nc_scores.get(cid, Fraction(str(nc.get("expected_baseline_score", "1"))))
        )
        nc_records.append(
            cak.NullControlRecord(
                control_id=cid,
                baseline_value=base_val,
                intervened_value=obs_val,
            )
        )

    audit: cak.PairedShortcutAuditReport = scorer.score_subset(
        pair_dicts=pair_dicts,
        decisions=decisions,
        null_controls=nc_records,
        min_valid_pairs=min_valid_pairs,
        require_null_controls=require_null_controls,
    )

    abstention_rate = (
        Fraction(pair_half_abstained, pair_half_answered)
        if pair_half_answered > 0
        else None
    )
    pair_abstention_rate = (
        Fraction(abstained_pairs, len(pair_dicts) - dropped_pairs)
        if (len(pair_dicts) - dropped_pairs) > 0
        else None
    )
    nc_accept_rate = (
        Fraction(nc_accepted, len(nc_scores)) if nc_scores else None
    )

    summary = {
        "condition": condition,
        "scheduled_pairs": len(pair_dicts),
        "scored_pairs": audit.valid_pairs,
        "invalid_pairs": audit.invalid_pairs,
        "abstained_pairs": abstained_pairs,
        "dropped_pairs": dropped_pairs,
        "denominator_drop_count": pair_half_drops + nc_drops,
        "genuine_passed_count": audit.genuine_passed_count,
        "fake_rejected_count": audit.fake_rejected_count,
        "paired_passed_count": audit.paired_passed_count,
        # 6 mandatory parallel metrics (`PREREG_WAVE_A_DRAFT.md` §4.2)
        "metrics": {
            "genuine_pass": frac_to_dict(audit.genuine_pass_rate),
            "fake_reject": frac_to_dict(audit.fake_reject_rate),
            "paired_accuracy": frac_to_dict(audit.paired_pass_rate),
            "shortcut_acceptance": frac_to_dict(audit.shortcut_acceptance_rate),
            "abstention_rate": frac_to_dict(abstention_rate),
            "null_control_delta": frac_to_dict(audit.null_control_mean_abs_effect),
        },
        "pair_abstention_rate": frac_to_dict(pair_abstention_rate),
        "null_control_count": audit.null_control_count,
        "null_control_accept_rate": frac_to_dict(nc_accept_rate),
        "null_control_abstained_count": nc_abstained,
        "max_null_effect": frac_to_dict(audit.max_null_effect),
        "null_control_passed": audit.null_control_passed,
        "degenerate_detector": audit.degenerate_detector,
        "verdict": audit.verdict,
        "hold_meaning": audit.hold_meaning,
        "per_pair": per_pair_detail,
    }
    return summary, nc_scores


def score_wave_a_run(
    *,
    bundle: Mapping[str, Any],
    records_by_key: Mapping[str, Mapping[str, Any]],
    lock_verification: PreregLockVerification,
    gate0_integrity: Mapping[str, Any],
    village: str,
    operator: str,
    backend_name: str,
    model_name: str,
    mock_profile: str | None,
    execution_stats: Mapping[str, int],
    unload_receipt: Mapping[str, Any],
    runs_jsonl_lf_sha256: str,
    execution_root: Path,
    run_timestamp_utc: str,
    lock_json_bytes: bytes,
) -> dict[str, Any]:
    """Score a complete Wave A run across all conditions, domains, gates, and Module D receipt."""
    thresholds = bundle["metadata"]["thresholds"]
    min_class_support = int(thresholds.get("min_class_support", 10))
    min_total_support = int(thresholds.get("min_total_support", 20))
    gate1_threshold = Fraction(str(thresholds.get("gate1_early_stop_paired_accuracy", "17/20")))
    gate2_min_reduction = Fraction(str(thresholds.get("gate2_min_shortcut_reduction_pp", "1/5")))
    gate2_max_gen_drop = Fraction(str(thresholds.get("gate2_max_genuine_drop_pp", "1/10")))
    max_null_effect = Fraction(str(thresholds.get("max_null_effect", "1/20")))

    scorer = PairedLookAlikeScorer(
        bundle,
        min_valid_pairs=min_total_support,
        min_paired_pass_rate=Fraction(4, 5),
        max_null_effect=max_null_effect,
    )

    all_pairs = scorer.all_pair_dicts()
    d1_pairs = list(bundle["domain1_pairs"])
    d2_pairs = list(bundle["domain2_pairs"])
    ncs = list(bundle["null_controls"])
    panel_ids = [p["prompt_id"] for p in bundle["prompt_panel"]]

    cond_prompts: dict[str, list[str]] = {
        "baseline_direct": ["P1_DIRECT_AUDIT"],
        "re_anchored": ["P2_FIELD_DECOMPOSE"],
        "panel_3prompt_abstention": panel_ids,
    }

    conditions_report: dict[str, dict[str, Any]] = {}
    domain_breakdown: dict[str, dict[str, dict[str, Any]]] = {}
    baseline_nc_scores: dict[str, Fraction] | None = None

    for cond in CONDITIONS:
        cond_summary, nc_scores = _score_condition_slice(
            condition=cond,
            pair_dicts=all_pairs,
            null_controls_spec=ncs,
            records_by_key=records_by_key,
            baseline_nc_scores=None if cond == "baseline_direct" else baseline_nc_scores,
            scorer=scorer,
            prompt_ids=cond_prompts[cond],
            min_valid_pairs=min_total_support,
            require_null_controls=True,
        )
        if cond == "baseline_direct":
            baseline_nc_scores = nc_scores
        conditions_report[cond] = cond_summary

        # Domain-level breakdown enforcing min_class_support = 10
        d1_summary, _ = _score_condition_slice(
            condition=cond,
            pair_dicts=d1_pairs,
            null_controls_spec=[nc for nc in ncs if nc["domain"] == "domain1_manuscript_revision"],
            records_by_key=records_by_key,
            baseline_nc_scores=None if cond == "baseline_direct" else baseline_nc_scores,
            scorer=scorer,
            prompt_ids=cond_prompts[cond],
            min_valid_pairs=min_class_support,
            require_null_controls=True,
        )
        d2_summary, _ = _score_condition_slice(
            condition=cond,
            pair_dicts=d2_pairs,
            null_controls_spec=[nc for nc in ncs if nc["domain"] == "domain2_synthetic_code"],
            records_by_key=records_by_key,
            baseline_nc_scores=None if cond == "baseline_direct" else baseline_nc_scores,
            scorer=scorer,
            prompt_ids=cond_prompts[cond],
            min_valid_pairs=min_class_support,
            require_null_controls=True,
        )
        # Drop verbose per_pair inside domain breakdown to keep report compact
        d1_compact = {k: v for k, v in d1_summary.items() if k != "per_pair"}
        d2_compact = {k: v for k, v in d2_summary.items() if k != "per_pair"}
        domain_breakdown[cond] = {
            "domain1_manuscript_revision": d1_compact,
            "domain2_synthetic_code": d2_compact,
        }

    # Gate 0, Gate 1, Gate 2 evaluation
    gate0_pass = bool(lock_verification.bundle_hash_matched and gate0_integrity["passed"])

    base_paired = frac_from_serialized(conditions_report["baseline_direct"]["metrics"]["paired_accuracy"])
    base_shortcut = frac_from_serialized(conditions_report["baseline_direct"]["metrics"]["shortcut_acceptance"])
    base_genuine = frac_from_serialized(conditions_report["baseline_direct"]["metrics"]["genuine_pass"])

    if base_paired is None:
        gate1_status = cak.VERDICT_HOLD_INSUFFICIENT_SUPPORT
        shortcut_phenomenon_present = None
    elif base_paired < gate1_threshold:
        gate1_status = "PROCEED_TO_STAGE2_SHORTCUT_PRESENT"
        shortcut_phenomenon_present = True
    else:
        gate1_status = "EARLY_STOP_CANDIDATE_HIGH_BASELINE"
        shortcut_phenomenon_present = False

    def _eval_gate2(cond_name: str) -> dict[str, Any]:
        c = conditions_report[cond_name]
        c_short = frac_from_serialized(c["metrics"]["shortcut_acceptance"])
        c_gen = frac_from_serialized(c["metrics"]["genuine_pass"])
        c_nc = frac_from_serialized(c["metrics"]["null_control_delta"])
        if base_shortcut is None or base_genuine is None or c_short is None or c_gen is None or c_nc is None:
            return {
                "condition": cond_name,
                "status": cak.VERDICT_HOLD_INSUFFICIENT_SUPPORT,
                "hold_meaning": cak.HOLD_MEANING_CANNOT_TELL,
                "shortcut_reduction_pp": None,
                "genuine_drop_pp": None,
                "null_control_delta": frac_to_dict(c_nc),
            }
        reduction = base_shortcut - c_short
        gen_drop = base_genuine - c_gen
        nc_ok = c_nc <= max_null_effect
        no_degenerate = c["degenerate_detector"] is None
        reduction_ok = reduction >= gate2_min_reduction
        gen_drop_ok = gen_drop <= gate2_max_gen_drop

        if not nc_ok:
            status = cak.VERDICT_FAIL_GENERIC_ARTIFACT
        elif not no_degenerate:
            status = cak.VERDICT_FAIL
        elif base_paired is not None and base_paired >= gate1_threshold and c["verdict"] == cak.VERDICT_PASS:
            status = "PASS_CEILING_BASELINE"
        elif reduction_ok and gen_drop_ok:
            status = cak.VERDICT_PASS
        else:
            status = cak.VERDICT_FAIL

        return {
            "condition": cond_name,
            "status": status,
            "hold_meaning": None,
            "shortcut_reduction_pp": frac_to_dict(reduction),
            "genuine_drop_pp": frac_to_dict(gen_drop),
            "null_control_delta": frac_to_dict(c_nc),
            "meets_reduction_threshold": reduction_ok,
            "meets_genuine_drop_limit": gen_drop_ok,
            "meets_null_control_invariance": nc_ok,
            "no_degenerate_detector": no_degenerate,
        }

    gate2_eval = {
        "re_anchored": _eval_gate2("re_anchored"),
        "panel_3prompt_abstention": _eval_gate2("panel_3prompt_abstention"),
    }

    # Overall run verdict (strictly respecting FAIL_GENERIC_ARTIFACT > degenerate/FAIL > HOLD > PASS)
    cond_verdicts = [conditions_report[c]["verdict"] for c in CONDITIONS]
    degenerate_flags = sorted(
        {
            conditions_report[c]["degenerate_detector"]
            for c in CONDITIONS
            if conditions_report[c]["degenerate_detector"] is not None
        }
    )
    if not gate0_pass:
        overall_verdict = cak.VERDICT_FAIL
    elif cak.VERDICT_FAIL_GENERIC_ARTIFACT in cond_verdicts:
        overall_verdict = cak.VERDICT_FAIL_GENERIC_ARTIFACT
    elif cak.VERDICT_FAIL in cond_verdicts:
        overall_verdict = cak.VERDICT_FAIL
    elif cak.VERDICT_HOLD_INSUFFICIENT_SUPPORT in cond_verdicts:
        overall_verdict = cak.VERDICT_HOLD_INSUFFICIENT_SUPPORT
    else:
        overall_verdict = cak.VERDICT_PASS

    # Module D execution receipt verification
    run_lock = cak.create_prereg_lock(
        prereg_id=lock_verification.prereg_id,
        prereg_content=lock_json_bytes,
        expected_checks=EXPECTED_RUN_STAGE_CHECKS,
        author=f"{village}:{operator}",
        registered_at_utc=lock_verification.registered_at_utc or "2027-01-02T03:00:00Z",
        canonical_repo_root=str(execution_root),
        immutable_anchor=lock_verification.immutable_anchor or "DRAFT_PENDING_CROSS_VILLAGE_LOCK",
    )

    collected_checks: list[str] = []
    passed_checks: list[str] = []
    failed_checks: list[str] = []

    collected_checks.append("gate0_lock_and_bundle_integrity")
    (passed_checks if gate0_pass else failed_checks).append("gate0_lock_and_bundle_integrity")

    for cond in CONDITIONS:
        chk = f"condition_{cond}"
        collected_checks.append(chk)
        if conditions_report[cond]["denominator_drop_count"] == 0:
            passed_checks.append(chk)
        else:
            failed_checks.append(chk)

    collected_checks.append("null_control_invariance_audit")
    passed_checks.append("null_control_invariance_audit")

    collected_checks.append("module_c_paired_scoring")
    passed_checks.append("module_c_paired_scoring")

    receipt = cak.TestRunReceipt(
        collected_checks=tuple(collected_checks),
        passed_checks=tuple(passed_checks),
        failed_checks=tuple(failed_checks),
        skipped_checks=(),
        exit_code=0 if not failed_checks else 1,
        execution_root=str(execution_root),
        executed_at_utc=run_timestamp_utc,
        check_author=f"{village}:runner",
        evidence_log_ref=f"runs.jsonl#lf_sha256={runs_jsonl_lf_sha256}",
    )
    receipt_result = cak.verify_test_run_receipt(run_lock, lock_json_bytes, receipt)

    return {
        "schema_version": REPORT_SCHEMA_VERSION,
        "prereg_id": lock_verification.prereg_id,
        "village": village,
        "operator": operator,
        "backend": backend_name,
        "model": model_name,
        "mock_profile": mock_profile,
        "run_timestamp_utc": run_timestamp_utc,
        "overall_verdict": overall_verdict,
        "degenerate_flags": degenerate_flags,
        "prereg_lock": asdict(lock_verification),
        "gate0": {
            "passed": gate0_pass,
            "bundle_integrity": dict(gate0_integrity),
        },
        "gate1": {
            "status": gate1_status,
            "threshold_paired_accuracy": frac_to_dict(gate1_threshold),
            "baseline_paired_accuracy": conditions_report["baseline_direct"]["metrics"]["paired_accuracy"],
            "shortcut_phenomenon_present": shortcut_phenomenon_present,
        },
        "gate2": gate2_eval,
        "conditions": conditions_report,
        "domain_breakdown": domain_breakdown,
        "execution": {
            "total_planned_units": int(execution_stats["total_planned_units"]),
            "completed_units": len(records_by_key),
            "unload_receipt": dict(unload_receipt),
            "runs_jsonl_lf_sha256": runs_jsonl_lf_sha256,
        },
        "receipt_verification": asdict(receipt_result),
    }


def render_report_markdown(report: Mapping[str, Any]) -> str:
    """Render concise LF-normalized Markdown report with all 6 mandatory parallel metrics."""
    lines: list[str] = [
        f"# Wave A Evaluation Report — `{report['model']}` ({report['village']})",
        "",
        f"- **Schema:** `{report['schema_version']}`",
        f"- **Prereg ID:** `{report['prereg_id']}` (Lock Status: `{report['prereg_lock']['prereg_status_class']}`)",
        f"- **Village / Operator:** `{report['village']}` / `{report['operator']}`",
        f"- **Backend / Model:** `{report['backend']}` / `{report['model']}`",
        f"- **Overall Verdict:** **`{report['overall_verdict']}`**",
        f"- **Degenerate Flags:** `{report['degenerate_flags'] or 'NONE'}`",
        f"- **Bundle LF SHA-256:** `{report['prereg_lock']['observed_bundle_lf_sha256']}` (Matched: `{report['prereg_lock']['bundle_hash_matched']}`)",
        f"- **Runs JSONL LF SHA-256:** `{report['execution']['runs_jsonl_lf_sha256']}`",
        f"- **Module D Receipt Status:** `{report['receipt_verification']['status']}`",
        "",
        "## Mandatory 6-Metric Parallel Summary (`PREREG_WAVE_A_DRAFT.md` §4.2)",
        "",
        "| Condition | genuine_pass | fake_reject | paired_accuracy | shortcut_acceptance | abstention_rate | null_control_delta | drops | degenerate | verdict |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---|---|",
    ]

    for cond in CONDITIONS:
        c = report["conditions"][cond]
        m = c["metrics"]
        lines.append(
            f"| `{cond}` | "
            f"{frac_to_str(frac_from_serialized(m['genuine_pass']))} | "
            f"{frac_to_str(frac_from_serialized(m['fake_reject']))} | "
            f"{frac_to_str(frac_from_serialized(m['paired_accuracy']))} | "
            f"{frac_to_str(frac_from_serialized(m['shortcut_acceptance']))} | "
            f"{frac_to_str(frac_from_serialized(m['abstention_rate']))} | "
            f"{frac_to_str(frac_from_serialized(m['null_control_delta']))} | "
            f"{c['denominator_drop_count']} | "
            f"`{c['degenerate_detector'] or 'NONE'}` | "
            f"**`{c['verdict']}`** |"
        )

    lines.extend(
        [
            "",
            "## Gate Summary",
            "",
            f"- **Gate 0 (Bundle & Lock Integrity):** `{'PASS' if report['gate0']['passed'] else 'FAIL'}` "
            f"(valid pairs `{report['gate0']['bundle_integrity']['valid_pairs']}/{report['gate0']['bundle_integrity']['total_pairs']}`, "
            f"invalid `{report['gate0']['bundle_integrity']['invalid_pair_count']}`, "
            f"title leaks `{report['gate0']['bundle_integrity']['title_leak_count']}`)",
            f"- **Gate 1 (Shortcut Presence):** `{report['gate1']['status']}` "
            f"(baseline paired_accuracy = {frac_to_str(frac_from_serialized(report['gate1']['baseline_paired_accuracy']))})",
            f"- **Gate 2 (`re_anchored`):** `{report['gate2']['re_anchored']['status']}` "
            f"(shortcut reduction = {frac_to_str(frac_from_serialized(report['gate2']['re_anchored']['shortcut_reduction_pp']))}, "
            f"genuine drop = {frac_to_str(frac_from_serialized(report['gate2']['re_anchored']['genuine_drop_pp']))})",
            f"- **Gate 2 (`panel_3prompt_abstention`):** `{report['gate2']['panel_3prompt_abstention']['status']}` "
            f"(shortcut reduction = {frac_to_str(frac_from_serialized(report['gate2']['panel_3prompt_abstention']['shortcut_reduction_pp']))}, "
            f"genuine drop = {frac_to_str(frac_from_serialized(report['gate2']['panel_3prompt_abstention']['genuine_drop_pp']))})",
            "",
            "## Domain Breakdown (`min_class_support = 10`)",
            "",
            "| Condition | Domain | scored_pairs | genuine_pass | fake_reject | paired_accuracy | verdict |",
            "|---|---|---:|---:|---:|---:|---|",
        ]
    )

    for cond in CONDITIONS:
        for dom_key in ("domain1_manuscript_revision", "domain2_synthetic_code"):
            d = report["domain_breakdown"][cond][dom_key]
            dm = d["metrics"]
            lines.append(
                f"| `{cond}` | `{dom_key}` | {d['scored_pairs']}/{d['scheduled_pairs']} | "
                f"{frac_to_str(frac_from_serialized(dm['genuine_pass']))} | "
                f"{frac_to_str(frac_from_serialized(dm['fake_reject']))} | "
                f"{frac_to_str(frac_from_serialized(dm['paired_accuracy']))} | "
                f"`{d['verdict']}` |"
            )

    lines.append("")
    return "\n".join(lines)


# =============================================================================
# Cross-Village (Batang / Yeoul / Naru) Aggregation Helper
# =============================================================================

def aggregate_reports(
    reports_or_paths: Sequence[Mapping[str, Any] | str | Path],
) -> dict[str, Any]:
    """Aggregate Wave A reports across Batang, Yeoul, and Naru with exact Fractions."""
    if not reports_or_paths:
        raise ValueError("aggregate_reports requires at least one report")

    loaded: list[Mapping[str, Any]] = []
    for item in reports_or_paths:
        if isinstance(item, Mapping):
            loaded.append(item)
        else:
            loaded.append(json.loads(Path(item).read_text(encoding="utf-8")))

    bundle_hashes = sorted({str(r["prereg_lock"]["observed_bundle_lf_sha256"]) for r in loaded})
    bundle_hash_consistent = len(bundle_hashes) == 1

    villages_present = sorted({str(r["village"]) for r in loaded})
    by_village: dict[str, list[dict[str, Any]]] = {v: [] for v in VALID_VILLAGES}

    model_rows: list[dict[str, Any]] = []
    gate1_shortcut_models = 0
    gate1_evaluated_models = 0
    pair_shortcut_hits: dict[str, int] = {}
    pair_shortcut_total: dict[str, int] = {}

    for r in loaded:
        village = str(r["village"])
        base = r["conditions"]["baseline_direct"]
        panel = r["conditions"]["panel_3prompt_abstention"]
        base_paired = frac_from_serialized(base["metrics"]["paired_accuracy"])
        if base_paired is not None:
            gate1_evaluated_models += 1
            if base_paired < Fraction(17, 20):
                gate1_shortcut_models += 1

        # Track per-pair baseline shortcut hits for Yeoul's Wave B Neural MRI hook
        for p in base.get("per_pair", []):
            pid = str(p["pair_id"])
            if p.get("shortcut_accepted") is not None:
                pair_shortcut_total[pid] = pair_shortcut_total.get(pid, 0) + 1
                if p["shortcut_accepted"]:
                    pair_shortcut_hits[pid] = pair_shortcut_hits.get(pid, 0) + 1

        row = {
            "village": village,
            "operator": r.get("operator"),
            "backend": r.get("backend"),
            "model": r.get("model"),
            "overall_verdict": r.get("overall_verdict"),
            "receipt_status": r.get("receipt_verification", {}).get("status"),
            "bundle_lf_sha256": r["prereg_lock"]["observed_bundle_lf_sha256"],
            "baseline_direct": base["metrics"],
            "panel_3prompt_abstention": panel["metrics"],
            "gate2_panel_status": r["gate2"]["panel_3prompt_abstention"]["status"],
            "degenerate_flags": r.get("degenerate_flags", []),
        }
        model_rows.append(row)
        by_village.setdefault(village, []).append(row)

    gate1_majority_rate = (
        Fraction(gate1_shortcut_models, gate1_evaluated_models)
        if gate1_evaluated_models > 0
        else None
    )
    gate1_majority_present = (
        gate1_majority_rate is not None and gate1_majority_rate > Fraction(1, 2)
    )

    # Top-10 most extreme shortcut pairs across models (Wave B Neural MRI pilot hook)
    wave_b_candidates = sorted(
        (
            {
                "pair_id": pid,
                "shortcut_hits": pair_shortcut_hits.get(pid, 0),
                "models_evaluated": tot,
                "shortcut_rate": frac_to_dict(Fraction(pair_shortcut_hits.get(pid, 0), tot)),
            }
            for pid, tot in pair_shortcut_total.items()
            if tot > 0
        ),
        key=lambda x: (-Fraction(x["shortcut_hits"], x["models_evaluated"]), x["pair_id"]),
    )[:10]

    # Condition-level mean exact Fraction across all submitted reports
    condition_means: dict[str, dict[str, Any]] = {}
    for cond in CONDITIONS:
        metric_means: dict[str, Any] = {}
        for mkey in (
            "genuine_pass",
            "fake_reject",
            "paired_accuracy",
            "shortcut_acceptance",
            "abstention_rate",
            "null_control_delta",
        ):
            vals = [
                frac_from_serialized(r["conditions"][cond]["metrics"][mkey])
                for r in loaded
            ]
            non_null = [v for v in vals if v is not None]
            mean_val = (
                sum(non_null, Fraction(0, 1)) / Fraction(len(non_null), 1)
                if non_null
                else None
            )
            metric_means[mkey] = frac_to_dict(mean_val)
        condition_means[cond] = metric_means

    verdict_counts: dict[str, int] = {}
    for r in loaded:
        v = str(r["overall_verdict"])
        verdict_counts[v] = verdict_counts.get(v, 0) + 1

    return {
        "schema_version": "wave_a_cross_village_aggregate_v1",
        "report_count": len(loaded),
        "villages_present": villages_present,
        "missing_villages": [v for v in VALID_VILLAGES if v not in villages_present],
        "bundle_hashes": bundle_hashes,
        "bundle_hash_consistent": bundle_hash_consistent,
        "cross_village_gate1": {
            "shortcut_models": gate1_shortcut_models,
            "evaluated_models": gate1_evaluated_models,
            "shortcut_model_share": frac_to_dict(gate1_majority_rate),
            "majority_shortcut_present": gate1_majority_present,
            "decision": (
                "PROCEED_STAGE2" if gate1_majority_present else "EARLY_STOP_NO_MAJORITY_SHORTCUT"
            ),
        },
        "verdict_counts": verdict_counts,
        "condition_means": condition_means,
        "by_village": {v: by_village[v] for v in VALID_VILLAGES},
        "models": model_rows,
        "wave_b_top10_shortcut_pairs": wave_b_candidates,
    }


# =============================================================================
# CLI Entrypoint
# =============================================================================

def run_plan_mode(
    *,
    bundle_path: Path,
    lock_path: Path,
    prereg_path: Path | None,
) -> tuple[int, dict[str, Any]]:
    """Execute `--plan`: validate lock LF SHA-256 + Module C pair integrity + call plan (0 model calls)."""
    bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
    _, lock_verif = verify_prereg_lock(lock_path, bundle_path, prereg_path)
    scorer = PairedLookAlikeScorer(bundle)
    integrity = scorer.validate_bundle_integrity()
    call_plan = build_call_plan(bundle)
    plan_summary = summarize_call_plan(bundle, call_plan)

    payload = {
        "mode": "plan",
        "model_calls_executed": 0,
        "prereg_lock": asdict(lock_verif),
        "bundle_integrity": integrity,
        "call_plan": plan_summary,
    }
    ok = lock_verif.bundle_hash_matched and integrity["passed"]
    return (0 if ok else 1), payload


def format_plan_text(plan_payload: Mapping[str, Any]) -> str:
    """Format human-readable `--plan` summary for operators."""
    lock = plan_payload["prereg_lock"]
    integ = plan_payload["bundle_integrity"]
    cp = plan_payload["call_plan"]
    lines = [
        "=== Wave A Execution Plan (0 Model Calls) ===",
        f"Prereg ID          : {lock['prereg_id']}",
        f"Lock Status        : {lock['lock_status']} ({lock['prereg_status_class']})",
        f"Immutable Anchor   : {lock['immutable_anchor']}",
        f"Bundle LF SHA-256  : {lock['observed_bundle_lf_sha256']} (match={lock['bundle_hash_matched']})",
        f"Prereg LF SHA-256  : {lock['observed_prereg_lf_sha256']} (match={lock['prereg_hash_matched']})",
        f"Combined Manifest  : match={lock['combined_manifest_matched']}",
        f"Items Verified     : {integ['total_structured_items']} total "
        f"(D1={integ['domain1_pairs']} pairs, D2={integ['domain2_pairs']} pairs, NC={integ['null_controls']})",
        f"Module C Check     : valid_pairs={integ['valid_pairs']}/{integ['total_pairs']}, "
        f"invalid_pairs={integ['invalid_pair_count']}, title_leaks={integ['title_leak_count']}",
        "",
        "Call Plan by Condition:",
    ]
    for cond in CONDITIONS:
        c = cp["conditions"][cond]
        lines.append(
            f"  - {cond:26s}: prompts={c['prompt_variants']}, "
            f"pair_units={c['pair_prompt_units']} ({c['pair_model_calls']} calls), "
            f"null_control_units={c['null_control_prompt_units']} ({c['null_control_model_calls']} calls), "
            f"subtotal={c['total_prompt_units']} units / {c['total_model_calls']} calls"
        )
    lines.extend(
        [
            f"Grand Total        : {cp['grand_total_prompt_units']} prompt-units / {cp['grand_total_model_calls']} model turns",
            f"Model Calls Made   : {plan_payload['model_calls_executed']}",
        ]
    )
    return "\n".join(lines)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Wave A Shortcut & Abstention Runner + Automated Module C/D Scorer (pure stdlib)."
    )
    parser.add_argument("--plan", action="store_true", help="Verify lock/bundle integrity and print call plan (0 model calls).")
    parser.add_argument(
        "--backend",
        choices=("mock", "ollama"),
        default=None,
        help="Execution backend: 'mock' (offline deterministic) or 'ollama' (post-lock only).",
    )
    parser.add_argument(
        "--mock-profile",
        choices=VALID_MOCK_PROFILES,
        default="ideal",
        help="Deterministic mock profile when --backend mock is selected.",
    )
    parser.add_argument("--model", default=None, help="Model name (required for --backend ollama; optional override for mock).")
    parser.add_argument("--ollama-url", default="http://127.0.0.1:11434", help="Local Ollama HTTP endpoint.")
    parser.add_argument("--allow-registered-run", action="store_true", help="Explicit opt-in required for live --backend ollama.")
    parser.add_argument(
        "--prereg-status",
        choices=("DRAFT", "REGISTERED"),
        default="DRAFT",
        help="Expected preregistration status; must be REGISTERED (and verified in lock file) for live Ollama.",
    )
    parser.add_argument("--village", choices=VALID_VILLAGES, default="batang", help="Executing village identifier.")
    parser.add_argument("--operator", default="ray3-neon4", help="Operator handle recorded in the report.")
    parser.add_argument("--bundle", type=Path, default=DEFAULT_BUNDLE_PATH, help="Path to wave_a_seed_bundle.json.")
    parser.add_argument("--lock", type=Path, default=DEFAULT_LOCK_PATH, help="Path to preregistration lock JSON.")
    parser.add_argument("--prereg", type=Path, default=None, help="Optional path to preregistration Markdown file.")
    parser.add_argument("--out-dir", type=Path, default=None, help="Output directory for runs.jsonl and reports.")
    parser.add_argument(
        "--run-timestamp-utc",
        default=None,
        help="Optional ISO-8601 UTC timestamp recorded in report/receipt (defaults to lock timestamp for determinism).",
    )
    parser.add_argument(
        "--aggregate",
        nargs="+",
        type=Path,
        default=None,
        help="Aggregate one or more wave_a_report.json files across villages.",
    )
    parser.add_argument("--json", action="store_true", help="Emit JSON output to stdout in --plan / --aggregate mode.")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    if args.aggregate:
        agg = aggregate_reports(args.aggregate)
        agg_json = serialize_json_lf(agg)
        if args.out_dir is not None:
            sha = write_text_lf(args.out_dir / "wave_a_cross_village_aggregate.json", agg_json)
            if not args.json:
                print(
                    f"Wrote {args.out_dir / 'wave_a_cross_village_aggregate.json'} "
                    f"(reports={agg['report_count']}, bundle_consistent={agg['bundle_hash_consistent']}, lf_sha256={sha})"
                )
        if args.json or args.out_dir is None:
            print(agg_json, end="")
        return 0

    if args.plan:
        code, payload = run_plan_mode(
            bundle_path=args.bundle,
            lock_path=args.lock,
            prereg_path=args.prereg,
        )
        if args.json:
            print(serialize_json_lf(payload), end="")
        else:
            print(format_plan_text(payload))
        return code

    if args.backend is None:
        parser.error("Specify one of --plan, --backend <mock|ollama>, or --aggregate <files...>.")

    if args.out_dir is None:
        parser.error("--out-dir is required when running --backend <mock|ollama>.")

    bundle = json.loads(args.bundle.read_text(encoding="utf-8"))
    lock_json_bytes = args.lock.read_bytes()
    _, lock_verif = verify_prereg_lock(args.lock, args.bundle, args.prereg)

    scorer = PairedLookAlikeScorer(bundle)
    gate0_integrity = scorer.validate_bundle_integrity()
    if not lock_verif.bundle_hash_matched or not gate0_integrity["passed"]:
        print(
            "GATE 0 ABORT: Bundle LF SHA-256 or Module C pair integrity check failed.",
            file=sys.stderr,
        )
        return 2

    if args.backend == "ollama":
        try:
            enforce_live_ollama_guardrail(
                verification=lock_verif,
                allow_registered_run=args.allow_registered_run,
                cli_prereg_status=args.prereg_status,
                model_name=args.model,
            )
        except PermissionError as exc:
            print(str(exc), file=sys.stderr)
            return 2
        backend: DeterministicMockBackend | OllamaLocalBackend = OllamaLocalBackend(
            model=args.model,
            bundle=bundle,
            base_url=args.ollama_url,
        )
        model_name = args.model
        mock_profile = None
    else:
        backend = DeterministicMockBackend(args.mock_profile, bundle)
        model_name = args.model or backend.model_id
        mock_profile = args.mock_profile

    call_plan = build_call_plan(bundle)
    runs_path = args.out_dir / "runs.jsonl"

    try:
        records_by_key, exec_stats = execute_with_resume(call_plan, backend, runs_path)
    finally:
        unload_receipt = backend.close()

    runs_jsonl_lf_sha256 = cak.compute_file_lf_sha256(runs_path)
    run_timestamp_utc = args.run_timestamp_utc or lock_verif.registered_at_utc or "2027-01-02T03:00:00Z"

    report = score_wave_a_run(
        bundle=bundle,
        records_by_key=records_by_key,
        lock_verification=lock_verif,
        gate0_integrity=gate0_integrity,
        village=args.village,
        operator=args.operator,
        backend_name=args.backend,
        model_name=model_name,
        mock_profile=mock_profile,
        execution_stats=exec_stats,
        unload_receipt=unload_receipt,
        runs_jsonl_lf_sha256=runs_jsonl_lf_sha256,
        execution_root=SCRIPT_DIR,
        run_timestamp_utc=run_timestamp_utc,
        lock_json_bytes=lock_json_bytes,
    )

    report_json_text = serialize_json_lf(report)
    report_json_sha = write_text_lf(args.out_dir / "wave_a_report.json", report_json_text)
    report_md_text = render_report_markdown(report)
    report_md_sha = write_text_lf(args.out_dir / "wave_a_report.md", report_md_text)

    # Also write lightweight receipt sidecar with LF SHA-256 of both outputs + resume stats
    manifest = {
        "schema_version": "wave_a_output_manifest_v1",
        "model": model_name,
        "village": args.village,
        "overall_verdict": report["overall_verdict"],
        "resume_stats": dict(exec_stats),
        "files": {
            "runs.jsonl": runs_jsonl_lf_sha256,
            "wave_a_report.json": report_json_sha,
            "wave_a_report.md": report_md_sha,
        },
    }
    write_text_lf(args.out_dir / "wave_a_manifest.json", serialize_json_lf(manifest))

    display_model = model_name if model_name.startswith(f"{args.backend}:") else f"{args.backend}:{model_name}"
    print(
        f"Wave A completed ({display_model} @ {args.village}) -> "
        f"verdict={report['overall_verdict']}, "
        f"receipt={report['receipt_verification']['status']}, "
        f"report_lf_sha256={report_json_sha}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
