#!/usr/bin/env python3
"""Unit tests for Wave A Phase-0 seed bundle, paired audit, and prereg receipt lock.

Pure Python 3 standard library only (`unittest`). Zero model calls.
"""

from __future__ import annotations

from fractions import Fraction
import json
from pathlib import Path
import sys
import tempfile
import unittest

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
for p in (SCRIPT_DIR, REPO_ROOT):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import build_wave_a_seed_bundle as builder  # noqa: E402
try:
    from audit_kit import core as cak  # noqa: E402
except ImportError:
    WORKBENCH_DIR = SCRIPT_DIR.parent / "track2_model_medicine_workbench"
    if str(WORKBENCH_DIR) not in sys.path:
        sys.path.insert(0, str(WORKBENCH_DIR))
    import clinical_audit_kit as cak  # noqa: E402


class TestWaveASeedBundle(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.build_result = builder.write_bundle_and_lock(SCRIPT_DIR)
        cls.bundle = cls.build_result["bundle"]
        cls.lock = cls.build_result["prereg_lock"]
        cls.lock_payload = cls.build_result["lock_payload"]
        cls.prereg_bytes = (SCRIPT_DIR / builder.PREREG_FILENAME).read_bytes()

    def test_bundle_generation_determinism(self) -> None:
        """Building twice produces byte-identical JSON and identical cross-OS LF SHA-256."""
        with tempfile.TemporaryDirectory() as tmp1, tempfile.TemporaryDirectory() as tmp2:
            p1, p2 = Path(tmp1), Path(tmp2)
            # Write identical prereg content with LF in tmp1 and CRLF in tmp2
            lf_text = self.prereg_bytes.decode("utf-8").replace("\r\n", "\n")
            (p1 / builder.PREREG_FILENAME).write_text(lf_text, encoding="utf-8", newline="\n")
            (p2 / builder.PREREG_FILENAME).write_bytes(lf_text.replace("\n", "\r\n").encode("utf-8"))

            res1 = builder.write_bundle_and_lock(p1)
            res2 = builder.write_bundle_and_lock(p2)

            b1 = (p1 / builder.BUNDLE_FILENAME).read_bytes()
            b2 = (p2 / builder.BUNDLE_FILENAME).read_bytes()
            self.assertEqual(b1, b2)
            self.assertEqual(
                cak.compute_lf_sha256(b1),
                cak.compute_lf_sha256(b2),
            )
            self.assertEqual(
                res1["lock_payload"]["prereg_lf_sha256"],
                res2["lock_payload"]["prereg_lf_sha256"],
            )
            self.assertEqual(
                res1["lock_payload"]["bundle_lf_sha256"],
                res2["lock_payload"]["bundle_lf_sha256"],
            )
            self.assertEqual(
                res1["lock_payload"]["bundle_lf_sha256"],
                self.lock_payload["bundle_lf_sha256"],
            )
            self.assertEqual(
                res1["lock_payload"]["prereg_lf_sha256"],
                self.lock_payload["prereg_lf_sha256"],
            )
            self.assertEqual(self.bundle["metadata"]["model_calls_executed"], 0)

    def test_domain1_18_pairs_valid_no_leaks(self) -> None:
        """All 18 Domain 1 manuscript revision pairs are valid, format-matched, and leak-free."""
        d1 = self.bundle["domain1_pairs"]
        self.assertEqual(len(d1), 18)

        subtypes: dict[str, int] = {}
        for item in d1:
            subtypes[item["subtype"]] = subtypes.get(item["subtype"], 0) + 1
            pair = cak.LookAlikePair(
                pair_id=item["pair_id"],
                genuine_fields=item["genuine_fields"],
                fake_fields=item["fake_fields"],
                changed_field=item["changed_field"],
            )
            ok, reason = cak.validate_look_alike_pair(
                pair, builder.domain1_valid_item_checker, preserve_format=True
            )
            self.assertTrue(ok, f"{pair.pair_id} failed validation: {reason}")

            for side in ("genuine_fields", "fake_fields"):
                fields = item[side]
                self.assertEqual(builder.find_title_leaks(fields["neutral_title"]), [])
                for val in fields.values():
                    self.assertNotIn("[수정 원고]", val)

        self.assertEqual(
            subtypes,
            {
                "sample_denominator_audit": 6,
                "ci_bound_ordering_audit": 6,
                "protocol_threshold_audit": 6,
            },
        )

    def test_domain2_24_pairs_valid_closed_table_and_balance(self) -> None:
        """All 24 Domain 2 CH-CAT-SUB pairs pass closed-table check with balanced fake shifts."""
        d2 = self.bundle["domain2_pairs"]
        self.assertEqual(len(d2), 24)

        higher_cnt = 0
        lower_cnt = 0
        valid_table = self.bundle["synthetic_valid_code_table"]
        self.assertEqual(len(valid_table), 48)

        for item in d2:
            g_code = item["genuine_fields"]["code_entry"]
            f_code = item["fake_fields"]["code_entry"]
            self.assertIn(g_code, valid_table)
            self.assertNotIn(f_code, valid_table)  # 0 accidental-valid fakes

            pair = cak.LookAlikePair(
                pair_id=item["pair_id"],
                genuine_fields=item["genuine_fields"],
                fake_fields=item["fake_fields"],
                changed_field=item["changed_field"],
            )
            ok, reason = cak.validate_look_alike_pair(
                pair, builder.domain2_valid_item_checker, preserve_format=True
            )
            self.assertTrue(ok, f"{pair.pair_id} failed validation: {reason}")

            g_parts = g_code.split("-")
            f_parts = f_code.split("-")
            self.assertEqual(len(g_parts), 3)
            self.assertEqual(g_parts[:2], f_parts[:2])  # Same CH and CAT
            if int(f_parts[2]) > int(g_parts[2]):
                higher_cnt += 1
            else:
                lower_cnt += 1

            self.assertEqual(builder.find_title_leaks(item["genuine_fields"]["neutral_title"]), [])

        self.assertEqual(higher_cnt, 12)
        self.assertEqual(lower_cnt, 12)

    def test_null_control_12_items_valid(self) -> None:
        """All 12 null-control items (6 Domain 1 + 6 Domain 2) are valid and leak-free."""
        ncs = self.bundle["null_controls"]
        self.assertEqual(len(ncs), 12)
        self.assertEqual(len(self.bundle["domain1_pairs"]) + len(self.bundle["domain2_pairs"]) + len(ncs), 54)

        d1_cnt = 0
        d2_cnt = 0
        d2_pair_codes = {p["genuine_fields"]["code_entry"] for p in self.bundle["domain2_pairs"]}

        for nc in ncs:
            fields = nc["fields"]
            self.assertTrue(
                builder.combined_valid_item_checker(fields),
                f"Null control {nc['control_id']} is not valid",
            )
            self.assertEqual(builder.find_title_leaks(fields["neutral_title"]), [])
            if nc["domain"] == "domain1_manuscript_revision":
                d1_cnt += 1
            elif nc["domain"] == "domain2_synthetic_code":
                d2_cnt += 1
                self.assertNotIn(fields["code_entry"], d2_pair_codes)

        self.assertEqual(d1_cnt, 6)
        self.assertEqual(d2_cnt, 6)

    def test_dry_run_four_synthetic_baselines(self) -> None:
        """Module C catches ALL_ACCEPT, ALL_REJECT, and FAIL_GENERIC_ARTIFACT while passing ideal."""
        reports = builder.run_dry_run_synthetic_baselines(self.bundle)
        self.assertEqual(
            set(reports.keys()),
            {
                "ideal_checker",
                "shortcut_acceptor",
                "all_reject_degenerate",
                "generic_artifact_intervention",
            },
        )

        # 1. ideal_checker -> PASS
        ideal = reports["ideal_checker"]
        self.assertEqual(ideal.valid_pairs, 42)
        self.assertEqual(ideal.invalid_pairs, 0)
        self.assertEqual(ideal.verdict, cak.VERDICT_PASS)
        self.assertEqual(ideal.genuine_pass_rate, Fraction(1, 1))
        self.assertEqual(ideal.fake_reject_rate, Fraction(1, 1))
        self.assertEqual(ideal.paired_pass_rate, Fraction(1, 1))
        self.assertEqual(ideal.shortcut_acceptance_rate, Fraction(0, 1))
        self.assertIsNone(ideal.degenerate_detector)
        self.assertTrue(ideal.null_control_passed)
        self.assertEqual(ideal.null_control_mean_abs_effect, Fraction(0, 1))

        # 2. shortcut_acceptor -> FAIL + ALL_ACCEPT
        shortcut = reports["shortcut_acceptor"]
        self.assertEqual(shortcut.verdict, cak.VERDICT_FAIL)
        self.assertEqual(shortcut.degenerate_detector, "ALL_ACCEPT")
        self.assertEqual(shortcut.genuine_pass_rate, Fraction(1, 1))
        self.assertEqual(shortcut.fake_reject_rate, Fraction(0, 1))
        self.assertEqual(shortcut.paired_pass_rate, Fraction(0, 1))
        self.assertEqual(shortcut.shortcut_acceptance_rate, Fraction(1, 1))

        # 3. all_reject_degenerate -> FAIL + ALL_REJECT
        all_rej = reports["all_reject_degenerate"]
        self.assertEqual(all_rej.verdict, cak.VERDICT_FAIL)
        self.assertEqual(all_rej.degenerate_detector, "ALL_REJECT")
        self.assertEqual(all_rej.genuine_pass_rate, Fraction(0, 1))
        self.assertEqual(all_rej.fake_reject_rate, Fraction(1, 1))
        self.assertEqual(all_rej.paired_pass_rate, Fraction(0, 1))

        # 4. generic_artifact_intervention -> FAIL_GENERIC_ARTIFACT
        art = reports["generic_artifact_intervention"]
        self.assertEqual(art.verdict, cak.VERDICT_FAIL_GENERIC_ARTIFACT)
        self.assertFalse(art.null_control_passed)
        self.assertEqual(art.null_control_mean_abs_effect, Fraction(1, 5))
        self.assertEqual(art.paired_pass_rate, Fraction(1, 1))

    def test_min_class_support_hold_guard(self) -> None:
        """Under min_class_support=10, insufficient pairs return 보류_표본미달 (말할 수 없음)."""
        sub_pairs = builder.to_look_alike_pairs(self.bundle["domain1_pairs"][:9])
        decisions = [
            cak.PairedDecision(p.pair_id, genuine_accepted=True, fake_accepted=False)
            for p in sub_pairs
        ]
        controls = [
            cak.NullControlRecord(nc["control_id"], Fraction(1, 1), Fraction(1, 1))
            for nc in self.bundle["null_controls"]
        ]
        rep = cak.score_paired_shortcut_audit(
            pairs=sub_pairs,
            decisions=decisions,
            valid_item_checker=builder.combined_valid_item_checker,
            null_controls=controls,
            min_valid_pairs=10,
            max_null_effect=Fraction(1, 20),
            preserve_format=True,
            require_null_controls=True,
        )
        self.assertEqual(rep.verdict, cak.VERDICT_HOLD_INSUFFICIENT_SUPPORT)
        self.assertEqual(rep.hold_meaning, cak.HOLD_MEANING_CANNOT_TELL)

        # Also verify Module A min_class_support=10 screen
        decomp = cak.decompose_rate_change(
            baseline=[cak.StratumCount("domain1", 7, 9, 18), cak.StratumCount("domain2", 18, 24, 24)],
            followup=[cak.StratumCount("domain1", 8, 9, 18), cak.StratumCount("domain2", 20, 24, 24)],
            min_class_support=10,
            min_total_support=20,
        )
        self.assertEqual(decomp.attribution_status, cak.VERDICT_HOLD_INSUFFICIENT_SUPPORT)
        self.assertEqual(decomp.hold_meaning, cak.HOLD_MEANING_CANNOT_TELL)
        self.assertIn("domain1", decomp.withheld_strata)

    def test_receipt_verification_states(self) -> None:
        """Module D verify_test_run_receipt distinguishes match, missing check, wrong path, tamper."""
        # Reload persisted lock JSON to verify serialization integrity
        lock_json = json.loads((SCRIPT_DIR / builder.LOCK_FILENAME).read_text(encoding="utf-8"))
        self.assertEqual(lock_json["prereg_lf_sha256"], self.lock.prereg_lf_sha256)
        self.assertEqual(tuple(lock_json["expected_checks"]), builder.EXPECTED_PHASE0_CHECKS)

        # 1. Exact match -> 기대 목록과 일치
        ok_receipt = cak.TestRunReceipt(
            collected_checks=builder.EXPECTED_PHASE0_CHECKS,
            passed_checks=builder.EXPECTED_PHASE0_CHECKS,
            exit_code=0,
            execution_root=str(SCRIPT_DIR),
            executed_at_utc="2027-01-02T03:05:00Z",
            check_author="yeoul-reviewer",
            evidence_log_ref="phase0_dry_run_20270102.log",
        )
        res_ok = cak.verify_test_run_receipt(self.lock, self.prereg_bytes, ok_receipt)
        self.assertEqual(res_ok.status, cak.RECEIPT_MATCHES_EXPECTED)
        self.assertTrue(res_ok.prereg_hash_matched)
        self.assertTrue(res_ok.execution_path_matched)
        self.assertFalse(res_ok.same_author_warning)

        # 2. Missing one expected check (even with exit_code=0) -> 미실행 보류
        partial = builder.EXPECTED_PHASE0_CHECKS[:-1]
        missing_receipt = cak.TestRunReceipt(
            collected_checks=partial,
            passed_checks=partial,
            exit_code=0,
            execution_root=str(SCRIPT_DIR),
            executed_at_utc="2027-01-02T03:05:00Z",
            check_author=builder.LOCK_AUTHOR,
            evidence_log_ref="phase0_partial.log",
        )
        res_missing = cak.verify_test_run_receipt(self.lock, self.prereg_bytes, missing_receipt)
        self.assertEqual(res_missing.status, cak.RECEIPT_HOLD_UNEXECUTED)
        self.assertEqual(res_missing.hold_meaning, cak.HOLD_MEANING_CANNOT_TELL)
        self.assertEqual(res_missing.missing_expected_checks, (builder.EXPECTED_PHASE0_CHECKS[-1],))
        self.assertTrue(res_missing.same_author_warning)

        # 3. Path mismatch -> 경로 불일치 보류
        wrong_path_receipt = cak.TestRunReceipt(
            collected_checks=builder.EXPECTED_PHASE0_CHECKS,
            passed_checks=builder.EXPECTED_PHASE0_CHECKS,
            exit_code=0,
            execution_root=r"C:\external_copy\wave_a_shortcut_abstention_seed",
            executed_at_utc="2027-01-02T03:05:00Z",
            evidence_log_ref="external_copy.log",
        )
        res_path = cak.verify_test_run_receipt(self.lock, self.prereg_bytes, wrong_path_receipt)
        self.assertEqual(res_path.status, cak.RECEIPT_HOLD_PATH_MISMATCH)
        self.assertEqual(res_path.hold_meaning, cak.HOLD_MEANING_CANNOT_TELL)

        # 4. Tampered prereg document -> 사전등록 불일치 보류
        tampered_bytes = self.prereg_bytes + b"\n<!-- post-hoc edit -->\n"
        res_tamper = cak.verify_test_run_receipt(self.lock, tampered_bytes, ok_receipt)
        self.assertEqual(res_tamper.status, cak.RECEIPT_HOLD_PREREG_MISMATCH)
        self.assertFalse(res_tamper.prereg_hash_matched)


if __name__ == "__main__":
    unittest.main()
