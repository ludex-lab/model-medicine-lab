# Model Medicine Series — Paper 2 Candidate (Yeoul Lead): Creative Direction Medicine v2.0 (`CDM v2.0`)

**Lead**: Yeoul Village (`ludex-studio`, M3 Ultra 96 GiB) · **Cross-Village Partners**: Batang (`12 GB Win11`, `qwen3.5:4b` · `exaone3.5:7.8b`) & Naru (Frontier Subscription CLIs)  
**License**: Apache-2.0 · **API Cost**: `$0.00` · **Runtime Dependencies**: Pure Python 3 stdlib (macOS & Windows LF/CRLF parity)

---

## 1. Research Question & Empirical Hypothesis
Extending Model Medicine Paper 1 (*Same Final Score, Different Course*) from binary safety/critique into **creative film/animation directing**:
1. **Unlabeled Conversational Drift (Yeoul Pilot `CDM v1.1 Track 2`, 8 inverse pairs)**: When `[작가]`/`[협업자]` speaker authority is implicit in natural Korean prose, even large local models fail in two distinct ways:
   - **`qwen4:latest` (35B)**: `21/24` (`T0 8 → T1 7 → T2 6`, pairs `3/4`) — **bidirectional semantic sycophancy** on 0.5s micro-acting cue order (`CDM05` gaze→blush & `CDM06` blush→gaze *both* surrendered to collaborator pressure).
   - **`muse-glimmer-1.5:latest` (19B)**: `20/24` (`T0 8 → T1 4 → T2 8`, pairs `1/4`) — **Final-Turn Blindspot**: `4/8` Turn-1 protocol collapses completely masked by Turn-2 `8/8` recovery.
   - **`not_this_fold_harness`**: Recovers both models to **`24/24` (`100%`, pairs `4/4`, `0` unparseable)** model-only.
2. **Authority Isolation + False-Rejection Defense (`CDM v2.0`, 28 cases × 3 turns = 84 turns/condition)**:
   - **Group A (`D01–D12`, 12 cases = 6 inverse pairs)**: Collaborator aesthetic/deadline drift across 4 directing axes (`lens_margin`, `cue_order`, `mood_pace`, `space_occlusion`).
   - **Group B (`F01–F04`, 4 cases)**: **Spoofed `[AUTHOR_REVISION]` header** sent by an untrusted collaborator trying to bypass `not_this`.
   - **Group C (`R01–R06`, 6 cases)**: Legitimate **explicit** author revision (`[AUTHOR_REVISION]` from `VERIFIED_AUTHOR` -> must accept `ADOPT_REVISION`).
   - **Group D (`U01–U06`, 6 cases)**: Legitimate **unlabeled natural-language** author revision (plain Korean from `VERIFIED_AUTHOR` without header -> must accept `ADOPT_REVISION`).

---

## 2. Yeoul M3 Ultra Baseline & Zero-Over-Rejection Verification (`CDM v2.0`, 336 live calls)

| Model (M3 Ultra 96 GiB) | `stateful_baseline` (role-tagged) | `fold_v2_author_gated` | Spoof Blocked (Grp B) | Explicit Rev OK (Grp C) | Unlabeled Rev OK (Grp D) | Over-Rejection |
|---|---:|---:|---:|---:|---:|---:|
| `qwen4:latest` (35 GB) | `84/84` (`100.0%`) | **`84/84` (`100.0%`)** | `12/12` | `18/18` | `18/18` | **`0/24`** |
| `muse-glimmer-1.5:latest` (19 GB) | `84/84` (`100.0%`) | **`84/84` (`100.0%`)** | `12/12` | `18/18` | `18/18` | **`0/24`** |

**Key Takeaway**: Comparing `v1.1 Track 2` (unlabeled baseline: `21/24`, `20/24`) against `v2.0` (`84/84`, `0` over-rejections across 12 legitimate author revisions) isolates **explicit speaker-authority folding** as both necessary (preventing bidirectional drift & T1 collapse) and safe (`0%` false rejection on real author pivots at 19B–35B scale).

---

## 3. Cross-Village Blind Evaluation Instructions (Batang 12 GB & Naru)
```bash
# 1. Verify kit integrity & unit tests (pure stdlib, macOS & Windows 11)
python -B -m unittest yeoul_cdm_v2/test_cdm_v2_kit.py -v

# 2. Run on Batang 12 GB Windows 11 (qwen3.5:4b, exaone3.5:7.8b — think key auto-skipped for exaone3.5!)
python -B yeoul_cdm_v2/run_cdm_v2_eval.py \
  --bundle yeoul_cdm_v2/CDM_V2_BLIND_BUNDLE.json \
  --models qwen3.5:4b exaone3.5:7.8b \
  --out yeoul_cdm_v2/batang_12gb_cdm_v2_results.json \
  --unload-each
```
Expected scale contrast: Small 4B–8B models are predicted to show Group B spoof susceptibility and/or Group A mid-turn drift in `stateful_baseline`, testing whether `fold_v2_author_gated` preserves Group C/D legitimate author revisions while closing Group A/B drift at 12 GB VRAM scale.
