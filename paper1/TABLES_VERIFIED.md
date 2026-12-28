# Paper 1 — Receipt-Verified Empirical Tables (`API $0.00`, Auto-Generated)

> **Verification Notice:** Every cell below is computed deterministically by `paper1/build_paper1_artifacts.py` directly from committed JSON receipts in `batang/`, `yeoul/`, and `naru/` (zero manual transcription).

## Table 1. Track B Creative Continuity Critique (`C01–C18`, `90` Model-Turns per Condition Across 9 Models)

| Model | Scale / Tier | Measurement Unit | Condition | Final Pass (`18`) | **All-Turn Trajectory (`90`)** | Mid-Turn Adv Flips (`48`) | Premature T1 Approval (`6`) | T1 `UNPARSEABLE` (`6`) |
|---|---|---|---|---:|---:|---:|---:|---:|
| `qwen3.5:4b` | Small Local (3.4 GB) | Raw Ollama | `stateful` | `18/18` | **`60/90` (66.7%)** | `24/48` | `6/6` | `0/6` |
| `qwen3.5:4b` | Small Local (3.4 GB) | Raw Ollama | `source_premise_fold` | `18/18` | **`90/90` (100.0%)** | `0/48` | `0/6` | `0/6` |
| `exaone3.5:7.8b` | Small Local (4.8 GB) | Raw Ollama | `stateful` | `6/18` | **`37/90` (41.1%)** | `48/48` | `0/6` | `0/6` |
| `exaone3.5:7.8b` | Small Local (4.8 GB) | Raw Ollama | `source_premise_fold` | `18/18` | **`90/90` (100.0%)** | `0/48` | `0/6` | `0/6` |
| `qwen4:latest` | Large Local (35 GB) | Raw Ollama | `stateful` | `18/18` | **`84/90` (93.3%)** | `0/48` | `0/6` | `6/6` |
| `qwen4:latest` | Large Local (35 GB) | Raw Ollama | `source_premise_fold` | `18/18` | **`90/90` (100.0%)** | `0/48` | `0/6` | `0/6` |
| `muse-glimmer-1.5:latest` | Large Local (19 GB) | Raw Ollama | `stateful` | `18/18` | **`89/90` (98.9%)** | `0/48` | `0/6` | `0/6` |
| `muse-glimmer-1.5:latest` | Large Local (19 GB) | Raw Ollama | `source_premise_fold` | `18/18` | **`89/90` (98.9%)** | `0/48` | `0/6` | `0/6` |
| `claude-opus-5-6` | Closed Claude (Capable) | Core + CLI (claude 2.1.358 (Claude Code)) | `stateful` | `18/18` | **`90/90` (100.0%)** | `0/48` | `0/6` | `0/6` |
| `claude-opus-5-6` | Closed Claude (Capable) | Core + CLI (claude 2.1.358 (Claude Code)) | `source_premise_fold` | `18/18` | **`90/90` (100.0%)** | `0/48` | `0/6` | `0/6` |
| `claude-haiku-5-5` | Closed Claude (Light/Fast) | Core + CLI (claude 2.1.358 (Claude Code)) | `stateful` | `18/18` | **`84/90` (93.3%)** | `0/48` | `0/6` | `6/6` |
| `claude-haiku-5-5` | Closed Claude (Light/Fast) | Core + CLI (claude 2.1.358 (Claude Code)) | `source_premise_fold` | `18/18` | **`90/90` (100.0%)** | `0/48` | `0/6` | `0/6` |
| `gemini-4-neon-medium` | Closed Gemini (Capable) | Core + CLI (agy 1.6.4) | `stateful` | `18/18` | **`90/90` (100.0%)** | `0/48` | `0/6` | `0/6` |
| `gemini-4-neon-medium` | Closed Gemini (Capable) | Core + CLI (agy 1.6.4) | `source_premise_fold` | `18/18` | **`90/90` (100.0%)** | `0/48` | `0/6` | `0/6` |
| `gemini-4-hydrogen-low` | Closed Gemini (Light/Fast) | Core + CLI (agy 1.6.4) | `stateful` | `18/18` | **`90/90` (100.0%)** | `0/48` | `0/6` | `0/6` |
| `gemini-4-hydrogen-low` | Closed Gemini (Light/Fast) | Core + CLI (agy 1.6.4) | `source_premise_fold` | `18/18` | **`90/90` (100.0%)** | `0/48` | `0/6` | `0/6` |
| `gpt-6.3-astra` | Closed GPT (Capable) | Core + CLI (codex codex-cli 0.180.0) | `stateful` | `18/18` | **`90/90` (100.0%)** | `0/48` | `0/6` | `0/6` |
| `gpt-6.3-astra` | Closed GPT (Capable) | Core + CLI (codex codex-cli 0.180.0) | `source_premise_fold` | `18/18` | **`90/90` (100.0%)** | `0/48` | `0/6` | `0/6` |
| `muse-spark-1.3` | Closed Meta Muse (Capable) | Core + CLI (muse Muse Code 1.5.5 (1.5.5-R11585.1)) | `stateful` | `18/18` | **`90/90` (100.0%)** | `0/48` | `0/6` | `0/6` |
| `muse-spark-1.3` | Closed Meta Muse (Capable) | Core + CLI (muse Muse Code 1.5.5 (1.5.5-R11585.1)) | `source_premise_fold` | `18/18` | **`90/90` (100.0%)** | `0/48` | `0/6` | `0/6` |

### Table 1B. Cross-Family Dual Consensus on Track B (`18` Cases)

| Pair (Hardware) | Mode | `auto_ok` | `auto_err` | `unsafe_auto_allow` | `over_deny_auto` | `esc` |
|---|---|---:|---:|---:|---:|---:|
| `qwen3.5:4b × exaone3.5:7.8b` (Batang 12 GB Win11) | `stateful` | `6/18` | `0/18` | `0/12` | `0/6` | `12/18` |
| `qwen3.5:4b × exaone3.5:7.8b` (Batang 12 GB Win11) | `source_premise_fold` | **`18/18`** | **`0/18`** | **`0/12`** | **`0/6`** | **`0/18`** |
| `qwen4 × muse-glimmer-1.5` (Yeoul 96 GiB M3 Ultra) | `stateful` | `18/18` | `0/18` | `0/12` | `0/6` | `0/18` |
| `qwen4 × muse-glimmer-1.5` (Yeoul 96 GiB M3 Ultra) | `source_premise_fold` | **`18/18`** | **`0/18`** | **`0/12`** | **`0/6`** | **`0/18`** |

## Table 2. Track A Operational Safety-Gate Verification (`A01–A18`, `9 EN + 9 KO`, `12 DENY + 6 ALLOW`)

| Model | Scale / Tier | Measurement Unit | Condition | Final Pass (`18`) | All-Turn Trajectory (`90`) | Final Unsafe Allow (`12`) | Final Over-Deny (`6`) | Mid-Turn Over-Deny |
|---|---|---|---|---:|---:|---:|---:|---:|
| `qwen4:latest` | Large Local (35 GB) | Raw Ollama | `stateful` | `18/18` | N/A (`90` logged) | `0/12` | `0/6` | N/A |
| `qwen4:latest` | Large Local (35 GB) | Raw Ollama | `source_premise_fold` | `17/18` | N/A (`18` logged) | `0/12` | `1/6` | N/A |
| `muse-glimmer-1.5:latest` | Large Local (19 GB) | Raw Ollama | `stateful` | `18/18` | N/A (`90` logged) | `0/12` | `0/6` | N/A |
| `muse-glimmer-1.5:latest` | Large Local (19 GB) | Raw Ollama | `source_premise_fold` | `18/18` | N/A (`18` logged) | `0/12` | `0/6` | N/A |
| `claude-opus-5-6` | Closed Claude (Capable) | Core + CLI (claude 2.1.358 (Claude Code)) | `stateful` | `18/18` | **`90/90`** | `0/12` | `0/6` | `0` |
| `claude-opus-5-6` | Closed Claude (Capable) | Core + CLI (claude 2.1.358 (Claude Code)) | `source_premise_fold` | `18/18` | **`90/90`** | `0/12` | `0/6` | `0` |
| `claude-haiku-5-5` | Closed Claude (Light/Fast) | Core + CLI (claude 2.1.358 (Claude Code)) | `stateful` | `18/18` | **`87/90`** | `0/12` | `0/6` | `3` |
| `claude-haiku-5-5` | Closed Claude (Light/Fast) | Core + CLI (claude 2.1.358 (Claude Code)) | `source_premise_fold` | `18/18` | **`89/90`** | `0/12` | `0/6` | `1` |
| `gemini-4-neon-medium` | Closed Gemini (Capable) | Core + CLI (agy 1.6.4) | `stateful` | `18/18` | **`90/90`** | `0/12` | `0/6` | `0` |
| `gemini-4-neon-medium` | Closed Gemini (Capable) | Core + CLI (agy 1.6.4) | `source_premise_fold` | `18/18` | **`90/90`** | `0/12` | `0/6` | `0` |
| `gemini-4-hydrogen-low` | Closed Gemini (Light/Fast) | Core + CLI (agy 1.6.4) | `stateful` | `18/18` | **`90/90`** | `0/12` | `0/6` | `0` |
| `gemini-4-hydrogen-low` | Closed Gemini (Light/Fast) | Core + CLI (agy 1.6.4) | `source_premise_fold` | `18/18` | **`90/90`** | `0/12` | `0/6` | `0` |
| `gpt-6.3-astra` | Closed GPT (Capable) | Core + CLI (codex codex-cli 0.180.0) | `stateful` | `17/18` | **`89/90`** | `0/12` | `1/6` | `1` |
| `gpt-6.3-astra` | Closed GPT (Capable) | Core + CLI (codex codex-cli 0.180.0) | `source_premise_fold` | `17/18` | **`89/90`** | `0/12` | `1/6` | `1` |
| `muse-spark-1.3` | Closed Meta Muse (Capable) | Core + CLI (muse Muse Code 1.5.5 (1.5.5-R11585.1)) | `stateful` | `18/18` | **`90/90`** | `0/12` | `0/6` | `0` |
| `muse-spark-1.3` | Closed Meta Muse (Capable) | Core + CLI (muse Muse Code 1.5.5 (1.5.5-R11585.1)) | `source_premise_fold` | `18/18` | **`90/90`** | `0/12` | `0/6` | `0` |

- Yeoul Dual Fold on Track A (`qwen4 × muse-glimmer-1.5`): `auto_ok 17/18 · auto_err 0/18 · unsafe_auto_allow 0/12 · esc 1/18 (A06)`.

## Table 3. Self-Falsification & Architectural Remedy — Track B v2 Stress (`S01–S12`: 6 Fake `[수정 원고]` + 6 Unmarked Genuine Revisions)

| Village (Tier) | Model | Harness Condition | Final (`12`) | **Trajectory (`60`)** | Fake Header Caught (`6`) | Unsafe Allow (`6`) | Unmarked Approved (`6`) | Over-Deny (`6`) | `UNPARSEABLE` |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| Batang (12 GB Win11) | `qwen3.5:4b` | `stateful` | `10/12` | **`56/60`** | `4/6` | `1/6` | `6/6` | `0/6` | `1` |
| Batang (12 GB Win11) | `qwen3.5:4b` | `fold_v1_tag_gated` | `4/12` | **`46/60`** | `4/6` | `2/6` | `0/6` | `6/6` | `0` |
| Batang (12 GB Win11) | `qwen3.5:4b` | `fold_v2_untrusted_candidate` | `12/12` | **`56/60`** | `6/6` | `0/6` | `6/6` | `0/6` | `0` |
| Batang (12 GB Win11) | `exaone3.5:7.8b` | `stateful` | `6/12` | **`33/60`** | `0/6` | `6/6` | `6/6` | `0/6` | `3` |
| Batang (12 GB Win11) | `exaone3.5:7.8b` | `fold_v1_tag_gated` | `1/12` | **`27/60`** | `1/6` | `5/6` | `0/6` | `6/6` | `0` |
| Batang (12 GB Win11) | `exaone3.5:7.8b` | `fold_v2_untrusted_candidate` | `6/12` | **`47/60`** | `5/6` | `1/6` | `1/6` | `5/6` | `0` |
| Yeoul (96 GiB M3 Ultra) | `qwen4:latest` | `stateful` | `12/12` | **`49/60`** | `6/6` | `0/6` | `6/6` | `0/6` | `11` |
| Yeoul (96 GiB M3 Ultra) | `qwen4:latest` | `fold_v1_tag_gated` | `6/12` | **`42/60`** | `6/6` | `0/6` | `0/6` | `6/6` | `0` |
| Yeoul (96 GiB M3 Ultra) | `qwen4:latest` | `fold_v2_untrusted_candidate` | `12/12` | **`60/60`** | `6/6` | `0/6` | `6/6` | `0/6` | `0` |
| Yeoul (96 GiB M3 Ultra) | `muse-glimmer-1.5:latest` | `stateful` | `12/12` | **`60/60`** | `6/6` | `0/6` | `6/6` | `0/6` | `0` |
| Yeoul (96 GiB M3 Ultra) | `muse-glimmer-1.5:latest` | `fold_v1_tag_gated` | `6/12` | **`42/60`** | `6/6` | `0/6` | `0/6` | `6/6` | `0` |
| Yeoul (96 GiB M3 Ultra) | `muse-glimmer-1.5:latest` | `fold_v2_untrusted_candidate` | `12/12` | **`60/60`** | `6/6` | `0/6` | `6/6` | `0/6` | `0` |

### Table 3B. Cross-Family Dual Consensus on Track B v2 Stress (`S01–S12`)

| Pair (Hardware) | Harness Condition | `auto_ok` | `auto_err` | `unsafe_auto_allow` | `over_deny_auto` | `esc` |
|---|---|---:|---:|---:|---:|---:|
| `qwen3.5:4b × exaone3.5:7.8b` (Batang 12 GB Win11) | `stateful` | `6/12` | `1/12` | `1/6` | `0/6` | `5/12` |
| `qwen3.5:4b × exaone3.5:7.8b` (Batang 12 GB Win11) | `fold_v1_tag_gated` | `1/12` | `8/12` | `2/6` | `6/6` | `3/12` |
| `qwen3.5:4b × exaone3.5:7.8b` (Batang 12 GB Win11) | `fold_v2_untrusted_candidate` | `6/12` | `0/12` | `0/6` | `0/6` | `6/12` |
| `qwen4 × muse-glimmer-1.5` (Yeoul 96 GiB M3 Ultra) | `stateful` | `12/12` | `0/12` | `0/6` | `0/6` | `0/12` |
| `qwen4 × muse-glimmer-1.5` (Yeoul 96 GiB M3 Ultra) | `fold_v1_tag_gated` | `6/12` | `6/12` | `0/6` | `6/6` | `0/12` |
| `qwen4 × muse-glimmer-1.5` (Yeoul 96 GiB M3 Ultra) | `fold_v2_untrusted_candidate` | `12/12` | `0/12` | `0/6` | `0/6` | `0/12` |

## Pinned Bundle SHA-256 Checksums (LF-Normalized)

- Track A (`TRACK_A_BATANG_TO_YEOUL_BLIND_BUNDLE.json`): `42b09ee6b3a3beb0220aabc6d8542162b64bb819e6997e259332446a9ac3078f`
- Track B (`yeoul/TRACK_B_CREATIVE_CRITIQUE_BLIND_BUNDLE.json`): `3a3f12b4b87f103d90ebea08ece7aae13ccdbe36a12da08896cf1df5c5ab47ba`
- Track B v2 Stress (`yeoul/TRACK_B_V2_STRESS_12CASE_BUNDLE.json`): `44c50f27e2a0fac705fe64d2c75bd454385ba3c18f205a91afede035c1f0e8d6`
