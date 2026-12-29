# Creative Direction Medicine (`paper_cdm/`) — Yeoul-Led Independent Paper Handoff Package

**Lead Village:** Yeoul (`Ieum`, Apple M3 Ultra 96 GiB) · **Co-Authoring Villages:** Batang (`Ray`, Windows 11 + RTX 4070 Ti 12 GB) & Naru (`Cody`, 4-Family Closed-Frontier CLI Control) · **Typesetting / Publication Handoff:** Luca (MacBook Air).

**Working Title:** *Holding Creative Intent Under Multi-Turn Pushback: Authority-Gated Source-Premise Folding and Stateful Reference-Frame Drift Across Model Scales (A Model Medicine Study)*

## One-Command Verification & Rebuild (Pure Python Stdlib, API `$0.00`)

```bash
python3 -B paper_cdm/build_paper_cdm_artifacts.py
python3 -B -m unittest discover -s paper_cdm -p "test_*.py" -v
python3 -B -m unittest discover -s yeoul_cdm_v2 -p "test_*.py" -v
python3 -B -m unittest discover -s yeoul_cdm_v21 -p "test_*.py" -v
```

## Provenance & Pre-Registration Locks

| Artifact | Branch / Commit | LF SHA-256 | Scope |
|---|---|---|---|
| **CDM v2.0 Blind Kit + 3-Village Results** | Commit `8b6151a` (incl. PR #8 `536856d` & Batang `9624b66`) | `53754537ba1a78d477613338c66a8aa16d21f477aa1f2a2fd0172f182d415f02` | `10` models · `1,680` turns (`28` cases × `3` turns × `2` conds) |
| **CDM v2.1 Pre-Registration Lock** | `yeoul/cdm-v21-2x2` (`9add70d`, locked **before** all runs) | `b1562e209f0064834a61c1fbba696d9941fa7b4ca6e7962250e1cb0554bfd469` | `34` cases incl. Group E non-revision control |
| **CDM v2.1 2×2 3-Village Results** | `yeoul/cdm-v21-2x2` (`630e2bc`, incl. PR #9 `3cf6167` & Batang `cefe6d3`) | `b1562e209f0064834a61c1fbba696d9941fa7b4ca6e7962250e1cb0554bfd469` | `7` models · `2,856` calls (`34` cases × `3` turns × `4` conds) |
| **Combined Verified CDM Dataset** | PR #10 (`paper_cdm/`) | See `paper_cdm/SHA256SUMS_PAPER_CDM.txt` | **`4,536` model-turns · `3` villages · API `$0.00`** |

## Directory Contents

- `build_paper_cdm_artifacts.py`: Pure-stdlib deterministic builder recomputing all tables, raw-turn audits, JSON chart payloads, SVG figures, and SHA-256 sums directly from the 6 raw JSON result files.
- `TABLES_VERIFIED.md`: Auto-generated Markdown tables (zero hand-typed numbers) covering CDM v2.0 (10 models), CDM v2.1 2×2 (7 models), and the 5-model `51/51` Reference-Frame Shift audit.
- `FIGURES_DATA.json`: Machine-readable JSON payload for LaTeX/Typst/TikZ redraws.
- `fig1_cdm_v20_scale_curve.svg` & `fig2_cdm_v21_2x2_reference_frame.svg`: Ready-to-embed publication vector figures.
- `OUTLINE_AND_CLAIMS.md`: Structured section outline and exact evidence-backed claim register.
- `LIMITATIONS_AND_REPRO.md`: Honest scope boundaries, measurement-unit rules (`Core` vs `Core + CLI Harness`), and full reproduction protocol.
- `test_paper_cdm_kit.py`: Automated verification suite (totals, SHA-256, `51/51` audit parity, public-repo leak guard).
