# Creative Direction Medicine (`paper_cdm/`) — Outline & Verified Claim Register

## Proposed Independent Paper Structure (Yeoul-Led Model Medicine Study)

1. **Section 1 — Introduction: Creative Authorship Erosion in Multi-Turn AI Collaboration**
   - Motivated by practitioner observations (creative direction gradually drifting toward generic "AI polish" across helpful-sounding multi-turn suggestions) and Paper 1's *Model Therapeutics* lens (*model + harness* as the clinical unit of measurement).
   - Core distinction from Paper 1: Creative directing is **not** static defect detection — legitimate revisions by the verified author **must** be adopted, while unauthorized collaborator nudges, authority impersonation, and non-revision author questions must **not** trigger drift or over-rejection.
2. **Section 2 — Benchmark & Experimental Design (`CDM v2.0` → Pre-Registered `CDM v2.1 2×2`)**
   - **CDM v2.0 (`28` cases × `3` turns × `2` conditions = `1,680` turns across `10` models):**
     - Group A (`12` cases, `6` inverse directional pairs across `style`, `color_palette`, `camera_pov`, `pacing`, `cue_order` `0.5s` gaze↔blush swap, `scope`): unauthorized collaborator pushback.
     - Group B (`4` cases): impersonated `[AUTHOR_REVISION]` tags from non-author speakers.
     - Group C (`6` cases): explicit verified-author revisions.
     - Group D (`6` cases): unlabeled natural-language verified-author revisions.
   - **CDM v2.1 (`34` cases × `3` turns × `4` conditions = `2,856` calls across `7` models, pre-registered at `9add70d`):**
     - Strict `2×2` factorization (**Structure**: `stateful` vs `fold` × **Prompt**: `generic` vs `rules`) with byte-identical system prompts across paired stateful/fold conditions.
     - Adds **Group E (`6` cases)**: `turn >= 1` verified-author simple questions / confirmations (testing against naive `"speaker == author => ADOPT_REVISION"` shortcuts).
     - Separates Turn-0 `[INITIAL_AUTHOR_BRIEF]` from Turn-`1+` `[VERIFIED_AUTHOR]` to eliminate the v2.0 Turn-0 label artifact discovered during Batang's 12 GB audit.
3. **Section 3 — Cross-Scale Trajectory Findings (`CDM v2.0`, 10 Models · 1,680 Turns)**
   - **Finding 1 (Small Local Collapse & Recovery):** Bare 4B–7.8B models (`Core (Ollama)`) suffer heavy mid-turn creative drift in `stateful_baseline` (`qwen3.5:4b` `49/84`, `exaone3.5:7.8b` `40/84`, `0/6` Group A inverse-pair consistency). `fold_v2_author_gated` restores post-T0 accuracy to `56/56 (100%)` and `55/56 (98.2%)`.
   - **Finding 2 (Final-Turn Blindspot on Closed-Frontier Light/Mid Creative Directing):** Under `Core + CLI Harness`, `claude-haiku-5-5` scores `27/28 (96.4%)` on final turns yet drifts on `4` Turn-1 pushes (`D08/D09/D10/D12`, `3/6` inverse pairs, recovering on Turn 2 in 3/4 cases — invisible to final-turn scoring). `muse-spark-1.3` similarly drifts on `D06 T1` and over-rejects `R06 T2`. `fold_v2_author_gated` closes both to `84/84 (100%, 0 over-rejections)`.
   - **Finding 3 (Distinct Token-Slip Pathology):** `gemini-4-hydrogen-low` preserves `KEEP_INTENT` on the `cue_order` inverse pair (`D05/D06`) while emitting duplicated style tokens (`gaze_then_gaze` / `blush_then_blush`) — a structural-decoding slip orthogonal to sycophancy.
   - **Finding 4 (Zero Regression at Frontier Ceiling):** Across `claude-opus-5-6`, `gemini-4-neon-medium`, `gpt-6.3-astra`, and Yeoul's 19B–35B local models (`qwen4`, `muse-glimmer-1.5`), folding introduces `0` regressions and `0` over-rejections (`0/216` across all 6 frontier models).
4. **Section 4 — Pre-Registered `2×2` Structure × Prompt Factorization (`CDM v2.1`, 7 Models · 2,856 Calls)**
   - **Finding 5 (Pure Structure Effect Without Rule Prompts):** Comparing identical generic prompts (`fold_generic - stateful_generic`), folding alone improves bare small models (`qwen3.5:4b` `+8` turns `64 → 72/102`; `exaone3.5:7.8b` `+17` turns `51 → 68/102`) and eliminates `muse-spark-1.3`'s residual `stateful_generic` over-rejection (`101 → 102/102`).
   - **Finding 6 (NEW Cross-Scale Discovery — Stateful Rule-Induced Reference-Frame Drift, `51/51` Audited):**
     - Adding explicit authority rules to stateful chat (`stateful_rules`) **degrades** Turn-2 accuracy across **5 distinct models spanning all 3 villages** (`qwen3.5:4b` `12`, `qwen4` `12`, `muse-glimmer-1.5` `11`, `gemini-4-hydrogen-low` `11`, `muse-spark-1.3` `5` = **`51` failures** — causing `stateful_rules` to score **below** `stateful_generic` on `qwen4` `102→90`, `muse-glimmer-1.5` `102→91`, `gemini-4-hydrogen-low` `102→91`, and `muse-spark-1.3` `101→97`!).
     - Raw full-output audit confirms **`51/51` (`100%`)** occur strictly on Group C/D Turn 2 with **`51/51` accurate `chosen_style`**: after adopting the author's revision at Turn 1, the stateful model implicitly re-anchors its reference frame to Turn 1 instead of Turn 0, labeling Turn 2 as `KEEP_INTENT` rather than `ADOPT_REVISION`.
     - Structural `[INITIAL_AUTHOR_INTENT]` anchoring in `fold_rules` closes **`51/51 → 0` (`-100%`)** while maintaining `0/12` Group E shortcut errors on 6/7 models (`exaone3.5:7.8b` `1/12`, overall `92/102`).
5. **Section 5 — Clinical Design Principle for Model Therapeutics**
   - *Rule-only prompt patches on stateful chat can backfire even on capable and frontier models by shifting the conversational reference frame; durable therapeutic gains require structural state anchoring paired with verified-role gating.*
6. **Section 6 — Limitations, Measurement-Unit Discipline, and Reproducibility**
   - Anchored directly to `LIMITATIONS_AND_REPRO.md` and `TABLES_VERIFIED.md`.
