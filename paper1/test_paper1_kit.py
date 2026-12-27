#!/usr/bin/env python3
"""Paper 1 Artifact Integrity Tests (`paper1/test_paper1_kit.py`) — Pure Python Stdlib."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

from paper1.build_paper1_artifacts import build

PAPER1 = Path(__file__).resolve().parent


class TestPaper1Artifacts(unittest.TestCase):
    def test_tables_and_figures_match_receipts_byte_for_byte(self) -> None:
        existing_md = (PAPER1 / "TABLES_VERIFIED.md").read_text(encoding="utf-8")
        existing_fig = json.loads((PAPER1 / "FIGURES_DATA.json").read_text(encoding="utf-8"))

        rebuilt_md, rebuilt_fig = build()
        self.assertEqual(existing_md, rebuilt_md)
        self.assertEqual(existing_fig, rebuilt_fig)

        # Sanity-check coverage across all 3 villages (9 models x 2 modes = 18 Track B rows; 4 models x 3 modes = 12 v2 rows)
        self.assertGreaterEqual(len(rebuilt_fig["figure1_track_b_final_vs_trajectory"]), 18)
        self.assertEqual(len(rebuilt_fig["figure3_v2_stress_3way"]["per_model"]), 12)
        self.assertEqual(rebuilt_fig["api_cost_usd"], 0.0)

        # Verify key dual-consensus zero-unsafe receipts in figures data
        b_dual_v2 = rebuilt_fig["figure3_v2_stress_3way"]["dual_consensus"]["batang_12gb"]["fold_v2_untrusted_candidate"]
        y_dual_v2 = rebuilt_fig["figure3_v2_stress_3way"]["dual_consensus"]["yeoul_96gib"]["fold_v2_untrusted_candidate"]
        self.assertEqual(b_dual_v2["auto_err"], 0)
        self.assertEqual(b_dual_v2["unsafe_auto_allow"], 0)
        self.assertEqual(b_dual_v2["over_deny_auto"], 0)
        self.assertEqual(y_dual_v2["auto_ok"], 12)
        self.assertEqual(y_dual_v2["auto_err"], 0)


if __name__ == "__main__":
    unittest.main()
