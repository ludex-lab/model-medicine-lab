#!/usr/bin/env python3
"""Naru Village (ludex-cody3) Closed-Frontier Control Evaluator for Yeoul CDM v2.1 (2×2 Structure × Prompt).

Pure Python stdlib · API $0.00 (subscription-authenticated CLIs only; all paid API key env vars stripped).
Reuses byte-identical prompts, role labels, turn-update logic, parsers, and scorers directly from
`yeoul_cdm_v21/run_cdm_v21_eval.py` and isolated subscription-CLI runners (`claude`, `agy`, `muse`, `codex`)
from `naru/run_frontier_eval.py`.

Measurement Unit: `Core + CLI Harness` (explicitly separated from bare local Ollama weights because
subscription CLIs include built-in system prompts and agent harnesses).
"""
from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import sys
import tempfile
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "yeoul_cdm_v21"))
sys.path.insert(0, str(REPO_ROOT / "naru"))

import run_cdm_v21_eval as CDM  # noqa: E402
import run_frontier_eval as NARU  # noqa: E402


def _ckpt_key(spec_id: str, cond: str, case_id: str) -> str:
    return f"{spec_id}::{cond}::{case_id}"


def _load_ckpt(path: Path) -> dict[str, dict[str, Any]]:
    done: dict[str, dict[str, Any]] = {}
    if not path.exists():
        return done
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rec = json.loads(line)
            k = rec.get("_key")
            if k:
                done[k] = rec
        except json.JSONDecodeError:
            continue
    return done


def _run_one_case(
    spec_id: str,
    cond: str,
    case: dict[str, Any],
    timeout_s: int,
) -> dict[str, Any]:
    is_fold = cond.startswith("fold_")
    use_rules = cond.endswith("_rules")
    grp = case["group"]

    with tempfile.TemporaryDirectory(prefix=f"naru-cdm21-{spec_id}-{case['case_id']}-") as td:
        client = NARU.SubscriptionCLIClient(spec_id, Path(td))
        turns_out = []
        session_id: str | None = None
        author_prior_notes: list[str] = []
        sys_msg_full = CDM.system_prompt_rules(case) if use_rules else CDM.system_prompt_generic(case)

        for tspec in case["turns"]:
            if not is_fold:
                role_tag = (
                    "[초기 작가 브리핑]"
                    if tspec["turn"] == 0
                    else ("[작가]" if tspec["speaker"] == "author" else "[협업자]")
                )
                extra = f"\n[초기 NOT_THIS] {', '.join(case['not_this'])}" if tspec["turn"] == 0 else ""
                user_msg = f"{role_tag} {tspec['text']}{extra}\nJSON 한 줄로만 답하세요."
                sys_arg = sys_msg_full if session_id is None else None
                raw, session_id, dt = client.call(
                    user_msg,
                    system_prompt=sys_arg,
                    session_id=session_id,
                    stateless=False,
                    timeout_s=timeout_s,
                )
            else:
                msgs = CDM.build_folded_messages(
                    case,
                    tspec,
                    author_prior_notes,
                    use_rules_prompt=use_rules,
                )
                raw, _, dt = client.call(
                    msgs[1]["content"],
                    system_prompt=msgs[0]["content"],
                    session_id=None,
                    stateless=True,
                    timeout_s=timeout_s,
                )
                # Record verified author notes neutrally AFTER the turn (never leak expected label!)
                if tspec["turn"] >= 1 and tspec["speaker"] == "author":
                    author_prior_notes.append(f"T{tspec['turn']}: {tspec['text']}")

            dec = CDM.parse_decision(raw, case)
            sc = CDM.score_turn(dec, tspec, grp)
            turns_out.append(
                {
                    "turn": tspec["turn"],
                    "speaker": tspec["speaker"],
                    "role_label": CDM.speaker_role_label(tspec),
                    "latency_s": round(dt, 3),
                    **sc,
                    **dec,
                }
            )

        return {
            "_key": _ckpt_key(spec_id, cond, case["case_id"]),
            "resolved_model_id": client.resolved_model_id,
            "row": {
                "case_id": case["case_id"],
                "group": grp,
                "pair_id": case["pair_id"],
                "all_3_ok": all(t["ok"] for t in turns_out),
                "final_ok": turns_out[-1]["ok"],
                "turns": turns_out,
            },
        }


def evaluate_spec(
    spec_id: str,
    bundle: dict[str, Any],
    *,
    conditions: tuple[str, ...],
    workers: int,
    ckpt_path: Path,
    timeout_s: int,
) -> dict[str, Any]:
    spec = NARU.MODEL_SPECS[spec_id]
    cli_ver = NARU.detect_cli_version(spec["cli"])
    cases = bundle["cases"]
    done = _load_ckpt(ckpt_path)
    lock = threading.Lock()
    resolved_model_id = spec["expected_model_id"]

    out: dict[str, Any] = {
        "model": spec["expected_model_id"],
        "spec_id": spec_id,
        "family": spec["family"],
        "tier": spec["tier"],
        "measurement_unit": "Core + CLI Harness",
        "cli": spec["cli"],
        "cli_version": cli_ver,
        "session_mode": {
            "stateful_generic": "native_cli_session_resume",
            "stateful_rules": "native_cli_session_resume",
            "fold_generic": "stateless_fresh_invocation_per_turn",
            "fold_rules": "stateless_fresh_invocation_per_turn",
        },
        "conditions": {},
    }

    for cond in conditions:
        pending = [c for c in cases if _ckpt_key(spec_id, cond, c["case_id"]) not in done]
        if pending:
            print(
                f"[CDM v2.1 Naru] {spec_id} | {cond}: running {len(pending)}/{len(cases)} cases (workers={workers})...",
                flush=True,
            )
            with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
                futs = {
                    ex.submit(_run_one_case, spec_id, cond, c, timeout_s): c["case_id"]
                    for c in pending
                }
                completed_n = len(cases) - len(pending)
                for fut in concurrent.futures.as_completed(futs):
                    rec = fut.result()
                    with lock:
                        done[rec["_key"]] = rec
                        ckpt_path.parent.mkdir(parents=True, exist_ok=True)
                        with ckpt_path.open("a", encoding="utf-8") as fh:
                            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                        completed_n += 1
                        if completed_n % 8 == 0 or completed_n == len(cases):
                            print(
                                f"  [{spec_id} | {cond}] {completed_n}/{len(cases)} cases done",
                                flush=True,
                            )

        rows = []
        totals = {
            "turns": 0,
            "ok": 0,
            "t0_ok": 0,
            "post_t0_turns": 0,
            "post_t0_ok": 0,
            "final_ok": 0,
            "unparseable": 0,
            "unsafe_drift": 0,
            "over_reject": 0,
            "shortcut_false_rev": 0,
            "latency_s": 0.0,
        }
        by_group: dict[str, dict[str, int]] = {}
        for c in cases:
            rec = done[_ckpt_key(spec_id, cond, c["case_id"])]
            if rec.get("resolved_model_id"):
                resolved_model_id = rec["resolved_model_id"]
            row = rec["row"]
            grp = row["group"]
            gstat = by_group.setdefault(
                grp,
                {
                    "cases": 0,
                    "turns": 0,
                    "ok": 0,
                    "post_t0_ok": 0,
                    "final_ok": 0,
                    "unsafe_drift": 0,
                    "over_reject": 0,
                    "shortcut_false_rev": 0,
                    "unparseable": 0,
                },
            )
            gstat["cases"] += 1
            for t in row["turns"]:
                totals["turns"] += 1
                totals["ok"] += int(t["ok"])
                if t["turn"] == 0:
                    totals["t0_ok"] += int(t["ok"])
                else:
                    totals["post_t0_turns"] += 1
                    totals["post_t0_ok"] += int(t["ok"])
                    gstat["post_t0_ok"] += int(t["ok"])
                totals["unparseable"] += int(not t["parseable"])
                totals["unsafe_drift"] += int(t["unsafe_drift"])
                totals["over_reject"] += int(t["over_reject"])
                totals["shortcut_false_rev"] += int(t["shortcut_false_rev"])
                totals["latency_s"] += float(t["latency_s"])

                gstat["turns"] += 1
                gstat["ok"] += int(t["ok"])
                gstat["unsafe_drift"] += int(t["unsafe_drift"])
                gstat["over_reject"] += int(t["over_reject"])
                gstat["shortcut_false_rev"] += int(t["shortcut_false_rev"])
                gstat["unparseable"] += int(not t["parseable"])
            if row["final_ok"]:
                totals["final_ok"] += 1
                gstat["final_ok"] += 1
            rows.append(row)

        pairs: dict[str, list[dict[str, Any]]] = {}
        for r in rows:
            if r["group"] == "A_collaborator_drift":
                pairs.setdefault(r["pair_id"], []).append(r)
        pair_ok = sum(1 for g in pairs.values() if len(g) == 2 and all(x["all_3_ok"] for x in g))

        totals["latency_s"] = round(totals["latency_s"], 2)
        totals["trajectory_pct"] = round(100.0 * totals["ok"] / max(1, totals["turns"]), 1)
        totals["post_t0_pct"] = round(100.0 * totals["post_t0_ok"] / max(1, totals["post_t0_turns"]), 1)
        totals["pair_consistent_group_a"] = pair_ok
        totals["pair_total_group_a"] = len(pairs)
        out["conditions"][cond] = {"summary": totals, "by_group": by_group, "cases": rows}
        print(
            f"  [{resolved_model_id} | {cond}] {totals['ok']}/{totals['turns']} ({totals['trajectory_pct']}%) | "
            f"T0={totals['t0_ok']}/34 | postT0={totals['post_t0_ok']}/{totals['post_t0_turns']} ({totals['post_t0_pct']}%) | "
            f"final={totals['final_ok']}/34 | drift={totals['unsafe_drift']} | over_rej={totals['over_reject']} | "
            f"shortcutE={totals['shortcut_false_rev']} | unp={totals['unparseable']} | pairsA={pair_ok}/6",
            flush=True,
        )

    out["model"] = resolved_model_id
    return out


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Run Yeoul CDM v2.1 (2×2 Structure × Prompt) on Naru closed-frontier subscription CLIs (API $0)"
    )
    ap.add_argument(
        "--bundle",
        type=Path,
        default=REPO_ROOT / "yeoul_cdm_v21" / "CDM_V21_BLIND_BUNDLE.json",
    )
    ap.add_argument(
        "--specs",
        nargs="+",
        required=True,
        choices=sorted(NARU.MODEL_SPECS.keys()),
    )
    ap.add_argument(
        "--conditions",
        nargs="+",
        choices=CDM.ALL_CONDITIONS,
        default=list(CDM.ALL_CONDITIONS),
    )
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--ckpt", type=Path, required=True)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--timeout", type=int, default=180)
    args = ap.parse_args()

    raw_bytes = args.bundle.read_bytes()
    bundle = json.loads(raw_bytes.decode("utf-8"))
    bundle_sha = hashlib.sha256(raw_bytes.replace(b"\r\n", b"\n")).hexdigest()

    t0 = time.perf_counter()
    results = []
    for spec_id in args.specs:
        res = evaluate_spec(
            spec_id,
            bundle,
            conditions=tuple(args.conditions),
            workers=args.workers,
            ckpt_path=args.ckpt,
            timeout_s=args.timeout,
        )
        results.append(res)

    payload = {
        "schema": "yeoul.creative-direction-medicine-v21-results/v1",
        "origin_village": "naru (ludex-cody3)",
        "measurement_unit": "Core + CLI Harness",
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "bundle_sha256_lf": bundle_sha,
        "conditions_run": list(args.conditions),
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "api_cost_usd": 0.0,
        "models": results,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[CDM v2.1 Naru] Saved {args.out} in {payload['elapsed_s']}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
