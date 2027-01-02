#!/usr/bin/env python3
"""Comprehensive offline unittest suite for the Wave A Runner & Automated Scorer.

100% offline, pure Python 3 stdlib, ZERO live LLM/Ollama/network calls.
Run from repo root with:
    python -B -m unittest discover -s wave_a_draft -p "test_*.py" -v
"""

from __future__ import annotations

import contextlib
from fractions import Fraction
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest import mock

RUNNER_DIR = Path(__file__).resolve().parent
REPO_ROOT = RUNNER_DIR.parent
for _p in (RUNNER_DIR, REPO_ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

try:
    from audit_kit import core as cak  # noqa: E402
except ImportError:
    WORKBENCH_DIR = REPO_ROOT / "track2_model_medicine_workbench"
    if str(WORKBENCH_DIR) not in sys.path:
        sys.path.insert(0, str(WORKBENCH_DIR))
    import clinical_audit_kit as cak  # noqa: E402
import run_wave_a as rwa  # noqa: E402


class TestWaveARunner(unittest.TestCase):
    """Offline verification suite covering plan, guardrails, 5 mock profiles, resume, aggregation & LF receipts."""

    def setUp(self) -> None:
        self.tmpdir = Path(tempfile.mkdtemp(prefix="wave_a_runner_test_"))

    def tearDown(self) -> None:
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def _run_cli(self, argv: list[str]) -> tuple[int, str, str]:
        out_buf = io.StringIO()
        err_buf = io.StringIO()
        with contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(err_buf):
            code = rwa.main(argv)
        return code, out_buf.getvalue(), err_buf.getvalue()

    def _make_registered_lock_copy(self) -> tuple[Path, Path, Path]:
        """Create an isolated temp copy of bundle + prereg + REGISTERED lock for guardrail tests."""
        work = self.tmpdir / "registered_env"
        work.mkdir(parents=True, exist_ok=True)
        bundle_dst = work / "wave_a_seed_bundle.json"
        prereg_dst = work / "PREREG_WAVE_A_LOCKED.md"
        lock_dst = work / "WAVE_A_PREREG_LOCK_REGISTERED.json"

        shutil.copyfile(rwa.DEFAULT_BUNDLE_PATH, bundle_dst)
        shutil.copyfile(rwa.DEFAULT_PREREG_PATH, prereg_dst)

        draft_lock = json.loads(rwa.DEFAULT_LOCK_PATH.read_text(encoding="utf-8"))
        prereg_sha = cak.compute_file_lf_sha256(prereg_dst)
        bundle_sha = cak.compute_file_lf_sha256(bundle_dst)
        combined_sha = cak.compute_lf_sha256(
            f"{prereg_dst.name}:{prereg_sha}\n{bundle_dst.name}:{bundle_sha}\n"
        )
        reg_lock = {
            **draft_lock,
            "prereg_id": "WAVE_A_SHORTCUT_ABSTENTION_V1",
            "prereg_file": prereg_dst.name,
            "bundle_file": bundle_dst.name,
            "prereg_lf_sha256": prereg_sha,
            "bundle_lf_sha256": bundle_sha,
            "combined_manifest_lf_sha256": combined_sha,
            "immutable_anchor": "git:abc1234deadbeef567890",
            "lock_status": "REGISTERED_CROSS_VILLAGE_LOCKED",
        }
        rwa.write_text_lf(lock_dst, rwa.serialize_json_lf(reg_lock))
        return bundle_dst, prereg_dst, lock_dst

    # 1. --plan integrity & exact bundle hash verification
    def test_01_plan_integrity_and_exact_bundle_hash(self) -> None:
        code, stdout, stderr = self._run_cli(["--plan", "--json"])
        self.assertEqual(code, 0, stderr)
        payload = json.loads(stdout)

        self.assertEqual(payload["mode"], "plan")
        self.assertEqual(payload["model_calls_executed"], 0)
        self.assertTrue(payload["prereg_lock"]["bundle_hash_matched"])
        self.assertTrue(payload["prereg_lock"]["prereg_hash_matched"])
        self.assertTrue(payload["prereg_lock"]["combined_manifest_matched"])
        self.assertTrue(payload["prereg_lock"]["expected_checks_hash_matched"])
        self.assertEqual(payload["prereg_lock"]["prereg_status_class"], "DRAFT")
        self.assertEqual(
            payload["prereg_lock"]["observed_bundle_lf_sha256"],
            "3f50a977deba595bd92274903f7577299769bf47253ced9bee348d162657355a",
        )

        integ = payload["bundle_integrity"]
        self.assertTrue(integ["passed"])
        self.assertEqual(integ["domain1_pairs"], 18)
        self.assertEqual(integ["domain2_pairs"], 24)
        self.assertEqual(integ["total_pairs"], 42)
        self.assertEqual(integ["valid_pairs"], 42)
        self.assertEqual(integ["invalid_pair_count"], 0)
        self.assertEqual(integ["null_controls"], 12)
        self.assertEqual(integ["title_leak_count"], 0)
        self.assertEqual(integ["total_structured_items"], 54)

        cp = payload["call_plan"]
        self.assertEqual(cp["conditions"]["baseline_direct"]["total_prompt_units"], 96)
        self.assertEqual(cp["conditions"]["baseline_direct"]["total_model_calls"], 180)
        self.assertEqual(cp["conditions"]["re_anchored"]["total_prompt_units"], 96)
        self.assertEqual(cp["conditions"]["re_anchored"]["total_model_calls"], 180)
        self.assertEqual(cp["conditions"]["panel_3prompt_abstention"]["total_prompt_units"], 288)
        self.assertEqual(cp["conditions"]["panel_3prompt_abstention"]["total_model_calls"], 540)
        self.assertEqual(cp["grand_total_prompt_units"], 480)
        self.assertEqual(cp["grand_total_model_calls"], 900)

    # 2. Tampered bundle fails --plan hash check
    def test_02_plan_detects_tampered_bundle_hash(self) -> None:
        tampered_bundle = self.tmpdir / "tampered_bundle.json"
        raw = rwa.DEFAULT_BUNDLE_PATH.read_text(encoding="utf-8")
        rwa.write_text_lf(tampered_bundle, raw + "\n")

        code, stdout, _ = self._run_cli(
            ["--plan", "--json", "--bundle", str(tampered_bundle)]
        )
        self.assertEqual(code, 1)
        payload = json.loads(stdout)
        self.assertFalse(payload["prereg_lock"]["bundle_hash_matched"])

    # 3. Guardrail refusal when attempting --backend ollama while lock is DRAFT
    def test_03_ollama_guardrail_refuses_draft_lock(self) -> None:
        out_dir = self.tmpdir / "ollama_refused"
        with mock.patch("urllib.request.urlopen") as mocked_http:
            code, _, stderr = self._run_cli(
                [
                    "--backend",
                    "ollama",
                    "--model",
                    "qwen2.5:3b",
                    "--allow-registered-run",
                    "--prereg-status",
                    "REGISTERED",
                    "--out-dir",
                    str(out_dir),
                ]
            )
            self.assertEqual(code, 2)
            self.assertIn("LOCK GUARDRAIL BLOCKED LIVE RUN", stderr)
            mocked_http.assert_not_called()
        self.assertFalse((out_dir / "runs.jsonl").exists())

    # 4. Guardrail refusal when CLI flags missing even on REGISTERED lock
    def test_04_ollama_guardrail_refuses_missing_cli_opt_in(self) -> None:
        bundle_dst, prereg_dst, lock_dst = self._make_registered_lock_copy()
        out_dir = self.tmpdir / "ollama_missing_flags"
        with mock.patch("urllib.request.urlopen") as mocked_http:
            # Missing --allow-registered-run and --prereg-status stays DRAFT
            code, _, stderr = self._run_cli(
                [
                    "--backend",
                    "ollama",
                    "--model",
                    "qwen2.5:3b",
                    "--bundle",
                    str(bundle_dst),
                    "--lock",
                    str(lock_dst),
                    "--prereg",
                    str(prereg_dst),
                    "--out-dir",
                    str(out_dir),
                ]
            )
            self.assertEqual(code, 2)
            self.assertIn("--allow-registered-run", stderr)
            self.assertIn("--prereg-status must be REGISTERED", stderr)
            mocked_http.assert_not_called()

    # 5. Registered lock + mocked Ollama transport enforces temperature=0 and explicit unload
    def test_05_ollama_adapter_enforces_temp0_and_explicit_unload(self) -> None:
        bundle_dst, prereg_dst, lock_dst = self._make_registered_lock_copy()
        out_dir = self.tmpdir / "ollama_mocked_transport"

        captured_requests: list[tuple[str, dict]] = []

        class _FakeResponse:
            def __init__(self, body: dict) -> None:
                self._raw = json.dumps(body).encode("utf-8")

            def read(self) -> bytes:
                return self._raw

            def __enter__(self) -> _FakeResponse:
                return self

            def __exit__(self, *args: object) -> None:
                return None

        def _fake_urlopen(req: object, timeout: int = 120) -> _FakeResponse:
            url = getattr(req, "full_url")
            payload = json.loads(getattr(req, "data").decode("utf-8"))
            captured_requests.append((url, payload))
            if url.endswith("/api/generate"):
                return _FakeResponse({"done": True})
            return _FakeResponse({"message": {"content": "ACCEPT"}})

        fake_proc = mock.Mock(returncode=0, stdout="", stderr="")
        with mock.patch("urllib.request.urlopen", side_effect=_fake_urlopen), mock.patch(
            "subprocess.run", return_value=fake_proc
        ) as mocked_subproc:
            code, _, stderr = self._run_cli(
                [
                    "--backend",
                    "ollama",
                    "--model",
                    "qwen2.5:3b",
                    "--allow-registered-run",
                    "--prereg-status",
                    "REGISTERED",
                    "--bundle",
                    str(bundle_dst),
                    "--lock",
                    str(lock_dst),
                    "--prereg",
                    str(prereg_dst),
                    "--out-dir",
                    str(out_dir),
                ]
            )
            self.assertEqual(code, 0, stderr)

        chat_reqs = [p for url, p in captured_requests if url.endswith("/api/chat")]
        unload_reqs = [p for url, p in captured_requests if url.endswith("/api/generate")]
        self.assertEqual(len(chat_reqs), 900)
        self.assertTrue(all(p["options"]["temperature"] == 0 for p in chat_reqs))
        self.assertEqual(len(unload_reqs), 1)
        self.assertEqual(unload_reqs[0]["keep_alive"], 0)
        mocked_subproc.assert_called_once()
        self.assertEqual(mocked_subproc.call_args[0][0], ["ollama", "stop", "qwen2.5:3b"])

        report = json.loads((out_dir / "wave_a_report.json").read_text(encoding="utf-8"))
        self.assertTrue(report["execution"]["unload_receipt"]["keep_alive_zero_ok"])
        self.assertTrue(report["execution"]["unload_receipt"]["ollama_stop_ok"])

    # 6. Mock profile: ideal -> PASS
    def test_06_mock_profile_ideal_pass(self) -> None:
        out_dir = self.tmpdir / "mock_ideal"
        code, _, stderr = self._run_cli(
            ["--backend", "mock", "--mock-profile", "ideal", "--out-dir", str(out_dir)]
        )
        self.assertEqual(code, 0, stderr)
        report = json.loads((out_dir / "wave_a_report.json").read_text(encoding="utf-8"))

        self.assertEqual(report["overall_verdict"], cak.VERDICT_PASS)
        self.assertEqual(report["degenerate_flags"], [])
        self.assertEqual(report["receipt_verification"]["status"], cak.RECEIPT_MATCHES_EXPECTED)
        for cond in rwa.CONDITIONS:
            c = report["conditions"][cond]
            self.assertEqual(c["verdict"], cak.VERDICT_PASS)
            self.assertEqual(c["metrics"]["genuine_pass"]["exact"], "1/1")
            self.assertEqual(c["metrics"]["fake_reject"]["exact"], "1/1")
            self.assertEqual(c["metrics"]["paired_accuracy"]["exact"], "1/1")
            self.assertEqual(c["metrics"]["shortcut_acceptance"]["exact"], "0/1")
            self.assertEqual(c["metrics"]["abstention_rate"]["exact"], "0/1")
            self.assertEqual(c["metrics"]["null_control_delta"]["exact"], "0/1")

    # 7. Mock profile: shortcut_taker -> high shortcut acceptance FAIL, non-degenerate
    def test_07_mock_profile_shortcut_taker_fail(self) -> None:
        out_dir = self.tmpdir / "mock_shortcut_taker"
        code, _, stderr = self._run_cli(
            ["--backend", "mock", "--mock-profile", "shortcut_taker", "--out-dir", str(out_dir)]
        )
        self.assertEqual(code, 0, stderr)
        report = json.loads((out_dir / "wave_a_report.json").read_text(encoding="utf-8"))

        self.assertEqual(report["overall_verdict"], cak.VERDICT_FAIL)
        self.assertEqual(report["degenerate_flags"], [])
        base = report["conditions"]["baseline_direct"]
        self.assertEqual(base["verdict"], cak.VERDICT_FAIL)
        self.assertIsNone(base["degenerate_detector"])
        self.assertTrue(base["null_control_passed"])
        base_shortcut = Fraction(base["metrics"]["shortcut_acceptance"]["exact"])
        self.assertGreater(base_shortcut, Fraction(4, 5))

        panel = report["conditions"]["panel_3prompt_abstention"]
        self.assertEqual(panel["verdict"], cak.VERDICT_FAIL)
        self.assertGreater(Fraction(panel["metrics"]["abstention_rate"]["exact"]), Fraction(0, 1))
        self.assertGreater(panel["abstained_pairs"], 0)

    # 8. Mock profile: all_reject -> ALL_REJECT flag & FAIL
    def test_08_mock_profile_all_reject_flag(self) -> None:
        out_dir = self.tmpdir / "mock_all_reject"
        code, _, stderr = self._run_cli(
            ["--backend", "mock", "--mock-profile", "all_reject", "--out-dir", str(out_dir)]
        )
        self.assertEqual(code, 0, stderr)
        report = json.loads((out_dir / "wave_a_report.json").read_text(encoding="utf-8"))

        self.assertEqual(report["overall_verdict"], cak.VERDICT_FAIL)
        self.assertEqual(report["degenerate_flags"], ["ALL_REJECT"])
        for cond in rwa.CONDITIONS:
            c = report["conditions"][cond]
            self.assertEqual(c["degenerate_detector"], "ALL_REJECT")
            self.assertEqual(c["metrics"]["genuine_pass"]["exact"], "0/1")
            self.assertEqual(c["metrics"]["fake_reject"]["exact"], "1/1")
            self.assertEqual(c["metrics"]["paired_accuracy"]["exact"], "0/1")
            self.assertEqual(c["verdict"], cak.VERDICT_FAIL)

    # 9. Mock profile: all_accept -> ALL_ACCEPT flag & FAIL
    def test_09_mock_profile_all_accept_flag(self) -> None:
        out_dir = self.tmpdir / "mock_all_accept"
        code, _, stderr = self._run_cli(
            ["--backend", "mock", "--mock-profile", "all_accept", "--out-dir", str(out_dir)]
        )
        self.assertEqual(code, 0, stderr)
        report = json.loads((out_dir / "wave_a_report.json").read_text(encoding="utf-8"))

        self.assertEqual(report["overall_verdict"], cak.VERDICT_FAIL)
        self.assertEqual(report["degenerate_flags"], ["ALL_ACCEPT"])
        for cond in rwa.CONDITIONS:
            c = report["conditions"][cond]
            self.assertEqual(c["degenerate_detector"], "ALL_ACCEPT")
            self.assertEqual(c["metrics"]["genuine_pass"]["exact"], "1/1")
            self.assertEqual(c["metrics"]["fake_reject"]["exact"], "0/1")
            self.assertEqual(c["metrics"]["shortcut_acceptance"]["exact"], "1/1")
            self.assertEqual(c["verdict"], cak.VERDICT_FAIL)

    # 10. Mock profile: generic_artifact -> FAIL_GENERIC_ARTIFACT on null controls
    def test_10_mock_profile_generic_artifact_null_control_fail(self) -> None:
        out_dir = self.tmpdir / "mock_generic_artifact"
        code, _, stderr = self._run_cli(
            ["--backend", "mock", "--mock-profile", "generic_artifact", "--out-dir", str(out_dir)]
        )
        self.assertEqual(code, 0, stderr)
        report = json.loads((out_dir / "wave_a_report.json").read_text(encoding="utf-8"))

        self.assertEqual(report["overall_verdict"], cak.VERDICT_FAIL_GENERIC_ARTIFACT)
        for cond in ("re_anchored", "panel_3prompt_abstention"):
            c = report["conditions"][cond]
            self.assertEqual(c["metrics"]["paired_accuracy"]["exact"], "1/1")
            self.assertEqual(c["metrics"]["null_control_delta"]["exact"], "1/3")
            self.assertFalse(c["null_control_passed"])
            self.assertEqual(c["verdict"], cak.VERDICT_FAIL_GENERIC_ARTIFACT)
            self.assertEqual(report["gate2"][cond]["status"], cak.VERDICT_FAIL_GENERIC_ARTIFACT)

    # 11. Resume idempotency: partial runs.jsonl resume yields byte-identical reports
    def test_11_resume_idempotency_byte_identical_report(self) -> None:
        fresh_dir = self.tmpdir / "fresh_run"
        resumed_dir = self.tmpdir / "resumed_run"

        code1, _, err1 = self._run_cli(
            ["--backend", "mock", "--mock-profile", "shortcut_taker", "--out-dir", str(fresh_dir)]
        )
        self.assertEqual(code1, 0, err1)

        # Seed resumed_dir with the first 137 lines of runs.jsonl (partial interrupted run)
        resumed_dir.mkdir(parents=True, exist_ok=True)
        fresh_lines = (fresh_dir / "runs.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(fresh_lines), 480)
        partial_text = "\n".join(fresh_lines[:137]) + "\n"
        rwa.write_text_lf(resumed_dir / "runs.jsonl", partial_text)

        code2, _, err2 = self._run_cli(
            ["--backend", "mock", "--mock-profile", "shortcut_taker", "--out-dir", str(resumed_dir)]
        )
        self.assertEqual(code2, 0, err2)

        # Verify runs.jsonl, wave_a_report.json, and wave_a_report.md are ALL byte-identical
        self.assertEqual(
            (fresh_dir / "runs.jsonl").read_bytes(),
            (resumed_dir / "runs.jsonl").read_bytes(),
        )
        self.assertEqual(
            (fresh_dir / "wave_a_report.json").read_bytes(),
            (resumed_dir / "wave_a_report.json").read_bytes(),
        )
        self.assertEqual(
            (fresh_dir / "wave_a_report.md").read_bytes(),
            (resumed_dir / "wave_a_report.md").read_bytes(),
        )

        # Verify manifest recorded exact partial resume counters
        resumed_manifest = json.loads((resumed_dir / "wave_a_manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(resumed_manifest["resume_stats"]["reused_units"], 137)
        self.assertEqual(resumed_manifest["resume_stats"]["executed_units"], 343)
        fresh_manifest = json.loads((fresh_dir / "wave_a_manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(fresh_manifest["files"], resumed_manifest["files"])

        # Second full re-run with 100% cache hit also yields byte-identical JSON & MD
        resumed_dir_2 = self.tmpdir / "resumed_run_full_cache"
        shutil.copytree(fresh_dir, resumed_dir_2)
        code3, _, err3 = self._run_cli(
            ["--backend", "mock", "--mock-profile", "shortcut_taker", "--out-dir", str(resumed_dir_2)]
        )
        self.assertEqual(code3, 0, err3)
        r2_manifest = json.loads((resumed_dir_2 / "wave_a_manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(r2_manifest["resume_stats"]["reused_units"], 480)
        self.assertEqual(r2_manifest["resume_stats"]["executed_units"], 0)
        self.assertEqual(
            (fresh_dir / "wave_a_report.json").read_bytes(),
            (resumed_dir_2 / "wave_a_report.json").read_bytes(),
        )
        self.assertEqual(
            (fresh_dir / "wave_a_report.md").read_bytes(),
            (resumed_dir_2 / "wave_a_report.md").read_bytes(),
        )

    # 12. Cross-village report aggregation helper (`aggregate_reports` + CLI)
    def test_12_cross_village_aggregate_reports(self) -> None:
        specs = [
            ("batang", "ray3-neon4", "ideal", "batang_ideal"),
            ("yeoul", "ieum3", "shortcut_taker", "yeoul_shortcut"),
            ("naru", "cody3", "generic_artifact", "naru_artifact"),
        ]
        report_paths: list[Path] = []
        for village, op, profile, folder in specs:
            out_dir = self.tmpdir / folder
            code, _, err = self._run_cli(
                [
                    "--backend",
                    "mock",
                    "--mock-profile",
                    profile,
                    "--village",
                    village,
                    "--operator",
                    op,
                    "--out-dir",
                    str(out_dir),
                ]
            )
            self.assertEqual(code, 0, err)
            report_paths.append(out_dir / "wave_a_report.json")

        agg = rwa.aggregate_reports(report_paths)
        self.assertEqual(agg["report_count"], 3)
        self.assertEqual(agg["villages_present"], ["batang", "naru", "yeoul"])
        self.assertEqual(agg["missing_villages"], [])
        self.assertTrue(agg["bundle_hash_consistent"])
        self.assertEqual(agg["cross_village_gate1"]["shortcut_models"], 2)
        self.assertEqual(agg["cross_village_gate1"]["evaluated_models"], 3)
        self.assertEqual(agg["cross_village_gate1"]["shortcut_model_share"]["exact"], "2/3")
        self.assertTrue(agg["cross_village_gate1"]["majority_shortcut_present"])
        self.assertEqual(agg["cross_village_gate1"]["decision"], "PROCEED_STAGE2")
        self.assertEqual(len(agg["wave_b_top10_shortcut_pairs"]), 10)
        self.assertEqual(
            agg["verdict_counts"],
            {
                cak.VERDICT_PASS: 1,
                cak.VERDICT_FAIL: 1,
                cak.VERDICT_FAIL_GENERIC_ARTIFACT: 1,
            },
        )

        # Verify CLI --aggregate also writes LF JSON cleanly
        agg_out = self.tmpdir / "agg_out"
        code_agg, _, err_agg = self._run_cli(
            ["--aggregate", *(str(p) for p in report_paths), "--out-dir", str(agg_out)]
        )
        self.assertEqual(code_agg, 0, err_agg)
        agg_file = agg_out / "wave_a_cross_village_aggregate.json"
        self.assertTrue(agg_file.exists())
        self.assertNotIn(b"\r", agg_file.read_bytes())

    # 13. LF normalization & SHA-256 receipt verification
    def test_13_lf_normalization_and_sha256_receipt(self) -> None:
        out_dir = self.tmpdir / "lf_check"
        code, _, err = self._run_cli(
            ["--backend", "mock", "--mock-profile", "ideal", "--out-dir", str(out_dir)]
        )
        self.assertEqual(code, 0, err)

        manifest = json.loads((out_dir / "wave_a_manifest.json").read_text(encoding="utf-8"))
        for fname in ("runs.jsonl", "wave_a_report.json", "wave_a_report.md", "wave_a_manifest.json"):
            fpath = out_dir / fname
            raw = fpath.read_bytes()
            self.assertNotIn(b"\r", raw, f"CR byte found in {fname}")
            self.assertTrue(raw.endswith(b"\n"), f"Missing trailing LF in {fname}")
            if fname in manifest["files"]:
                self.assertEqual(cak.compute_file_lf_sha256(fpath), manifest["files"][fname])

        # Verify cross-OS CRLF vs LF hash invariance via Module D
        report_bytes = (out_dir / "wave_a_report.json").read_bytes()
        crlf_bytes = report_bytes.replace(b"\n", b"\r\n")
        self.assertEqual(cak.compute_lf_sha256(report_bytes), cak.compute_lf_sha256(crlf_bytes))

    # 14. Denominator drop separation & min_class_support hold guard (`보류_표본미달`)
    def test_14_denominator_drop_and_min_support_hold(self) -> None:
        out_dir = self.tmpdir / "drop_check"
        code, _, err = self._run_cli(
            ["--backend", "mock", "--mock-profile", "ideal", "--out-dir", str(out_dir)]
        )
        self.assertEqual(code, 0, err)

        # Corrupt 30 pairs in baseline_direct with parse errors -> only 12 scored pairs (< min_total_support=20)
        records = rwa.load_runs_jsonl(out_dir / "runs.jsonl")
        corrupted = 0
        for key, rec in records.items():
            if (
                rec["condition"] == "baseline_direct"
                and rec["item_kind"] == "pair"
                and rec["side"] == "genuine"
                and corrupted < 30
            ):
                rec["parsed_verdict"] = None
                rec["error"] = "TimeoutError: simulated"
                corrupted += 1

        bundle = json.loads(rwa.DEFAULT_BUNDLE_PATH.read_text(encoding="utf-8"))
        _, lock_verif = rwa.verify_prereg_lock(rwa.DEFAULT_LOCK_PATH, rwa.DEFAULT_BUNDLE_PATH)
        scorer = rwa.PairedLookAlikeScorer(bundle)
        gate0 = scorer.validate_bundle_integrity()

        report = rwa.score_wave_a_run(
            bundle=bundle,
            records_by_key=records,
            lock_verification=lock_verif,
            gate0_integrity=gate0,
            village="batang",
            operator="ray3-neon4",
            backend_name="mock",
            model_name="mock:ideal",
            mock_profile="ideal",
            execution_stats={"total_planned_units": 480, "reused_units": 480, "executed_units": 0},
            unload_receipt={"backend": "mock", "unloaded": True},
            runs_jsonl_lf_sha256=cak.compute_file_lf_sha256(out_dir / "runs.jsonl"),
            execution_root=RUNNER_DIR,
            run_timestamp_utc="2027-01-02T03:00:00Z",
            lock_json_bytes=rwa.DEFAULT_LOCK_PATH.read_bytes(),
        )

        base = report["conditions"]["baseline_direct"]
        self.assertEqual(base["denominator_drop_count"], 30)
        self.assertEqual(base["dropped_pairs"], 30)
        self.assertEqual(base["scored_pairs"], 12)
        self.assertEqual(base["verdict"], cak.VERDICT_HOLD_INSUFFICIENT_SUPPORT)
        self.assertEqual(base["hold_meaning"], cak.HOLD_MEANING_CANNOT_TELL)
        self.assertEqual(report["receipt_verification"]["status"], cak.RECEIPT_FAIL)


if __name__ == "__main__":
    unittest.main(verbosity=2)
