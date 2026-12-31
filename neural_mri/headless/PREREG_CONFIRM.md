# Pre-registration draft: Does averaging over prompts make a Neural MRI scan reliable?

Status: REGISTERED. It becomes binding when committed, before any scan with `prompts/confirm.json` is run.

## Why
In stage 2 (registration 935636e) one-prompt scans failed the reliability bar in most models, so stage 3
did not start. An unregistered look at the same data suggested that averaging over about ten prompts
raises agreement between separate prompt sets to 0.87-0.94, much as averaging repeated acquisitions
does in medical MRI. That idea came from the data, so it needs new prompts and new models.

## Materials
- Twelve models, six base/tuned pairs. Seen in stage 2: Gemma-2-2B, Llama-3.2-3B, Qwen2.5-3B. New:
  OLMo-2-0425-1B, Qwen3-1.7B, SmolLM3-3B, each with its base version.
- 40 new prompts (`prompts/confirm.json`), none used before, in five domains (facts, word meaning, story
  openings, code, numbers). They form four fixed sets, A to D, of ten prompts; every set has two prompts
  from each domain.
- Perturbations `zero` and `mean_rest`; every attention and MLP output. Scanner 0.2.0, unchanged. float16,
  each tokenizer's own start token (`--bos tokenizer`), raw text without a chat template.
- If a model stops because of NaN or Inf in float16, it is scanned in bfloat16 and this is reported.

## Measure
A set's profile is the mean over its ten prompts of log(KL + 1e-6), for every component. Agreement is
the Spearman correlation between the profiles of two sets.

## Hypotheses and decisions (each perturbation separately)
**C1, averaging works.** A model is reliable when the lowest of its six set-to-set correlations is at least
0.80. Averaging is confirmed when at least 10 of the 12 models are reliable.

**C2, the averaged scan sees tuning.** For each pair, each set of each model is compared with the mean
profile of the other three sets of its own model and of its sibling (8 comparisons per pair, Euclidean
distance). A pair is told apart when at least 7 of 8 are closer to their own model. The scan sees tuning
when this holds for at least 4 of the 6 pairs. The comparisons within a pair are not independent, so
this is a decision rule, not a significance test.

**Descriptive.** Agreement for 1, 2, 5 and 10 prompts, and the correlation between base and tuned profiles.

## What each result leads to
- C1 and C2 both hold for a perturbation: it enters stage 3, which gets its own registration.
- C1 holds, C2 fails: averaged scans describe a model family but not what tuning did. Stage 3 does not start.
- C1 fails: the paper reports that averaging ten prompts is not enough. No other number of prompts is
  tried on these data.

## Rules
- Batang: Qwen2.5-3B, Qwen3-1.7B, OLMo-2-0425-1B (base and tuned). Yeoul: Gemma-2-2B, Llama-3.2-3B,
  SmolLM3-3B (base and tuned).
- One scan per model. After an error, the same command may be repeated once; the error is recorded.
- All twelve files are committed before anyone runs `analyze_confirm.py`. Luca runs it; Yeoul repeats it
  and compares the printed SHA-256.
- No prompt, model or threshold is changed after registration.

## Limits
Small models, short English and code prompts, one kind of damage at a time. A reliable scan is
repeatable; whether it helps a diagnosis is the question for stage 3.
