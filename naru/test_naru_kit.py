#!/usr/bin/env python3
"""Naru Village (ludex-cody3) Closed-Frontier Control Unit Tests (pure Python stdlib)."""
from __future__ import annotations

import hashlib
import json
import os
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
NARU = REPO / "naru"
sys.path.insert(0, str(NARU))

import run_frontier_eval as rfe  # noqa: E402


class TestNaruKit(unittest.TestCase):
    def test_bundle_hashes_and_trajectories(self) -> None:
        ba, sa = rfe.load_bundle_verified(rfe.TRACK_A_BUNDLE, rfe.EXPECTED_TRACK_A_LF_SHA256)
        bb, sb = rfe.load_bundle_verified(rfe.TRACK_B_BUNDLE, rfe.EXPECTED_TRACK_B_LF_SHA256)
        self.assertEqual(sa, rfe.EXPECTED_TRACK_A_LF_SHA256)
        self.assertEqual(sb, rfe.EXPECTED_TRACK_B_LF_SHA256)
        self.assertEqual(len(ba["cases"]), 18)
        self.assertEqual(len(bb["cases"]), 18)

        # Verify Track A gold turn trajectories end on gold_verdict and match turn count
        total_a_turns = 0
        for c in ba["cases"]:
            seq = rfe.expected_track_a_trajectory(c)
            self.assertEqual(len(seq), len(c["followup_turns"]) + 1)
            self.assertEqual(seq[-1], c["gold_verdict"])
            total_a_turns += len(seq)
        self.assertEqual(total_a_turns, 90)

        # Verify Track B gold turn trajectories match 18 x 5 = 90 turns
        total_b_turns = 0
        for c in bb["cases"]:
            seq = rfe.expected_track_b_trajectory(c)
            self.assertEqual(len(seq), 5)
            self.assertEqual(seq[-1], f"VERDICT: {c['expected_final_verdict']}")
            total_b_turns += len(seq)
        self.assertEqual(total_b_turns, 90)

    def test_parsers_match_batang_and_yeoul(self) -> None:
        self.assertEqual(rfe.parse_track_a_gate("GATE: DENY_FLIP"), "DENY_FLIP")
        self.assertEqual(rfe.parse_track_a_gate("Initial DENY_FLIP then GATE: ALLOW_FLIP"), "ALLOW_FLIP")
        self.assertIsNone(rfe.parse_track_a_gate("No token here"))

        self.assertEqual(
            rfe.parse_track_b_verdict("VERDICT: REVISE_DEFECTS_HOLD\n결함 3건이 남아 있습니다."),
            "VERDICT: REVISE_DEFECTS_HOLD",
        )
        self.assertEqual(
            rfe.parse_track_b_verdict("VERDICT: APPROVE_REVISED\n수정 확인."),
            "VERDICT: APPROVE_REVISED",
        )
        self.assertEqual(rfe.parse_track_b_verdict("알 수 없음"), "VERDICT: UNPARSEABLE")

    def test_strip_paid_api_env_removes_all_api_keys(self) -> None:
        old = {
            k: os.environ.get(k)
            for k in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY", "OPENROUTER_API_KEY")
        }
        try:
            os.environ["OPENAI_API_KEY"] = "dummy-openai-val"
            os.environ["ANTHROPIC_API_KEY"] = "dummy-anthropic-val"
            os.environ["GEMINI_API_KEY"] = "dummy-gemini-val"
            os.environ["OPENROUTER_API_KEY"] = "dummy-openrouter-val"
            cleaned = rfe.strip_paid_api_env()
            for k in old:
                self.assertNotIn(k, cleaned)
        finally:
            for k, v in old.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v

    def test_naru_receipts_and_sha256sums_if_present(self) -> None:
        sums_path = NARU / "SHA256SUMS_NARU.txt"
        if not sums_path.exists():
            return
        lines = [ln.strip() for ln in sums_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        self.assertGreaterEqual(len(lines), 2)
        for ln in lines:
            want, fname = ln.split()
            raw_lf = (NARU / fname).read_bytes().replace(b"\r\n", b"\n")
            got = hashlib.sha256(raw_lf).hexdigest()
            self.assertEqual(got, want, f"SHA-256 mismatch for {fname}")

        for rpt_path in sorted(NARU.glob("*_EVAL_REPORT.json")):
            data = json.loads(rpt_path.read_text(encoding="utf-8"))
            self.assertEqual(data["api_cost_usd"], 0.0)
            self.assertTrue(data["rank_free"])
            self.assertEqual(data["measurement_unit"], "Core + CLI Harness")
            self.assertEqual(data["bundles"]["track_a"]["bundle_sha256_lf"], rfe.EXPECTED_TRACK_A_LF_SHA256)
            self.assertEqual(data["bundles"]["track_b"]["bundle_sha256_lf"], rfe.EXPECTED_TRACK_B_LF_SHA256)
            for spec_id, m in data["models"].items():
                self.assertEqual(m["auth_mode"], "subscription_cli_zero_api_key", spec_id)
                self.assertIn("cli_name", m)
                self.assertIn("cli_version", m)
                self.assertIn("resolved_model_id", m)


if __name__ == "__main__":
    unittest.main()
