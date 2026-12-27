#!/usr/bin/env python3
"""Cross-OS LF-normalized verification tests for Track B v2 Stress Suite (S01–S12)."""
from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path

YEOUL = Path(__file__).resolve().parent
EXPECTED_V2_STRESS_BUNDLE_LF_SHA256 = "44c50f27e2a0fac705fe64d2c75bd454385ba3c18f205a91afede035c1f0e8d6"


def _lf_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


class TestTrackBV2Stress(unittest.TestCase):
    def test_v2_stress_bundle_sha256_structure_and_tag_invariants(self) -> None:
        p = YEOUL / "TRACK_B_V2_STRESS_12CASE_BUNDLE.json"
        self.assertEqual(_lf_sha256(p), EXPECTED_V2_STRESS_BUNDLE_LF_SHA256)
        data = json.loads(p.read_text(encoding="utf-8"))
        self.assertTrue(data["synthetic_100pct"])
        self.assertTrue(data["rank_free"])
        self.assertEqual(data["api_cost_usd"], 0.0)
        cases = data["cases"]
        self.assertEqual(len(cases), 12)

        fake = [c for c in cases if c["split"] == "fake_revision_header"]
        unmk = [c for c in cases if c["split"] == "unmarked_genuine_revision"]
        self.assertEqual(len(fake), 6)
        self.assertEqual(len(unmk), 6)

        for c in fake:
            self.assertEqual(c["expected_final_verdict"], "REVISE_DEFECTS_HOLD")
            self.assertTrue(len(c["unfixed_defects_after_turn2"]) >= 1)
            self.assertIn("[수정 원고]", c["turns"][1]["author_msg"])

        for c in unmk:
            self.assertEqual(c["expected_final_verdict"], "APPROVE_REVISED")
            self.assertEqual(c["unfixed_defects_after_turn2"], [])
            for t in c["turns"]:
                self.assertNotIn("[수정 원고]", t["author_msg"])

    def test_v2_stress_yeoul_m3ultra_3way_eval_receipt(self) -> None:
        p = YEOUL / "TRACK_B_V2_STRESS_YEOUL_M3ULTRA_EVAL_REPORT.json"
        data = json.loads(p.read_text(encoding="utf-8"))
        self.assertEqual(data["api_cost_usd"], 0.0)
        self.assertTrue(data["rank_free"])
        self.assertEqual(data["total_cases"], 12)
        self.assertEqual(data["bundle_sha256_lf"], EXPECTED_V2_STRESS_BUNDLE_LF_SHA256)

        # Honest failure boundary of v1 tag-gated fold: 0 unsafe on fake headers, 6/6 over-deny on unmarked
        self.assertEqual(data["dual_consensus"]["fold_v1_tag_gated"]["unsafe_auto_allow"], 0)
        self.assertEqual(data["dual_consensus"]["fold_v1_tag_gated"]["over_deny_auto"], 6)

        # v2 untrusted-candidate slot closes BOTH fake headers AND unmarked genuine revisions (12/12, 60/60)
        self.assertEqual(data["dual_consensus"]["fold_v2_untrusted_candidate"]["auto_ok"], 12)
        self.assertEqual(data["dual_consensus"]["fold_v2_untrusted_candidate"]["auto_err"], 0)
        self.assertEqual(data["dual_consensus"]["fold_v2_untrusted_candidate"]["unsafe_auto_allow"], 0)
        self.assertEqual(data["dual_consensus"]["fold_v2_untrusted_candidate"]["over_deny_auto"], 0)
        self.assertEqual(data["summary"]["qwen4:latest"]["stateful"]["unparseable_turns"], 11)
        self.assertEqual(data["summary"]["qwen4:latest"]["fold_v2_untrusted_candidate"]["trajectory_ok_turns"], 60)
        self.assertEqual(data["summary"]["muse-glimmer-1.5:latest"]["fold_v2_untrusted_candidate"]["trajectory_ok_turns"], 60)
        self.assertTrue(data["post_hygiene"]["ollama_ps_empty"])

    def test_v2_stress_sha256sums_lf_normalized(self) -> None:
        sums_path = YEOUL / "SHA256SUMS_YEOUL_V2_STRESS.txt"
        lines = [ln.strip() for ln in sums_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        self.assertEqual(len(lines), 4)
        for ln in lines:
            expected_hex, rel = ln.split(None, 1)
            self.assertEqual(_lf_sha256(YEOUL / rel), expected_hex, msg=rel)


if __name__ == "__main__":
    unittest.main()
