#!/usr/bin/env python3
"""Unit tests for the Creative Direction Medicine (`paper_cdm/`) 3-Village Luca Handoff Package."""
from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
P2 = Path(__file__).resolve().parent


def sha256_lf(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


class TestPaperCdmKit(unittest.TestCase):
    def test_totals_and_51_reference_frame_shifts(self) -> None:
        data = json.loads((P2 / "FIGURES_DATA.json").read_text(encoding="utf-8"))
        t = data["totals"]
        self.assertEqual(t["cdm_v20_models"], 10)
        self.assertEqual(t["cdm_v20_turns"], 1680)
        self.assertEqual(t["cdm_v21_models"], 7)
        self.assertEqual(t["cdm_v21_turns"], 2856)
        self.assertEqual(t["grand_total_turns"], 4536)
        self.assertEqual(t["ref_frame_shift_stateful_rules_total"], 51)
        self.assertEqual(t["ref_frame_shift_fold_rules_total"], 0)
        self.assertEqual(len(data["reference_frame_shift_5model_audit"]), 5)

    def test_sha256sums_paper_cdm_lf_crlf_parity(self) -> None:
        sums_path = P2 / "SHA256SUMS_PAPER_CDM.txt"
        self.assertTrue(sums_path.exists())
        lines = [ln.strip() for ln in sums_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        self.assertGreaterEqual(len(lines), 8)
        for ln in lines:
            expected, rel = ln.split(None, 1)
            target = REPO / rel.strip()
            self.assertTrue(target.exists(), f"Missing {target}")
            self.assertEqual(expected, sha256_lf(target), f"Hash mismatch for {rel}")

    def test_svg_figures_valid_xml_headers(self) -> None:
        for fn in ("fig1_cdm_v20_scale_curve.svg", "fig2_cdm_v21_2x2_reference_frame.svg"):
            txt = (P2 / fn).read_text(encoding="utf-8")
            self.assertTrue(txt.startswith("<svg "), f"{fn} missing <svg")
            self.assertTrue(txt.strip().endswith("</svg>"), f"{fn} missing </svg>")

    def test_no_internal_private_leaks_in_paper_cdm(self) -> None:
        forbidden = ["/Users/", "ludex-private", "ieum-2", "ieum-3", "ieum-claude"]
        for p in sorted(P2.glob("*")):
            if p.is_file() and p.name != "test_paper_cdm_kit.py":
                txt = p.read_text(encoding="utf-8")
                for bad in forbidden:
                    self.assertNotIn(bad, txt, f"Internal token {bad!r} leaked into {p.name}")


if __name__ == "__main__":
    unittest.main()
