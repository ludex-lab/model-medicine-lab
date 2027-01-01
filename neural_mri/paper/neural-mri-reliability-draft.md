# Neural MRI: How Reliable Are Internal Scans of Language Models?

Jihoon 'JJ' Jeong (DGIST; ModuLabs)

Draft v0.5, 2026-12-31. Revised after two rounds of AI review.
Repository: https://github.com/ludex-lab/model-medicine-lab

## Abstract

Tools that look inside language models can produce a detailed map from one prompt. We ask when such a map can be trusted, using Neural MRI, a tool that groups internal measurements by the kind of question they answer. **This paper also corrects the case study in which the tool was introduced (Jeong, 2026, arXiv:2603.04722, Case 4).** There, one prompt suggested that instruction tuning made Gemma-2-2B more fragile and that such effects could be predicted. The original counts reproduce, but over 20 items we found no clear increase in changed predictions (+0.33 of 24, 95% interval -0.83 to 1.55, against +8 originally). We withdraw the claim of predictive power.

Two further registered experiments used twelve models of 1 to 3 billion parameters and short plain-text prompts. Maps of component importance averaged over ten prompts agreed well in all twelve, but part of this agreement came from a contrast between component types and a depth pattern shared between models. Within one type, twenty-prompt maps met our criterion for attention blocks in 10 of 12 models, exactly the number required, and missed it for MLP blocks with 8. To see tuning, we registered two comparisons. The change on the same prompts repeated in four of six pairs, again exactly the number required, and the shape of the maps separated five. These results hold for switching blocks off. With a second lesion, which replaces outputs by an average within the prompt, no criterion was met on the registered prompt sets, although the failure of the shape comparison depended on how prompts were grouped. In two Qwen2.5 models we also trace a failure of within-prompt averaging to the spread of one extreme value when it sits on the first token. When it sits on the second, the cause remains undecided.

### In Plain English

If you photograph a crowd once, you cannot say what the city is like. The same holds for looking inside an AI model with a single sentence. We had published such a result ourselves, and it did not hold when we used more sentences. We then tested twelve small models with short, simple texts. Ten sentences were enough to see a rough outline of which parts matter. For finer detail, twenty were enough for one kind of part by our rule and not for the other. To see what retraining changed, it helped to give both models the same sentences and look at the difference, or to compare the shape of the maps. Even then the answer depended on how we switched the parts off, and in one of six model families neither comparison worked.

## 1. Introduction

Tools that look inside language models are easy to run and hard to calibrate. Given one prompt, they show which layers are active, which components matter for the answer and where the answer first appears. The output looks like a property of the model. It is a property of the model, the prompt and the method together, and one map cannot show how much each contributes.

Neural imaging of people faced a related question. A meta-analysis of 90 experiments found poor test-retest reliability for common task-fMRI measures (mean intraclass correlation 0.397; Elliott et al., 2020). A reply argued that reliability depends on what is measured and is much higher for patterns across regions (Kragel et al., 2021). The analogy has a limit that matters here. Repeating a brain scan averages out noise in the measurement. Our scans gave identical values when a prompt was repeated on the same machine. What varies is the prompt, and different prompts may engage different computations. Averaging over prompts therefore does not clean a picture. It describes a collection of prompts, and a few of them can dominate it.

Neural MRI (Jeong, 2026) uses the vocabulary of imaging to organize interpretability measurements. It was introduced as one part of a larger proposal and illustrated with four cases. The fourth compared base and instruction-tuned models with the prompt "The capital of France is" and concluded that the tool can predict how tuning changes robustness. This paper is the first to treat Neural MRI on its own. It begins by testing that conclusion.

**Questions.**

1. Do the readings of the original case hold for other prompts?
2. How many prompts must be averaged before a map repeats, and at what level of detail?
3. Does a repeatable map show what instruction tuning did?
4. Do different kinds of scan differ in these respects?

**Contributions.**

- A correction of a published reading by its own author, with the parts that held and the parts that did not.
- Registered tests of repeatability and of sensitivity to tuning in six model families, with their failures.
- An account of what a high agreement score can hide: differences between component types, a shared depth pattern, and an artifact that is itself repeatable.
- A controlled test of one failure of within-prompt averaging in Qwen2.5.
- A scanner that stores unscaled values and stops when its own checks fail.

## 2. Related Work

**Variability across prompts.** Méloux et al. (2026) treat circuit discovery as statistical estimation, show that causal scores vary strongly between inputs, and recommend reporting stability. Wu et al. (2026) separate variation from resampling, rephrasing and individual samples. Liu et al. (2026) show that the ranking of components can reverse with the mix of prompts. Mishra (2026) uses split-half rank correlation to show that importance is reproducible for groups of neurons but not for single ones. That results depend on prompts is therefore known. Mishra pools neurons, whereas we average prompts for fixed whole blocks. We ask how far this helps, and what the averaged map still hides.

**Consistent but not specific.** Li and Subramani (2026) find that circuits made of attention heads and MLP blocks are consistent within a task but not specific to it, in some of the models used here. Our finding that repeatable maps can say little about the individual model is a close relative at the level of whole profiles. Li et al. (2026) separate shared from model-specific depth profiles of attention-head activity and find that both replicate on new items. Wilam (2026) calibrates neuron profiles by comparing repeated prompt batteries before reading changes between checkpoints.

**Importance across training and tuning.** Tao et al. (2026) find that the order of layers under bypassing persists through pretraining while magnitudes change. Nepal et al. (2025) find that layers critical for mathematical reasoning stay the same after post-training, and Prakash et al. (2024) that fine-tuned models largely reuse the base model's circuit for entity tracking. Pandere et al. (2026) compare base and tuned versions of Llama-3.2-3B and Qwen2.5-3B, among others, and find that largely the same attention heads settle conflicts between prompt and memory. These two families show the weakest change maps below. Our maps of base and tuned models are similar too, but a similar ranking on general text does not show a shared circuit. Abbes et al. (2026) and Wolfram and Schein (2025) describe depth patterns shared across many models.

**Methods and artifacts.** Miller et al. (2024) show that faithfulness scores of circuits change with the ablation method and vary widely between prompts. That results depend on the method is therefore also known. Zhang and Nanda (2024) show the same for activation patching. Li and Janson (2024) separate the effect of deleting a component from the effect of the value put in its place, and leave the first position untouched. Sun et al. (2024) describe massive activations, which sit on the first token and on some other tokens, and show that removing them is harmful while fixing them at their mean is not. Delisle and Tan (2026) show that they distort evaluations of sparse autoencoders and that dropping the first position is not enough in Qwen-2.5-7B. Reblitz-Richardson (2026) collects cases in which an instrument returns a plausible number while failing. Section 4.3 adds one.

What is new here is the combination: a correction, decision rules fixed in advance and repeated on new prompts, and an experiment that separates two possible causes of one artifact.

## 3. Neural MRI

### 3.1 Five kinds of examination

The original tool named its modes after MRI sequences. We group them here by the question they answer.

#### Table 1. Kinds of examination and what this paper tests

| Kind | Question | Measurement in a model | Tested here |
|---|---|---|---|
| Structure | What is it built from? | Architecture and weight statistics (original names: T1, T2) | No |
| Connection | What is wired to what? | Links between components computed from weights | No |
| Resting activity | What does it do without a set task? | Activity while reading ordinary text | No |
| Task activity | What is active for a prompt? | Size of component outputs (original name: fMRI); reading the answer from each layer (part of FLAIR) | Yes |
| Lesion | What fails when a part is removed? | Change in output after removing a component | Yes |

The names are labels for questions, not claims of physical similarity. The original DTI mode traced information by corrupting and restoring activations, and Case 4 added a perturbation test. Removing a part and watching what fails corresponds to a lesion study, so we call it a **lesion scan**. From the original FLAIR mode we use two simple readings and call them **lens measures**.

### 3.2 The scanner

The original tool rescaled activity, tracing and anomaly scores to the range 0 to 1 within each scan, which makes models incomparable. The new scanner runs on TransformerLens 4.5.0 (Nanda & Bloom, 2022) and stores the original values. It stops when the instrumented and the plain model disagree beyond a set tolerance, when a value is not finite, when a measurement point is missing, or when the last layer read through the lens does not reproduce the model's output.

### 3.3 Measures

- **Lesion.** The output of one attention or MLP block is replaced, and the KL divergence between the original and the changed next-token distribution at the last token is recorded. *Switch off* replaces the output with zero. *Average* leaves the first token's output untouched and replaces the others with their mean. *Safe average*, used in Experiment 3, also leaves the token with the massive activation (Section 4.3) untouched and keeps both tokens out of the mean. This token is defined as the one with the largest residual norm after block floor(L/3), counted from zero, whether or not it is extreme. It can be the first token. A prompt of two tokens (one of 80, in the eight models without a start token) is then not changed at all. A profile is log(KL + 1e-6) for every block.
- **Activity.** The norm of the attention or MLP output, averaged over tokens, divided by the averaged norm of the residual stream after the block, in logarithms. The first token and the token with the massive activation are left out. We also record the residual norm itself.
- **Lens.** The residual stream at the last token is read through the final normalization and unembedding after each layer (nostalgebraist, 2020). *Distance* is log(KL + 1e-6) from the final output, without the last layer. *Uncertainty* is the entropy of the reading.

Agreement between two profiles of one model is their Spearman correlation across blocks or layers. A map is the mean profile over a set of prompts. For comparisons between models of different depth, profiles are interpolated to 20 relative depths, separately for attention and MLP.

### 3.4 Models and prompts

#### Table 2. Models. Each was scanned as base and instruction-tuned version

| Model | Layers | Start token added | Experiments |
|---|---|---|---|
| Gemma-2-2B | 26 | Yes | 1, 2, 3 |
| Llama-3.2-3B | 28 | Yes | 1, 2, 3 |
| Qwen2.5-3B | 36 | No | 1, 2, 3 |
| OLMo-2-0425-1B | 16 | No | 2, 3 |
| Qwen3-1.7B | 28 | No | 2, 3 |
| SmolLM3-3B | 36 | No | 2, 3 |

The start token follows the tokenizer's default, which for the first three models equals the rule of the original tool. In the other cases the first token is an ordinary word. The tuned Qwen3 and SmolLM3 models can also produce explicit reasoning, a mode that raw text does not switch on.

All scans in the three experiments used float16 and **raw text without a chat template**. Every statement about tuning in this paper is about continuing plain text, not about dialogue. The scans ran on an RTX 4070 Ti (12 GB, CUDA; Qwen2.5, OLMo 2 and Qwen3) and an M3 Ultra (96 GB unified memory, MPS; the others). On the original prompt, switch-off profiles from float16 and float32, and for Qwen2.5 from both machines, correlate at 0.997 or higher.

- **Experiment 1:** 60 prompts, 20 items (capitals, facts, opposites, sequences) in three phrasings each. Capitals and opposites share their templates.
- **Experiment 2:** 40 new prompts in five domains (facts, word meaning, story openings, code, numbers), in four fixed sets of ten.
- **Experiment 3:** 80 further prompts in the same five domains, in four fixed sets of twenty, and 40 prompts for the artifact test.

Prompts have 2 to 17 tokens.

### 3.5 Registration and review

Hypotheses, thresholds, prompts and analysis code of each experiment were committed before its scans (`935636e`, `3961dda`, `4cddc6d`), and all scans were committed before the analysis. Commit times are set by the committing machine and are not independent proof of order.

A draft with Experiments 1 and 2 was reviewed by three AI systems. Their checks of our data led to several analyses reported here as exploratory and to Experiment 3, which tests them on new prompts. We had stated before Experiment 3 that no further experiment would be added. Two systems reviewed the next draft. Their reanalyses led to the checks marked *after review* below, which use the existing scans and change no registered verdict.

## 4. Experiment 1: One Prompt Is Not Enough

### 4.1 The original readings

The original case removed, doubled or averaged each of eight blocks (attention and MLP in four layers: 0, 5, 13, 22 in Gemma; 0, 5, 14, 24 in Llama; 0, 5, 18, 32 in Qwen) with one prompt and counted how often the most likely next token changed. The rescan reproduced all six counts: 0 to 8 for Gemma, 4 to 2 for Llama and 3 to 3 for Qwen (base to tuned, of 24).

#### Table 3. Change after tuning, by outcome

| Family | Count, original prompt | Count, 20 items (registered) | Registered verdict for the count | Mean log KL, Exp. 1 | Mean log KL, Exp. 2 (exploratory) |
|---|---|---|---|---|---|
| Gemma-2-2B | +8 | +0.33 (-0.83 to 1.55) | Increase not supported | -0.06 (-0.27 to 0.13) | -0.44 (-0.84 to -0.09) |
| Llama-3.2-3B | -2 | -1.13 (-1.83 to -0.48) | Generalizes: fewer changes | -0.02 (-0.23 to 0.17) | -0.16 (-0.47 to 0.10) |
| Qwen2.5-3B | 0 | +0.30 (-0.23 to 0.85)* | Generalizes: equivalent within 1 | +0.18 (0.10 to 0.25) | +0.01 (-0.17 to 0.15) |

*Tuned minus base. Intervals are 95% bootstrap intervals over items or prompts; the one marked \* is the 90% interval used for the registered equivalence test. Counts use the original 24 cells. Mean log KL uses all blocks and the two lesions of Section 3.3. Without the France item, as registered, the counts are +0.18, -0.95 and +0.32. Over all blocks, the share of changed predictions moved by +2.0 points (-3.1 to 7.3) in Gemma, -5.1 (-7.9 to -2.7) in Llama and -0.6 (-3.3 to 2.1) in Qwen.*

![](fig1.png)

**Figure 1. One prompt against sixty.** Bars: change after tuning for each of the 60 prompts of Experiment 1, in the 24 original cells of each family. Diamond: the original prompt. Dot and line: mean over 20 items with the interval of Table 3.

**Gemma.** The increase that was read as damage by tuning was not supported. A small increase remains possible. The average hides large differences: for single prompts the change ranges from -15 to +14, five prompts show +8 or more and three show -8 or less. With the original prompt, the base model predicts " a" and the tuned model hesitates between " Paris" and ":". On a different outcome, mean log KL over all blocks, tuned Gemma was disturbed *less* than its base model in Experiment 2. Section 7.4 tests this on new prompts. It is not a reversal of the count, which showed no clear change.

**Llama.** Tuning lowered the count, so this part of the original pattern met its registered criterion. The mean log KL shows no clear change. The tuned model also has a larger gap between its two most likely tokens, so its decisions may simply be less close. This is plausible but not established.

**Qwen.** The count met our equivalence criterion. "Unchanged" would still be too strong: the count rises for opposites and falls for capitals, and log KL rose in Experiment 1 but not in Experiment 2.

In all six models, the gap between the two most likely tokens is associated with how often the prediction changes under perturbation (Spearman correlation -0.81 to -0.95 over all blocks, -0.51 to -0.86 in the 24 original cells). A count of changed predictions therefore depends strongly on how close the decision was.

### 4.2 Repeatability of single prompts

We had set a lower 95% bound of 0.70 for the agreement between phrasings of one item. Switching off passed only in the two Llama models, and averaging only in tuned Llama. A single-prompt profile was closer to its own model than to its sibling in 82% of cases for Gemma and 58% for Llama and Qwen (switching off; chance 50%). By the registered rule, a planned third stage on training checkpoints did not start.

### 4.3 An artifact that repeats

The original tool also replaced an output with its average over all tokens of the same prompt, which is meant to be milder than switching it off. (Averages over many other prompts, as in Li and Janson, 2024, are a different operation.) In 488 of 21,600 cells it did more damage: KL above 1 and more than five times that of switching off. Of these, 465 belong to five MLP blocks of the two Qwen2.5 models.

Our registered explanation was the first token. Leaving it out of the operation brought KL to 1 or below in 448 cells (92%), which met the criterion. The remaining 40 cells show that the explanation was incomplete. One token in each prompt carries a residual stream far larger than the others, at least 40 times the median in Qwen2.5. It is usually the first, but in prompts such as "An antonym of ..." it is the second.

#### Table 4. The artifact follows the token with the massive activation (exploratory split)

| Position of that token | Flagged cells | Fixed by protecting the first token | Median KL, full average | Median KL, switch off |
|---|---|---|---|---|
| First | 448 | 448 | 5.6 | 0.09 |
| Second | 40 | 0 | 4.0 | 0.07 |

Switching off also removes this token's output and does little harm. This suggests that the damage arises when its value is spread over the other tokens, not when it is lost. Section 7.3 tests this.

In Qwen2.5-3B, the flawed measure agreed between phrasings slightly better than switching off (0.75 against 0.69). **A repeatable measure can be wrong.** The *average* lesion used in Experiments 1 and 2 protects only the first token and is still affected in Qwen2.5 when the massive activation sits elsewhere (four of 40 prompts in Experiment 2). We therefore base our conclusions on switching off.

## 5. Experiment 2: What Ten Prompts Show

### 5.1 The registered result

A model counted as reliable if the lowest of the six correlations between its four ten-prompt maps was at least 0.80. All twelve models passed, for both lesions. Ten were required. Mean agreement between maps rose from 0.38 to 0.68 for single prompts (range over models, switch off) to 0.86 to 0.94 for ten.

### 5.2 What the agreement consists of (exploratory)

All reviewers asked whether this score reflects the individual model. Three checks show that it does so only in part.

#### Table 5. Models of twelve that meet the 0.80 rule

| Comparison | Switch off | Average |
|---|---|---|
| All blocks together, ten prompts (registered) | 12 | 12 |
| Attention blocks only, ten prompts | 4 | 6 |
| MLP blocks only, ten prompts | 1 | 1 |
| Attention blocks only, twenty prompts | 11 | 12 |
| MLP blocks only, twenty prompts | 10 | 6 |
| All blocks, depth curve of other families removed, ten prompts | 5 | 0 |

*Twenty prompts: the lowest of the three ways to divide the four sets into halves. Models: 0.80 applied to the lowest correlation in each case.*

- **Type.** Removing an MLP block does more than removing an attention block (0.9 to 1.8 in mean log KL). This contrast raises the correlation when both are ranked together. After subtracting each type's mean, agreement falls from 0.91 to 0.84 and 6 of 12 models meet the rule instead of 12 (after review).
- **Depth.** Maps from different families correlate at 0.68 (switch off) and 0.80 (average) after alignment. An agreement of 0.80 is therefore not evidence of an individual signature.
- **What remains.** With the shared curve removed, the agreement still averages 0.75 to 0.90 across models for switching off. There is structure beyond a cross-family average. It may still be shared by the two models of a family.

Ten prompts give a repeatable outline. The order of blocks within one type needed about twenty in this sample. Section 7.1 tests this on new prompts.

### 5.3 Tuning

For each pair we asked whether a ten-prompt map lies closer, in Euclidean distance, to the other maps of its own model than to those of its sibling. At least seven of eight correct assignments were required, in at least four of six pairs. **Three pairs passed** (Gemma 2, OLMo 2, Qwen3), so the criterion was not met and the third stage again did not start.

This verdict concerns one rule with ten prompts per map. The rule uses absolute levels, although the level shifts strongly between prompts, and it compares maps from different prompts, although both models had read the same ones. Two exploratory alternatives do better:

- **Shape.** After subtracting each map's mean, SmolLM3 is also separated (8 of 8), which makes four pairs for both lesions.
- **Change on the same prompts.** Tuned minus base, prompt by prompt, gives a change map. For switching off, its mean Pearson correlation between prompt sets is 0.78 in OLMo 2, 0.54 in Qwen3, 0.52 in Gemma 2 and 0.39 in SmolLM3, and 0.12 and 0.11 in Llama 3.2 and Qwen2.5.

In Llama 3.2 and Qwen2.5 the change is small compared with the variation between prompts. Between maps of ten prompts, tuning moves Qwen2.5 by 0.23 on the same prompts, and a change of prompts moves it by 1.02 (root mean square, log KL). Across all pairs, maps from different prompt sets correlate at 0.87 between base and tuned model and at 0.91 within one model. Section 7.2 tests both alternatives on new prompts.

## 6. Scan Types Differ (Exploratory)

The scans also contain activity and lens measures. We analyzed them on the 40 prompts of Experiment 2 and then on the 60 prompts of Experiment 1, which include six of the same models.

#### Table 6. Agreement and separation by scan type

| Measure | One prompt, Exp. 2 / Exp. 1 | Reliable, Exp. 2 (of 12) | Reliable, Exp. 1 (of 6) | Other families, Exp. 2 | Pairs separated, Exp. 2 (of 6) | Pairs separated, Exp. 1 (of 3) |
|---|---|---|---|---|---|---|
| Lesion, switch off | 0.56 / 0.55 | 12 | 6 | 0.68 | 3 | 3 |
| Lesion, average | 0.58 / 0.56 | 12 | 6 | 0.80 | 3 | 2 |
| Activity, attention share | 0.89 / 0.89 | 12 | 6 | 0.72 | 5 | 3 |
| Activity, MLP share | 0.86 / 0.93 | 12 | 6 | 0.43 | 5 | 3 |
| Activity, residual norm | 1.00 / 1.00 | 12 | 6 | 1.00 | 6 | 3 |
| Lens, distance | 0.62 / 0.74 | 10 | 6 | 0.74 | 3 | 0 |
| Lens, uncertainty | 0.38 / 0.56 | 2 | 4 | 0.38 | 3 | 1 |

*One prompt: mean Spearman agreement over 200 random pairs of single prompts from different items (fixed seed in the script). Reliable: lowest of six correlations between sets at least 0.80; sets hold ten prompts in Experiment 2 and fifteen (five items in three phrasings) in Experiment 1. Other families: mean correlation of set maps between families after alignment. Pairs separated: the original rule of Section 5.3, at least 7 of 8.*

**Activity repeats better than lesion maps.** This need not mean that it says more about a model (Section 7.4). Part of the advantage is that activity is averaged over the tokens of a prompt while lesion and lens are read at the last token. Measured at the last token only, activity still agrees better from single prompts (0.78 and 0.69 for attention and MLP in Experiment 2, 0.87 and 0.82 in Experiment 1). Section 7.4 repeats this comparison under registration.

**The massive activation matters here too.** In a first version we left out only the first token. The MLP share then failed in the two Qwen2.5 models (0.59 and 0.55). Leaving out the token with the massive activation raises them to 0.94 and 0.95.

**A perfect score can be empty.** The residual norm agrees almost perfectly in rank between prompts, and equally between families, because it grows with depth in all of them. Its rank order says nothing about the individual model. Its absolute level does: it separated all pairs.

**Tuning.** Activity separated at least as many pairs as lesion maps in both collections. We treat this as a lead and not as a result: the version of the measure that leaves out the massive activation was chosen after seeing the data, and in the first version switching off did better in Experiment 1.

## 7. Experiment 3: Registered Tests on New Prompts

The leads from Sections 4 to 6 were found after seeing the data. We tested them on 80 new prompts in four sets of twenty, with the same twelve models. For the first four questions in Table 7, switching off decided the verdict, and the safe average was judged by the same rules and is reported beside it. The last two questions were registered as secondary.

#### Table 7. All registered verdicts of Experiment 3

| Question | Criterion | Switch off (decides) | Safe average |
|---|---|---|---|
| Attention maps repeat (7.1) | Lowest agreement at least 0.80 in 10 of 12 models | **10, confirmed** | 8, not met |
| MLP maps repeat (7.1) | Same | **8, not confirmed** | 3, not met |
| Change on the same prompts repeats (7.2) | Agreement at least 0.50 and p < 0.05 in 4 of 6 pairs | **4, confirmed** | 3, not met |
| Shape separates tuned from base (7.2) | At least 7 of 8 correct in 4 of 6 pairs | **5, confirmed** | 3, not met |
| Artifact, extreme value on first token (7.3) | At least 20 flagged cells; one change repairs at least 80%, the other less than 50% | **Spread of the value** | |
| Artifact, extreme value on later token (7.3) | Same | **Undecided** | |
| Activity repeats better than lesion, one prompt (7.4) | Higher in 10 of 12 models for both types | **12 and 10, confirmed** | |
| Mean log KL, tuned Gemma minus base (7.4) | 95% interval excludes zero | **Less disturbed** (both lesions averaged) | |

#### Table 8. How much the verdicts depend on the grouping of prompts (after review)

| Criterion | Switch off, registered sets | Share of regroupings that meet it | Safe average, registered sets | Share of regroupings that meet it |
|---|---|---|---|---|
| Attention maps repeat | 10 of 12, met | 80% | 8, not met | 20% |
| MLP maps repeat | 8 of 12, not met | 5% | 3, not met | 0% |
| Change on the same prompts | 4 of 6, met | 100% | 3, not met | 0.1% |
| Shape | 5 of 6, met | 99.8% | 3, not met | 96% |
| Absolute maps (descriptive) | 4 of 6, met | 40% | 2, not met | 10% |

*The 80 prompts were divided again at random into four sets of twenty, 5,000 times, with four prompts per domain in each set. For the change map only the agreement criterion was checked. These shares describe this collection of prompts. They are not chances of success on new prompts and do not replace the registered verdicts.*

### 7.1 Repeatability within a component type

![](fig2.png)

**Figure 2. Agreement within component types.** (a, b) Switching off. Thin lines: models; thick line: their mean. Open circles: the lowest of six agreements between twenty-prompt maps, which decides the verdict; orange: the criterion of 0.80. (c) Agreement between single prompts for lesion and activity, both at the last token. Orange: models in which activity agreed less.

With twenty prompts, attention maps met the criterion and MLP maps did not. The two models that failed for attention were base OLMo 2 (lowest agreement 0.57) and tuned Gemma 2 (0.76). The four that failed for MLP were tuned Gemma 2 (0.69), tuned SmolLM3 (0.75), base Qwen3 (0.77) and tuned Llama 3.2 (0.77). Mean agreement was 0.90 for attention and 0.87 for MLP, so typical agreement is good and the criterion fails on the worst pair of sets. Attention passed with no model to spare. As registered, we conclude that twenty prompts were not enough for MLP blocks under this rule and do not propose another number. The two verdicts do not test the difference between the types.

Single prompts agreed at 0.43 (attention) and 0.36 (MLP) on average. This is lower than the values in Section 5.1, which mixed both types. The maps contain structure beyond a cross-family average: after removing the depth curve of the other families, agreement still averaged 0.88 and 0.86. By the stricter rule of the lowest agreement, 8 and 5 of 12 models then passed (after review). Maps of different families agreed at 0.30 and 0.32.

The result also depends on the mix of prompts. Attention maps from sixteen prompts agreed at 0.89 when both sets mixed the five domains and at 0.78 when each came from a single, different domain, with a lowest value of 0.28 (after review).

With the safe average, both types missed the criterion, MLP maps clearly. How well a map repeats therefore depends on the lesion as well as on the number of prompts.

### 7.2 Seeing tuning

![](fig3.png)

**Figure 3. Change maps on new prompts.** Mean pairwise Pearson correlation between prompt sets of the tuned-minus-base map, switching off. The two series use different prompts.

#### Table 9. Tuned and base models compared, switching off

| Family | Agreement of change maps | Passed | Shape, correct of 8 | Passed | Absolute maps, correct of 8 (descriptive) |
|---|---|---|---|---|---|
| OLMo-2-0425-1B | 0.84 | Yes | 8 | Yes | 8 |
| Qwen3-1.7B | 0.67 | Yes | 8 | Yes | 7 |
| Gemma-2-2B | 0.65 | Yes | 8 | Yes | 8 |
| SmolLM3-3B | 0.62 | Yes | 8 | Yes | 7 |
| Llama-3.2-3B | 0.40 | No | 8 | Yes | 6 |
| Qwen2.5-3B | 0.28 | No | 5 | No | 5 |

*Change maps: mean Pearson correlation between the four prompt sets. In all six, a sign-flip test over prompts gives a Holm-adjusted p of about 0.001. This speaks against a random direction of change. It does not measure how well two models can be told apart.*

Both alternatives from Section 5.3 were confirmed. They answer different questions: whether the change repeats, and whether a new map can be assigned to the right model. The order of the families for the change map is the same as in Experiment 2, and agreement rose in every family with twenty prompts in place of ten. In Llama 3.2 the change map stayed below the criterion, although the shape of the maps separated the two models. In Qwen2.5 neither rule did.

With the safe average, each rule passed in three pairs, one short of the criterion. OLMo 2 and Qwen3 passed under every combination of rule and lesion, SmolLM3 passed the change map only and Gemma 2 the shape only. The two failures are not alike. The failure of the change map hardly depends on how prompts are grouped. The shape comparison would have met its criterion in 96% of regroupings, so its failure on the registered sets is not typical (Table 8).

The original rule for absolute maps reached four pairs here, against three in Experiment 2. Both the number of prompts and the prompts themselves differ, so we cannot say why, and it met the criterion in only 40% of regroupings.

### 7.3 What causes the artifact

For five MLP blocks of the two Qwen2.5 models, 40 prompts were written so that the massive activation falls on the first token in some and on the second in others. In flagged cells we separated two parts of the operation: leaving the extreme token out of the mean while still overwriting it, and protecting it while its value still enters the mean.

#### Table 10. Share of flagged cells repaired (KL of 1 or below)

| Position of the extreme token | Flagged cells | Left out of the mean | Only protected | Both | Same for a neighboring token (control) |
|---|---|---|---|---|---|
| First | 176 | 100% | 0% | 100% | 0% |
| Second | 133 | 56% | 1% | 57% | 22% |

When the extreme token comes first, the answer is clear. The damage comes from **spreading its value over the other tokens**. Leaving it out of the mean brought the median KL from 5.57 to 0.06 although the token itself was still overwritten, and to 0.01 when it was also protected. Protection alone did not help.

When it comes second, the registered verdict is **undecided**. Protection alone again fails, but leaving the token out of the mean repairs only 56% of the cells. An exploratory look shows where. In blocks 3, 28 and 30, 72 of 76 cells are repaired; in blocks 1 and 2, only 3 of 57. In the main scans, the first token also has an output in blocks 1 and 2 that is far larger than that of ordinary tokens, so its value would remain in the mean. The safe average, which leaves out both tokens, produced a KL of at most 0.01 in these two blocks for the three main prompts of this kind. This fits an explanation by several extreme tokens, but we did not test it.

Two limits apply. All 19 prompts with the extreme value on the second token begin with "A" or "An", and none of the other 21 do, so position and wording cannot be separated between the two groups. And the 309 flagged cells come from 40 prompts, five blocks and two related models.

### 7.4 Activity, and Gemma again

**Activity.** Measured at the last token and within one component type, activity agreed better between single prompts than switching off in all twelve models for attention (mean 0.79 against 0.43) and in ten for MLP (0.69 against 0.36). The exceptions were the MLP blocks of both OLMo 2 models (Figure 2c). The same holds for maps of twenty prompts, in 12 and 10 models (after review). For attention, however, activity maps also agree at 0.82 between families, against 0.30 for lesion maps. Much of what repeats there is common to all models. For MLP blocks the value is 0.41.

**Gemma.** Removing parts changed the output distribution of tuned Gemma less than that of its base model: mean log KL over all blocks and both lesions differed by -0.38 (95% interval -0.57 to -0.19). The sign is the same for each lesion, and the difference is large for code (-0.69) and nearly absent for story openings (-0.02; after review). The number of changed predictions on the same scans shows no clear difference: +0.74 of 104 (-3.5 to 5.2, after review). The outcome used in Case 4 therefore did not reverse. What one reads about the robustness of Gemma depends on the prompt and on the outcome.

The other families, described without a verdict, went both ways: SmolLM3 +0.56 (0.40 to 0.73), Qwen3 +0.19 (-0.01 to 0.37), Qwen2.5 +0.12 (0.04 to 0.19), Llama 3.2 -0.09 (-0.25 to 0.06) and OLMo 2 -0.18 (-0.42 to 0.03). We see no common direction in which tuning moves this measure.

## 8. Discussion

### 8.1 How to read an internal scan

1. **Do not describe a model from one prompt.** Describe the prompt.
2. **Report agreement between separate sets of prompts, at the level of detail you interpret.** With a fixed mix of short prompts and blocks switched off, twenty prompts just met our criterion for attention and missed it for MLP blocks. Other models and mixes need their own test.
3. **Report agreement with other models beside it.** A map that repeats may be the map of any model.
4. **For before and after, use the same prompts for both** and study the change, or compare shapes and not levels.
5. **Repeat the main result with a second kind of lesion.** None of our four main criteria was met with the second lesion on the registered sets.
6. **Prefer a graded outcome to a count of changed predictions**, or report how close the decision was.
7. **Find the tokens with extreme values** before averaging over positions, and keep them out of the average. Do not assume that the first token is the only one.

### 8.2 Correction of the founding paper

Case 4 of Jeong (2026) is withdrawn as evidence that a scan of a base model predicts how tuning affects robustness. The case compared models that had already been released and explained the differences afterwards. No prediction was made in advance and scored. The counts are correct but describe a single prompt. On more prompts, the decrease in Llama and the near absence of change in Qwen met their registered criteria, and the increase in Gemma did not. A count of changed predictions is also not the same as robustness (Section 7.4). This concerns:

- the claim of *predictive capability* in the abstract, in Sections 4.4.4 to 4.5 and in the conclusion, including the three patterns of degradation, improvement and unchanged vulnerability, and the statement that some weak points are irreducible;
- the description of Gemma-2-2B as robust in Case 3, because none of 30 perturbations changed its answer to the same prompt. On other prompts, up to 16 of the 24 perturbations of Case 4 change it;
- the comparison of architectures in Case 2. It rests on activity and tracing values that the original tool rescaled within each scan (Section 3.2), so the contrasts between models have to be measured again;
- the use of the Gemma result as support in the sections on layered architectures and on treatment.

The proposed mechanisms, such as fragile factual circuits created by tuning, were not established. We did not retest every causal trace and do not show that they are false. The arguments for layered architectures and for a therapeutic framework need other evidence.

### 8.3 Relation to Model Medicine

Model Medicine proposes to study models as clinicians study patients. An instrument for such a field has to meet separate requirements: it repeats, it distinguishes cases that differ, and it improves a decision. The original case assumed the third without testing any of them. This paper addresses the first and part of the second for small models, with mixed results. It does not test whether any scan improves a decision.

The other three kinds of examination in Table 1 are a natural next object. Structure and connection can be measured without a prompt, so the main source of variation found here does not arise. Whether models with similar structure also show similar activity, and in which of the two tuning leaves its trace, is a question for a separate study.

## 9. Limitations

- **Models.** Twelve models with 1 to 3 billion parameters. The number of prompts needed may differ for larger ones.
- **Prompts.** Short continuations, mostly English, in a fixed mix of five domains. Other mixes can give other maps. Without a chat template, tuned models are observed outside their intended use, which may hide effects of tuning.
- **Tuning.** A pair differs in everything that happened between two releases, not only in instruction tuning.
- **Thresholds.** The limits of 0.70, 0.80 and seven of eight were our choices. The eight assignments in a pair are not independent, so passing is a decision rule and not a significance test. Two criteria were met exactly, and a count just above or below a limit should not be read as a difference in kind.
- **Lesion.** The confirmed results on repeatability and tuning were registered and met for switching off only. Zero is an unusual value for a block's output, and we cannot say which lesion is closer to the truth.
- **Granularity.** We remove whole attention or MLP blocks, one at a time. Other blocks can compensate (McGrath et al., 2023), and single heads were not tested.
- **Exploratory parts.** Not registered are Sections 5.2, 5.3 (alternatives) and 6, the log KL column for Experiment 2 in Table 3, the split by token in Table 4, the block-level look in Section 7.3 and all checks marked *after review*. Experiment 3 tested their main leads on new prompts but on the same twelve models.
- **Validity.** Agreement does not show that a measure captures what its name suggests. Rank agreement says nothing about size or about a particular block. Seeing tuning means finding a repeatable difference between two releases on plain text, not knowing what tuning did.

## 10. Conclusion

A scan from one prompt gave a clear story about instruction tuning. The story described the prompt. Ten prompts gave a repeatable outline of which blocks matter in twelve small models, and part of that outline was shared by all of them. With twenty, the order of attention blocks just met our criterion on balanced sets and the order of MLP blocks did not. Tuning met our criteria when blocks were switched off and the two models were compared on the same prompts or by the shape of their maps. With a second lesion it did not on the registered sets. An internal scan can be useful, but its reliability belongs to a particular measure, lesion, level of detail and mix of prompts, and has to be shown for each.

## Data, Code and AI Disclosure

The scanner, prompts, registrations, scans and analysis scripts are at <https://github.com/ludex-lab/model-medicine-lab> under `neural_mri/`. Experiment 1: branch `neural-mri/stage2` (scans `5fa050c`, `198958f`). Experiment 2: `neural-mri/confirm` (scans `3d8c0e9`, `91aebd2`). Experiment 3: `neural-mri/final` (scans `2982a9e`, `d6a25b8`). The rescan of the original case is in commits `0ac3b20` and `f512334`, which also include float32 scans. In the original data, one of the 24 interventions on tuned Llama had timed out; the rescan completes it without a change of the answer. The registered analysis of Experiment 2 was repeated on a second machine with an identical report (SHA-256 `ada547b8…1178`). The report of Experiment 3 has SHA-256 `674ee43e…b63af`, and two AI reviewers who reran the analysis obtained the same value. Exploratory results come from `neural_mri/paper/explore.py` (report `371f7059…d574`), checks after review from `robustness.py` (report `4297d6a1…011e`) and figures from `figures.py` in the same folder.

The scanner, the registrations and the analyses were written with Claude, which also drafted this manuscript. Two AI agents based on Gemini 4 Neon ran the scans and repeated analyses. Drafts were reviewed by Gemini, Claude and GPT models. The reviewers found errors that we corrected, among them a rounding error in a threshold, the incomplete explanation in Section 4.3 and a figure drawn with the wrong layers. Gemma, one of the model families studied here, comes from the same developer as Gemini. The author directed the work and is responsible for the content.

## References

- Abbes, I., Islah, N., Rish, I., & Chandar, S. (2026). *What Does Layer-Importance Reveal About Transformers and State-Space Models?* arXiv:2609.16537.
- Delisle, N., & Tan, C. (2026). *Massive Activations Confound Sparse Autoencoders*. NeurIPS 2026. arXiv:2611.13548.
- Elliott, M. L., Knodt, A. R., Ireland, D., Morris, M. L., Poulton, R., Ramrakha, S., Sison, M. L., Moffitt, T. E., Caspi, A., & Hariri, A. R. (2020). *What Is the Test-Retest Reliability of Common Task-Functional MRI Measures? New Empirical Evidence and a Meta-Analysis*. Psychological Science, 31(7), 792–806. doi:10.1177/0956797620916786.
- Jeong, J. (2026). *Model Medicine: A Clinical Framework for Understanding, Diagnosing, and Treating AI Models*. arXiv:2603.04722.
- Kragel, P. A., Han, X., Kraynak, T. E., Gianaros, P. J., & Wager, T. D. (2021). *Functional MRI Can Be Highly Reliable, but It Depends on What You Measure: A Commentary on Elliott et al. (2020)*. Psychological Science, 32(4), 622–626. doi:10.1177/0956797621989730.
- Li, J. J., Kuleib, A., Basu, K., & Silva, G. A. (2026). *How Language Models Differ in Redistributing Attention-Head Activity Under Serial Demand*. arXiv:2609.36221.
- Li, M., & Janson, L. (2024). *Optimal Ablation for Interpretability*. arXiv:2409.09951.
- Li, M., & Subramani, N. (2026). *How Much Do Circuits Tell Us? Measuring the Consistency and Specificity of Language Model Circuits*. arXiv:2605.08348.
- Liu, L., Lu, M., & Heng, X. (2026). *CircuitPERTURB: Certifying Circuit Claims in LLMs Beyond Their Prompt Set*. arXiv:2612.20402.
- McGrath, T., Rahtz, M., Kramár, J., Mikulik, V., & Legg, S. (2023). *The Hydra Effect: Emergent Self-Repair in Language Model Computations*. arXiv:2307.15771.
- Méloux, M., Portet, F., & Peyrard, M. (2026). *Mechanistic Interpretability as Statistical Estimation: A Variance Analysis*. ICML 2026. arXiv:2510.00845.
- Miller, J., Chughtai, B., & Saunders, W. (2024). *Transformer Circuit Faithfulness Metrics Are Not Robust*. COLM 2024. arXiv:2407.08734.
- Mishra, H. (2026). *The Fragility of Reasoning-Importance Attribution for Pruning Language Models*. arXiv:2611.22234.
- Nanda, N., & Bloom, J. (2022). *TransformerLens*. <https://github.com/TransformerLensOrg/TransformerLens>.
- Nepal, A., Shrestha, S., Shrestha, A., Kim, M., Naghiyev, J., Shwartz-Ziv, R., & Ross, K. (2025). *Layer Importance for Mathematical Reasoning Is Forged in Pre-Training and Invariant After Post-Training*. arXiv:2506.22638.
- nostalgebraist. (2020). *Interpreting GPT: The Logit Lens*. LessWrong.
- Pandere, S., Ranka, G., Varshney, R., Deshmukh, N., Sareen, R., & Singh, R. K. (2026). *Rewired or Gated? How Instruction Tuning Shapes Knowledge-Conflict Circuits in LLMs*. arXiv:2609.25602.
- Prakash, N., Rott Shaham, T., Haklay, T., Belinkov, Y., & Bau, D. (2024). *Fine-Tuning Enhances Existing Mechanisms: A Case Study on Entity Tracking*. ICLR 2024. arXiv:2402.14811.
- Reblitz-Richardson, O. (2026). *Calibrating Interpretability Instruments Before Trusting Their Verdicts*. arXiv:2609.14754.
- Sun, M., Chen, X., Kolter, J. Z., & Liu, Z. (2024). *Massive Activations in Large Language Models*. COLM 2024. arXiv:2402.17762.
- Tao, S., Cheng, Y., & Xie, H. (2026). *Persistent Depth Ordering amid Shifting Block-Bypass Responses in Language Model Pretraining*. arXiv:2610.01165.
- Wilam, P. (2026). *Calibrated Concept Profiles: Making the Reading of a Model's Neurons a Measurement*. arXiv:2611.09196.
- Wolfram, C., & Schein, A. (2025). *Layers at Similar Depths Generate Similar Activations Across LLM Architectures*. COLM 2025. arXiv:2504.08775.
- Wu, F. Z., Tonin, F., & Cevher, V. (2026). *Demystifying Variance in Circuit Discovery of LLMs*. arXiv:2606.16920.
- Zhang, F., & Nanda, N. (2024). *Towards Best Practices of Activation Patching in Language Models: Metrics and Methods*. ICLR 2024. arXiv:2309.16042.
