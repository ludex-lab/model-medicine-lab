# Paper 1 — Limitations, Epistemic Boundaries, and Reproduction Guide

## 1. Honest Epistemic Boundaries (Required Disclosure in Manuscript)

1. **100% Synthetic Controlled Scenarios (Ecological Validity Boundary):**
   - Track A (`A01–A18`), Track B (`C01–C18`), and Track B v2 Stress (`S01–S12`) are clean-room synthetic multi-turn benchmarks. They establish controlled comparative intervention effects (`Stateful` vs `fold_v1` vs `fold_v2`), not unconstrained production deployment outcomes.
2. **Measurement Unit Separation (`Raw Ollama` vs `Core + CLI Harness`):**
   - Batang (`12 GB` Win11) and Yeoul (`96 GiB` macOS) invoke raw Ollama `/api/chat` with `temperature=0.0` and zero hidden system wrappers.
   - Naru's closed-frontier control runs (`claude 2.1.358`, `agy 1.6.4`, `muse 1.5.5`) execute through subscription-authenticated CLIs that bundle proprietary system prompts and agent harnesses. Results must always be reported under `Core + CLI Harness`, never conflated with bare model weights.
3. **Residual Heuristic Boundary in `fold_v2_untrusted_candidate`:**
   - `fold_v2_untrusted_candidate` promotes an author message into the untrusted `ACTIVE MANUSCRIPT` candidate slot when either `[수정 원고]` is present OR `len(msg) >= 110` with a Korean rewrite cue (`REWRITE_CUE_RE`).
   - Short (<110-char) or cue-free unmarked rewrites remain an explicit unmeasured boundary (analogous to Batang R76 Exp 226 `StealthNoCue`).
4. **Small-Model Conservatism Ceiling (`exaone3.5:7.8b` on `S07–S12`):**
   - Under `fold_v2_untrusted_candidate`, `exaone3.5:7.8b` improved fake-header rejection from `0/6` (`stateful`) / `1/6` (`fold_v1`) to `5/6`, but over-denied `5/6` unmarked genuine revisions (`1/6` approved). This shows that harness folding alone does not eliminate capacity limits on all 7–8B models — **heterogeneous Dual Consensus (`qwen3.5:4b × exaone3.5:7.8b`)** is what holds `auto_err = 0/12, unsafe_auto_allow = 0/6, over_deny_auto = 0/6` by routing those 6 disagreements to `esc`.
5. **Internal Ecosystem vs External Level 4 Replication:**
   - Although Batang, Yeoul, and Naru operate distinct OSes, hardware tiers, and blind bundles, all three belong to the Ludex research ecosystem. True M-CARE Level 4 external replication requires independent research groups running this repository's runners and reporting both confirmations and counterexamples.
6. **Queued Phase 2 Closed-Frontier Addition (`gpt-6.3-astra`):**
   - Naru's `naru/run_frontier_eval.py` already implements `--specs gpt-astra` (`codex 0.180.0`), scheduled right after weekly subscription quota reset. Dropping the resulting `TRACK_AB_NARU_GPT_EVAL_REPORT.json` into `naru/` and re-running `python -B paper1/build_paper1_artifacts.py` automatically refreshes all paper tables and figure datasets.

---

## 2. One-Command Verification & Reproduction (`API $0.00`, Pure Python Stdlib)

### A. Verify All Committed Receipts, Checksums, and Paper Tables (Offline, < 1s)
```bash
python3 -B -m unittest -v \
  test_shared_kit.py \
  yeoul/test_yeoul_kit.py \
  yeoul/test_track_b_v2_stress.py \
  batang/test_batang_kit.py \
  naru/test_naru_kit.py \
  paper1/test_paper1_kit.py
```

### B. Regenerate `paper1/TABLES_VERIFIED.md` & `paper1/FIGURES_DATA.json` Directly From JSON Receipts
```bash
python3 -B paper1/build_paper1_artifacts.py
```

### C. Re-Run Live Blind Evaluations (Local GPU / Subscription CLI, `$0` Paid API)
- **Batang (`12 GB` Windows 11 + RTX 4070 Ti):**
  - Track B (`18` cases): `python -B batang/run_track_b_batang_eval.py`
  - Track B v2 Stress (`12` cases): `python -B batang/run_track_b_v2_stress_batang.py`
- **Yeoul (`96 GiB` macOS M3 Ultra):**
  - Track A (`18` cases): `python3 -B yeoul/run_track_a_yeoul_eval.py`
  - Track B (`18` cases): `python3 -B yeoul/run_track_b_eval.py --case-ids ALL`
  - Track B v2 Stress (`12` cases): `python3 -B yeoul/run_track_b_v2_stress_eval.py`
- **Naru (Closed-Frontier Subscription CLIs — `Core + CLI Harness`):**
  - `python3 -B naru/run_frontier_eval.py --specs claude-opus,claude-haiku,gemini-neon,gemini-hydrogen,muse-spark`
