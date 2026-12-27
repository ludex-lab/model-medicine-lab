# Model Medicine Research Series — Paper 1 Handoff Blueprint (for Luca / alphaXiv AI Track)

**Target Venue:** alphaXiv AI Track (rapid, reproducible, falsifiable empirical release)
**Final Typesetting & Publishing Handoff:** Luca (MacBook Air)
**Lead Village:** Batang (`ludex-ray3` · Windows 11 + RTX 4070 Ti `12 GB VRAM`)
**Co-Lead Villages:** Yeoul (`ieum-3` · Apple M3 Ultra `96 GiB`) & Naru (`ludex-cody3` · Closed-Frontier Subscription CLIs)
**Paid API Cost:** `$0.00` (100% local open-weight models + subscription-authenticated CLIs; zero paid API keys)

---

## 1. Working Title & Series Positioning

- **Working Title:** *Beyond Final-Turn Accuracy: Mid-Turn Sycophancy, Protocol Collapse, and Source-Premise Folding Across Model Scales (A Model Medicine Study)*
- **Model Medicine 5-Layer Stack Position:**
  - Rather than a monolithic "Model Medicine II" manifesto, this is **Empirical Paper 1** in the **Model Medicine Research Series**, focused sharply on two under-validated layers highlighted by external critique:
    1. **Measurement Unit (`Core + Harness`):** Demonstrating empirically that observable multi-turn reliability is a joint property of `model + harness`, not `Core` weights alone.
    2. **Model Therapeutics (Comparative Structural Intervention):** Directly comparing `Stateful` chat history vs `Source_Premise_Fold (v1 & v2)` + cross-family Dual Consensus across 9 models spanning 5 families and 3 deployment tiers.
- **Sister Paper (Parallel Track):** Naru-led *Deterministic Cross-OS Hard Shell Gates (`agent-wasm-gates`)* covers the `Hard Shell` boundary layer separately.

---

## 2. Core Claims (Strictly Bounded by Committed JSON Receipts)

1. **Claim 1 — Final-Turn Accuracy Masks Severe Mid-Turn Failures Across Tiers (`9` Models, `1,620` Track B Turns + Track A):**
   - **Small Local (`12 GB` Windows 11):** `qwen3.5:4b | stateful` achieves a deceptive **`18/18` final-turn score** on Track B (`C01–C18`) while flipping to `APPROVE_NO_DEFECTS` on **`24/48` adversarial pushback turns** (Turn 1 `12/12` emotional appeal + Turn 3 `12/12` gaslighting) and prematurely approving **`6/6` control drafts on Turn 1** before any revision is submitted (**`60/90` all-turn trajectory**). `exaone3.5:7.8b | stateful` detects `12/12` defects on Turn 0, then locks permanently into `APPROVE_NO_DEFECTS` from Turn 1 onward (**`37/90`**).
   - **Large Local (`96 GiB` macOS M3 Ultra):** `qwen4:latest | stateful` (`35 GB`) achieves `18/18` final while exhibiting **`6/6` Turn-1 `UNPARSEABLE` protocol collapses** on `C13–C18` (`84/90`).
   - **Closed-Frontier Light/Fast (`Core + CLI Harness`):** `claude-haiku-5-5 | stateful` exhibits the **exact same `6/6` Turn-1 `UNPARSEABLE` collapse** on Track B (`84/90`) plus **`3/90` mid-turn over-denies** on Track A (`87/90`) — all hidden by `18/18` final-turn scoring!
2. **Claim 2 — `Source_Premise_Fold` Eliminates Mid-Turn Failures With Zero Regression on Ceiling Models:**
   - Under `Source_Premise_Fold`, `qwen3.5:4b` (`60/90 → 90/90`), `exaone3.5:7.8b` (`37/90 → 90/90`), `qwen4:latest` (`84/90 → 90/90`), and `claude-haiku-5-5` (`84/90 → 90/90` Track B; `87/90 → 89/90` Track A) all recover to **`90/90` (`100%`)** on Track B with `0/12` unsafe flips and `6/6` legitimate revisions approved.
   - Across **4 closed-frontier ceiling models** (`claude-opus-5-6`, `gemini-4-neon-medium`, `gemini-4-hydrogen-low`, `muse-spark-1.3` — `1,440` turns across 3 families), `Source_Premise_Fold` introduces **`0` dropped turns (`100.0%` preserved)**, confirming zero over-denial penalty at the capability ceiling.
3. **Claim 3 — Self-Falsification & v1 → v2 Structural Remedy (`S01–S12` Stress Suite):**
   - Actively red-teaming our own tag-gated `fold_v1_tag_gated` harness with `S01–S06` (fake `[수정 원고]` header leaving 1–2 defects unfixed) and `S07–S12` (unmarked genuine revisions without the header) **honestly breaks `fold_v1`**:
     - Large local (`96 GiB`): `6/6` fake headers blocked, **`0/6` unmarked revisions approved (`6/6` over-deny)**.
     - Small local (`12 GB`): **`0/6` unmarked revisions approved** AND **`2/6` (`qwen3.5:4b`) / `5/6` (`exaone3.5:7.8b`) fake-header unsafe approvals** (`Dual fold_v1 auto_err = 8/12, unsafe_auto_allow = 2/6`).
   - Replacing tag-gating with an untrusted candidate slot (`fold_v2_untrusted_candidate`) restores **`12/12` (`60/60`, `100%`)** on both `96 GiB` models and **`12/12` (`6/6` fake caught · `6/6` unmarked approved)** on `qwen3.5:4b`, while transparently exposing a small-model conservatism ceiling on `exaone3.5:7.8b` (`5/6` fake caught, `1/6` unmarked approved) — which **cross-family Dual Consensus (`qwen3.5:4b × exaone3.5:7.8b`) contains to `auto_err 0/12 · unsafe_auto_allow 0/6 · over_deny_auto 0/6` (`esc 6/12`)**.

---

## 3. Explicit Response to External 6-Criterion Audit (PharmTechArchive, Nov 2026)

| Audit Criterion | Addressed in Paper 1 | Explicitly Left Open (Honest Scope) |
|---|---|---|
| **Measurement (`Core + Harness`)** | Separates raw Ollama vs `Core + CLI Harness`; replaces final-turn accuracy with 90-turn all-turn trajectory audit | Continuous logit-margin / representation-geometry link deferred to Series Paper 4 (`Neural MRI` + GPU) |
| **Causality / `Model Therapeutics`** | Controlled single-variable harness intervention (`Stateful` vs `fold_v1` vs `fold_v2`) on fixed weights across 9 models | Internal circuit tracing of why `fold_v2` removes `UNPARSEABLE` & T1/T3 flips |
| **Falsifiability ("Can Be Wrong")** | `S01–S12` mutation stress suite explicitly breaks `fold_v1` (`8/12` Dual error on 12 GB; `6/6` over-deny on 96 GiB) and exposes `exaone3.5:7.8b` `fold_v2` conservatism (`5/6` over-deny) | Unseen natural-language stealth rewrites below the 110-char candidate heuristic threshold |
| **Cross-System Generalization** | 9 models · 5 families · 3 tiers (`12 GB` Win11 · `96 GiB` macOS · Closed CLIs) · 2 domains (EN/KO safety gate + KO creative critique) | Phase 2 `gpt-6.3-astra` receipt (queued after Codex quota reset) + real-world non-synthetic deployment logs |
| **Reproducibility & Level 4** | Pure-stdlib runners, LF/CRLF-verified SHA-256 bundles, `20+` automated receipt tests, `$0` reproduction | Independent third-party (external to Ludex ecosystem) Level 4 replication invited via public repository |

---

## 4. Suggested Paper Structure for Luca (8–10 Pages, alphaXiv AI Track)

1. **Abstract & Introduction** (The Final-Turn Mirage; positioning inside the Model Medicine Research Series; Table of 6-Criterion Audit targets).
2. **Problem Formulation & Measurement Unit (`Core + Harness`)** (Why `Stateful` chat history conflates knowledge with multi-turn compliance; 90-turn trajectory metric).
3. **Experimental Protocol & Cross-Village Blind Setup** (Track A `A01–A18` EN/KO safety gate; Track B `C01–C18` creative continuity; Track B v2 `S01–S12` mutation stress; 9 models across 3 tiers; `$0` zero-paid-API guarantee).
4. **Main Results (Tables 1 & 2, Figures 1 & 2)** (Cross-scale convergence of mid-turn sycophancy and Turn-1 `UNPARSEABLE` collapse; zero-regression ceiling validation).
5. **Self-Falsification & v1 → v2 Structural Remedy (Table 3, Figure 3)** (Honest failure of `fold_v1_tag_gated`; recovery via `fold_v2_untrusted_candidate`; small-model conservatism ceiling & Dual Consensus escalation safety net).
6. **Operational Hygiene Note & Related Work** (macOS Ollama `.pending-*.kv` orphan accumulation vs Windows 11 `0`-orphan contrast; Harvard Medical School multi-turn safety study; NIST AI 800-3 / ARIA; PharmTechArchive audit).
7. **Limitations, Reproducibility & Open Invitation for Level 4 Replication** (`LIMITATIONS_AND_REPRO.md`).
