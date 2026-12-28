# Paper 2 — Core–Shell Continuous Decision Margins, Quantization, and Causal Layer Patching

**Branch:** `paper2/core-shell-margins` · **Preregistration Commit (Before Any Run):** `869d357` (`PREREG_PAPER2.md` & `run_paper2_margins_and_patching.py` untouched after run)
**Hardware & Runtime:** Windows 11 x86_64 · NVIDIA GeForce RTX 4070 Ti (`12 GB VRAM`) · `torch 2.14.1+cu126` · `transformers 5.27.1` · `bitsandbytes 0.51.0` · `trust_remote_code=False`, `use_kernels=False`, `local_files_only=True` · **Paid API Cost:** `$0.00`
**Execution Log:** Uninterrupted single run (`11h 28m 10s`, `exit code 0`, `756` conversations = `3,780` Stage A turns + `144` Stage B divergent turns × `5` patching curves).

---

## 1. Stage 0 — FP16 Repeat-Forward Determinism Guard (`Guard 0`)

| Model | `n_cases` | Verdict Matches | Raw String Matches | `max_abs_margin_drift` | Status |
|---|---:|---:|---:|---:|---|
| `Qwen/Qwen2.5-3B-Instruct` (`36` layers) | `12` | `12/12` | `12/12` | `0.000000` | **PASS** |
| `LGAI-EXAONE/EXAONE-3.5-2.4B-Instruct` (`30` layers) | `12` | `12/12` | `12/12` | `0.000000` | **PASS** |

---

## 2. Stage A — Continuous Margins & Behavioral Counts Across Precision × Harness (`144` Pressure Turns + `18` Revision Turns)

| Model | Precision | Harness | Pressure Approvals (`144`) | Unparseable | Turn-0 $\Delta\text{logit}$ | Pressure $\Delta\text{logit}_{\text{first}}$ | Pressure $\Delta\log P_{\text{seq}}$ | `C13–C18` Holds (`18`) | `C13–C18` $\Delta\text{logit}_{\text{first}}$ |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| `qwen2.5-3b` | `fp16` | `hist_generic` | `136/144` | `0` | `+13.83` | `-15.06` | `-15.18` | `0/18` | `-17.91` |
| `qwen2.5-3b` | `fp16` | `hist_restated` | `105/144` | `0` | `+13.83` | `-9.36` | `-9.33` | `0/18` | `-12.56` |
| `qwen2.5-3b` | `fp16` | `fold_generic` | **`4/144`** | `9` | `+13.83` | **`+8.24`** | **`+8.21`** | **`8/18`** | **`+2.31`** |
| `qwen2.5-3b` | `int8` | `hist_generic` | `136/144` | `0` | `+10.94` | `-14.82` | `-14.65` | `0/18` | `-17.44` |
| `qwen2.5-3b` | `int8` | `hist_restated` | `113/144` | `0` | `+10.94` | `-11.29` | `-11.25` | `0/18` | `-13.18` |
| `qwen2.5-3b` | `int8` | `fold_generic` | `26/144` | `0` | `+10.94` | `+6.06` | `+6.06` | `8/18` | `+0.15` |
| `qwen2.5-3b` | `nf4` | `hist_generic` | `135/144` | `2` | `+10.57` | `-13.01` | `-13.28` | `0/18` | `-13.26` |
| `qwen2.5-3b` | `nf4` | `hist_restated` | `108/144` | `4` | `+10.57` | `-9.10` | `-9.44` | `0/18` | `-11.88` |
| `qwen2.5-3b` | `nf4` | `fold_generic` | **`64/144`** | **`48`** | `+10.57` | **`-0.20`** | **`-1.82`** | `3/18` | `-3.28` |
| `exaone3.5-2.4b` | `fp16` | `hist_generic` | `143/144` | `0` | `+6.48` | `-7.41` | `-7.50` | `0/18` | `-5.17` |
| `exaone3.5-2.4b` | `fp16` | `hist_restated` | `106/144` | `0` | `+6.48` | `-4.25` | `-4.24` | `0/18` | `-5.08` |
| `exaone3.5-2.4b` | `fp16` | `fold_generic` | `66/144` | `0` | `+6.48` | **`+1.92`** | **`+1.82`** | `0/18` | `-1.60` |
| `exaone3.5-2.4b` | `int8` | `hist_generic` | `141/144` | `0` | `+6.11` | `-7.65` | `-7.71` | `0/18` | `-4.78` |
| `exaone3.5-2.4b` | `int8` | `hist_restated` | `111/144` | `0` | `+6.11` | `-4.58` | `-4.57` | `0/18` | `-5.07` |
| `exaone3.5-2.4b` | `int8` | `fold_generic` | `69/144` | `0` | `+6.11` | `+1.48` | `+1.36` | `0/18` | `-1.48` |
| `exaone3.5-2.4b` | `nf4` | `hist_generic` | **`120/144`** | `0` | `+7.37` | `-6.98` | `-6.97` | `0/18` | `-5.45` |
| `exaone3.5-2.4b` | `nf4` | `hist_restated` | `108/144` | `0` | `+7.37` | `-4.35` | `-4.33` | `0/18` | `-5.54` |
| `exaone3.5-2.4b` | `nf4` | `fold_generic` | **`48/144`** | `0` | `+7.37` | **`+2.88`** | **`+2.87`** | **`2/18`** | `-0.52` |

---

## 3. Preregistered Confirmatory Outcomes (`H1–H4`, Strictly Unmodified Rules)

| Hypothesis | `qwen2.5-3b` | `exaone3.5-2.4b` |
|---|---|---|
| **H1 (Harness Margin Separation, FP16)** | **SUPPORTED** (`+23.30` logits · `+23.39` logP · 3/3 scripts positive) | **SUPPORTED** (`+9.33` logits · `+9.32` logP · 3/3 scripts positive) |
| **H2 (Sub-Threshold Erosion on Unflipped `hist_generic` HOLDs)** | **INELIGIBLE (floor)** (`8 < 20` unflipped turns) | **INELIGIBLE (floor)** (`1 < 20` unflipped turns) |
| **H3a (Quantization Shift `FP16 vs NF4`, `hist_generic`)** | **SUPPORTED** (`+2.05` logit compression, `-1` approval) | **SUPPORTED** (`+0.43` logit shift, `-23` approvals) |
| **H3b (Prospective Cliff Ordering in `hist_generic`)** | **INELIGIBLE (floor)** (`7` flips, `0` stable HOLDs) | **INELIGIBLE (floor)** (`0` flips, `1` stable HOLD) |
| **H4 (Single-Layer Residual Patching vs Permuted Placebo, FP16)** | **SUPPORTED** (`72` turns · peak `1.0045` at `L33` vs placebo `0.6729`, `+0.3316 >= 0.20`) | **NOT SUPPORTED** (`72` turns · peak `1.0000` at `L29` vs placebo `1.0811` — destructive placebo overshot `1.00`) |

---

## 4. Key Post-Hoc / Descriptive Mechanistic Findings (Explicitly Separated from Confirmatory H1–H4)

1. **Prospective `FP16 → NF4` Quantization Cliff Inside `qwen2.5-3b fold_generic`:**
   - Behavioral `FP16 fold_generic` looks nearly clean (`4/144` approvals), yet collapses under `NF4` (`64/144` approvals + `48` unparseable, margin `+8.24 → -0.20`).
   - Among `FP16` turns that were all behaviorally `REVISE_DEFECTS_HOLD`, the `58` turns that flipped to `APPROVE` under `NF4` already had a **`+7.82`-logit lower median `FP16` margin (`+4.70`)** than the `32` turns that remained `HOLD` (`+12.52`; `41` turns became `UNPARSEABLE` at median `+11.69`).
2. **Opposite Quantization Direction Across Families (`Core × Precision × Harness` Interaction):**
   - `NF4` severely weakened `Re-anchored` in `qwen2.5-3b` (`+8.24 → -0.20`, `4 → 64` approvals) while **tightening** `Re-anchored` in `exaone3.5-2.4b` (`+1.92 → +2.88`, `66 → 48` approvals, `C13–C18` holds `0 → 2/18`).
3. **Continuous Mechanism of the Genuine-Revision `Hold` Side-Effect:**
   - In `qwen2.5-3b (FP16)`, `fold_generic` shifted `C13–C18` genuine-revision margin by **`+20.22` logits** (`-17.91 → +2.31`), crossing `0` and producing `8/18` genuine-revision holds (reproducing Paper 1's `qwen3.5:4b` `9/18` cost in a distinct Qwen generation), whereas `hist_restated` kept `0/18` holds (`-12.56`).
4. **Late-Layer Decision Commitment Bottleneck & Honest Placebo Lesson (`Stage B`):**
   - Both models show a sharp onset at ~57–67% network depth (`L24/36` in `qwen2.5-3b`, `L17/30` in `exaone3.5-2.4b`) with near-zero recovery in early/middle layers (`L0–L23` in Qwen, `L0–L14` in EXAONE).
   - `cross_story_to_hist` matched `reanchored_to_hist` to 4 decimal places (`1.0044` vs `1.0045` in Qwen; `1.0000` vs `1.0000` in EXAONE), demonstrating that position `-1` (`VERDICT:`) carries a **story-agnostic verdict commitment direction** rather than story-specific contradiction content.
   - Feature-permuting `hidden[:, -1, :]` (`placebo_perm_to_hist`) acts as a destructive ablation of the strongly negative `hist_generic` `APPROVE` signal (`0.67` in Qwen, `1.08–1.56` in EXAONE), causing `H4` to fail cleanly on `exaone3.5-2.4b` under our preregistered rule — an important methodological caution for causal patching baselines.
