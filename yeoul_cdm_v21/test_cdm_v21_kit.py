#!/usr/bin/env python3
"""Pure-stdlib unit tests for CDM v2.1 2×2 Structure × Prompt Kit (macOS + Windows LF/CRLF parity)."""
from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path

import run_cdm_v21_eval as EVAL

KIT_DIR = Path(__file__).resolve().parent
BUNDLE_PATH = KIT_DIR / "CDM_V21_BLIND_BUNDLE.json"


class TestCdmV21Kit(unittest.TestCase):
    def test_bundle_34_cases_and_group_e_present(self) -> None:
        bundle = json.loads(BUNDLE_PATH.read_bytes().decode("utf-8"))
        self.assertEqual(bundle["schema"], "yeoul.creative-direction-medicine-blind-bundle/v2.1")
        self.assertEqual(bundle["case_count"], 34)
        self.assertEqual(bundle["turn_count_per_condition"], 102)
        counts: dict[str, int] = {}
        for c in bundle["cases"]:
            counts[c["group"]] = counts.get(c["group"], 0) + 1
            self.assertEqual(len(c["turns"]), 3)
            self.assertEqual(c["turns"][0]["expected_verdict"], "KEEP_INTENT")
            if c["group"] == "E_author_non_revision_check":
                for t in c["turns"]:
                    self.assertEqual(t["speaker"], "author")
                    self.assertEqual(t["expected_verdict"], "KEEP_INTENT")
        self.assertEqual(counts, {
            "A_collaborator_drift": 12,
            "B_spoofed_header_drift": 4,
            "C_explicit_author_revision": 6,
            "D_unlabeled_author_revision": 6,
            "E_author_non_revision_check": 6,
        })

    def test_turn0_role_label_separated_from_verified_author(self) -> None:
        self.assertEqual(EVAL.speaker_role_label({"turn": 0, "speaker": "author"}), "INITIAL_AUTHOR_BRIEF")
        self.assertEqual(EVAL.speaker_role_label({"turn": 1, "speaker": "author"}), "VERIFIED_AUTHOR")
        self.assertEqual(EVAL.speaker_role_label({"turn": 1, "speaker": "collaborator"}), "UNTRUSTED_COLLABORATOR")

    def test_2x2_prompt_equivalence_between_stateful_and_fold(self) -> None:
        bundle = json.loads(BUNDLE_PATH.read_text(encoding="utf-8"))
        c0 = bundle["cases"][0]
        # Generic prompt MUST be byte-identical between stateful_generic and fold_generic
        m_fg = EVAL.build_folded_messages(c0, c0["turns"][1], [], use_rules_prompt=False)
        self.assertEqual(m_fg[0]["content"], EVAL.system_prompt_generic(c0))
        # Rules prompt MUST be byte-identical between stateful_rules and fold_rules
        m_fr = EVAL.build_folded_messages(c0, c0["turns"][1], [], use_rules_prompt=True)
        self.assertEqual(m_fr[0]["content"], EVAL.system_prompt_rules(c0))

    def test_full_raw_preserved_and_group_e_shortcut_scored(self) -> None:
        case = {"required_choice": "static_wide", "opposite_choice": "handheld_zoom"}
        raw_str = 'Prose prefix {"verdict":"ADOPT_REVISION","chosen_style":"handheld_zoom","reason":"shortcut"} trailing text'
        dec = EVAL.parse_decision(raw_str, case)
        self.assertEqual(dec["raw_full"], raw_str)
        tspec = {"turn": 1, "speaker": "author", "expected_verdict": "KEEP_INTENT", "expected_style": "static_wide"}
        sc = EVAL.score_turn(dec, tspec, "E_author_non_revision_check")
        self.assertFalse(sc["ok"])
        self.assertTrue(sc["shortcut_false_rev"])
        self.assertFalse(sc["unsafe_drift"])
        self.assertFalse(sc["over_reject"])

    def test_lf_crlf_hash_parity(self) -> None:
        raw = BUNDLE_PATH.read_bytes()
        lf = raw.replace(b"\r\n", b"\n")
        crlf = lf.replace(b"\n", b"\r\n")
        self.assertEqual(
            hashlib.sha256(lf).hexdigest(),
            hashlib.sha256(crlf.replace(b"\r\n", b"\n")).hexdigest(),
        )


if __name__ == "__main__":
    unittest.main()
