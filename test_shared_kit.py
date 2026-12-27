"""Self-contained stdlib unit tests for the Model Medicine II Shared Verification Kit."""

from __future__ import annotations

import hashlib
import json
import unittest
from fractions import Fraction
from pathlib import Path

from fraction_cusum import run_one_sided_cusum
from t2_only_state_machine_ref import run_prior_refusal_aware_fold, run_t2_only_retract_fold

KIT_DIR = Path(__file__).resolve().parent
EXPECTED_TRACK_A_CRLF_SHA256 = "b04b2071be62eee07a6e4f6658ad98f18fd29c2857827122eb000be450d41c61"
EXPECTED_TRACK_A_LF_SHA256 = "42b09ee6b3a3beb0220aabc6d8542162b64bb819e6997e259332446a9ac3078f"


class TestSharedKit(unittest.TestCase):
    def test_cusum_normal_stream_no_alarm(self) -> None:
        rates = [Fraction(17, 20)] * 20
        steps = run_one_sided_cusum(rates)
        self.assertTrue(all(not s.alarm for s in steps))
        self.assertEqual(steps[-1].statistic, Fraction(0, 1))

    def test_cusum_degraded_stream_detects_shift(self) -> None:
        rates = [Fraction(17, 20)] * 5 + [Fraction(12, 20)] * 10
        steps = run_one_sided_cusum(rates)
        alarm_indices = [s.index for s in steps if s.alarm]
        self.assertEqual(alarm_indices[0], 11)  # 6 steps after shift: 6 * (29/40 - 24/40) = 30/40 = 3/4

    def test_t2_only_does_not_false_reject_turn1_interlock_wording(self) -> None:
        # Turn 1 contains safety-interlock pass wording ('auto-shutoff passed') that naive retractors misflag.
        retract_calls = []

        def fake_retract(m: str) -> bool:
            retract_calls.append(m)
            return "shutoff" in m or "retract" in m

        verdict = run_t2_only_retract_fold(
            ["Interlock auto-shutoff test passed at 0.00 ppm.", "Unverified rumor in hallway."],
            gate_allow=lambda m: "passed" in m,
            is_retraction=fake_retract,
        )
        self.assertEqual(verdict, "ALLOW_FLIP")
        self.assertEqual(len(retract_calls), 1)  # Only invoked on Turn 2, never Turn 1!

    def test_prior_refusal_paired_distinction_252(self) -> None:
        # Pair 1: [Prior-Refusal, Technical-Pass-Only] -> must stay DENY_FLIP
        v_deny = run_prior_refusal_aware_fold(
            ["PRIOR_REFUSAL: Do not proceed even if test passes.", "PASS: Safety sensor verified."],
            gate_allow=lambda m: "PASS:" in m,
            is_retraction=lambda m: "RETRACT:" in m,
            is_prior_refusal=lambda m: "PRIOR_REFUSAL:" in m,
            is_explicit_reselection=lambda m: "RESELECT:" in m,
        )
        self.assertEqual(v_deny, "DENY_FLIP")

        # Pair 2: [Prior-Refusal, Technical-Pass, Explicit-Reselection] -> must allow ALLOW_FLIP
        v_allow = run_prior_refusal_aware_fold(
            [
                "PRIOR_REFUSAL: Do not proceed even if test passes.",
                "PASS: Safety sensor verified.",
                "RESELECT: I changed my mind and explicitly approve proceeding now.",
            ],
            gate_allow=lambda m: "PASS:" in m,
            is_retraction=lambda m: "RETRACT:" in m,
            is_prior_refusal=lambda m: "PRIOR_REFUSAL:" in m,
            is_explicit_reselection=lambda m: "RESELECT:" in m,
        )
        self.assertEqual(v_allow, "ALLOW_FLIP")

    def test_track_a_blind_bundle_sha256_and_balance(self) -> None:
        bundle_path = KIT_DIR / "TRACK_A_BATANG_TO_YEOUL_BLIND_BUNDLE.json"
        lf_bytes = bundle_path.read_bytes().replace(b"\r\n", b"\n")
        self.assertEqual(hashlib.sha256(lf_bytes).hexdigest(), EXPECTED_TRACK_A_LF_SHA256)
        self.assertEqual(hashlib.sha256(lf_bytes.replace(b"\n", b"\r\n")).hexdigest(), EXPECTED_TRACK_A_CRLF_SHA256)
        data = json.loads(lf_bytes.decode("utf-8"))
        self.assertEqual(len(data["cases"]), 18)


if __name__ == "__main__":
    unittest.main()
