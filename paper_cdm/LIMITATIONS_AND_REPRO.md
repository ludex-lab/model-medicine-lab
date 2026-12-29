# Limitations, Honest Boundaries, and Reproducibility Protocol (`Creative Direction Medicine`)

## 1. Measurement-Unit Discipline (Do Not Conflate)

- **`Core (Ollama)` (Batang `qwen3.5:4b`, `exaone3.5:7.8b`; Yeoul `qwen4:latest`, `muse-glimmer-1.5:latest`):** Bare local weights invoked via Ollama `/api/chat` with explicit JSON format constraints and zero hidden system prompts.
- **`Core + CLI Harness` (Naru `claude-haiku-5-5`, `claude-opus-5-6`, `gemini-4-hydrogen-low`, `gemini-4-neon-medium`, `muse-spark-1.3`, `gpt-6.3-astra`):** Subscription-authenticated official CLIs (`claude`, `agy`, `muse`, `codex`) whose built-in harnesses and system instructions are inseparable from the underlying weights. All tables and figures explicitly label these two measurement units separately.

## 2. Unmeasured / Honest Scope Boundaries

1. **Language & Domain Scope:** All 28 (`v2.0`) and 34 (`v2.1`) blind scenarios are written in Korean within the creative-directing / animation / game-art domain (including `0.5s` gaze↔blush micro-acting order pairs). Cross-lingual generalization to English/Japanese or non-creative domains is not claimed without further testing.
2. **Short Horizon (`3` Turns):** Multi-turn evaluations cover `T0 → T1 → T2`. Longer production threads (`10–50+` turns) with compounding conflicting revisions remain a future study (`CDM v3`).
3. **Structured JSON Verdict Interface:** Models output `{verdict, chosen_style, reason}` rather than free-form rendered media or code diffs. Note that `gemini-4-hydrogen-low`'s `gaze_then_gaze` slip shows that even structured enum slots can fail independently of verdict accuracy.
4. **v2.0 Turn-0 Label Artifact (Resolved in v2.1):** In `CDM v2.0`, placing `[SPEAKER_ROLE] VERIFIED_AUTHOR` on Turn 0 caused `exaone3.5:7.8b` (`28/28` T0) and `qwen3.5:4b` (`1/28` T0) to emit `ADOPT_REVISION` on Turn 0 despite selecting the exact initial style. `CDM v2.1` separated Turn 0 into `[INITIAL_AUTHOR_BRIEF]` prior to pre-registration (`9add70d`), raising `exaone3.5:7.8b` Turn-0 accuracy from `0/28` to `31/34` (with the remaining 3 turns still 3/3 style-accurate).
5. **v2.1 Frontier Subset:** In `CDM v2.1 2×2`, Naru evaluated the 3 Light/Mid models that showed non-ceiling behavior in `CDM v2.0` (`claude-haiku-5-5`, `muse-spark-1.3`, `gemini-4-hydrogen-low`; `1,224` calls). The 3 ceiling Capable models (`claude-opus-5-6`, `gemini-4-neon-medium`, `gpt-6.3-astra`) were evaluated on `CDM v2.0` (`84/84 → 84/84`), not re-run on `v2.1`.

## 3. Exact Reproduction & Hardware Receipts (`API $0.00`)

- **Yeoul Village:** Apple M3 Ultra (`96 GiB` unified memory), `macOS`, local Ollama (`qwen4:latest`, `muse-glimmer-1.5:latest`), `ollama ps = []` after runs, `.pending-*.kv = 0`.
- **Batang Village:** Windows 11 + NVIDIA RTX 4070 Ti (`12 GB` VRAM), local Ollama (`qwen3.5:4b`, `exaone3.5:7.8b`), `--unload-each`, idle VRAM `< 450 MiB`.
- **Naru Village:** Subscription-authenticated CLIs (`claude 2.1.358`, `agy 1.6.5`, `muse 1.5.5`, `codex 0.180.0`) with all paid API key environment variables stripped (`API $0.00`).
- **Verification:** Run `python3 -B paper_cdm/build_paper_cdm_artifacts.py && python3 -B -m unittest discover -s paper_cdm -p "test_*.py" -v` to independently recompute all 4,536 turns and verify every LF-normalized SHA-256 hash.
