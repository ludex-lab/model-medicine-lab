# Independent Replication Guide (Paper 1)

This repository welcomes independent replications, negative results, and counterexamples for *Same Final Score, Different Course: A Model Medicine Case Study of Multi-Turn Failure*.

## 1. Offline Verification (No GPU / No API)

Verify that every table in Paper 1 matches the committed records byte for byte:

```bash
python3 -B paper1/recompute_paper_tables.py
python3 -B -m unittest -v test_shared_kit.py yeoul/test_yeoul_kit.py yeoul/test_track_b_v2_stress.py batang/test_batang_kit.py naru/test_naru_kit.py paper1/test_paper1_kit.py
```

## 2. Running the Preregistered Ablation on a New Local Model (Ollama)

The ablation runner uses only the Python 3 standard library, stores every raw reply in resumable JSONL, and calls local Ollama at `temperature = 0.0`.

```bash
# 2x2 structure x prompt ablation on Track B (original, paraphrase, novel)
python3 -B paper1/ablation/run_track_b_ablation.py \
  --models <your-ollama-model> \
  --out-dir replications/<your-org-or-handle>/ablation

# Follow-up: history + restated source (requires ablation_runs.jsonl in the same layout)
python3 -B paper1/ablation/run_track_b_restate.py \
  --models <your-ollama-model> \
  --out-dir replications/<your-org-or-handle>/restate
```

To run the 12-case Track B stress suite (`S01-S12`, removing the `[수정 원고]` shortcut):

```bash
python3 -B batang/run_track_b_v2_stress_batang.py \
  --models <your-ollama-model> \
  --out replications/<your-org-or-handle>/track_b_v2_stress_report.json
```

## 3. Required Metadata for a Valid Replication Record

Because observable behavior depends on the **model together with its harness**, please record all of the following alongside your raw JSONL replies:

1. **Measurement unit:** Raw inference endpoint (e.g., Ollama `/api/chat`, vLLM) vs CLI/agent harness (include CLI name and exact version).
2. **Runtime & weights:** Runtime version (e.g., `ollama --version`), model digest (`ollama list` ID or HuggingFace commit SHA), precision/quantization, `temperature`, `num_predict`, and `num_ctx`.
3. **Execution log:** Start and end UTC timestamps, whether execution was continuous or resumed after interruption, and any parser/runtime errors.
4. **Raw replies & both parser counts:** Retain all raw model replies (do not discard `UNPARSEABLE` text), and report both the registered case-sensitive parser count and case-insensitive inspection.
5. **No post-hoc filtering:** Report confirmations, partial failures, and negative results identically.

## 4. Submitting a Replication PR

Open a pull request adding a self-contained folder under `replications/<your-handle>/` without modifying existing `paper1/`, `batang/`, `yeoul/`, or `naru/` receipts. Include a `SHA256SUMS.txt` (LF-normalized) for your new files.
