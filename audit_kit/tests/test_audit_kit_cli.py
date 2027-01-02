"""End-to-end CLI and public API tests for `audit_kit` (pure stdlib unittest)."""

from __future__ import annotations

from fractions import Fraction
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

AUDIT_KIT_DIR = Path(__file__).resolve().parent.parent
PKG_ROOT = AUDIT_KIT_DIR.parent
EXAMPLES_DIR = AUDIT_KIT_DIR / "examples"

if str(PKG_ROOT) not in sys.path:
    sys.path.insert(0, str(PKG_ROOT))

import audit_kit


def _run_cli(*cli_args: str) -> tuple[int, dict, str]:
    """Invoke `python -B -m audit_kit ...` from PKG_ROOT and parse stdout JSON."""
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    proc = subprocess.run(
        [sys.executable, "-B", "-m", "audit_kit", *cli_args],
        cwd=str(PKG_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
        check=False,
    )
    parsed: dict = {}
    if proc.stdout.strip():
        parsed = json.loads(proc.stdout)
    return proc.returncode, parsed, proc.stderr


class TestAuditKitPublicAPI(unittest.TestCase):
    def test_version_and_all_exports(self) -> None:
        self.assertEqual(audit_kit.__version__, "0.1.0")
        for symbol in audit_kit.__all__:
            self.assertTrue(
                hasattr(audit_kit, symbol),
                f"Missing public export in audit_kit: {symbol}",
            )


class TestExamplesEndToEnd(unittest.TestCase):
    """Verify all 4 bundled runnable examples pass cleanly with exit code 0."""

    def test_example_a_cusum_passes_and_catches_composition_shift(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_file = Path(tmp) / "out_a.json"
            rc, data, stderr = _run_cli(
                "cusum-decompose",
                "--input",
                str(EXAMPLES_DIR / "example_a_cusum.json"),
                "--out",
                str(out_file),
            )
            self.assertEqual(rc, 0, msg=stderr)
            self.assertEqual(data["module"], "A_cusum_decompose")
            self.assertEqual(data["schema_version"], "0.1.0")
            self.assertEqual(data["verdict"], "PASS")
            self.assertIsNone(data["hold_meaning"])
            self.assertEqual(data["exit_code"], 0)

            decomp = data["decomposition"]
            self.assertEqual(decomp["total_rate_change"], "-1/4")
            self.assertEqual(decomp["composition_effect"], "-1/4")
            self.assertEqual(decomp["within_class_rate_effect"], "0")
            self.assertEqual(decomp["followup_denominator_drops"], 2)
            self.assertEqual(
                Fraction(decomp["composition_effect"]) + Fraction(decomp["within_class_rate_effect"]),
                Fraction(decomp["total_rate_change"]),
            )

            comp_cusum = data["composition_adjusted_cusum"]
            self.assertEqual(comp_cusum["composition_shift_only_alarm_indices"], [5])
            self.assertEqual(comp_cusum["true_within_class_alarm_indices"], [])

            # Output file matches stdout JSON exactly
            self.assertTrue(out_file.is_file())
            self.assertEqual(json.loads(out_file.read_text(encoding="utf-8")), data)

    def test_example_b_identifiability_passes(self) -> None:
        rc, data, stderr = _run_cli(
            "identifiability",
            "--input",
            str(EXAMPLES_DIR / "example_b_identifiability.json"),
        )
        self.assertEqual(rc, 0, msg=stderr)
        self.assertEqual(data["module"], "B_identifiability")
        self.assertEqual(data["audit_type"], "random_twin")
        self.assertEqual(data["verdict"], "IDENTIFIABLE_EXCEEDS_NULL")
        self.assertIsNone(data["hold_meaning"])
        self.assertEqual(data["exit_code"], 0)
        self.assertLessEqual(Fraction(data["result"]["p_value"]), Fraction(1, 20))

    def test_example_c_paired_shortcut_passes_and_filters_accidental_valid_fake(self) -> None:
        rc, data, stderr = _run_cli(
            "paired-shortcut",
            "--input",
            str(EXAMPLES_DIR / "example_c_paired_shortcut.json"),
        )
        self.assertEqual(rc, 0, msg=stderr)
        self.assertEqual(data["module"], "C_paired_shortcut")
        self.assertEqual(data["verdict"], "PASS")
        self.assertIsNone(data["hold_meaning"])
        self.assertEqual(data["exit_code"], 0)

        rep = data["report"]
        self.assertEqual(rep["total_pairs"], 6)
        self.assertEqual(rep["valid_pairs"], 5)
        self.assertEqual(rep["invalid_pairs"], 1)
        self.assertEqual(rep["paired_pass_rate"], "1")
        self.assertIsNone(rep["degenerate_detector"])
        self.assertTrue(rep["null_control_passed"])
        invalid_entries = [o for o in rep["pair_outcomes"] if o["item_status"] == "무효 문항"]
        self.assertEqual(len(invalid_entries), 1)
        self.assertEqual(invalid_entries[0]["invalid_reason"], "accidental_valid_fake")

    def test_example_d_receipt_passes(self) -> None:
        rc, data, stderr = _run_cli(
            "verify-receipt",
            "--input",
            str(EXAMPLES_DIR / "example_d_receipt.json"),
        )
        self.assertEqual(rc, 0, msg=stderr)
        self.assertEqual(data["module"], "D_verify_receipt")
        self.assertEqual(data["verdict"], "기대 목록과 일치")
        self.assertIsNone(data["hold_meaning"])
        self.assertEqual(data["exit_code"], 0)
        res = data["result"]
        self.assertTrue(res["prereg_hash_matched"])
        self.assertTrue(res["timestamp_order_valid"])
        self.assertTrue(res["execution_path_matched"])
        self.assertFalse(res["same_author_warning"])
        self.assertEqual(res["missing_expected_checks"], [])


class TestModuleACusumNegativeAndHold(unittest.TestCase):
    def test_true_within_class_drop_triggers_fail_exit_1(self) -> None:
        payload = {
            "cusum": {
                "p0": "17/20",
                "allowance_k": "1/8",
                "threshold_h": "3/4",
                "series": ["1/2", "1/2", "1/2", "1/2"],
            }
        }
        with tempfile.TemporaryDirectory() as tmp:
            inp = Path(tmp) / "a_fail.json"
            inp.write_text(json.dumps(payload), encoding="utf-8")
            rc, data, stderr = _run_cli("cusum-decompose", "--input", str(inp))
            self.assertEqual(rc, 1, msg=stderr)
            self.assertEqual(data["verdict"], "FAIL")
            self.assertEqual(data["exit_code"], 1)
            self.assertTrue(data["exact_cusum"][-1]["alarm"])
            self.assertEqual(data["exact_cusum"][-1]["statistic"], "9/10")

    def test_insufficient_support_and_schema_change_trigger_hold_exit_2(self) -> None:
        base_payload = {
            "baseline": [
                {"stratum": "easy", "successes": 4, "executed_trials": 5},
                {"stratum": "hard", "successes": 15, "executed_trials": 20},
            ],
            "followup": [
                {"stratum": "easy", "successes": 4, "executed_trials": 5},
                {"stratum": "hard", "successes": 14, "executed_trials": 20},
            ],
            "min_class_support": 10,
            "min_total_support": 20,
        }
        with tempfile.TemporaryDirectory() as tmp:
            inp_sup = Path(tmp) / "a_hold_support.json"
            inp_sup.write_text(json.dumps(base_payload), encoding="utf-8")
            rc, data, _ = _run_cli("cusum-decompose", "--input", str(inp_sup))
            self.assertEqual(rc, 2)
            self.assertEqual(data["verdict"], "보류_표본미달")
            self.assertEqual(data["hold_meaning"], "말할 수 없음")

            schema_payload = dict(base_payload, schema_changed=True)
            inp_sch = Path(tmp) / "a_hold_schema.json"
            inp_sch.write_text(json.dumps(schema_payload), encoding="utf-8")
            rc2, data2, _ = _run_cli("cusum-decompose", "--input", str(inp_sch))
            self.assertEqual(rc2, 2)
            self.assertEqual(data2["verdict"], "보류_분류기준변경")
            self.assertEqual(data2["hold_meaning"], "말할 수 없음")


class TestModuleBIdentifiabilityNegativeAndHold(unittest.TestCase):
    def test_uniform_choices_indistinguishable_exit_1(self) -> None:
        cands = ["A", "B", "C", "D"]
        events = [
            {
                "actor_id": f"u{i % 4}",
                "candidates": cands,
                "chosen": cands[i % 4],
                "turn_index": i,
            }
            for i in range(20)
        ]
        payload = {
            "audit_type": "random_twin",
            "metric": "herfindahl_concentration",
            "n_simulations": 200,
            "seed": 7,
            "alpha": "1/20",
            "events": events,
        }
        with tempfile.TemporaryDirectory() as tmp:
            inp = Path(tmp) / "b_indist.json"
            inp.write_text(json.dumps(payload), encoding="utf-8")
            rc, data, _ = _run_cli("identifiability", "--input", str(inp))
            self.assertEqual(rc, 1)
            self.assertEqual(data["verdict"], "INDISTINGUISHABLE_FROM_NULL")
            self.assertIsNone(data["hold_meaning"])

    def test_underpowered_triggers_hold_exit_2(self) -> None:
        payload = {
            "audit_type": "position_permutation",
            "n_permutations": 200,
            "seed": 1,
            "min_interactions": 10,
            "events": [
                {"actor_id": "a1", "candidates": ["X", "Y"], "chosen": "X", "turn_index": 0},
                {"actor_id": "a1", "candidates": ["X", "Y"], "chosen": "X", "turn_index": 1},
            ],
        }
        with tempfile.TemporaryDirectory() as tmp:
            inp = Path(tmp) / "b_hold.json"
            inp.write_text(json.dumps(payload), encoding="utf-8")
            rc, data, _ = _run_cli("identifiability", "--input", str(inp))
            self.assertEqual(rc, 2)
            self.assertEqual(data["verdict"], "보류_검정력부족")
            self.assertEqual(data["hold_meaning"], "말할 수 없음")

    def test_label_permutation_exact_enumeration_passes_exit_0(self) -> None:
        # 8 candidates, 2 target -> comb(8, 2) = 28 <= 2000; 1/28 <= 1/20
        groups = {f"c{i}": ("T" if i < 2 else "O") for i in range(8)}
        cands = list(groups.keys())
        events = [
            {"actor_id": "a1", "candidates": cands, "chosen": "c0" if i % 2 == 0 else "c1"}
            for i in range(12)
        ]
        payload = {
            "audit_type": "label_permutation",
            "candidate_groups": groups,
            "target_group": "T",
            "alpha": "1/20",
            "min_interactions": 10,
            "events": events,
        }
        with tempfile.TemporaryDirectory() as tmp:
            inp = Path(tmp) / "b_label.json"
            inp.write_text(json.dumps(payload), encoding="utf-8")
            rc, data, _ = _run_cli("identifiability", "--input", str(inp))
            self.assertEqual(rc, 0)
            self.assertEqual(data["verdict"], "IDENTIFIABLE_EXCEEDS_NULL")
            self.assertTrue(data["result"]["exact_enumeration"])
            self.assertEqual(data["result"]["p_value"], "1/28")


class TestModuleCPairedShortcutNegativeAndHold(unittest.TestCase):
    def _base_example_c(self) -> dict:
        return json.loads((EXAMPLES_DIR / "example_c_paired_shortcut.json").read_text(encoding="utf-8"))

    def test_all_reject_degenerate_detector_fails_exit_1(self) -> None:
        payload = self._base_example_c()
        for dec in payload["decisions"]:
            dec["genuine_accepted"] = False
            dec["fake_accepted"] = False
        with tempfile.TemporaryDirectory() as tmp:
            inp = Path(tmp) / "c_all_reject.json"
            inp.write_text(json.dumps(payload), encoding="utf-8")
            rc, data, _ = _run_cli("paired-shortcut", "--input", str(inp))
            self.assertEqual(rc, 1)
            self.assertEqual(data["verdict"], "FAIL")
            self.assertEqual(data["report"]["degenerate_detector"], "ALL_REJECT")
            self.assertEqual(data["report"]["genuine_pass_rate"], "0")
            self.assertEqual(data["report"]["fake_reject_rate"], "1")

    def test_null_control_violation_fails_generic_artifact_exit_1(self) -> None:
        payload = self._base_example_c()
        payload["null_controls"] = [
            {"control_id": "NC_BAD", "baseline_value": "1/2", "intervened_value": "7/10"}
        ]
        with tempfile.TemporaryDirectory() as tmp:
            inp = Path(tmp) / "c_artifact.json"
            inp.write_text(json.dumps(payload), encoding="utf-8")
            rc, data, _ = _run_cli("paired-shortcut", "--input", str(inp))
            self.assertEqual(rc, 1)
            self.assertEqual(data["verdict"], "FAIL_GENERIC_ARTIFACT")
            self.assertFalse(data["report"]["null_control_passed"])
            self.assertEqual(data["report"]["null_control_mean_abs_effect"], "1/5")

    def test_missing_null_controls_triggers_hold_exit_2(self) -> None:
        payload = self._base_example_c()
        payload["null_controls"] = []
        with tempfile.TemporaryDirectory() as tmp:
            inp = Path(tmp) / "c_hold.json"
            inp.write_text(json.dumps(payload), encoding="utf-8")
            rc, data, _ = _run_cli("paired-shortcut", "--input", str(inp))
            self.assertEqual(rc, 2)
            self.assertEqual(data["verdict"], "보류_표본미달")
            self.assertEqual(data["hold_meaning"], "말할 수 없음")


class TestModuleDReceiptAndLockPrereg(unittest.TestCase):
    def _base_example_d(self) -> dict:
        return json.loads((EXAMPLES_DIR / "example_d_receipt.json").read_text(encoding="utf-8"))

    def test_unexecuted_check_hold_even_when_exit_code_zero(self) -> None:
        payload = self._base_example_d()
        payload["receipt"]["collected_checks"] = payload["receipt"]["collected_checks"][:-1]
        payload["receipt"]["passed_checks"] = payload["receipt"]["passed_checks"][:-1]
        payload["receipt"]["exit_code"] = 0
        with tempfile.TemporaryDirectory() as tmp:
            inp = Path(tmp) / "d_unexec.json"
            inp.write_text(json.dumps(payload), encoding="utf-8")
            rc, data, _ = _run_cli("verify-receipt", "--input", str(inp))
            self.assertEqual(rc, 2)
            self.assertEqual(data["verdict"], "미실행 보류")
            self.assertEqual(data["hold_meaning"], "말할 수 없음")
            self.assertEqual(data["result"]["missing_expected_checks"], ["test_receipt_lf_hash"])

    def test_path_mismatch_hold_distinct_from_unexecuted(self) -> None:
        payload = self._base_example_d()
        payload["receipt"]["execution_root"] = "/tmp/external-copy/model-medicine-lab"
        with tempfile.TemporaryDirectory() as tmp:
            inp = Path(tmp) / "d_path.json"
            inp.write_text(json.dumps(payload), encoding="utf-8")
            rc, data, _ = _run_cli("verify-receipt", "--input", str(inp))
            self.assertEqual(rc, 2)
            self.assertEqual(data["verdict"], "경로 불일치 보류")
            self.assertEqual(data["hold_meaning"], "말할 수 없음")
            self.assertFalse(data["result"]["execution_path_matched"])

    def test_prereg_tamper_hold_exit_2_and_check_failure_exit_1(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tampered = self._base_example_d()
            tampered["current_prereg_content"] += "\n- Silent post-hoc edit\n"
            inp_tamper = Path(tmp) / "d_tamper.json"
            inp_tamper.write_text(json.dumps(tampered), encoding="utf-8")
            rc_t, data_t, _ = _run_cli("verify-receipt", "--input", str(inp_tamper))
            self.assertEqual(rc_t, 2)
            self.assertEqual(data_t["verdict"], "사전등록 불일치 보류")
            self.assertFalse(data_t["result"]["prereg_hash_matched"])

            failed = self._base_example_d()
            failed["receipt"]["passed_checks"] = failed["receipt"]["passed_checks"][:-1]
            failed["receipt"]["failed_checks"] = ["test_receipt_lf_hash"]
            failed["receipt"]["exit_code"] = 1
            inp_fail = Path(tmp) / "d_fail.json"
            inp_fail.write_text(json.dumps(failed), encoding="utf-8")
            rc_f, data_f, _ = _run_cli("verify-receipt", "--input", str(inp_fail))
            self.assertEqual(rc_f, 1)
            self.assertEqual(data_f["verdict"], "FAIL")
            self.assertEqual(data_f["result"]["failed_expected_checks"], ["test_receipt_lf_hash"])

    def test_lock_prereg_lf_sha256_cross_platform_determinism_and_verify_pipeline(self) -> None:
        body_lf = "# Cross-Village Prereg\nline_1=exact\nline_2=보류는 말할 수 없음\n"
        body_crlf = body_lf.replace("\n", "\r\n")
        body_cr = body_lf.replace("\n", "\r")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            f_lf = tmp_path / "prereg_lf.md"
            f_crlf = tmp_path / "prereg_crlf.md"
            f_cr = tmp_path / "prereg_cr.md"
            f_lf.write_bytes(body_lf.encode("utf-8"))
            f_crlf.write_bytes(body_crlf.encode("utf-8"))
            f_cr.write_bytes(body_cr.encode("utf-8"))

            lock_out = tmp_path / "prereg_lock.json"
            common_flags = [
                "--author",
                "naru-lead",
                "--repo-root",
                r"D:\Repos\model-medicine-lab",
                "--expected-checks",
                "check_alpha, check_beta",
                "--registered-at-utc",
                "2027-01-02T01:00:00Z",
                "--immutable-anchor",
                "relay-222-test",
            ]

            rc1, d_lf, err1 = _run_cli("lock-prereg", "--file", str(f_lf), *common_flags, "--out", str(lock_out))
            rc2, d_crlf, err2 = _run_cli("lock-prereg", "--file", str(f_crlf), *common_flags)
            rc3, d_cr, err3 = _run_cli("lock-prereg", "--file", str(f_cr), *common_flags)

            self.assertEqual((rc1, rc2, rc3), (0, 0, 0), msg=f"{err1} {err2} {err3}")
            self.assertEqual(d_lf["module"], "D_lock_prereg")
            self.assertEqual(d_lf["verdict"], "LOCKED")
            self.assertEqual(
                d_lf["lock"]["prereg_lf_sha256"],
                d_crlf["lock"]["prereg_lf_sha256"],
            )
            self.assertEqual(
                d_lf["lock"]["prereg_lf_sha256"],
                d_cr["lock"]["prereg_lf_sha256"],
            )
            self.assertEqual(
                d_lf["lock"]["expected_checks_sha256"],
                d_crlf["lock"]["expected_checks_sha256"],
            )
            self.assertTrue(lock_out.is_file())

            # Pipe lock_file + CRLF file directly into verify-receipt with slash-normalized path
            verify_input = {
                "lock_file": str(lock_out),
                "current_prereg_file": str(f_crlf),
                "receipt": {
                    "collected_checks": ["check_alpha", "check_beta"],
                    "passed_checks": ["check_alpha", "check_beta"],
                    "failed_checks": [],
                    "skipped_checks": [],
                    "exit_code": 0,
                    "execution_root": "d:/repos/model-medicine-lab/",
                    "executed_at_utc": "2027-01-02T01:30:00Z",
                    "check_author": "batang-runner",
                    "evidence_log_ref": "logs/run.txt",
                },
            }
            verify_inp_path = tmp_path / "verify_piped.json"
            verify_inp_path.write_text(json.dumps(verify_input), encoding="utf-8")

            rc_v, d_v, err_v = _run_cli("verify-receipt", "--input", str(verify_inp_path))
            self.assertEqual(rc_v, 0, msg=err_v)
            self.assertEqual(d_v["verdict"], "기대 목록과 일치")
            self.assertTrue(d_v["result"]["prereg_hash_matched"])
            self.assertTrue(d_v["result"]["execution_path_matched"])

    def test_missing_input_file_returns_exit_code_3(self) -> None:
        rc, _, stderr = _run_cli("verify-receipt", "--input", "does_not_exist_12345.json")
        self.assertEqual(rc, 3)
        err_json = json.loads(stderr)
        self.assertEqual(err_json["verdict"], "ERROR")
        self.assertEqual(err_json["exit_code"], 3)


if __name__ == "__main__":
    unittest.main()
