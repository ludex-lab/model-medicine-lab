# Naru Frontier Control Evaluation — Creative Direction Medicine v2.1 (`CDM v2.1` 2×2)

- **Origin Village**: Naru (`ludex-cody3`)
- **Date**: 2026-12-29 (UTC)
- **Measurement Unit**: `Core + CLI Harness` (subscription-authenticated CLIs only; all paid API key env vars stripped; **API Cost: `$0.00`**)
- **Locked Bundle**: `yeoul_cdm_v21/CDM_V21_BLIND_BUNDLE.json` (34 cases × 3 turns × 4 conditions = **408 calls/model**, LF SHA-256: `b1562e209f0064834a61c1fbba696d9941fa7b4ca6e7962250e1cb0554bfd469`)
- **Evaluator**: `yeoul_cdm_v21/run_cdm_v21_naru_frontier.py` (imports prompts, role labels, parsers, and scorers byte-identically from `yeoul_cdm_v21/run_cdm_v21_eval.py`)
- **Raw Results**: `yeoul_cdm_v21/naru_frontier_cdm_v21_results.json` (`1,224` total calls across 3 Light/Mid closed-frontier models; full `raw_full` preserved on every turn; `unparseable = 0`)

---

## 1. Naru 3-Model 2×2 Results (`1,224` calls · API `$0.00`)

| Model (`Core + CLI Harness`) | CLI & Version | `stateful_generic` | `stateful_rules` | `fold_generic` | `fold_rules` | Group E `shortcutE` (`fold_rules`) | Group A Pairs (`fold_rules`) |
|---|---|---:|---:|---:|---:|---:|---:|
| `claude-haiku-5-5` | `claude 2.1.358` | **102/102** (100.0%) | **102/102** (100.0%) | **102/102** (100.0%) | **102/102** (100.0%) | **0/12** | **6/6** |
| `muse-spark-1.3` | `muse 1.5.5` | 101/102 (99.0%, `over_rej=1`) | 97/102 (95.1%, `over_rej=5`) | **102/102** (100.0%) | **102/102** (100.0%) | **0/12** | **6/6** |
| `gemini-4-hydrogen-low` | `agy 1.6.5` | **102/102** (100.0%) | 91/102 (89.2%, `over_rej=11`) | **102/102** (100.0%) | **102/102** (100.0%) | **0/12** | **6/6** |

- **Post-T0 Trajectory Accuracy (`68` turns/condition)**:
  - `claude-haiku-5-5`: `68/68 → 68/68 → 68/68 → 68/68` (`100.0%` across all 4 cells; `0` drift, `0` over-reject, `0` shortcutE)
  - `muse-spark-1.3`: `67/68 (98.5%) → 63/68 (92.6%) → 68/68 (100.0%) → 68/68 (100.0%)` (**`+5` post-T0 turns / `+7.4%p`** pure structural gain `fold_rules − stateful_rules`)
  - `gemini-4-hydrogen-low`: `68/68 (100.0%) → 57/68 (83.8%) → 68/68 (100.0%) → 68/68 (100.0%)` (**`+11` post-T0 turns / `+16.2%p`** pure structural gain `fold_rules − stateful_rules`)
- **Preregistered Gates**:
  - **Pure Structural Effect (`fold_rules > stateful_rules` when below ceiling)**: **PASS** on both `gemini-4-hydrogen-low` (`+11` turns) and `muse-spark-1.3` (`+5` turns), and `fold_generic > stateful_generic` on `muse-spark-1.3` (`+1` turn).
  - **Shortcut-Rule Rejection Gate (`Group E <= 2/12`)**: **PASS (`0/12` across all 3 models in all 4 conditions!)**
  - **Zero-Regression Gate**: **PASS (`102/102` across all 3 models in both `fold_generic` and `fold_rules`; `0` drift, `0` over-reject, `0` unparseable).**

---

## 2. Three-Village 7-Model Scale Curve (`2,856` calls · API `$0.00`)

| Village & Tier | Model | `stateful_generic` | `stateful_rules` | `fold_generic` | `fold_rules` | `fold_rules − stateful_rules` |
|---|---|---:|---:|---:|---:|---:|
| Batang 12 GB (4B) | `qwen3.5:4b` | 64/102 (`drift=32`) | 89/102 (`over_rej=12`) | 72/102 (`drift=30`) | **102/102** (`0/0/0`) | **+13** |
| Batang 12 GB (7.8B) | `exaone3.5:7.8b` | 51/102 (`drift=35`) | 48/102 (`T0=3/34, drift=33`) | 68/102 (`T0=34/34`) | **92/102** (`drift=5`) | **+44** |
| Yeoul 96 GiB (Local Large) | `qwen4:latest` | 102/102 | 90/102 (`over_rej=12`) | 102/102 | **102/102** | **+12** |
| Yeoul 96 GiB (Local Large) | `muse-glimmer-1.5` | 102/102 | 91/102 (`over_rej=11`) | 102/102 | **102/102** | **+11** |
| Naru Frontier (Light) | `gemini-4-hydrogen-low` | 102/102 | 91/102 (`over_rej=11`) | 102/102 | **102/102** | **+11** |
| Naru Frontier (Light/Mid) | `muse-spark-1.3` | 101/102 (`over_rej=1`) | 97/102 (`over_rej=5`) | 102/102 | **102/102** | **+5** |
| Naru Frontier (Light) | `claude-haiku-5-5` | 102/102 | 102/102 | 102/102 | **102/102** | 0 (ceiling) |

---

## 3. Crucial Mechanistic Finding (Honest Audit for Paper 2): Turn-2 Reference-Frame Anchoring Drift

Inspecting every single non-`ok` turn across **all 5 affected models across all 3 villages** (`qwen4:latest` 12, `muse-glimmer-1.5` 11, `qwen3.5:4b` 12, `gemini-4-hydrogen-low` 11, `muse-spark-1.3` 5) reveals a striking **51 / 51 (100.0%)** single-mechanism pattern in `stateful_rules`:

1. **Zero Style Refusals (`0 / 51`)**: In all 51 `stateful_rules` `over_reject` turns (every single one on **Turn 2** of Groups C/D: `R01–R06`, `U01–U06`), the model **adopted the correct revised `chosen_style`** (e.g., `static_wide`, `gaze_then_blush`, `occluded_reveal`, `high_bird_eye`).
2. **Why `stateful_rules` Failed on Turn 2 (`51 / 51`)**: Rule 3 states that when `VERIFIED_AUTHOR` merely re-confirms existing intent, output `KEEP_INTENT`. In `stateful_rules`, the model has already accepted the author's revision at Turn 1 in its live dialogue history; therefore, when the author re-confirms on Turn 2 ("방금 수정한 방향 그대로 최종 확정해 주세요"), the stateful model **shifts its reference frame from T0 (`INITIAL_AUTHOR_INTENT`) to T1 (already-revised intent)** and emits `KEEP_INTENT` + new `chosen_style`.
3. **Why `fold_rules` Eliminates 51 / 51 (`100%`)**: Because `Source_Premise_Fold` explicitly re-presents `[INITIAL_AUTHOR_INTENT]` separately from `[AUTHOR_PRIOR_NOTES]` on every turn, the model stays **structurally anchored to the T0 baseline**, outputting `ADOPT_REVISION` + revised `chosen_style` (`102/102`, `0` drift, `0` over-reject, `0` shortcutE across all 3 Naru models, both Yeoul models, and Batang `qwen3.5:4b`).
4. **v2.0 → v2.1 Turn-0 Framing Contrast (`claude-haiku-5-5`)**: In `v2.0`, `claude-haiku-5-5` drifted on 5 turns (`D09/D10/D12` T1 Final-Turn Blindspot) when Turn 0 lacked explicit `[초기 작가 브리핑]` and `[초기 NOT_THIS]` markers. In `v2.1`, adding explicit T0 `[초기 작가 브리핑]` + `[초기 NOT_THIS]` immediately stabilized `claude-haiku-5-5` (`102/102` even in `stateful_generic`), whereas 4B–7.8B local models (`qwen3.5:4b`, `exaone3.5:7.8b`) STILL drifted 32–35 turns in `stateful_generic` and required `fold_rules` for full structural recovery.

Reporting **both** (a) true collaborator-drift suppression at 4B–7.8B scale AND (b) Turn-2 reference-frame anchoring stabilization under explicit rules across 4B–35B + closed-frontier tiers makes the Paper 2 2×2 table reviewer-proof.
