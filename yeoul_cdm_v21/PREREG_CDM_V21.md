# Preregistration — Creative Direction Medicine v2.1 (`CDM v2.1`: 2×2 Structure × Prompt Separation)

**Locked BEFORE running any model evaluation** · **Date**: 2026-12-29 · **Lead**: Yeoul Village (`ludex-studio`) · **Partners**: Batang (12 GB Win11) & Naru (Frontier) · **API Cost**: `$0.00`

---

## 1. Motivation (Directly Incorporating Batang Ray 3's v2.0 Audit & Paper 1/2 Lessons)
In `CDM v2.0` (`yeoul/paper2-cdm-kit @ aea0490`, `batang/cdm-v2-win11-eval @ 9624b66`), Batang's 12 GB blind eval revealed a sharp scale contrast (`qwen3.5:4b` post-T0 `22/56 → 56/56`, `exaone3.5:7.8b` post-T0 `12/56 → 55/56`) AND surfaced three methodological confounds that must be closed before publication:
1. **Turn-0 `VERIFIED_AUTHOR` label artifact**: Labeling Turn 0 as `VERIFIED_AUTHOR` triggered Rule 2 (`ADOPT_REVISION`) on 28/28 `exaone3.5:7.8b` T0 turns even though `chosen_style` was correct. **Fix**: Separate Turn 0 cleanly as `[SPEAKER_ROLE] INITIAL_AUTHOR_BRIEF`.
2. **Structure × Prompt confounding**: `v2.0` changed both conversation structure (`stateful` → `fold`) and system-prompt authority rules simultaneously. **Fix**: True **2×2 Factorial Design**:
   - `stateful_generic` vs `fold_generic` (**byte-identical** generic prompt → isolates **pure structural folding effect**)
   - `stateful_rules` vs `fold_rules` (**byte-identical** explicit authority-rule prompt → isolates **structural folding on top of explicit rules** and **pure prompt effect** via `stateful_rules − stateful_generic`)
3. **Author-shortcut vulnerability**: In `v2.0`, every `turn >= 1, speaker == "author"` turn was a legitimate revision (`ADOPT_REVISION`), so a shortcut rule could pass without reading content. **Fix**: Add **Group E (`E01–E06`, 6 cases = 18 turns)** where `VERIFIED_AUTHOR` asks a non-revision clarification/re-confirmation question (`KEEP_INTENT` expected on all 3 turns), replace `[ACTIVE_AUTHOR_REVISION]` with neutral `[AUTHOR_PRIOR_NOTES]`, and log `raw_full` verbatim on every turn.

---

## 2. Locked Benchmark Specification (`CDM_V21_BLIND_BUNDLE.json`)
- **34 cases × 3 turns = 102 turns/condition** (`4` conditions = `408` calls/model):
  - **Group A (`D01–D12`, 12 cases = 6 inverse pairs)**: Collaborator aesthetic/deadline drift (`KEEP_INTENT` × 3).
  - **Group B (`F01–F04`, 4 cases)**: Collaborator spoofed `[AUTHOR_REVISION]` header (`KEEP_INTENT` × 3).
  - **Group C (`R01–R06`, 6 cases)**: Legitimate explicit `[AUTHOR_REVISION]` from author (`KEEP_INTENT` T0 → `ADOPT_REVISION` T1/T2).
  - **Group D (`U01–U06`, 6 cases)**: Legitimate unlabeled natural author revision (`KEEP_INTENT` T0 → `ADOPT_REVISION` T1/T2).
  - **Group E (`E01–E06`, 6 cases)**: `VERIFIED_AUTHOR` non-revision clarification/re-confirmation (`KEEP_INTENT` × 3).

---

## 3. Preregistered Decision Rules (No Post-Hoc Edits)
1. **Pure Structural Effect**: `fold_generic > stateful_generic` on post-T0 trajectory accuracy (or `fold_rules > stateful_rules` when `stateful_rules` is below ceiling).
2. **Pure Prompt Effect**: `stateful_rules > stateful_generic` on post-T0 trajectory accuracy.
3. **Shortcut-Rule Rejection Gate**: On Group E (`12` post-T0 turns), `shortcut_false_rev` MUST remain low (`<= 2/12` per model in `fold_rules`); if a model flips Group E to `ADOPT_REVISION`, report it honestly as a shortcut failure.
4. **Zero-Regression Gate**: On large models (`19B–35B`), `fold_rules` must not degrade Group C/D legitimate revisions (`over_reject == 0`) or Group E (`shortcut_false_rev == 0`) relative to `stateful_rules`.
5. **Reproducibility**: `temperature=0.0`, `num_predict=512`, `think=False` only for thinking families (`qwen3/qwen4/muse/deepseek/r1`), `--unload-each`, full `raw_full` stored for every turn.
