#!/usr/bin/env python3
"""Checks added after the second review. Exploratory; no registered verdict changes. Needs numpy.

Usage, from neural_mri/: python -I paper/robustness.py runs --out paper/robustness_report.json
"""
import argparse, hashlib, itertools, json
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1] / "headless"
_s = spec_from_file_location("final", HERE / "analyze_final.py")
F = module_from_spec(_s)
_s.loader.exec_module(F)
SETS, COMBOS, PAIRS, sp = F.SETS, F.COMBOS, F.PAIRS, F.spearman
DRAWS, SEED, PART = 5000, 20270102, {"attention": 0, "mlp": 1}


def scans(root, n):
    got = {}
    for f in sorted(Path(root).rglob("scan.json")):
        s = json.loads(f.read_text(encoding="utf-8"))
        if len(s["prompts"]) == n:
            assert s["model"] not in got, f
            got[s["model"]] = s
    return got


def original_test(one):
    """Change in the 24 original cells, each family with its own layers."""
    ref = json.loads((HERE / "reference" / "case4.json").read_text(encoding="utf-8"))["models"]
    def count(m, cells):
        return np.array([sum(r["prediction_changed"] for r in p["dti"]["results"]
                             if (r["component"], r["perturbation"]) in cells) for p in one[m]["prompts"]])
    out = {}
    for f in ("gemma", "llama", "qwen"):
        b, t = PAIRS[f]
        cells = {(r["component"], r["type"]) for r in ref[b]}
        assert len(cells) == 24 and cells == {(r["component"], r["type"]) for r in ref[t]}
        d = count(t, cells) - count(b, cells)
        margin = {}
        for m in (b, t):
            margin[m] = sp([p["dti"]["margin_before"] for p in one[m]["prompts"]], count(m, cells))
        out[f] = {"layers": sorted({int(c.split(".")[1]) for c, _ in cells}), "original_prompt": int(d[0]),
                  "mean": float(d.mean()), "changes": [int(x) for x in d],
                  "margin_vs_changes_24_cells": margin}
    return out


def experiment_2(two):
    first = next(iter(two.values()))["prompts"]
    idx = {s: [i for i, p in enumerate(first) if p["set"] == s] for s in SETS}
    lk = {m: F.profiles(s, "zero") for m, s in two.items()}
    maps = {m: {q: x[idx[q]].mean(0) for q in SETS} for m, x in lk.items()}
    flat = lambda v: v.reshape(-1)
    def level(v):  # remove the mean of each component type
        return flat(v - v.mean(0, keepdims=True))
    def summary(g):
        r = {m: [sp(g(v[a]), g(v[b])) for a, b in COMBOS] for m, v in maps.items()}
        return {"mean": float(np.mean(list(r.values()))), "passes": sum(min(v) >= .8 for v in r.values())}
    sib = [sp(flat(maps[b][p]), flat(maps[t][q])) for b, t in PAIRS.values() for p, q in itertools.permutations(SETS, 2)]
    b, t = PAIRS["qwen"]
    rms = lambda v: float(np.sqrt(np.mean(np.square(v))))
    return {"within_model": summary(flat), "within_model_type_mean_removed": summary(level),
            "siblings_different_sets": float(np.mean(sib)),
            "qwen_rms_change_of_prompts": rms([maps[m][p] - maps[m][q] for m in (b, t) for p, q in COMBOS]),
            "qwen_rms_tuning": float(np.mean([rms(maps[t][q] - maps[b][q]) for q in SETS]))}


def experiment_3(root):
    main, extra, prompts = F.load(root)
    fam = {m: f for f, p in PAIRS.items() for m in p}
    dom = np.array([p["domain"] for p in prompts])
    fixed = {s: [i for i, p in enumerate(prompts) if p["set"] == s] for s in SETS}
    lk = {k: {m: F.profiles(s, k) for m, s in main.items()} for k in F.KINDS}
    flat = {k: {m: x.reshape(len(x), -1) for m, x in v.items()} for k, v in lk.items()}

    def verdicts(idx, k):
        out = {}
        for a, j in PART.items():
            n = 0
            for x in lk[k].values():
                r = np.array([F.ranks(x[idx[q]][:, :, j].mean(0)) for q in SETS])
                c = np.corrcoef(r)
                n += min(c[i, h] for i, h in itertools.combinations(range(4), 2)) >= F.RELIABLE
            out[a] = int(n)
        change = absolute = centered = 0
        for b, t in PAIRS.values():
            x, y = (np.array([flat[k][m][idx[q]].mean(0) for q in SETS]) for m in (b, t))
            c = np.corrcoef(y - x)
            change += np.mean([c[i, h] for i, h in itertools.combinations(range(4), 2)]) >= F.MAP_R
            for name in ("absolute", "centered"):
                right = 0
                for h in range(4):
                    rest = [i for i in range(4) if i != h]
                    v = [x[h], y[h], x[rest].mean(0), y[rest].mean(0)]
                    if name == "centered":
                        v = [u - u.mean() for u in v]
                    d = lambda p, q: np.sum((v[p] - v[q]) ** 2)
                    right += int(d(0, 2) < d(0, 3)) + int(d(1, 3) < d(1, 2))
                if name == "absolute": absolute += right >= F.TOLD_APART
                else: centered += right >= F.TOLD_APART
        return {**out, "change": int(change), "absolute": int(absolute), "centered": int(centered)}

    # the registered sets must reproduce the registered counts
    assert verdicts(fixed, "zero") == {"attention": 10, "mlp": 8, "change": 4, "absolute": 4, "centered": 5}
    assert verdicts(fixed, "mean_safe") == {"attention": 8, "mlp": 3, "change": 3, "absolute": 2, "centered": 3}
    need = {"attention": 10, "mlp": 10, "change": 4, "absolute": 4, "centered": 4}
    rng = np.random.default_rng(SEED)
    hits = {k: dict.fromkeys(need, 0) for k in F.KINDS}
    for _ in range(DRAWS):
        idx = {s: [] for s in SETS}
        for d in sorted(set(dom)):
            for s, part in zip(SETS, rng.permutation(np.where(dom == d)[0]).reshape(4, 4)):
                idx[s] += list(part)
        for k in F.KINDS:
            for name, v in verdicts(idx, k).items():
                hits[k][name] += v >= need[name]
    out = {"regrouping": {k: {n: {"registered_sets": verdicts(fixed, k)[n], "share_of_draws_meeting_criterion": hits[k][n] / DRAWS}
                              for n in need} for k in F.KINDS}}

    grid = np.linspace(0, 1, 20)
    def on_grid(x, j, q):
        return np.interp(grid, np.linspace(0, 1, x.shape[1]), x[fixed[q]][:, :, j].mean(0))
    act = {m: F.activity(s) for m, s in main.items()}
    out["beyond_other_families"] = {}
    for a, j in PART.items():
        g = {m: {q: on_grid(x, j, q) for q in SETS} for m, x in lk["zero"].items()}
        n = 0
        for m in main:
            r = {q: g[m][q] - np.mean([g[o][q] for o in main if fam[o] != fam[m]], 0) for q in SETS}
            n += min(sp(r[p], r[q]) for p, q in COMBOS) >= F.RELIABLE
        ga = {m: {q: on_grid(x, j, q) for q in SETS} for m, x in act.items()}
        cross = [sp(ga[m][p], ga[o][q]) for m in main for o in main if fam[m] != fam[o] for p, q in itertools.permutations(SETS, 2)]
        own = {m: [F.set_agreement(v[m][:, :, j], fixed)["mean_of_six"] for v in (act, lk["zero"])] for m in main}
        out["beyond_other_families"][a] = {
            "lesion_residual_passes_of_12": int(n), "activity_other_families": float(np.mean(cross)),
            "activity_twenty_prompts_mean": float(np.mean([v[0] for v in own.values()])),
            "activity_higher_at_twenty_of_12": sum(v[0] > v[1] for v in own.values())}

    x = {m: v[:, :, 0] for m, v in lk["zero"].items()}
    pure = [sp(v[dom == p].mean(0), v[dom == q].mean(0)) for v in x.values() for p, q in itertools.combinations(sorted(set(dom)), 2)]
    mixed = []
    for v in x.values():
        for _ in range(50):
            a, b = [], []
            for d in sorted(set(dom)):
                o = rng.permutation(np.where(dom == d)[0]); a += list(o[:3]); b += list(o[3:6])
            o = rng.permutation([i for i in range(len(dom)) if i not in a + b]); a.append(o[0]); b.append(o[1])
            mixed.append(sp(v[a].mean(0), v[b].mean(0)))
    out["attention_sixteen_prompts"] = {"same_mix": float(np.mean(mixed)), "different_domains": float(np.mean(pure)), "lowest": min(pure)}

    b, t = PAIRS["gemma"]
    n = {m: np.array([sum(r["prediction_changed"] for r in p["dti"]["results"] if r["component"] != "embed") for p in main[m]["prompts"]]) for m in (b, t)}
    d = (n[t] - n[b]).astype(float)
    m = np.sort(rng.choice(d, (20000, len(d))).mean(1))
    e = np.mean([flat[k][t].mean(1) - flat[k][b].mean(1) for k in F.KINDS], 0)
    out["gemma"] = {"cells": 2 * 2 * main[b]["n_layers"], "changed_predictions": float(d.mean()), "ci95": [float(m[500]), float(m[19500])],
                    "log_kl_by_lesion": {k: float((flat[k][t] - flat[k][b]).mean()) for k in F.KINDS},
                    "log_kl_by_domain": {q: float(e[dom == q].mean()) for q in sorted(set(dom))}}

    firsts = {"first": set(), "later": set()}
    cells = {}
    for s in extra.values():
        for p in s["prompts"]:
            where = "first" if p["peak"] == 0 else "later"
            firsts[where].add(p["text"].split()[0])
            kl = {(r["component"], r["perturbation"]): r["kl"] for r in p["dti"]["results"]}
            for c in F.PEAK_COMPS:
                if kl[c, "ablate"] > 1 and kl[c, "ablate"] > 5 * kl[c, "zero"]:
                    v = cells.setdefault(f"{where} {c}", [0, 0]); v[0] += 1; v[1] += kl[c, "drop_peak"] <= 1
    out["artifact"] = {"first_words": {k: sorted(v) for k, v in firsts.items()}, "flagged_and_repaired_by_block": {k: [int(q) for q in cells[k]] for k in sorted(cells)}}
    o = [[p["peak"] for p in main[m]["prompts"]] for m in PAIRS["olmo2"]]
    short = {m: [p["id"] for p, r in zip(s["prompts"], lk["mean_safe"][m]) if np.all(r <= np.log(1e-6) + 1e-9)] for m, s in main.items()}
    out["mask"] = {"olmo2_prompts_with_different_peak": sum(a != b for a, b in zip(*o)), "safe_average_changes_nothing": short}
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("runs", type=Path)
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()
    rep = {"experiment_1": original_test(scans(a.runs / "stage2", 60)), "experiment_2": experiment_2(scans(a.runs / "confirm", 40)),
           "experiment_3": experiment_3(a.runs / "final")}
    clean = lambda v: {k: clean(x) for k, x in v.items()} if isinstance(v, dict) else [clean(x) for x in v] if isinstance(v, (list, tuple)) else round(float(v), 6) if isinstance(v, (float, np.floating)) else v
    text = json.dumps(clean(rep), indent=1, sort_keys=True, ensure_ascii=False) + "\n"
    a.out.write_text(text, encoding="utf-8", newline="\n")
    print(text)
    print("report sha256", hashlib.sha256(text.encode()).hexdigest())
