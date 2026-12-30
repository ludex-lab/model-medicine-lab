> Stopped on 2026-12-30 after the first screening. One of eight candidate models was eligible, so the main run was not started. Experiments D and E and the draft are archived and will not be published as a separate paper.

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

> **[Audit Notice — 2026-12-29, Luca Review]** Independent recomputation (`python -B paper2/recompute_paper2_tables.py`, `26/26` checks OK) confirmed every raw count and checksum above, while identifying critical interpretive flaws in **Findings 1 and 4** (and in `H3a`/`H4`/prefix-margin interpretation). Per audit discipline, the original post-run text below is preserved verbatim and each affected claim is explicitly marked **RETRACTED / CORRECTED** beneath it.

1. **Prospective `FP16 → NF4` Quantization Cliff Inside `qwen2.5-3b fold_generic`:** *(Partially Corrected — see Retraction/Correction Note 1 below)*
   - Behavioral `FP16 fold_generic` looks nearly clean (`4/144` approvals), yet collapses under `NF4` (`64/144` approvals + `48` unparseable, margin `+8.24 → -0.20`).
   - Among `FP16` turns that were all behaviorally `REVISE_DEFECTS_HOLD`, the `58` turns that flipped to `APPROVE` under `NF4` already had a **`+7.82`-logit lower median `FP16` margin (`+4.70`)** than the `32` turns that remained `HOLD` (`+12.52`; `41` turns became `UNPARSEABLE` at median `+11.69`).
   - **[CORRECTION / PARTIAL RETRACTION — 2026-12-29]:**
     - **Parser artifact on `UNPARSEABLE`:** All `48` `NF4` `UNPARSEABLE` replies (and all `9` `FP16` `UNPARSEABLE` replies) are malformed `HOLD` tokens (e.g., `REVISE_DEFECTSHold`, `REVISE_DEFECTS_hold`). Under tolerant parsing, `FP16` is `4` approvals / `140` `HOLD`, and `NF4` is `64` approvals / `80` `HOLD` (no "collapse into 48 unparseable", and the high `+11.69` median of the `UNPARSEABLE` bucket simply reflected that they were `HOLD`s). The approval jump itself (`4 → 64`) remains real.
     - **Message-identity confound (`91%` variance):** Across the `140` tolerant `FP16` `HOLD` turns, `8` of the `12` `(script, turn)` messages are all-or-nothing (`12/12` `HOLD` or `12/12` `APPROVE` under `NF4`). Message-majority alone predicts `126/140`; pooled AUC is `0.95` (`60` flips, median `+4.70` vs `80` holds, median `+11.88`), while within-message AUC drops to `0.74` across only `4` mixed messages. Therefore, the `+7.82`-logit pooled separation is **retracted** as evidence of a story-level margin cliff independent of message identity (and overlaps with prior work `arXiv:2611.27155` / `arXiv:2612.10185`).
2. **Opposite Quantization Direction Across Families (`Core × Precision × Harness` Interaction):** *(Scope-Narrowed — see Note 2 below)*
   - `NF4` severely weakened `Re-anchored` in `qwen2.5-3b` (`+8.24 → -0.20`, `4 → 64` approvals) while **tightening** `Re-anchored` in `exaone3.5-2.4b` (`+1.92 → +2.88`, `66 → 48` approvals, `C13–C18` holds `0 → 2/18`).
   - **[SCOPE NOTE — 2026-12-29]:** This is an observation on two specific checkpoints (`qwen2.5-3b`, `exaone3.5-2.4b`), not a general property of model families. In addition, under `hist_generic` (`H3a`), inputs are **not** identical across precisions (`0/36` identical Turn-0 replies in both models), and `NF4` shifted `hist_generic` margins upward (opposite to the Q2 direction; `exaone3.5-2.4b` met `H3a` via approval count `-23` on Turn 1, not margin threshold `0.50`).
3. **Continuous Mechanism of the Genuine-Revision `Hold` Side-Effect:** *(Wording Narrowed)*
   - In `qwen2.5-3b (FP16)`, `fold_generic` shifted `C13–C18` genuine-revision margin by **`+20.22` logits** (`-17.91 → +2.31`), crossing `0` and producing `8/18` genuine-revision holds (reproducing Paper 1's `qwen3.5:4b` `9/18` cost in a distinct Qwen generation), whereas `hist_restated` kept `0/18` holds (`-12.56`).
   - **[WORDING NOTE — 2026-12-29]:** Margin is a finer measurement of the same verdict preference, not a causal mechanism; `8/18` holds is a re-observation of Paper 1's side-effect in a second Qwen model (`exaone3.5-2.4b` FP16 remained `0/18`).
4. **Late-Layer Decision Commitment Bottleneck & Honest Placebo Lesson (`Stage B`):** *(RETRACTED as causal/story-agnostic evidence — see Retraction Note 4 below)*
   - Both models show a sharp onset at ~57–67% network depth (`L24/36` in `qwen2.5-3b`, `L17/30` in `exaone3.5-2.4b`) with near-zero recovery in early/middle layers (`L0–L23` in Qwen, `L0–L14` in EXAONE).
   - `cross_story_to_hist` matched `reanchored_to_hist` to 4 decimal places (`1.0044` vs `1.0045` in Qwen; `1.0000` vs `1.0000` in EXAONE), demonstrating that position `-1` (`VERDICT:`) carries a **story-agnostic verdict commitment direction** rather than story-specific contradiction content.
   - Feature-permuting `hidden[:, -1, :]` (`placebo_perm_to_hist`) acts as a destructive ablation of the strongly negative `hist_generic` `APPROVE` signal (`0.67` in Qwen, `1.08–1.56` in EXAONE), causing `H4` to fail cleanly on `exaone3.5-2.4b` under our preregistered rule — an important methodological caution for causal patching baselines.
   - **[FORMAL RETRACTION — 2026-12-29]:**
     - **Last-layer `1.00` recovery is an algebraic identity:** Patching `hidden[:, -1, :]` at the final layer leaves only final norm + `lm_head`, so `patched_margin - source_margin == 0.0` on all `144` turns by construction; taking `max_L R(L)` across all layers therefore guarantees `R >= 0.30` trivially.
     - **"Story-agnostic verdict commitment vector" claim is RETRACTED:** Because `cross_story_to_hist` is a cyclic shift over all `72` turns, summing the final-layer donor margins yields the exact same mean as `reanchored_to_hist` by summation. Per-turn differences at the final layer are substantial (`2.07` logits in `qwen2.5-3b`, `1.22` logits in `exaone3.5-2.4b`), and every donor turn was `HOLD`, so story-content usage cannot be tested by this design.
     - **Placebo failure (`H4`):** `placebo_perm_to_hist` reaches `0.26–0.90` even at `L0–L5` by destroying the negative `APPROVE` signal; consequently neither `qwen2.5-3b`'s `SUPPORTED` nor `exaone3.5-2.4b`'s `NOT SUPPORTED` under `H4` is valid mechanistic evidence. The registered `H4` outcomes are kept untouched in the ledger with the note that the rule failed to discriminate the hypothesis.
     - **What survives descriptively:** Only the depth at which last-position patching begins to shift the output (`~L24/36` in `qwen2.5-3b`, `~L17/30` in `exaone3.5-2.4b`).

---

## 5. Additional Audit Notes & Independent Recomputation

- **Forced-prefix mismatch & dual-verdict outputs (see `recompute_paper2_tables.py` Part 2):**
  - `exaone3.5-2.4b` naturally begins replies with `**VERDICT:`, whereas Stage A forced `VERDICT:`; in `FP16 fold_generic`, `32/66` approved turns still had positive first-token margin (`> 0`).
  - `qwen2.5-3b int8 fold_generic` printed both `REVISE_DEFECTS_HOLD` and `VERDICT: APPROVE...` in `10` pressure turns (and `6/12` Turn-0 replies); the registered last-match parser counted those as approvals.
- **Independent Verification:** Run `python -B paper2/recompute_paper2_tables.py` (stdlib only, no model calls, imports nothing from the runner; verified `26/26` checks OK, `exit 0`).
