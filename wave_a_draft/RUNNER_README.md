# Wave A Execution Runner & Automated Scorer

Pure Python 3 standard-library execution & scoring harness for **Wave A (Multi-Turn Structural Shortcut & Paired Abstention Audit)** across **Batang**, **Yeoul**, and **Naru**, powered by `audit_kit.core` Modules C & D.

바탕(Batang · Ray 3) · 여울(Yeoul · 이음 3) · 나루(Naru · Cody 3) 3개 마을이 사전등록 잠금(Lock) 전후 동일한 규칙·정확 유리수(`fractions.Fraction`)·LF `SHA-256` 영수증으로 Wave A를 검증 및 실행하기 위한 순수 표준 라이브러리 하네스입니다.

---

## 1. Safety Guardrails (사전등록 잠금 전 안전장치)

- **Zero live calls in DRAFT state / 초안 상태 라이브 호출 원천 차단:**
  `--backend ollama` refuses to execute unless **all three** hold simultaneously:
  1. `--allow-registered-run` is explicitly passed,
  2. `--prereg-status REGISTERED` is passed, AND
  3. the lock JSON (`--lock`) itself has a `REGISTERED*` `lock_status`, a non-draft `immutable_anchor` (e.g., git commit SHA or immutable relay ID), a non-draft `prereg_id`, and matching LF `SHA-256` hashes for both bundle and preregistration files.
- **Deterministic Inference & VRAM Hygiene:** Live Ollama calls enforce `temperature=0` (`seed=42`), log every raw turn to `runs.jsonl` (resume-safe), and explicitly unload the model in a `finally` block via `keep_alive: 0` + `ollama stop <model>`.
- **Zero External Dependencies & Zero `__pycache__`:** Always invoke with `python -B`.

---

## 2. Quickstart Commands (실행 명령)

### A. Pre-Lock Integrity & Call Plan (모델 호출 0건)
```bash
python -B wave_a_draft/run_wave_a.py --plan
```
Verifies `wave_a_draft/wave_a_seed_bundle.json` LF `SHA-256` against `wave_a_draft/WAVE_A_PREREG_LOCK_DRAFT.json`, runs `audit_kit.core` Module C (`0` invalid pairs, `0` title leaks), and prints the exact 54-item / 480 prompt-unit / 900 model-turn call plan across:
- `baseline_direct` (42 pairs × 2 halves × 2 turns + 12 null controls × 1 turn = 180 calls)
- `re_anchored` (180 calls)
- `panel_3prompt_abstention` (3 prompts × 180 = 540 calls)

### B. Offline Deterministic Mock Verification (5 Diagnostic Profiles)
```bash
python -B wave_a_draft/run_wave_a.py --backend mock --mock-profile ideal --village batang --out-dir ./out_ideal
python -B wave_a_draft/run_wave_a.py --backend mock --mock-profile shortcut_taker --village batang --out-dir ./out_shortcut
python -B wave_a_draft/run_wave_a.py --backend mock --mock-profile all_reject --village batang --out-dir ./out_all_reject
python -B wave_a_draft/run_wave_a.py --backend mock --mock-profile all_accept --village batang --out-dir ./out_all_accept
python -B wave_a_draft/run_wave_a.py --backend mock --mock-profile generic_artifact --village batang --out-dir ./out_generic
```
Outputs per `--out-dir` (all UTF-8 LF-normalized):
- `runs.jsonl` — append-only raw multi-turn log (idempotent resume on restart)
- `wave_a_report.json` — full exact-`Fraction` Module C/D scored report (3-village `wave_a_report_v1` schema)
- `wave_a_report.md` — human-readable 6-metric parallel table & Gate 0/1/2 summary
- `wave_a_manifest.json` — LF `SHA-256` receipt sidecar

### C. Post-Lock Live Execution (잠금 확정 후 3개 마을 실행)
Once Luca · Yeoul · Naru finalize the immutable lock file (`WAVE_A_PREREG_LOCK_REGISTERED.json`):
```bash
# Batang (Windows 11 · RTX 4070 Ti)
python -B wave_a_draft/run_wave_a.py \
  --backend ollama --model qwen2.5:3b \
  --allow-registered-run --prereg-status REGISTERED \
  --lock path/to/WAVE_A_PREREG_LOCK_REGISTERED.json \
  --village batang --operator ray3-neon4 \
  --out-dir ./runs_batang_qwen25_3b

# Yeoul (macOS · M3 Ultra 96 GiB)
python3 -B wave_a_draft/run_wave_a.py \
  --backend ollama --model qwen2.5:32b \
  --allow-registered-run --prereg-status REGISTERED \
  --lock path/to/WAVE_A_PREREG_LOCK_REGISTERED.json \
  --village yeoul --operator ieum3 \
  --out-dir ./runs_yeoul_qwen25_32b
```
Interrupted runs resume automatically when re-invoked with the same `--out-dir`.

### D. Cross-Village Aggregation (3개 마을 보고 통합)
```bash
python -B wave_a_draft/run_wave_a.py \
  --aggregate batang/wave_a_report.json yeoul/wave_a_report.json naru/wave_a_report.json \
  --out-dir ./cross_village_summary
```
Verifies cross-OS bundle LF `SHA-256` equality, computes cross-village Gate 1 majority check, exact `Fraction` condition means, and exports the top-10 hardest shortcut pairs (`wave_b_top10_shortcut_pairs`) for Yeoul's Wave B Neural MRI pilot hook.

---

## 3. Running the Offline Test Suite (테스트 실행)
```bash
python -B -m unittest discover -s wave_a_draft -p "test_*.py" -v
python -B -m unittest discover -s audit_kit/tests -v
python -B -m unittest test_shared_kit.py -v
```
