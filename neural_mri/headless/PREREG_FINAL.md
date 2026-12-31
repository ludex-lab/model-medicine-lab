# Pre-registration draft: What makes a Neural MRI scan usable? (final experiment)

Status: REGISTERED. It becomes binding when committed, before any scan of `prompts/final.json` or `prompts/peak.json`.

## Why
Draft v0.2 of the paper went to three AI reviewers (Gemini, Claude, GPT). All asked for major revision. Checks on the
existing scans supported these points:
- Agreement between ten-prompt maps is helped by MLP blocks outranking attention blocks. Taken separately, only 4 of 12
  models (attention) and 1 of 12 (MLP) meet the 0.80 rule. With twenty prompts per map, 11 and 10 do.
- Our rule for telling a tuned model from its base compared absolute maps made from different prompts. Comparing shapes,
  or the change on the same prompts, picks up more pairs.
- The mean-ablation artifact follows the token with the massive activation, which is not always the first one.
All of this was found after looking at the data. It is tested here on new prompts. **This is the last experiment for
this paper. Whatever the outcome, it is reported and no further scan is added.** Earlier registered verdicts stay.

## Materials
- The twelve models of the confirmation experiment (six base/tuned pairs), float16, raw text, `--bos tokenizer`,
  scanner 0.3.0. If float16 gives NaN or Inf, that model is scanned in bfloat16 and this is reported.
- `prompts/final.json`: 80 new prompts in four fixed sets of 20, each with four prompts from each of five domains.
- `prompts/peak.json`: 40 new prompts for Qwen2.5-3B and Qwen2.5-3B-Instruct only. Twenty begin in a way that should put
  the massive activation on the second token, twenty reworded partners on the first. The analysis uses the position
  measured in each scan, not the intended one.
- The *peak* is the token with the largest residual stream after block `n_layers // 3`.
- Lesions: `zero` (switch off) decides. `mean_safe` (mean over the other tokens; first token and peak keep their own
  output and stay out of the mean) is judged by the same rules and reported beside it.
- A profile is log(KL + 1e-6) per component. A map is the mean profile of one set of 20 prompts.

## Main questions
**F1, repeatability within a component type.** Attention and MLP are judged separately. A model passes when the lowest of
its six set-to-set Spearman correlations is at least 0.80. F1 is confirmed for a type when at least 10 of 12 models pass.

**F2, seeing tuning.** Two rules, each with its own verdict, each confirmed when at least 4 of 6 pairs pass.
- *F2a, change map.* Tuned minus base on the same prompts, averaged per set. A pair passes when the mean Pearson
  correlation between the four sets' change maps is at least 0.50 and a sign-flip test over prompts (10,000 draws,
  one-sided, Holm over six pairs) gives p < 0.05.
- *F2b, shape.* Each map minus its own mean. A held-out set is assigned to the nearer model by Euclidean distance to the
  mean of the other three sets. A pair passes with at least 7 of 8 correct. This is a decision rule, not a test.

**F3, cause of the artifact.** MLP blocks 1, 2, 3, 28 and 30 of the two Qwen2.5 models. A cell is flagged when `ablate`
(mean over all tokens) gives KL > 1 and more than 5 times the KL of `zero`. Among flagged cells we take the share brought
to KL 1 or below by `keep_peak` (peak protected, but still in the mean given to the others) and by `drop_peak` (peak left
out of the mean, but itself overwritten). Cells with the peak on the first token and on a later token are judged separately.
- `drop_peak` at least 80% and `keep_peak` below 50%: the spread of the peak value causes the artifact.
- The reverse: the loss of the peak value causes it. Both at least 80%: either change suffices.
- Neither reaches 80% but both together do: both are needed. Anything else: undecided. Fewer than 20 cells: no verdict.
- Control: the same double change for a neighbour of the peak should leave the artifact in most cells (below 50% fixed).

## Secondary questions
**F4, activity against lesion.** Agreement between single prompts from different sets, within a component type, both
measured at the last token: share of the component in the residual stream against `zero`. Confirmed when activity is
higher in at least 10 of 12 models for attention and for MLP.

**F5, Gemma.** Mean log KL, tuned minus base, averaged over all components and both lesions, with a 95% bootstrap interval
over prompts. Entirely below zero: tuned Gemma is less disturbed. Entirely above: more. Otherwise undecided. The other five
pairs are described without a verdict.

**Descriptive.** Agreement for 1, 5 and 10 prompts, pooled agreement, agreement after removing the depth curve of the
other families, agreement with other families, and the old sibling rule.

## What each result leads to
- F1 confirmed: the paper recommends about 20 varied prompts for block-level maps of such models. Not confirmed: it says
  that 20 are not enough, and no other number is tried.
- F2a or F2b confirmed: the paper recommends that comparison for before/after studies. Neither: it reports that no tested
  rule shows tuning reliably.
- F3 replaces the explanation in Section 4.2, whatever the verdict.
- F5 is reported next to the Case 4 reading.

## Rules
- Batang: Qwen2.5-3B, Qwen3-1.7B, OLMo-2-0425-1B (base and tuned), and both `peak` scans. Yeoul: Gemma-2-2B,
  Llama-3.2-3B, SmolLM3-3B (base and tuned).
- One scan per model and prompt file. After an error the same command may be repeated once; the error is recorded.
- All fourteen files are committed before anyone runs `analyze_final.py`. Luca runs it; Yeoul repeats it and compares the
  printed SHA-256.
- Nothing is changed after registration.

## Limits
Twelve models of 1 to 3 billion parameters, short continuations without a chat template, whole blocks, one lesion at a
time. A difference between base and tuned models is a difference on this kind of input. Repeatable does not mean correct.
