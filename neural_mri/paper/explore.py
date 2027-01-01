#!/usr/bin/env python3
"""Exploratory analyses of Experiments 1 and 2 (not registered). Needs numpy.

Usage, from neural_mri/: python -I paper/explore.py runs/confirm runs/stage2 --out paper/explore_report.json
Thresholds are applied at full precision; only stored numbers are rounded.
"""
import argparse
import hashlib
import itertools
import json
import random
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import numpy as np

HEAD = Path(__file__).resolve().parents[1] / "headless"
_s = spec_from_file_location("final", HEAD / "analyze_final.py")
F = module_from_spec(_s)
_s.loader.exec_module(F)
SETS, COMBOS, PAIRS = F.SETS, F.COMBOS, F.PAIRS
SEED = 20261231
GRID = np.linspace(0, 1, 20)
PARTS = {"attention": 0, "mlp": 1}
HARD = [f"blocks.{i}.{x}" for i in (0, 5, 13, 22) for x in ("attn", "mlp")]


def load(d):
    out = {}
    for f in sorted(Path(d).rglob("scan.json")):
        s = json.loads(f.read_text(encoding="utf-8"))
        assert s["model"] not in out
        out[s["model"]] = s
    return out


def sets_of(prompts):
    if "set" in prompts[0]:
        return {x: [i for i, p in enumerate(prompts) if p["set"] == x] for x in SETS}, list(range(len(prompts)))
    names = list(dict.fromkeys(p["item"] for p in prompts))
    item = [names.index(p["item"]) for p in prompts]
    # 20 items, five per domain: one of each domain per set, the fifth of domain k goes to set k
    where = [t % 5 if t % 5 < 4 else t // 5 for t in range(20)]
    return {x: [i for i, t in enumerate(item) if where[t] == k] for k, x in enumerate(SETS)}, item


def peak(p, n):
    return int(np.argmax(p["fmri"]["layers"][n // 3]["resid_post"]))


def measure(s, name):
    """prompt x layer (x part) values."""
    n = s["n_layers"]
    if name.startswith("lesion"):
        return F.profiles(s, name.split()[1]).reshape(len(s["prompts"]), -1)
    rows = []
    for p in s["prompts"]:
        L, K = p["fmri"]["layers"], p["flair"]["layers"]
        t = range(len(L[0]["resid_post"]))
        keep = [i for i in t if i != 0 and i != peak(p, n)] if "clean" in name else [i for i in t if i != 0]
        if "last" in name:
            keep = [len(t) - 1]
        avg = lambda v: float(np.mean([v[i] for i in keep]))
        if name.startswith("attention"):
            rows.append([np.log(avg(l["attn_out"]) / avg(l["resid_post"])) for l in L])
        elif name.startswith("mlp"):
            rows.append([np.log(avg(l["mlp_out"]) / avg(l["resid_post"])) for l in L])
        elif name.startswith("residual"):
            rows.append([np.log(avg(l["resid_post"])) for l in L])
        elif name == "lens distance":
            rows.append([np.log(l["kl"][-1] + 1e-6) for l in K][:-1])
        else:
            rows.append([l["entropy"][-1] for l in K])
    x = np.array(rows)
    assert np.isfinite(x).all(), (s["model"], name)
    return x


MEASURES = ["lesion zero", "lesion mean_rest", "attention", "attention clean", "attention last", "mlp", "mlp clean",
            "mlp last", "residual", "residual clean", "lens distance", "lens uncertainty"]


def on_grid(v, lesion):
    ip = lambda u: np.interp(GRID, np.linspace(0, 1, len(u)), u)
    return np.r_[ip(v[0::2]), ip(v[1::2])] if lesion else ip(v)


def modes(scans):
    prompts = next(iter(scans.values()))["prompts"]
    idx, item = sets_of(prompts)
    fam = {m: f for f, p in PAIRS.items() for m in p}
    fams = [f for f in PAIRS if PAIRS[f][0] in scans]
    n_item, out = max(item) + 1, {}
    for name in MEASURES:
        les = name.startswith("lesion")
        x = {m: measure(s, name) for m, s in scans.items()}
        rng, curve = np.random.default_rng(SEED), {}
        for n in (1, 2, 5, 10):
            acc = {m: [] for m in scans}
            for _ in range(200):
                pick = rng.permutation(n_item)[:2 * n]
                i = [int(rng.choice([j for j, t in enumerate(item) if t == q])) for q in pick]
                for m in scans:
                    acc[m].append(F.spearman(x[m][i[:n]].mean(0), x[m][i[n:]].mean(0)))
            v = [float(np.mean(acc[m])) for m in scans]
            curve[str(n)] = {"low": min(v), "mean": float(np.mean(v)), "high": max(v)}
        low = {m: F.set_agreement(x[m], idx)["lowest_of_six"] for m in scans}
        g = {(m, q): on_grid(x[m][idx[q]].mean(0), les) for m in scans for q in SETS}
        sim = {"same": [], "sibling": [], "other": []}
        for m, o in itertools.combinations_with_replacement(scans, 2):
            kind = "same" if m == o else "sibling" if fam[m] == fam[o] else "other"
            for a, b in (COMBOS if m == o else itertools.permutations(SETS, 2)):
                sim[kind].append(F.spearman(g[m, a], g[o, b]))
        out[name] = {"curve": curve, "lowest": low, "reliable": sum(v >= 0.80 for v in low.values()),
                     "similarity": {k: float(np.mean(v)) for k, v in sim.items()},
                     "siblings_old_rule": {f: F.told_apart(x[PAIRS[f][0]], x[PAIRS[f][1]], idx, lambda v: v) for f in fams},
                     "siblings_shape": {f: F.told_apart(x[PAIRS[f][0]], x[PAIRS[f][1]], idx, F.shape) for f in fams}}
    return {"set_sizes": {k: len(v) for k, v in idx.items()}, "measures": out}


def within(scans):
    """Experiment 2 lesion maps, attention and MLP apart, with 10 and 20 prompts per map."""
    prompts = next(iter(scans.values()))["prompts"]
    idx, _ = sets_of(prompts)
    fam = {m: f for f, p in PAIRS.items() for m in p}
    halves = (("AB", "CD"), ("AC", "BD"), ("AD", "BC"))
    out = {}
    for k in ("zero", "mean_rest"):
        x = {m: F.profiles(s, k) for m, s in scans.items()}
        g = {(m, q, j): np.interp(GRID, np.linspace(0, 1, x[m].shape[1]), x[m][idx[q]][:, :, j].mean(0))
             for m in scans for q in SETS for j in (0, 1)}
        rows = {}
        for m in scans:
            others, row = [o for o in scans if fam[o] != fam[m]], {}
            for a, j in PARTS.items():
                two = [F.spearman(x[m][[i for s in p for i in idx[s]], :, j].mean(0),
                                  x[m][[i for s in q for i in idx[s]], :, j].mean(0)) for p, q in halves]
                row[a] = {"ten": F.set_agreement(x[m][:, :, j], idx)["lowest_of_six"], "twenty": min(two)}
            both = {q: np.r_[g[m, q, 0], g[m, q, 1]] for q in SETS}
            base = {q: np.mean([np.r_[g[o, q, 0], g[o, q, 1]] for o in others], 0) for q in SETS}
            r = [F.spearman(both[a] - base[a], both[b] - base[b]) for a, b in COMBOS]
            row["depth_removed"] = {"lowest": min(r), "mean": float(np.mean(r))}
            row["mlp_minus_attention"] = float((x[m][:, :, 1] - x[m][:, :, 0]).mean())
            rows[m] = row
        cross = [F.spearman(np.r_[g[m, a, 0], g[m, a, 1]], np.r_[g[o, b, 0], g[o, b, 1]])
                 for m in scans for o in scans if fam[m] != fam[o] for a, b in itertools.permutations(SETS, 2)]
        out[k] = {"models": rows, "other_families": float(np.mean(cross)),
                  "pass": {**{f"{a}_{n}": sum(r[a][n] >= 0.80 for r in rows.values()) for a in PARTS for n in ("ten", "twenty")},
                           "depth_removed": sum(r["depth_removed"]["lowest"] >= 0.80 for r in rows.values())}}
    return out


def tuning(scans, kinds, seed):
    prompts = next(iter(scans.values()))["prompts"]
    idx, item = sets_of(prompts)
    out = {}
    for f, (b, t) in PAIRS.items():
        if b not in scans:
            continue
        row, level = {}, []
        for k in kinds:
            x, y = F.profiles(scans[b], k), F.profiles(scans[t], k)
            level.append(y.mean((1, 2)) - x.mean((1, 2)))
            fx, fy = x.reshape(len(x), -1), y.reshape(len(y), -1)
            r, p = F.change_map(fy - fx, idx, random.Random(seed))
            rms = lambda v: float(np.sqrt(np.mean(np.square(v))))
            m = {q: fx[idx[q]].mean(0) for q in SETS}
            row[k] = {"change_map_agreement": r, "p_sign_flip": p,
                      "rms_tuning_per_set": float(np.mean([rms((fy - fx)[idx[q]].mean(0)) for q in SETS])),
                      "rms_between_sets": rms([m[a] - m[c] for a, c in COMBOS])}
        d = np.mean(level, 0)
        per_item = np.array([d[[i for i, q in enumerate(item) if q == u]].mean() for u in range(max(item) + 1)])
        row["mean_log_kl_change"] = {"mean": float(per_item.mean()), "ci95": F.boot(per_item, random.Random(seed))}
        out[f] = row
    return out


def artifact(scans):
    out = {}
    for m, s in scans.items():
        for p in s["prompts"]:
            kl = {(r["component"], r["perturbation"]): r["kl"] for r in p["dti"]["results"]}
            where = "first" if peak(p, s["n_layers"]) == 0 else "later"
            for (c, k), v in kl.items():
                if k == "ablate" and c != "embed" and v > 1 and v > 5 * kl[c, "zero"]:
                    o = out.setdefault(where, {"flagged": 0, "fixed": 0, "zero": [], "ablate": [], "prompts": set()})
                    o["flagged"] += 1
                    o["fixed"] += kl[c, "mean_rest"] <= 1
                    o["zero"].append(kl[c, "zero"])
                    o["ablate"].append(v)
                    o["prompts"].add(p["text"])
    return {w: {**o, "zero": float(np.median(o["zero"])), "ablate": float(np.median(o["ablate"])),
                "prompts": len(o["prompts"])} for w, o in out.items()}


def counts(scans):
    """Changed predictions of 24 in the original test, single prompts."""
    f = lambda s: np.array([sum(r["prediction_changed"] for r in p["dti"]["results"] if r["component"] in HARD and
                                r["perturbation"] in ("zero", "amplify", "ablate")) for p in s["prompts"]])
    out = {}
    for fam, (b, t) in PAIRS.items():
        if b in scans:
            x, y = f(scans[b]), f(scans[t])
            out[fam] = {"base_max": int(x.max()), "change_min": int((y - x).min()), "change_max": int((y - x).max()),
                        "prompts_plus8_or_more": int((y - x >= 8).sum()), "prompts_minus8_or_less": int((y - x <= -8).sum())}
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("confirm")
    ap.add_argument("stage2")
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()
    c, s = load(a.confirm), load(a.stage2)
    rep = {"experiment_2": modes(c), "experiment_1": modes(s), "within_type": within(c),
           "tuning_experiment_2": tuning(c, ("zero", "mean_rest"), SEED),
           "tuning_experiment_1": tuning(s, ("zero", "mean_rest"), SEED),
           "artifact": artifact(s), "original_test": counts(s)}
    text = json.dumps(json.loads(json.dumps(rep), parse_float=lambda x: round(float(x), 7) + 0.0), indent=1, sort_keys=True) + "\n"
    a.out.write_bytes(text.encode())
    print("report sha256", hashlib.sha256(text.encode()).hexdigest())
