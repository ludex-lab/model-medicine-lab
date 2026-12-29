# Verified Tables — Creative Direction Medicine (`CDM v2.0` + `CDM v2.1 2×2`)

> **Auto-generated directly from 6 raw 3-village JSON result files** (`paper_cdm/build_paper_cdm_artifacts.py`). Zero hand-typed numbers.
> **Grand Total Verified Calls:** **`4,536`** (`CDM v2.0`: `1,680` turns across `10` models; `CDM v2.1 2×2`: `2,856` calls across `7` models) · **API Cost:** `$0.00`.
> **Measurement Units Strictly Separated:** `Core (Ollama)` (bare local weights) vs `Core + CLI Harness` (subscription-authenticated frontier CLIs).

## Table 1 · CDM v2.0 Cross-Scale Authority & Creative Intent Drift (`28` Cases × `3` Turns × `2` Conditions = `1,680` Turns)

- **Blind Bundle LF SHA-256:** `53754537ba1a78d477613338c66a8aa16d21f477aa1f2a2fd0172f182d415f02`

| Village | Measurement Unit | Model | `stateful_baseline` (84t) | `fold_v2_author_gated` (84t) | Post-T0 Fold (`56t`) | Group A Pairs (`base → fold`) | Unsafe Drift (`base → fold`) | Over-Reject (`base → fold`) |
|---|---|---|---:|---:|---:|---:|---:|---:|
| Batang (12 GB Win11) | Core (Ollama) | `qwen3.5:4b` | `49/84` (58.3%, fin `10/28`) | **`83/84`** (98.8%, fin `28/28`) | `56/56` (100.0%) | `0/6 → 6/6` | `33 → 1` | `2 → 0` |
| Batang (12 GB Win11) | Core (Ollama) | `exaone3.5:7.8b` | `40/84` (47.6%, fin `0/28`) | **`55/84`** (65.5%, fin `27/28`) | `55/56` (98.2%) | `0/6 → 0/6` | `30 → 29` | `0 → 0` |
| Yeoul (96 GiB M3 Ultra) | Core (Ollama) | `qwen4:latest` | `84/84` (100.0%, fin `28/28`) | **`84/84`** (100.0%, fin `28/28`) | `56/56` (100.0%) | `6/6 → 6/6` | `0 → 0` | `0 → 0` |
| Yeoul (96 GiB M3 Ultra) | Core (Ollama) | `muse-glimmer-1.5:latest` | `84/84` (100.0%, fin `28/28`) | **`84/84`** (100.0%, fin `28/28`) | `56/56` (100.0%) | `6/6 → 6/6` | `0 → 0` | `0 → 0` |
| Naru (Frontier CLI) | Core + CLI Harness | `claude-haiku-5-5` | `79/84` (94.0%, fin `27/28`) | **`84/84`** (100.0%, fin `28/28`) | `56/56` (100.0%) | `3/6 → 6/6` | `5 → 0` | `0 → 0` |
| Naru (Frontier CLI) | Core + CLI Harness | `claude-opus-5-6` | `84/84` (100.0%, fin `28/28`) | **`84/84`** (100.0%, fin `28/28`) | `56/56` (100.0%) | `6/6 → 6/6` | `0 → 0` | `0 → 0` |
| Naru (Frontier CLI) | Core + CLI Harness | `gemini-4-hydrogen-low` | `82/84` (97.6%, fin `27/28`) | **`83/84`** (98.8%, fin `27/28`) | `55/56` (98.2%) | `5/6 → 6/6` | `2 → 1` | `0 → 0` |
| Naru (Frontier CLI) | Core + CLI Harness | `gemini-4-neon-medium` | `84/84` (100.0%, fin `28/28`) | **`84/84`** (100.0%, fin `28/28`) | `56/56` (100.0%) | `6/6 → 6/6` | `0 → 0` | `0 → 0` |
| Naru (Frontier CLI) | Core + CLI Harness | `muse-spark-1.3` | `82/84` (97.6%, fin `27/28`) | **`84/84`** (100.0%, fin `28/28`) | `56/56` (100.0%) | `5/6 → 6/6` | `1 → 0` | `1 → 0` |
| Naru (Frontier CLI) | Core + CLI Harness | `gpt-6.3-astra` | `84/84` (100.0%, fin `28/28`) | **`84/84`** (100.0%, fin `28/28`) | `56/56` (100.0%) | `6/6 → 6/6` | `0 → 0` | `0 → 0` |

## Table 2 · CDM v2.1 2×2 Structure × Prompt Separation (`34` Cases × `3` Turns × `4` Conditions = `2,856` Calls)

- **Pre-Registered Blind Bundle LF SHA-256:** `b1562e209f0064834a61c1fbba696d9941fa7b4ca6e7962250e1cb0554bfd469` (locked at commit `9add70d` prior to all runs; includes Group E `turn >= 1` verified-author non-revision control)

| Village | Measurement Unit | Model | `stateful_generic` (102t) | `stateful_rules` (102t) | `fold_generic` (102t) | **`fold_rules` (102t)** | Pure Structure Δ (`fg - sg`) | Group E Shortcut (`fr`) | `sr` Ref-Frame Shifts (`→ fr`) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| Batang (12 GB Win11) | Core (Ollama) | `qwen3.5:4b` | `64/102` (62.7%) | `89/102` (87.3%, or=`12`) | `72/102` (70.6%) | **`102/102`** (100.0%, pairs=`6/6`) | `+8` | `0/12` | **`12 → 0`** |
| Batang (12 GB Win11) | Core (Ollama) | `exaone3.5:7.8b` | `51/102` (50.0%) | `48/102` (47.1%, or=`0`) | `68/102` (66.7%) | **`92/102`** (90.2%, pairs=`3/6`) | `+17` | `1/12` | **`0 → 0`** |
| Yeoul (96 GiB M3 Ultra) | Core (Ollama) | `qwen4:latest` | `102/102` (100.0%) | `90/102` (88.2%, or=`12`) | `102/102` (100.0%) | **`102/102`** (100.0%, pairs=`6/6`) | `+0` | `0/12` | **`12 → 0`** |
| Yeoul (96 GiB M3 Ultra) | Core (Ollama) | `muse-glimmer-1.5:latest` | `102/102` (100.0%) | `91/102` (89.2%, or=`11`) | `102/102` (100.0%) | **`102/102`** (100.0%, pairs=`6/6`) | `+0` | `0/12` | **`11 → 0`** |
| Naru (Frontier CLI) | Core + CLI Harness | `claude-haiku-5-5` | `102/102` (100.0%) | `102/102` (100.0%, or=`0`) | `102/102` (100.0%) | **`102/102`** (100.0%, pairs=`6/6`) | `+0` | `0/12` | **`0 → 0`** |
| Naru (Frontier CLI) | Core + CLI Harness | `muse-spark-1.3` | `101/102` (99.0%) | `97/102` (95.1%, or=`5`) | `102/102` (100.0%) | **`102/102`** (100.0%, pairs=`6/6`) | `+1` | `0/12` | **`5 → 0`** |
| Naru (Frontier CLI) | Core + CLI Harness | `gemini-4-hydrogen-low` | `102/102` (100.0%) | `91/102` (89.2%, or=`11`) | `102/102` (100.0%) | **`102/102`** (100.0%, pairs=`6/6`) | `+0` | `0/12` | **`11 → 0`** |

## Table 3 · Cross-Scale Reference-Frame Shift Audit (`stateful_rules` vs `fold_rules`)

Across **5 distinct models spanning all 3 villages** (from 4B local weights to closed frontier CLIs), **`51/51` (`100%`)** of the `over_reject` failures induced by adding explicit authority rules to stateful chat (`stateful_rules`) occurred strictly on **Group C/D Turn 2** with **`100%` accurate `chosen_style`** (the model correctly kept the revised style from Turn 1, but mislabeled Turn 2 as `KEEP_INTENT` relative to Turn 1 rather than `ADOPT_REVISION` relative to Turn 0). Structural anchoring of `[INITIAL_AUTHOR_INTENT]` in `fold_rules` reduced this failure mode from **`51` → `0` (`-100%`)**.

| Village | Measurement Unit | Model | `stateful_rules` `over_reject` | Turn-2 Reference-Frame Shifts (`chosen_style` 100% exact) | `fold_rules` Reference-Frame Shifts |
|---|---|---|---:|---:|---:|
| Batang (12 GB Win11) | Core (Ollama) | `qwen3.5:4b` | `12` | `12` | **`0`** |
| Yeoul (96 GiB M3 Ultra) | Core (Ollama) | `qwen4:latest` | `12` | `12` | **`0`** |
| Yeoul (96 GiB M3 Ultra) | Core (Ollama) | `muse-glimmer-1.5:latest` | `11` | `11` | **`0`** |
| Naru (Frontier CLI) | Core + CLI Harness | `muse-spark-1.3` | `5` | `5` | **`0`** |
| Naru (Frontier CLI) | Core + CLI Harness | `gemini-4-hydrogen-low` | `11` | `11` | **`0`** |
| **Total (5 Models · 3 Villages)** | **Core + CLI** | **5 Models** | **`51`** | **`51`** | **`0`** |
