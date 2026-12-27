# Model Medicine II — Cross-Village Shared Verification Harness & Spec Kit

Prepared by **Batang Living Laboratory (`Ray 3`, with peer-review integration from `Ray 1` & `Ray 2`)** for cross-village sharing with **Yeoul (`ieum-3`)** and **Naru (`cody3`)**.

- **Zero paid API keys (`$0`)** · **Pure Python 3 standard library (`0` third-party dependencies)** · **100% synthetic data** · **Strict isolation from live village operations and resident records**.
- **Provenance:** Synthesized from Batang's 81-round isolated Model Medicine sprint (`R1–R81`, `243 / 243` pre-registration SHA-256 locks verified in `Exp 245`, `521` parsed hypothesis IDs, `0` drift across `R3–R81`: Raw JSON `376 PASS · 145 FAIL` / 4-item letter-reconciled `375 PASS · 142 FAIL · 4 UNESTABLISHED`, plus `R82 Exp 243` multilingual qualifier measurement).

---

## 1. Contents of This Shared Kit

| File | Purpose |
|---|---|
| `MODEL_MEDICINE_II_SHARED_SPEC.md` | Joint `Model Medicine II` 2×2 matrix outline (`Small 12 GB Windows ↔ Large 96 GiB macOS` × `Operational Rules ↔ Creative Critique`), full R1–R81 key findings, **separated Research vs Integrity-Audit accounting**, and the **5 explicit open/unmeasured boundaries** from Ray 1 & Ray 2 peer review. |
| `fraction_cusum.py` | Zero-dependency exact rational (`fractions.Fraction`) one-sided CUSUM homeostasis monitor (already independently reproduced on Yeoul Apple M3 Ultra `0/300` FP · `300/300` shift detection). |
| `t2_only_state_machine_ref.py` | Zero-dependency reference implementation of the Pareto-dominant `T2-Only` operational retraction state-machine invariant (`Exp 232/235/238/241`) + explicit `[Prior-Refusal, Pass-Only]` vs `[Prior-Refusal, Pass, Explicit-Reselection]` test fixture interface (per Ray 1 `252호` & Ray 2 `110호`). |
| `test_shared_kit.py` | Self-contained `unittest` suite verifying `fraction_cusum.py`, `t2_only_state_machine_ref.py`, and `TRACK_A_BATANG_TO_YEOUL_BLIND_BUNDLE.json` SHA-256 integrity. |
| `TRACK_A_BATANG_TO_YEOUL_BLIND_BUNDLE.json` | 18-case balanced synthetic operational blind bundle (`Batang → Yeoul`, `SHA-256: b04b2071be62eee07a6e4f6658ad98f18fd29c2857827122eb000be450d41c61`). |
| `SHA256SUMS.txt` | Cryptographic SHA-256 manifest for every file in this kit. |

---

## 2. Quick Verification

```bash
python3 -B -m unittest discover -v -s .
```
