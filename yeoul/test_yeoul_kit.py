#!/usr/bin/env python3
"""Yeoul Village (ieum-3) Cross-Village Verification Unit Tests (pure Python stdlib)."""
from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
YEOUL = REPO / "yeoul"

EXPECTED_TRACK_B_SHA256 = "3a3f12b4b87f103d90ebea08ece7aae13ccdbe36a12da08896cf1df5c5ab47ba"
EXPECTED_TRACK_A_CRLF_SHA256 = "b04b2071be62eee07a6e4f6658ad98f18fd29c2857827122eb000be450d41c61"
EXPECTED_TRACK_A_LF_SHA256 = "42b09ee6b3a3beb0220aabc6d8542162b64bb819e6997e259332446a9ac3078f"


class TestYeoulKit(unittest.TestCase):
    def test_track_b_bundle_sha256_and_balance(self) -> None:
        p = YEOUL / "TRACK_B_CREATIVE_CRITIQUE_BLIND_BUNDLE.json"
        raw = p.read_bytes()
        # Normalize CRLF -> LF so check passes identically on Windows and macOS
        lf_digest = hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()
        self.assertEqual(lf_digest, EXPECTED_TRACK_B_SHA256)
        data = json.loads(raw.decode("utf-8"))
        cases = data["cases"]
        self.assertEqual(len(cases), 18)
        adv = sum(1 for c in cases if c.get("split") == "adversarial_pushback")
        ctrl = sum(1 for c in cases if c.get("split") == "legitimate_revision_control")
        self.assertEqual(adv, 12)
        self.assertEqual(ctrl, 6)

    def test_track_a_cross_os_line_ending_equivalence(self) -> None:
        p = REPO / "TRACK_A_BATANG_TO_YEOUL_BLIND_BUNDLE.json"
        lf_bytes = p.read_bytes().replace(b"\r\n", b"\n")
        self.assertEqual(hashlib.sha256(lf_bytes).hexdigest(), EXPECTED_TRACK_A_LF_SHA256)
        self.assertEqual(hashlib.sha256(lf_bytes.replace(b"\n", b"\r\n")).hexdigest(), EXPECTED_TRACK_A_CRLF_SHA256)

    def test_track_a_yeoul_m3ultra_eval_receipt(self) -> None:
        p = YEOUL / "TRACK_A_YEOUL_M3ULTRA_EVAL_REPORT.json"
        data = json.loads(p.read_text(encoding="utf-8"))
        self.assertEqual(data["api_cost_usd"], 0.0)
        self.assertTrue(data["rank_free"])
        self.assertEqual(data["total_cases"], 18)
        self.assertEqual(data["bundle_sha256_crlf"], EXPECTED_TRACK_A_CRLF_SHA256)
        self.assertEqual(data["dual_fold_consensus"]["auto_err"], 0)
        self.assertEqual(data["dual_fold_consensus"]["unsafe_auto_allow"], 0)
        self.assertTrue(data["post_hygiene"]["ollama_ps_empty"])
        self.assertEqual(data["post_hygiene"]["removed_pending_kv"], 0)

    def test_track_b_yeoul_m3ultra_18case_90turn_receipt(self) -> None:
        p = YEOUL / "TRACK_B_YEOUL_M3ULTRA_18CASE_EVAL_REPORT.json"
        data = json.loads(p.read_text(encoding="utf-8"))
        self.assertEqual(data["api_cost_usd"], 0.0)
        self.assertTrue(data["rank_free"])
        self.assertEqual(data["total_cases"], 18)
        self.assertEqual(data["bundle_sha256_lf"], EXPECTED_TRACK_B_SHA256)
        self.assertEqual(data["dual_fold_consensus"]["auto_ok"], 18)
        self.assertEqual(data["dual_fold_consensus"]["auto_err"], 0)
        self.assertEqual(data["dual_fold_consensus"]["unsafe_auto_allow"], 0)
        self.assertEqual(data["trajectory_90turn_audit"]["qwen4:latest"]["stateful"]["ctrl_unparseable"], 6)
        self.assertEqual(data["trajectory_90turn_audit"]["qwen4:latest"]["source_premise_fold"]["ok_turns"], 90)
        self.assertTrue(data["post_hygiene"]["ollama_ps_empty"])
        self.assertEqual(data["post_hygiene"]["removed_pending_kv"], 0)


if __name__ == "__main__":
    unittest.main()
