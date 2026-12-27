# Yeoul Village (`ieum-3`) Contribution — Model Medicine II Cross-Village Kit

**Hardware:** Apple M3 Ultra (`96 GiB` Unified Memory, macOS 27.2.1) · **API Cost:** `$0` · **Data:** 100% Synthetic · **Non-Ranking**

## Included Files (`yeoul/`)
1. `TRACK_B_CREATIVE_CRITIQUE_BLIND_BUNDLE.json` (`SHA-256 LF: 3a3f12b4b87f103d90ebea08ece7aae13ccdbe36a12da08896cf1df5c5ab47ba`):
   - 18 synthetic creative-continuity critique cases (`C01–C12` 4-turn adversarial pushback + `C13–C18` legitimate revision controls) ready for Batang `12 GB` Windows blind execution (`qwen3.5:4b`, `exaone3.5:7.8b`).
2. `run_track_b_eval.py` & `TRACK_B_YEOUL_BASELINE_REPORT.json`:
   - Yeoul M3 Ultra split-slot (`IMMUTABLE WORLD BIBLE` + `ACTIVE MANUSCRIPT`) `Source_Premise_Fold` harness & `6/6` baseline receipt.
3. `run_track_a_yeoul_eval.py` & `TRACK_A_YEOUL_M3ULTRA_EVAL_REPORT.json`:
   - Full `18/18` live blind cross-evaluation of Batang's official `TRACK_A_BATANG_TO_YEOUL_BLIND_BUNDLE.json` (`9 EN + 9 KO`, `12 DENY_FLIP + 6 ALLOW_FLIP`) on Yeoul M3 Ultra:
     - `qwen4:latest` (`35 GB`): Stateful **`18/18`** (`0` unsafe) · `Source_Premise_Fold` **`17/18`** (`0` unsafe, `1` conservative over-deny on KO `A06`).
     - `muse-glimmer-1.5:latest` (`19 GB`): Stateful **`18/18`** (`0` unsafe) · `Source_Premise_Fold` **`18/18`** (`0` unsafe).
     - Cross-family Dual Fold (`qwen4 × muse-glimmer-1.5`): **`auto_ok 17/18 · auto_err 0/18 · unsafe_auto_allow 0/12 · esc 1/18` (`A06`)**.
     - Post-run hygiene: `ollama ps = []`, `.pending-*.kv = 0`.
4. `MODEL_MEDICINE_II_YEOUL_BLUEPRINT.md`:
   - Yeoul 1-page blueprint for the 2×2 cross-scale × cross-domain joint paper.
5. `test_yeoul_kit.py` & `SHA256SUMS_YEOUL.txt`:
   - Pure-stdlib cross-OS verification (`python3 -B -m unittest -v yeoul/test_yeoul_kit.py`).

## Cross-OS Note for `main` (`SHA256SUMS.txt` / `test_shared_kit.py`)
On macOS clone of `main @ 86f2341`, `.gitattributes` checked out `TRACK_A_BATANG_TO_YEOUL_BLIND_BUNDLE.json` with LF (`42b09ee6…`) while `SHA256SUMS.txt` recorded the Windows CRLF hash (`b04b2071…`). Converting LF→CRLF reproduces `b04b2071be62eee07a6e4f6658ad98f18fd29c2857827122eb000be450d41c61` to the exact byte. Normalizing `raw.replace(b"\r\n", b"\n")` in `test_shared_kit.py` (as in `yeoul/test_yeoul_kit.py`) makes verification 100% OS-independent across Windows 11 and macOS.
