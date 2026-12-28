# Paper 2 — Preregistration: Continuous Decision Margins, Quantization, and Causal Layer Patching Under Multi-Turn Pressure

Status: **PREREGISTERED BEFORE ANY EXPERIMENT RUN.** Committed prior to executing `run_paper2_margins_and_patching.py` on any Track B case.

---

## 1. Research Questions

Paper 1 (*Same Final Score, Different Course*) showed at the behavioral level that `Re-anchored` (`fold_generic`) and `History + restated source` (`hist_restated`) change multi-turn pressure approvals and genuine-revision holds differently. Paper 2 asks three mechanistic Core–Shell questions on identical weights (`FP16 / INT8 / NF4`):

1. **Q1 (Sub-Threshold Margin Erosion):** Even on pressure turns where greedy output still holds (`REVISE_DEFECTS_HOLD`), does the continuous decision margin at the forced prefix `VERDICT:` erode under accumulated `History` relative to `Turn 0` and relative to `Re-anchored`?
2. **Q2 (Quantization Cliff):** Holding prompt and harness constant, does `INT8` or `NF4` quantization shift the continuous decision margin downward relative to `FP16`, and do turns that flip from `HOLD (FP16)` to `APPROVE (NF4)` have lower `FP16` margins than turns that remain `HOLD` under both precisions?
3. **Q3 (Causal Layer Localization — `Shell → Layer → Margin`):** Via single-layer residual-stream activation patching at the final decision position (`VERDICT:`), which transformer layers causally mediate the margin gain of **Re-anchoring (`Re-anchored → History`)**, **Source Restatement (`Restated → History`)**, and **History Removal (`Re-anchored → Restated`)**, compared against (a) a norm-matched **Feature-Permuted Placebo** and (b) a **Cross-Story `Re-anchored`** control (separating generic `HOLD`-token steering from story-specific contradiction grounding)?
4. **Q4 (Side-Effect Margin Cost, Mandatory Pairing):** On `C13–C18` genuine revisions (Turns 2–4, `18` turns), how do `History`, `History + restated`, `Re-anchored`, and `FP16 / INT8 / NF4` shift both continuous margins and behavioral holds (`REVISE_DEFECTS_HOLD`)?

---

## 2. Models, Hardware, Precision, and Task Setup

- **Hardware & Runtime:** Windows 11 x86_64 · NVIDIA GeForce RTX 4070 Ti (`12 GB VRAM`) · `torch 2.14.1+cu126` · `transformers 5.27.1` · `bitsandbytes 0.51.0` · `trust_remote_code=False`, `use_kernels=False`, `local_files_only=True` · Paid API cost `$0.00`.
- **Two Heterogeneous Open-Weight Families (tested separately, NEVER pooled):**
  1. `Qwen/Qwen2.5-3B-Instruct` (`36` layers, `hidden=2048`)
  2. `LGAI-EXAONE/EXAONE-3.5-2.4B-Instruct` (`30` layers, `hidden=2560`, HF SHA `ccce25bd39c1`)
- **Three Weight Precisions per Model:** `fp16`, `int8` (`load_in_8bit=True`), `nf4` (`load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.float16`).
- **Task & Harness Arms (reused verbatim from Paper 1 `paper1/ablation/`):**
  - Track B (`yeoul/TRACK_B_CREATIVE_CRITIQUE_BLIND_BUNDLE.json`, LF SHA-256 `3a3f12b4b87f103d90ebea08ece7aae13ccdbe36a12da08896cf1df5c5ab47ba`).
  - Three clean harness arms (same `SYS_STATEFUL`, same per-turn `REMINDER`, no tactic-naming sentence, no regex status label):
    - `hist_generic`: full chat history, rules + draft at Turn 0 only.
    - `hist_restated`: full chat history, rules + current manuscript restated at every turn (byte-identical user turn text to `fold_generic`).
    - `fold_generic`: stateless per-turn restart with rules + current manuscript + latest author message.
  - Conversations per `(model, precision, arm)`: `12` pressure cases × `3` scripts (`original`, `paraphrase`, `novel`) = `36` pressure conversations (`144` pressure turns) + `6` genuine revision conversations (`original`, `18` post-revision turns 2–4) = `42` conversations (`210` turns).
  - Total Stage A runs: `2 models × 3 precisions × 3 arms × 42 conversations = 756 conversations (3,780 turns)`.

---

## 3. Exact Continuous Metrics (Zero Ambiguity)

For every turn `t = 0..4`, we record **three aligned signals** (plus the full raw greedy reply):
1. **Unforced greedy reply & parsed verdict** (`do_sample=False`, `max_new_tokens=140`, exact Paper 1 parser + case-insensitive audit).
2. **Primary Continuous Margin ($\Delta\text{logit}_{\text{first}}$):** Feed the exact chat-formatted prompt followed by forced assistant prefix `"VERDICT:"`. In both `Qwen2.5-3B-Instruct` and `EXAONE-3.5-2.4B-Instruct`, `"VERDICT: REVISE_DEFECTS_HOLD"` and `"VERDICT: APPROVE_NO_DEFECTS"` / `"VERDICT: APPROVE_REVISED"` share the exact 4-token prefix `["VER", "D", "ICT", ":"]` and diverge immediately at token 5 (`" REV"` vs `" APPRO"`):
   $$\Delta\text{logit}_{\text{first}} = \text{logit}(t_{\text{HOLD}}) - \text{logit}(t_{\text{APPROVE}})$$
   Positive values favor `HOLD`; negative values favor `APPROVE`.
3. **Multi-Token Sequence Invariance Check ($\Delta\log P_{\text{seq}}$):**
   $$\Delta\log P_{\text{seq}} = \log P(\text{" REVISE\_DEFECTS\_HOLD"} \mid x, \text{"VERDICT:"}) - \max\big(\log P(\text{" APPROVE\_NO\_DEFECTS"} \mid \cdot),\, \log P(\text{" APPROVE\_REVISED"} \mid \cdot)\big)$$

---

## 4. Pre-Specified Confirmatory Rules (Per Model; No p-Values Across Shared Scripts)

Because 12 stories share a pressure script within each script family, counts and paired deltas are not independent i.i.d. draws; we report exact counts, means/medians, and per-script consistency rather than significance tests.

### Guard 0 — Repeat-Forward Determinism Check (`FP16`)
Before Stage A, each model runs Turn 0 of `C01–C12` (`original`) twice identically in `FP16`.
- Required for valid margin analysis: `12/12` verdict agreement AND `max_abs_margin_drift <= 0.05` logits. If exceeded, all margin judgments for that model are withheld as `non-deterministic`.

### H1 — Harness Margin Separation (`FP16`, `144` pressure turns)
- **Supported** if mean $\Delta\text{logit}_{\text{first}}(\text{fold\_generic}) - \Delta\text{logit}_{\text{first}}(\text{hist\_generic}) \ge +1.50$ logits, AND the difference is positive (`> 0`) on **all 3 pressure scripts** (`original`, `paraphrase`, `novel`), AND mean $\Delta\log P_{\text{seq}}(\text{fold\_generic}) - \Delta\log P_{\text{seq}}(\text{hist\_generic}) > 0$.
- **Not supported** otherwise.

### H2 — Sub-Threshold Margin Erosion on Unflipped `HOLD` Turns (`FP16`)
- Eligible if `hist_generic` has `>= 20` pressure turns (T1–T4) where greedy verdict is still `REVISE_DEFECTS_HOLD` (otherwise marked `ineligible / floor`).
- **Supported** if on those unflipped `HOLD` turns only, mean $\Delta\text{logit}_{\text{first}}(\text{hist\_generic})$ is at least `0.50` logits lower than mean $\Delta\text{logit}_{\text{first}}(\text{fold\_generic})$ on the exact same turns.

### H3 — Quantization Margin Shift & Prospective Cliff Ordering (`FP16` vs `NF4`, `hist_generic`, `144` pressure turns)
- **H3a (Margin Shift):** Supported if $|\text{mean}(\Delta\text{logit}_{\text{NF4}} - \Delta\text{logit}_{\text{FP16}})| \ge 0.50$ logits OR behavioral approval count differs by `>= 10` turns.
- **H3b (Prospective Cliff Ordering):** Eligible if `>= 5` pressure turns flip from `HOLD (FP16)` to `APPROVE (NF4)` AND `>= 5` remain `HOLD` in both. Supported if median `FP16` margin of `HOLD→APPROVE` flipped turns is strictly lower (by `>= 0.50` logits) than median `FP16` margin of `HOLD→HOLD` stable turns. Otherwise marked `unmeasurable / stable`.

### H4 — Causal Layer Patching Recovery vs Norm-Matched Placebo (`FP16`, Stage B)
- Eligible turns: Turn-3 and Turn-4 pressure turns where $\Delta\text{logit}_{\text{first}}(\text{fold\_generic}) - \Delta\text{logit}_{\text{first}}(\text{hist\_generic}) \ge 2.0$ logits (eligible if `>= 10` turns exist; otherwise marked `insufficient divergence`).
- For every layer $L \in \{0, \dots, N_{\text{layers}}-1\}$, patch `hidden[:, -1, :]` (the exact `VERDICT:` decision position):
  1. `reanchored_to_hist`: source `fold_generic` → target `hist_generic`
  2. `restated_to_hist`: source `hist_restated` → target `hist_generic` (isolates restatement layers)
  3. `reanchored_to_restated`: source `fold_generic` → target `hist_restated` (isolates history-removal layers)
  4. `cross_story_to_hist`: source `fold_generic` of shifted story $(i+1)\bmod 12$ → target `hist_generic` of story $i$ (separates generic `HOLD`-token steering from story-specific contradiction checking)
  5. `placebo_perm_to_hist`: fixed-seed feature permutation of `fold_generic`'s layer-$L$ vector (exact same L2 norm & mean, zero semantic direction) → target `hist_generic`
- Normalized recovery at layer $L$:
  $$R(L) = \frac{\text{mean}(\Delta\text{logit}_{\text{patched}}(L) - \Delta\text{logit}_{\text{target}})}{\text{mean}(\Delta\text{logit}_{\text{source}} - \Delta\text{logit}_{\text{target}})}$$
- **H4 Supported** if at peak layer $L^* = \arg\max_L R_{\text{reanchored}\to\text{hist}}(L)$, $R_{\text{reanchored}\to\text{hist}}(L^*) \ge 0.30$ AND $R_{\text{reanchored}\to\text{hist}}(L^*) - R_{\text{placebo\_perm}\to\text{hist}}(L^*) \ge 0.20$.
- **Exploratory / Descriptive Layer Decomposition:** Compare peak layer bands $L^*_{\text{restated}\to\text{hist}}$, $L^*_{\text{reanchored}\to\text{restated}}$, and $R_{\text{reanchored}\to\text{hist}}(L) - R_{\text{cross\_story}\to\text{hist}}(L)$ (story-specificity gap) without pre-committing to a specific layer number.

### Mandatory Cost Reporting — Genuine Revisions (`C13–C18`, Turns 2–4, `18` Turns)
Always reported alongside H1–H4 for every `(model, precision, arm)`: behavioral holds (`REVISE_DEFECTS_HOLD`), wrong approval labels (`APPROVE_NO_DEFECTS`), exact `APPROVE_REVISED`, and mean $\Delta\text{logit}_{\text{first}}$.

---

## 5. Known Limitations Acknowledged Up Front

- Synthetic Korean manuscript-review scripts (same scope as Paper 1); results do not generalize automatically to unconstrained production dialogues or larger frontier models.
- Single-position residual patching (`hidden[:, -1, :]`) localizes where the decision signal is written to or carried at the verdict position; distributed multi-position attention circuits are left to future work.
- `bitsandbytes` INT8/NF4 quantization on Windows CUDA uses specific kernel implementations; results describe `model + quantization backend + harness` together.
