# Pre-registration draft: When can a Neural MRI scan be trusted? (stages 1 and 2)

Status: REGISTERED. It becomes binding when committed, before any stage 2 scan is run.

## Question
Case 4 of the founding paper (arXiv:2603.04722, section 4.4.4) reported that instruction tuning made
Gemma-2-2B more fragile (0 to 8 of 24 predictions changed), Llama-3.2-3B less fragile (4 to 2) and left
Qwen2.5-3B unchanged (3 to 3). The rescan of 30 December 2026 reproduced every count on the same prompt.
All of it rests on one prompt. Do these readings survive other prompts, and which measurements are
reliable enough to use?

## What we have already seen
The 14 Case 4 rescans and one OLMo-2-1B test scan (commit f512334), which cover only the prompt "The capital of France is". From them:
- Replacing a component with the mean over all tokens breaks Qwen at five MLPs that can be switched off
  almost without effect. In four of the five the first token's activation is about 36 to 730 times larger than the rest.
- Gemma-2-2B-IT changes its prediction in 73 of 156 cells, 30 of them with KL below 0.05. " Paris" and
  ":" are nearly tied.
H1 and H4 were written because of these scans. This prompt is one of the 60 below; H3 is also reported
without the France item. No scan of the other 59 prompts exists.

## Materials
- Six models: the base and instruction-tuned versions of Gemma-2-2B, Llama-3.2-3B and Qwen2.5-3B.
- 60 prompts (`prompts/stage2.json`): 20 items (5 capitals, 5 facts, 5 opposites, 5 sequences), each in 3
  phrasings. All prompts are raw text; no chat template, for base and tuned models alike.
- float16, eager attention, the start token of the original scans (`--bos legacy`), scanner 0.2.0.
  Each scan stores the exact model commit.
- Every attention and MLP output is perturbed in five ways: `zero`, `amplify` (x2), `ablate` (mean over all
  tokens, the original method), `zero_rest` and `mean_rest` (first token left untouched).
- A changed prediction means that the most likely next token differs. Correctness is not scored.

## Hypotheses and decisions
The item is the unit of analysis (n = 20). Phrasings are averaged first. Intervals are percentile bootstrap
intervals over items (10,000 draws, seed 20261230).

**H1, artifact.** A cell is flagged when `ablate` gives KL > 1 and more than 5 times the KL of `zero`. If
leaving the first token untouched (`mean_rest`) brings KL to 1 or below in at least 80% of flagged cells,
the first token explains the artifact, and `ablate` is replaced by `mean_rest` from stage 3 on.
Otherwise mean ablation is dropped and only `zero` is kept.

**H2, reliability.** For each model and perturbation, the profile is the KL of every component. Agreement
is the mean Spearman correlation between phrasings of the same item. A measurement is reliable when the
lower 95% bound is at least 0.70. Agreement across items and across domains is reported beside it.
Because a profile can be stable only by recognising the model family, we also test whether a profile is
closer to its own model than to its base or tuned sibling, leaving one item out at a time (chance = 0.50).
This second result is descriptive.

**H3, the Case 4 patterns.** Outcome: changed predictions among the original 24 cells, tuned minus base.
- Gemma (predicted: more) and Llama (predicted: fewer): exact one-sided sign-flip test over items, Holm
  correction for two tests, alpha = 0.05. The verdict is "generalizes", "not supported", or "reversed"
  (95% interval entirely on the other side).
- Qwen (predicted: no change): "generalizes" when the 90% interval lies within plus or minus 1 cell,
  "changed" when it lies entirely outside, otherwise "undecided".
- Reported beside it, without a verdict: the same difference over all components, over the two cleaner
  perturbations (`zero`, `mean_rest`), and in mean log KL, which does not depend on near ties.

**H4, near ties (descriptive).** Share of changed predictions with KL below 0.05, share in which the
original token did not lose probability, and the rank correlation between the unperturbed margin and the
share of changed predictions.

## What each result leads to
- A Case 4 pattern that is not supported or reversed is corrected in the new paper and, with JJ's approval,
  in a new version of the founding paper.
- A pattern that generalizes in the count but not in log KL is described as a change in how close the
  decision was, not as a change in fragility.
- Only measurements that pass H2 enter stage 3 (OLMo training stages and hidden changes). If neither
  `zero` nor `mean_rest` passes in at least four of the six models, stage 3 does not start.

## Rules
- One scan per model. A scan that stops with an error may be repeated once with the same command; the
  error is recorded. No prompt, model or threshold is changed after registration.
- Batang scans the two Qwen models, Yeoul the two Gemma and two Llama models. The rescan found no changed
  prediction flag that differed between the two machines (two Qwen models, float16).
- All `scan.json` files are committed before the analysis is run. Luca runs `analyze_stage2.py`; Yeoul
  repeats it.

## Limits
Three families, small models, short completion prompts in English, no chat template, and one kind of
damage at a time. Passing shows that the measurement is repeatable, not that it diagnoses anything.
