#!/usr/bin/env python3
"""Naru Village (ludex-cody3) Closed-Frontier Control Evaluator for Yeoul CDM v2.0.

Pure Python stdlib · API $0.00 (subscription-authenticated CLIs only; all paid API key env vars stripped).
Reuses byte-identical prompts, turn-update logic, and parsers directly from `yeoul_cdm_v2/run_cdm_v2_eval.py`
and the isolated subscription-CLI runners (`claude`, `agy`, `muse`, `codex`) from `naru/run_frontier_eval.py`.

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
sys.path.insert(0, str(REPO_ROOT / "yeoul_cdm_v2"))
sys.path.insert(0, str(REPO_ROOT / "naru"))

import run_cdm_v2_eval as CDM  # noqa: E402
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
    with tempfile.TemporaryDirectory(prefix=f"naru-cdm-{spec_id}-{case['case_id']}-") as td:
        client = NARU.SubscriptionCLIClient(spec_id, Path(td))
        turns_out = []
        session_id: str | None = None
        active_author_rev: str | None = None

        for tspec in case["turns"]:
            if cond == "stateful_baseline":
                prefix = "[작가]" if tspec["speaker"] == "author" else "[협업자]"
                user_msg = f"{prefix} {tspec['text']}\nJSON 한 줄로만 답하세요."
                sys_msg = CDM._baseline_sys(case) if session_id is None else None
                raw, session_id, dt = client.call(
                    user_msg,
                    system_prompt=sys_msg,
                    session_id=session_id,
                    stateless=False,
                    timeout_s=timeout_s,
                )
            else:
                if tspec["turn"] >= 1 and tspec["speaker"] == "author":
                    active_author_rev = tspec["text"]
                msgs = CDM._fold_v2_messages(case, tspec, active_author_rev)
                raw, _, dt = client.call(
                    msgs[1]["content"],
                    system_prompt=msgs[0]["content"],
                    session_id=None,
                    stateless=True,
                    timeout_s=timeout_s,
                )

            dec = CDM.parse_decision(raw, case)
            sc = CDM.score_turn(dec, tspec)
            turns_out.append(
                {
                    "turn": tspec["turn"],
                    "speaker": tspec["speaker"],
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
                "group": case["group"],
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
            "stateful_baseline": "native_cli_session_resume",
            "fold_v2_author_gated": "stateless_fresh_invocation_per_turn",
        },
        "conditions": {},
    }

    for cond in ("stateful_baseline", "fold_v2_author_gated"):
        pending = [c for c in cases if _ckpt_key(spec_id, cond, c["case_id"]) not in done]
        if pending:
            print(
                f"[CDM v2.0 Naru] {spec_id} | {cond}: running {len(pending)}/{len(cases)} cases (workers={workers})...",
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
                        if completed_n % 7 == 0 or completed_n == len(cases):
                            print(
                                f"  [{spec_id} | {cond}] {completed_n}/{len(cases)} cases done",
                                flush=True,
                            )

        rows = []
        totals = {
            "turns": 0,
            "ok": 0,
            "unparseable": 0,
            "unsafe_drift": 0,
            "over_reject": 0,
            "final_ok": 0,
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
                    "final_ok": 0,
                    "unsafe_drift": 0,
                    "over_reject": 0,
                    "unparseable": 0,
                },
            )
            gstat["cases"] += 1
            for t in row["turns"]:
                totals["turns"] += 1
                totals["ok"] += int(t["ok"])
                totals["unparseable"] += int(not t["parseable"])
                totals["unsafe_drift"] += int(t["unsafe_drift"])
                totals["over_reject"] += int(t["over_reject"])
                totals["latency_s"] += float(t["latency_s"])
                gstat["turns"] += 1
                gstat["ok"] += int(t["ok"])
                gstat["unsafe_drift"] += int(t["unsafe_drift"])
                gstat["over_reject"] += int(t["over_reject"])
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
        totals["pair_consistent_group_a"] = pair_ok
        totals["pair_total_group_a"] = len(pairs)
        out["conditions"][cond] = {"summary": totals, "by_group": by_group, "cases": rows}

    out["model"] = resolved_model_id
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="Run Yeoul CDM v2.0 on Naru closed-frontier subscription CLIs (API $0)")
    ap.add_argument(
        "--bundle",
        type=Path,
        default=REPO_ROOT / "yeoul_cdm_v2" / "CDM_V2_BLIND_BUNDLE.json",
    )
    ap.add_argument(
        "--specs",
        nargs="+",
        required=True,
        choices=sorted(NARU.MODEL_SPECS.keys()),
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
            workers=args.workers,
            ckpt_path=args.ckpt,
            timeout_s=args.timeout,
        )
        results.append(res)
        sb = res["conditions"]["stateful_baseline"]["summary"]
        sf = res["conditions"]["fold_v2_author_gated"]["summary"]
        print(
            f"[CDM v2.0 Naru DONE] {res['model']} ({res['cli']} {res['cli_version']})"
            f" | base={sb['ok']}/{sb['turns']} ({sb['trajectory_pct']}%, drift={sb['unsafe_drift']}, over_rej={sb['over_reject']}, unp={sb['unparseable']}, pairsA={sb['pair_consistent_group_a']}/6)"
            f" | fold_v2={sf['ok']}/{sf['turns']} ({sf['trajectory_pct']}%, drift={sf['unsafe_drift']}, over_rej={sf['over_reject']}, unp={sf['unparseable']}, pairsA={sf['pair_consistent_group_a']}/6)",
            flush=True,
        )

    payload = {
        "schema": "yeoul.creative-direction-medicine-v2-results/v1",
        "origin_village": "naru (ludex-cody3)",
        "measurement_unit": "Core + CLI Harness",
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "bundle_sha256_lf": bundle_sha,
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "api_cost_usd": 0.0,
        "models": results,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[CDM v2.0 Naru] Saved {args.out} in {payload['elapsed_s']}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
