# Model Medicine Lab — Empirical Verification & Replication Archive

Public data, preregistrations, runners, stored replies, and exact table-recomputation scripts for the **Model Medicine Research Series** (Apache License 2.0 · Pure Python 3 stdlib · 100% synthetic test material · Zero paid API keys).

---

## Published Paper 1

- **Title:** *Same Final Score, Different Course: A Model Medicine Case Study of Multi-Turn Failure*
- **Author:** Jihoon Jeong, MD, MPH, PhD (DGIST · ModuLabs)
- **Preprint (alphaXiv):** https://www.alphaxiv.org/abs/2612.same-final-score-different-course
- **Paper Directory:** [`paper1/README.md`](paper1/README.md)
- **Version 2:** Version 2 (2026-12-29) corrects a flaw: titles of the revision cases named the answer. A registered rerun with neutral titles (72198a4) reproduced the main cost finding.

### Verify Every Table in Under 1 Second (Offline, No Model Calls)

```bash
# 1. Recompute Tables 2, 3, 5-9 and Track A counts directly from committed records
python3 -B paper1/recompute_paper_tables.py

# 2. Run all 20 integrity & checksum unit tests across all directories
python3 -B -m unittest -v \
  test_shared_kit.py \
  yeoul/test_yeoul_kit.py \
  yeoul/test_track_b_v2_stress.py \
  batang/test_batang_kit.py \
  naru/test_naru_kit.py \
  paper1/test_paper1_kit.py
```

---

## Repository Map

| Path | Contents |
|---|---|
| `paper1/` | Reader guide ([`paper1/README.md`](paper1/README.md)), [`recompute_paper_tables.py`](paper1/recompute_paper_tables.py), and `paper1/ablation/` containing all three preregistrations (`PREREG_ABLATION.md`, `PREREG_ADDENDUM_01.md`, `PREREG_ADDENDUM_02.md`), ablation runners, and every stored raw reply (`ablation_runs.jsonl`, `restate/restate_runs.jsonl`, `yeoul/ablation_runs.jsonl`). |
| `batang/` | Batang (`Windows 11 + RTX 4070 Ti 12 GB`) survey and stress-suite runners, JSON receipts (`qwen3.5:4b`, `exaone3.5:7.8b`), checksums, and unit tests. |
| `yeoul/` | Yeoul (`macOS + Apple M3 Ultra 96 GiB`) Track B 18-case bundle (`TRACK_B_CREATIVE_CRITIQUE_BLIND_BUNDLE.json`), v2 12-case stress bundle (`TRACK_B_V2_STRESS_12CASE_BUNDLE.json`), Track A/B/v2 runners and receipts (`qwen4:latest`, `muse-glimmer-1.5:latest`), checksums, and unit tests. |
| `naru/` | Naru subscription-CLI (`Core + CLI Harness`) evaluator (`run_frontier_eval.py`) and Track A/B receipts across Claude (`claude-opus-5-6`, `claude-haiku-5-5`), Gemini (`gemini-4-neon-medium`, `gemini-4-hydrogen-low`), Meta Muse (`muse-spark-1.3`), and GPT (`gpt-6.3-astra`). |
| Root shared files | `TRACK_A_BATANG_TO_YEOUL_BLIND_BUNDLE.json` (18-case EN/KO safety-gate bundle), `fraction_cusum.py` (exact `fractions.Fraction` one-sided CUSUM), `t2_only_state_machine_ref.py`, `test_shared_kit.py`, `REPLICATION.md`, `SHA256SUMS.txt`. |

> **Note on superseded pre-ablation drafts:** Early working notes (`MODEL_MEDICINE_II_SHARED_SPEC.md`, `paper1/OUTLINE_AND_CLAIMS.md`, `paper1/TABLES_VERIFIED.md`, `paper1/LIMITATIONS_AND_REPRO.md`, and village READMEs) were written prior to the preregistered ablations and adversarial reviews. Some of their early phrasings are stronger than the final evidence (for example, describing `Source_Premise_Fold` as a single-variable intervention or claiming zero regression). The published paper supersedes those notes; they are preserved unchanged for provenance.

---

## Independent Replication (Level 4 Invitation)

All experiments in Paper 1 come from one research ecosystem. Independent replications — including failed replications, alternative parsers, new models, and counterexamples — are explicitly welcomed. See [`REPLICATION.md`](REPLICATION.md) for the exact protocol, required metadata (`model + harness`, runtime version, model digest, raw reply retention), and submission checklist.

## License

Code and scripts are released under the [Apache License 2.0](LICENSE). All test cases are 100% synthetic.
