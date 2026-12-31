# Neural MRI: How Reliable Are Internal Scans of Language Models?

Jihoon 'JJ' Jeong (DGIST; ModuLabs)

Draft v0.1, 2026-12-31. Not yet reviewed.
Repository: https://github.com/ludex-lab/model-medicine-lab

## Abstract

Interpretability tools can produce a picture of the inside of a language model from a single prompt. We ask how far such a picture can be trusted. Neural MRI is a tool that arranges these measurements like the examinations of a radiology department. In its first case study, one prompt suggested that instruction tuning made Gemma-2-2B more fragile, made Llama-3.2-3B less fragile and left Qwen2.5-3B unchanged. We rebuilt the scanner, reproduced every count, and then tested the readings on 60 prompts under a registered plan. The Gemma reading did not hold: the original prompt gives 8 more changed predictions out of 24, the average over 20 items gives 0.33 more (95% interval -0.83 to 1.55). The Llama reading held for the count but not for a measure that does not depend on near ties. One common way of removing a component also produced apparent damage that came mostly from the first token.

In a second registered experiment with twelve models and 40 new prompts, a map of component importance averaged over ten prompts agreed with a map from ten other prompts in all twelve models (lowest correlation 0.82). The same averaged maps separated a base model from its tuned version in only three of six pairs, short of the four we had required. An exploratory comparison of scan types, repeated on both prompt collections, shows that they need different amounts of averaging: activity measures agree at about 0.85 from single prompts, importance maps at about 0.56, and one uncertainty measure stays below 0.8 in most models even after ten. No scan type was consistently best at seeing tuning. A reproducible scan is a starting point for diagnosis. It is not a diagnosis.

### In Plain English

Doctors do not judge a brain from one blurry image. They know how much an image changes from one scan to the next, and they average several acquisitions when a single one is too noisy. We checked whether the same care is needed when looking inside AI models. It is. A striking result that we had published from one sentence disappeared when we used sixty. Averaging about ten sentences gave stable pictures of twelve small models. Even a stable picture, however, often could not tell a model from its retrained version.

## 1. Introduction

Tools that look inside language models are easy to run and hard to calibrate. Given one prompt, they show which layers are active, which components matter for the answer and where the answer first appears. The output looks like a property of the model. It is a property of the model, the prompt and the method together, and one picture cannot show how much each contributes.

Medical imaging has the same problem and has developed habits for it. A sequence is tested for repeatability before anyone reads disease from it. Repeated acquisitions are averaged to raise signal over noise. The lesson has sometimes come late: a meta-analysis of 90 experiments found poor test-retest reliability for common task-fMRI measures (mean intraclass correlation 0.397; Elliott et al., 2020).

Neural MRI (Jeong, 2026) borrows the vocabulary of imaging to organize interpretability measurements. It was introduced as one part of a larger proposal and illustrated with four cases, all using the prompt "The capital of France is". The fourth case compared base and instruction-tuned models and concluded that the tool can predict how tuning changes robustness. This paper is the first to treat Neural MRI on its own, and it begins by testing that conclusion.

**Questions.**

1. Do the readings of the original case hold for other prompts?
2. How many prompts must be averaged before a scan repeats?
3. Does a repeatable scan show what instruction tuning did?
4. Do different kinds of scan differ in these respects?

Questions 1 to 3 were answered under two registered plans. Question 4 is exploratory.

**Contributions.**

- A correction of a published reading by its own authors, with the reason it failed.
- A registered confirmation, in twelve models from six families, that averaging over ten prompts makes component-importance maps repeatable, together with a registered negative result: these maps did not meet our criterion for detecting tuning.
- A side-by-side comparison of the reliability of seven internal measures on the same models and prompts.
- A scanner that stores unscaled values and stops when its own checks fail.

## 2. Related Work

**Variability of circuit findings.** Méloux et al. (2026) treat circuit discovery as statistical estimation. They show that the causal score of a component varies strongly between inputs and recommend reporting stability. Wu et al. (2026) separate variation from resampling, rephrasing and individual samples, and find that different templates activate different circuits. Li and Subramani (2026) find that circuits made of attention heads and MLP blocks are consistent within a task but not specific to it. Liu et al. (2026) show that the ranking of components can reverse when the mix of prompts changes. That results depend on prompts is therefore known. We measure how much averaging removes this dependence for whole-model maps, and what the averaged map still fails to show.

**Method and artifact.** Zhang and Nanda (2024) show that metrics and corruption methods change the outcome of activation patching. Sun et al. (2024) describe massive activations, very large values that often sit on the first token. Delisle and Tan (2026) show that they distort evaluations of sparse autoencoders. Reblitz-Richardson (2026) collects six ways in which an interpretability instrument returns a plausible number while failing, and argues for calibration first. Our artifact in Section 4.2 is a further example.

**Importance across depth, training and tuning.** Tao et al. (2026) follow the effect of bypassing each layer through pretraining and find that the order of layers persists while magnitudes change. Nepal et al. (2025) find that the layers critical for mathematical reasoning stay the same after several kinds of post-training. Abbes et al. (2026) compare layer importance across sizes from 0.6B to 70B. Wolfram and Schein (2025) find similar activation geometry at corresponding depths of 24 models. The similarity between base and tuned models that we report in Section 5.3 agrees with this work and is not a new finding.

## 3. Neural MRI

### 3.1 Five kinds of examination

The original tool named its modes after MRI sequences. For the present purpose it is clearer to group them by the question they answer.

#### Table 1. Kinds of examination and what this paper tests

| Kind | Question | Measurement in a model | Tested here |
|---|---|---|---|
| Structure | What is it built from? | Architecture and weight statistics (T1, T2) | No |
| Connection | What is wired to what? | Links between components computed from weights | No |
| Resting activity | What does it do without a set task? | Activity while reading ordinary text | No |
| Task activity | What changes with a prompt? | Size of component outputs (fMRI); reading the answer from each layer (part of FLAIR) | Yes |
| Lesion | What fails when a part is removed? | Change in output after removing a component | Yes |

Two names need care. The original DTI mode traced information by corrupting and restoring activations, and Case 4 added a perturbation test. Removing a part and watching what fails corresponds to a lesion study, not to tractography, so we call it a **lesion scan**. The original FLAIR mode combined several anomaly signals. We use only two simple measures from it and call them **lens measures**.

This paper covers two of the five kinds. The other three do not depend on a task prompt in the same way and need separate validation.

### 3.2 The scanner

The original tool rescaled activity, tracing and anomaly scores to the range 0 to 1 within each scan, which makes scans of different models incomparable. It also relied on a library class that newer versions have removed. The new scanner runs without a graphical interface on TransformerLens 4.5.0 (Nanda & Bloom, 2022) and stores the original values. It stops when

- the instrumented model and the plain model give different outputs beyond a set tolerance,
- any value is not finite,
- a required measurement point is missing, or
- the last layer read through the lens does not reproduce the model's output.

### 3.3 Measures

All measures are taken at the last token of the prompt, except activity, which is averaged over all tokens but the first.

- **Lesion.** The output of one attention or MLP block is replaced, and the KL divergence between the original and the changed next-token distribution is recorded. *Switch off* replaces the output with zero. *Average* leaves the first token's output untouched and replaces every other output with the mean over those other tokens. A profile is log(KL + 1e-6) for every component.
- **Activity.** The norm of the attention or MLP output divided by the norm of the residual stream after the block, in logarithms. We also record the residual norm itself.
- **Lens.** The residual stream after each layer is read through the final normalization and unembedding (nostalgebraist, 2020). *Distance* is the KL divergence from the final output, *uncertainty* the entropy of the reading.

Agreement between two profiles of one model is their Spearman correlation across components or layers.

### 3.4 Models and prompts

#### Table 2. Models, each as base and instruction-tuned version

| Family | Models | Used in |
|---|---|---|
| Gemma 2 | Gemma-2-2B | Experiments 1 and 2 |
| Llama 3.2 | Llama-3.2-3B | Experiments 1 and 2 |
| Qwen2.5 | Qwen2.5-3B | Experiments 1 and 2 |
| OLMo 2 | OLMo-2-0425-1B | Experiment 2 |
| Qwen3 | Qwen3-1.7B | Experiment 2 |
| SmolLM3 | SmolLM3-3B | Experiment 2 |

All scans used float16 and raw text without a chat template. Start tokens followed the original tool in Experiment 1 and each tokenizer's default in Experiment 2. The scans ran on two machines, an RTX 4070 Ti with 12 GB and an M3 Ultra. Experiment 1 used 60 prompts: 20 items (capitals, facts, opposites, sequences) in three phrasings each. Experiment 2 used 40 new prompts in five domains (facts, word meaning, story openings, code, numbers), divided in advance into four sets of ten with two prompts per domain.

### 3.5 Registration

Hypotheses, thresholds, prompts and analysis code were committed before the scans of each experiment (`935636e` and `3961dda`), and all scans were committed before the analysis. Experiment 2 was designed after an exploratory look at Experiment 1, which is why it uses new prompts and adds six new models. Commit times are set by the committing machine and are not independent proof of order.

## 4. Experiment 1: One Prompt Is Not Enough

### 4.1 The original readings

The original case removed, doubled or averaged each of eight components with one prompt and counted how often the most likely next token changed. The rescan reproduced all six counts: 0 to 8 for Gemma, 4 to 2 for Llama and 3 to 3 for Qwen (base to tuned, of 24). The measurement was correct. The question is what it represents.

#### Table 3. Change in the number of changed predictions after tuning (of 24)

| Family | Original prompt | 20 items, mean | Interval | Registered verdict |
|---|---|---|---|---|
| Gemma-2-2B | +8 | +0.33 | -0.83 to 1.55 (95%) | Not supported (Holm p = 0.31) |
| Llama-3.2-3B | -2 | -1.13 | -1.83 to -0.48 (95%) | Generalizes (Holm p = 0.003) |
| Qwen2.5-3B | 0 | +0.30 | -0.23 to 0.85 (90%) | Generalizes (within 1 cell) |

![Figure 1](fig1.png)

**Figure 1.** Change after instruction tuning in the original test. For Gemma, the original prompt lies at the edge of what other items show.

The Gemma result was the most prominent of the three, and it was read as damage caused by tuning. Across items the change is positive for some and negative for others. With "The capital of France is", the tuned model hesitates between " Paris" and ":", so small disturbances flip its answer. This describes one prompt.

The other two readings also need qualification. In Llama, tuning lowered the count, but the mean log KL over the two lesion measures of Section 3.3 did not change (-0.02, 95% interval -0.23 to 0.17). Under our registered rule this means that the decisions became less close, not that the model became harder to disturb. In Qwen, the count did not change, but mean log KL rose by 0.18 (0.10 to 0.25). "Unchanged" is true of the count only.

The reason is general. In all six models, the gap between the two most likely tokens predicts how often the prediction changes under perturbation (Spearman correlation -0.81 to -0.95). Counting changed predictions mostly measures how close the decision was.

### 4.2 An artifact that repeats

Replacing a component's output with its average over all tokens is a common choice. In 488 of 21,600 cells this gave a KL above 1 and more than five times that of switching the component off, although averaging is meant to be the milder intervention. Leaving the first token untouched brought KL to 1 or below in 448 of them (92%). Of all flagged cells, 465 belong to five MLP blocks of the two Qwen2.5 models. In the scans that prompted this test, the first token's output in four such blocks was about 36 to 730 times larger than that of the other tokens. Averaging spreads this value over the whole prompt. The apparent damage comes from the replacement, not from the loss of the component.

In Qwen2.5-3B, this flawed measure agreed between phrasings slightly better than switching the component off (0.75 against 0.69). **A high repeatability does not show that a measure is right.** An artifact can be very stable.

### 4.3 Repeatability of single prompts

We had set a lower 95% bound of 0.70 for the agreement between phrasings of one item. Switching off passed only in the two Llama models, and averaging without the first token passed only in tuned Llama. By the registered rule, we did not start a planned third stage on training checkpoints.

## 5. Experiment 2: Ten Prompts Repeat, but Do Not Always Discriminate

### 5.1 Averaging works

A model counted as reliable if the lowest of the six correlations between its four ten-prompt maps was at least 0.80. We required this in ten of twelve models.

#### Table 4. Agreement of lesion maps by number of prompts averaged (range over 12 models)

| Prompts per map | Switch off | Average, first token kept |
|---|---|---|
| 1 | 0.38 to 0.68 | 0.47 to 0.68 |
| 2 | 0.52 to 0.81 | 0.51 to 0.82 |
| 5 | 0.77 to 0.88 | 0.74 to 0.92 |
| 10 | 0.86 to 0.94 | 0.90 to 0.96 |
| 10, lowest of six | 0.82 to 0.93 | 0.86 to 0.95 |
| Models reliable | 12 of 12 | 12 of 12 |

The criterion was met for both lesion measures.

### 5.2 Tuning is often not visible

For each pair of base and tuned model, we asked whether a ten-prompt map lies closer to the other maps of its own model than to those of its sibling. Each pair allows eight comparisons. We required at least seven correct in at least four of six pairs.

The criterion was not met. Both lesion measures separated the pairs in Gemma 2, OLMo 2 and Qwen3 (7 or 8 of 8) and failed in Llama 3.2, Qwen2.5 and SmolLM3 (4 or 5 of 8). By the registered rule, the third stage again did not start.

### 5.3 Why (exploratory)

In four of six pairs, tuning moves the switch-off map less than a change of prompts does. The difference is extreme in Qwen2.5 (root mean square 0.09 for tuning, 0.89 for prompts, in log KL). After aligning depth, maps correlate at 0.96 within a model, 0.93 between siblings and 0.69 between families. The maps mostly show the family.

When both models of a pair are scanned with the same prompts and subtracted, part of the prompt effect cancels. The resulting difference map repeats across prompt sets in four pairs (mean correlation 0.78 in OLMo 2, 0.54 in Qwen3, 0.52 in Gemma 2 and 0.39 in SmolLM3) and stays at chance level in Llama 3.2 and Qwen2.5 (0.12 and 0.11). Before-and-after subtraction is therefore worth testing as a protocol. We did not register it.

## 6. Scan Types Differ (Exploratory)

The scans of both experiments also contain activity and lens measures. We analyzed them after the registered results were known. We first examined the 40 prompts of Experiment 2 and then repeated the analysis on the 60 prompts of Experiment 1, which use other sentences but include six of the same models. For the comparison of siblings, those 60 prompts were divided into four sets of 15.

![Figure 2](fig2.png)

**Figure 2.** Agreement between two profiles, each averaged over the stated number of prompts from different items (mean of 200 random draws). The dashed line marks 0.8.

#### Table 5. Reliability and sensitivity by scan type

| Measure | One prompt, Exp. 2 / Exp. 1 | Reliable at ten, Exp. 2 | Siblings separated, Exp. 2 | Same three families, Exp. 2 / Exp. 1 |
|---|---|---|---|---|
| Lesion, switch off | 0.56 / 0.56 | 12 of 12 | 3 of 6 | 1 / 3 |
| Lesion, average | 0.58 / 0.56 | 12 of 12 | 3 of 6 | 1 / 2 |
| Activity, attention share | 0.87 / 0.82 | 12 of 12 | 5 of 6 | 2 / 2 |
| Activity, MLP share | 0.85 / 0.88 | 10 of 12 | 5 of 6 | 2 / 2 |
| Activity, residual norm | 0.98 / 0.95 | 12 of 12 | 5 of 6 | 2 / 2 |
| Lens, distance | 0.62 / 0.74 | 11 of 12 | 3 of 6 | 1 / 0 |
| Lens, uncertainty | 0.38 / 0.57 | 2 of 12 | 3 of 6 | 2 / 1 |

*One prompt: mean agreement over models. Reliable at ten: the rule of Section 5.1. Siblings separated: the rule of Section 5.2. Last column: pairs separated among Gemma 2, Llama 3.2 and Qwen2.5, the families present in both experiments.*

**Reliability differs by scan type, in the same way on both collections.** Activity measures agree well from single prompts. Lesion maps and lens distance need averaging. Lens uncertainty has not settled in most models after ten prompts.

**Sensitivity to tuning does not have a stable order.** On the 40 prompts, activity seemed better than lesion maps at separating siblings. On the 60 prompts it did not: switching off separated all three pairs and activity two. We therefore do not recommend one type for detecting tuning.

**High agreement can carry little information.** The residual norm is almost perfectly repeatable, but it also correlates at 0.97 between families, because it grows with depth in similar ways in all of them. A reliability coefficient should be reported together with the similarity to other models.

This does not explain the other results away. After subtracting the average depth curve of the other families, agreement between ten-prompt profiles of one model still averages about 0.80 or more for every measure (Experiment 2). It falls to 0.41 in the worst case, for lens distance in one model.

## 7. Discussion

### 7.1 What to report

For anyone who reads properties of a model from internal measurements, our results suggest five habits.

1. **Do not describe a model from one prompt.** Describe the prompt.
2. **Report agreement between separate sets of prompts**, by scan type. About ten varied prompts were enough for lesion maps in these models. Other models and tasks need their own test.
3. **Compare with other models.** A map that repeats may still be the map of any model.
4. **Prefer a graded outcome to a count of changed predictions**, or report how close the decision was.
5. **Check the first token** before averaging activations over positions.

### 7.2 What this changes in the earlier work

The founding paper presented Case 4 as evidence that Neural MRI has predictive power, and used the fragility of tuned Gemma as an example in its discussion of layered architectures and of treatment. The counts were correct. The generalization from one prompt was not justified, and the Gemma example should no longer be used in support of those arguments. The present results neither support nor refute the arguments themselves.

### 7.3 Relation to Model Medicine

Model Medicine proposes to study models as clinicians study patients. An instrument in such a field has to pass three separate steps: it repeats, it distinguishes cases that differ, and it improves a decision. The original case went directly to the third. This paper completes the first step for lesion maps of small models, finds mixed results for the second and does not address the third.

The three examinations left open in Table 1 are the natural next object. Structure and connection can be measured without a prompt, so the main source of variation found here does not arise. Whether models with similar structure also show similar activity, and in which of the two tuning leaves its trace, is a question for a separate study.

## 8. Limitations

- **Models.** Twelve models with 1 to 3 billion parameters. Nothing here shows that ten prompts are enough for larger ones.
- **Prompts.** Short completions, mostly English, with some code. No chat template was used, which may hide effects of tuning that appear in dialogue.
- **Thresholds.** The limits of 0.70, 0.80 and seven of eight were our choices. The eight comparisons within a pair are not independent, so Section 5.2 applies a decision rule and not a significance test.
- **Granularity.** We remove whole attention or MLP blocks, one at a time. Other components can compensate, and individual heads were not tested.
- **Exploratory parts.** Sections 5.3 and 6 were not registered. The two prompt collections in Section 6 are not independent samples of models.
- **Validity.** Agreement between prompts is one kind of reliability. It does not show that a measure captures what its name suggests (Section 4.2).

## 9. Conclusion

A scan taken with one prompt gave a clear story about instruction tuning, and most of that story did not survive other prompts. Averaging ten prompts made maps of component importance repeatable in all twelve models we tested. It did not make them sensitive enough to separate a model from its tuned version in half of the pairs. Reliability has to be established for each kind of scan, and it is only the first requirement. The interpretation of internal scans should start there.

## Data, Code and AI Disclosure

The scanner, prompts, registrations, scans and analysis scripts are at https://github.com/ludex-lab/model-medicine-lab under `neural_mri/`. Experiment 1 is on branch `neural-mri/stage2` (scans `5fa050c` and `198958f`), Experiment 2 on `neural-mri/confirm` (scans `3d8c0e9` and `91aebd2`), and the rescan of the original case is commit `f512334`. The analysis of Experiment 2 was repeated on a second machine and gave an identical report file (SHA-256 `ada547b8…1178`). The analysis of Experiment 1 was also repeated, with identical printed results. The script for Section 6 is `explore_modes.py`.

The scanner, the registrations and the analyses were written with Claude, which also drafted this manuscript. Two AI agents based on Gemini 4 Neon ran the scans and repeated the registered analyses. Gemma, one of the model families studied here, comes from the same developer as Gemini. The author directed the work and is responsible for the content.

## References

- Abbes, I., Islah, N., Rish, I., & Chandar, S. (2026). *What Does Layer-Importance Reveal About Transformers and State-Space Models?* arXiv:2609.16537.
- Delisle, N., & Tan, C. (2026). *Massive Activations Confound Sparse Autoencoders*. NeurIPS 2026. arXiv:2611.13548.
- Elliott, M. L., Knodt, A. R., Ireland, D., Morris, M. L., Poulton, R., Ramrakha, S., Sison, M. L., Moffitt, T. E., Caspi, A., & Hariri, A. R. (2020). *What Is the Test-Retest Reliability of Common Task-Functional MRI Measures? New Empirical Evidence and a Meta-Analysis*. Psychological Science, 31(7), 792–806. doi:10.1177/0956797620916786.
- Jeong, J. (2026). *Model Medicine: A Clinical Framework for Understanding, Diagnosing, and Treating AI Models*. arXiv:2603.04722.
- Li, M., & Subramani, N. (2026). *How Much Do Circuits Tell Us? Measuring the Consistency and Specificity of Language Model Circuits*. arXiv:2605.08348.
- Liu, L., Lu, M., & Heng, X. (2026). *CircuitPERTURB: Certifying Circuit Claims in LLMs Beyond Their Prompt Set*. arXiv:2612.20402.
- Méloux, M., Portet, F., & Peyrard, M. (2026). *Mechanistic Interpretability as Statistical Estimation: A Variance Analysis*. ICML 2026. arXiv:2510.00845.
- Nanda, N., & Bloom, J. (2022). *TransformerLens*. https://github.com/TransformerLensOrg/TransformerLens.
- Nepal, A., Shrestha, S., Shrestha, A., Kim, M., Naghiyev, J., Shwartz-Ziv, R., & Ross, K. (2025). *Layer Importance for Mathematical Reasoning Is Forged in Pre-Training and Invariant After Post-Training*. arXiv:2506.22638.
- nostalgebraist. (2020). *Interpreting GPT: The Logit Lens*. LessWrong.
- Reblitz-Richardson, O. (2026). *Calibrating Interpretability Instruments Before Trusting Their Verdicts*. arXiv:2609.14754.
- Sun, M., Chen, X., Kolter, J. Z., & Liu, Z. (2024). *Massive Activations in Large Language Models*. COLM 2024. arXiv:2402.17762.
- Tao, S., Cheng, Y., & Xie, H. (2026). *Persistent Depth Ordering amid Shifting Block-Bypass Responses in Language Model Pretraining*. arXiv:2610.01165.
- Wolfram, C., & Schein, A. (2025). *Layers at Similar Depths Generate Similar Activations Across LLM Architectures*. COLM 2025. arXiv:2504.08775.
- Wu, F. Z., Tonin, F., & Cevher, V. (2026). *Demystifying Variance in Circuit Discovery of LLMs*. arXiv:2606.16920.
- Zhang, F., & Nanda, N. (2024). *Towards Best Practices of Activation Patching in Language Models: Metrics and Methods*. ICLR 2024. arXiv:2309.16042.
