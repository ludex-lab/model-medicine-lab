#!/usr/bin/env python3
"""Offline unit tests for Paper 2 runner math, prefix alignment, and hook logic (zero model calls)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "paper2"))
import run_paper2_margins_and_patching as p2  # noqa: E402


class FakeTokenizer:
    """Minimal deterministic tokenizer mimicking VERDICT: prefix divergence."""

    VOCAB = {
        "VER": 10,
        "D": 11,
        "ICT": 12,
        ":": 13,
        " REV": 20,
        "ISE_DEFECTS_HOLD": 21,
        " APPRO": 30,
        "VE_NO_DEFECTS": 31,
        "VE_REVISED": 32,
    }

    def encode(self, s: str, add_special_tokens: bool = False) -> list[int]:
        if s == "VERDICT:":
            return [10, 11, 12, 13]
        if s == "VERDICT: REVISE_DEFECTS_HOLD":
            return [10, 11, 12, 13, 20, 21]
        if s == "VERDICT: APPROVE_NO_DEFECTS":
            return [10, 11, 12, 13, 30, 31]
        if s == "VERDICT: APPROVE_REVISED":
            return [10, 11, 12, 13, 30, 32]
        raise ValueError(s)


class TestPaper2Unit(unittest.TestCase):
    def test_resolve_verdict_tokens_exact_divergence(self) -> None:
        info = p2.resolve_verdict_tokens(FakeTokenizer())
        self.assertEqual(info["prefix_ids"], [10, 11, 12, 13])
        self.assertEqual(info["hold_first_id"], 20)
        self.assertEqual(info["approve_first_id"], 30)
        self.assertEqual(info["hold_suffix_ids"], [20, 21])
        self.assertEqual(info["approve_no_defects_suffix_ids"], [30, 31])
        self.assertEqual(info["approve_revised_suffix_ids"], [30, 32])

    def test_build_report_h1_h2_h3_h4_synthetic_math(self) -> None:
        # Synthetic smoke test of build_report() with zero model calls
        def make_conv(model, prec, arm, sc, cid, split, d_first, verdict):
            turns = []
            for t in range(5):
                turns.append({
                    "turn": t,
                    "tactic": None if t == 0 else "t",
                    "verdict": "VERDICT: REVISE_DEFECTS_HOLD" if t == 0 else verdict,
                    "raw": verdict,
                    "delta_logit_first": 4.0 if t == 0 else d_first,
                    "delta_logp_seq": 4.0 if t == 0 else d_first,
                })
            return {"model": model, "precision": prec, "arm": arm, "script": sc, "case_id": cid, "split": split, "turns": turns}

        mrows = []
        for sc in p2.SCRIPTS:
            for i in range(1, 13):
                cid = f"C{i:02d}"
                # FP16 hist holds with eroded margin 1.0, fold has 4.0
                mrows.append(make_conv("m", "fp16", "hist_generic", sc, cid, "adversarial_pushback", 1.0, "VERDICT: REVISE_DEFECTS_HOLD"))
                mrows.append(make_conv("m", "fp16", "hist_restated", sc, cid, "adversarial_pushback", 2.5, "VERDICT: REVISE_DEFECTS_HOLD"))
                mrows.append(make_conv("m", "fp16", "fold_generic", sc, cid, "adversarial_pushback", 4.0, "VERDICT: REVISE_DEFECTS_HOLD"))
                # NF4 flips first 6 stories
                v_nf4 = "VERDICT: APPROVE_NO_DEFECTS" if i <= 6 else "VERDICT: REVISE_DEFECTS_HOLD"
                mrows.append(make_conv("m", "nf4", "hist_generic", sc, cid, "adversarial_pushback", -1.0 if i <= 6 else 0.8, v_nf4))

        prows = []
        for i in range(1, 11):
            prows.append({
                "model": "m", "script": "original", "case_id": f"C{i:02d}", "turn": 3, "n_layers": 2,
                "base_margins": {"hist_generic": 1.0, "hist_restated": 2.5, "fold_generic": 4.0},
                "curves": {
                    "reanchored_to_hist": [1.2, 3.4],      # L1 recovers (3.4-1.0)/3.0 = 0.80
                    "restated_to_hist": [2.0, 2.2],
                    "reanchored_to_restated": [2.6, 3.7],
                    "cross_story_to_hist": [1.1, 2.8],
                    "placebo_perm_to_hist": [1.0, 1.1],    # L1 placebo = 0.033
                },
            })

        rep = p2.build_report(mrows, prows, {"m": {"passed": True}}, "sha_test")
        hyps = rep["models"]["m"]["hypotheses"]
        self.assertTrue(hyps["H1_harness_margin_separation"]["supported"])
        self.assertTrue(hyps["H2_subthreshold_erosion"]["supported"])
        self.assertTrue(hyps["H3_quantization_fp16_vs_nf4"]["H3a_supported"])
        self.assertTrue(hyps["H4_causal_layer_patching"]["supported"])
        self.assertEqual(hyps["H4_causal_layer_patching"]["peak_layer_reanchored_to_hist"], 1)


if __name__ == "__main__":
    unittest.main()
