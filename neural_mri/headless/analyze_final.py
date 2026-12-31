#!/usr/bin/env python3
"""Pre-registered analysis of the final experiment (PREREG_FINAL.md). Needs numpy.

Usage: python -I analyze_final.py RUNS_DIR --out final_report.json
RUNS_DIR holds twelve scans of prompts/final.json and two scans of prompts/peak.json.
"""
import argparse
import hashlib
import itertools
import json
import random
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
_s = spec_from_file_location("confirm", HERE / "analyze_confirm.py")
_c = module_from_spec(_s)
_s.loader.exec_module(_c)
PAIRS = _c.PAIRS

SETS = "ABCD"
COMBOS = list(itertools.combinations(SETS, 2))
KINDS = ("zero", "mean_safe")          # zero decides; mean_safe is reported beside it
PEAK_MODELS = PAIRS["qwen"]
PEAK_COMPS = tuple(f"blocks.{i}.mlp" for i in (1, 2, 3, 28, 30))
PEAK_KINDS = ("zero", "ablate", "keep_peak", "drop_peak", "keep_drop_peak", "keep_drop_other")
RELIABLE, NEED_MODELS = 0.80, 10       # F1, F4
TOLD_APART, NEED_PAIRS = 7, 4          # F2b
MAP_R, ALPHA, FLIPS = 0.50, 0.05, 10_000  # F2a
FIXED, NOT_FIXED, MIN_CELLS = 0.80, 0.50, 20  # F3
BOOT, SEED = 10_000, 20270101


def ranks(v):
    v = np.asarray(v, float)
    order = np.argsort(v, kind="stable")
    r = np.empty(len(v))
    r[order] = np.arange(len(v))
    _, inv, n = np.unique(v, return_inverse=True, return_counts=True)
    return (np.bincount(inv, r) / n)[inv]


def pearson(a, b):
    a, b = np.asarray(a, float) - np.mean(a), np.asarray(b, float) - np.mean(b)
    d = np.sqrt((a @ a) * (b @ b))
    return float(a @ b / d) if d else 0.0


def spearman(a, b):
    return pearson(ranks(a), ranks(b))


def read(name):
    raw = (HERE / "prompts" / name).read_text(encoding="utf-8").replace("\r\n", "\n")
    return json.loads(raw), hashlib.sha256(raw.encode()).hexdigest()


def load(root):
    (final, fh), (peak, ph) = read("final.json"), read("peak.json")
    main, extra, versions = {}, {}, set()
    for f in sorted(Path(root).rglob("scan.json")):
        s = json.loads(f.read_text(encoding="utf-8"))
        if s["prompts_sha256"] not in (fh, ph):
            continue
        is_peak = s["prompts_sha256"] == ph
        box, prompts = (extra, peak) if is_peak else (main, final)
        comps = set(PEAK_COMPS) if is_peak else {"embed"} | {
            f"blocks.{i}.{x}" for i in range(s["n_layers"]) for x in ("attn", "mlp")}
        want = {(c, k) for c in comps for k in (PEAK_KINDS if is_peak else KINDS)}
        if s["model"] in box:
            raise SystemExit(f"repeated model {s['model']}")
        if s["bos"] != "tokenizer" or s["quant"] != "none" or s["dtype"] not in ("float16", "bfloat16"):
            raise SystemExit(f"{f}: wrong settings")
        if not s["repeat_identical"] or [p["id"] for p in s["prompts"]] != [p["id"] for p in prompts]:
            raise SystemExit(f"{f}: incomplete, reordered or not repeatable")
        for p in s["prompts"]:
            got = [(r["component"], r["perturbation"]) for r in p["dti"]["results"]]
            if set(got) != want or len(got) != len(want):
                raise SystemExit(f"{f}: wrong cells")
        box[s["model"]] = s
        versions.add(s["scanner_sha256"])
    need = {m for p in PAIRS.values() for m in p}
    if set(main) != need or set(extra) != set(PEAK_MODELS):
        raise SystemExit(f"missing or unexpected models: {sorted(set(main) ^ need)} / "
                         f"{sorted(set(extra) ^ set(PEAK_MODELS))}")
    if len(versions) != 1:
        raise SystemExit("scans come from different scanner versions")
    return main, extra, final


def profiles(s, kind):
    """prompt x layer x (attention, MLP), log(KL + 1e-6)."""
    out = np.full((len(s["prompts"]), s["n_layers"], 2), np.nan)
    for i, p in enumerate(s["prompts"]):
        for r in p["dti"]["results"]:
            if r["perturbation"] == kind and r["component"] != "embed":
                _, layer, part = r["component"].split(".")
                out[i, int(layer), int(part == "mlp")] = r["kl"]
    if np.isnan(out).any():
        raise SystemExit("a component is missing")
    return np.log(out + 1e-6)


def activity(s):
    """Same shape, at the last token: log share of attention / MLP output in the residual stream."""
    return np.log([[[l["attn_out"][-1] / l["resid_post"][-1], l["mlp_out"][-1] / l["resid_post"][-1]]
                    for l in p["fmri"]["layers"]] for p in s["prompts"]])


def set_agreement(x, idx):
    r = [spearman(x[idx[a]].mean(0), x[idx[b]].mean(0)) for a, b in COMBOS]
    return {"lowest_of_six": min(r), "mean_of_six": float(np.mean(r))}


def one_prompt(x, idx):
    return float(np.mean([spearman(x[i], x[j]) for a, b in COMBOS for i in idx[a] for j in idx[b]]))


def shape(v):
    return v - v.mean()


def told_apart(x, y, idx, f):
    """x, y: prompt x component. Held-out set against the mean of the other three sets."""
    right = 0
    for h in SETS:
        rest = [i for s in SETS if s != h for i in idx[s]]
        cx, cy = f(x[rest].mean(0)), f(y[rest].mean(0))
        a, b = f(x[idx[h]].mean(0)), f(y[idx[h]].mean(0))
        right += int(np.linalg.norm(a - cx) < np.linalg.norm(a - cy))
        right += int(np.linalg.norm(b - cy) < np.linalg.norm(b - cx))
    return right


def change_map(d, idx, rng):
    """d: prompt x component, tuned minus base on the same prompt."""
    def stat(maps):  # maps: ... x set x component
        z = maps - maps.mean(-1, keepdims=True)
        z = z / np.maximum(np.linalg.norm(z, axis=-1, keepdims=True), 1e-300)
        return np.mean([(z[..., i, :] * z[..., j, :]).sum(-1) for i, j in itertools.combinations(range(4), 2)], 0)
    groups = np.array([idx[s] for s in SETS])
    got = float(stat(d[groups].mean(1)))
    signs = np.array([[1 if b == "1" else -1 for b in format(rng.getrandbits(len(d)), f"0{len(d)}b")]
                      for _ in range(FLIPS)], float)
    null = np.concatenate([stat(np.einsum("fsp,spc->fsc", chunk[:, groups], d[groups]) / groups.shape[1])
                           for chunk in np.array_split(signs, 20)])
    return got, float((1 + np.sum(null >= got - 1e-9)) / (1 + FLIPS))


def holm(p):
    out, worst = {}, 0.0
    for i, k in enumerate(sorted(p, key=lambda k: (p[k], k))):
        worst = max(worst, min(1.0, (len(p) - i) * p[k]))
        out[k] = worst
    return out


def boot(v, rng):
    n = len(v)
    m = np.sort([np.mean(v[[rng.randrange(n) for _ in range(n)]]) for _ in range(BOOT)])
    return [float(m[int(0.025 * BOOT)]), float(m[int(0.975 * BOOT)])]


def peak_test(extra):
    out = {}
    for where, test in (("first", lambda i: i == 0), ("later", lambda i: i > 0)):
        fixed, medians, n, prompts = dict.fromkeys(PEAK_KINDS, 0), {k: [] for k in PEAK_KINDS}, 0, set()
        for s in extra.values():
            for p in s["prompts"]:
                if not test(p["peak"]):
                    continue
                kl = {(r["component"], r["perturbation"]): r["kl"] for r in p["dti"]["results"]}
                for c in PEAK_COMPS:
                    if kl[c, "ablate"] > 1 and kl[c, "ablate"] > 5 * kl[c, "zero"]:
                        n += 1
                        prompts.add(p["id"])
                        for k in PEAK_KINDS:
                            fixed[k] += kl[c, k] <= 1
                            medians[k].append(kl[c, k])
        share = {k: fixed[k] / n if n else None for k in PEAK_KINDS}
        if n < MIN_CELLS:
            verdict = "too few cells"
        else:
            drop, keep = share["drop_peak"], share["keep_peak"]
            verdict = ("spread of the peak value" if drop >= FIXED and keep < NOT_FIXED else
                       "loss of the peak value" if keep >= FIXED and drop < NOT_FIXED else
                       "either change suffices" if keep >= FIXED and drop >= FIXED else
                       "both changes needed" if share["keep_drop_peak"] >= FIXED and
                       max(keep, drop) < FIXED else "undecided")
        out[where] = {"flagged_cells": n, "prompts": len(prompts), "share_fixed": share, "verdict": verdict,
                      "control_leaves_artifact": None if n < MIN_CELLS else share["keep_drop_other"] < NOT_FIXED,
                      "median_kl": {k: float(np.median(v)) if v else None for k, v in medians.items()}}
    return out


def analyze(root):
    main, extra, prompts = load(root)
    idx = {s: [i for i, p in enumerate(prompts) if p["set"] == s] for s in SETS}
    lk = {(m, k): profiles(s, k) for m, s in main.items() for k in KINDS}
    parts = {"attention": 0, "mlp": 1}
    out = {"F1_repeatability": {}, "F2_tuning": {}, "F4_activity": {}, "decisions": {},
           "dtype": {m: s["dtype"] for m, s in main.items()}}
    fam = {m: f for f, p in PAIRS.items() for m in p}
    grid = np.linspace(0, 1, 20)
    on_grid = {(m, k, a, q): np.interp(grid, np.linspace(0, 1, main[m]["n_layers"]), lk[m, k][idx[q]][:, :, j].mean(0))
               for m in main for k in KINDS for a, j in parts.items() for q in SETS}
    for m, s in main.items():
        out["F1_repeatability"][m] = {}
        for k in KINDS:
            x, row = lk[m, k], {}
            for a, j in parts.items():
                own = set_agreement(x[:, :, j], idx)
                curve = {str(n): float(np.mean([spearman(x[idx[p][:n], :, j].mean(0), x[idx[q][:n], :, j].mean(0))
                                                for p, q in COMBOS])) for n in (5, 10)}
                others = [o for o in main if fam[o] != fam[m]]
                resid = {q: on_grid[m, k, a, q] - np.mean([on_grid[o, k, a, q] for o in others], 0) for q in SETS}
                cross = [spearman(on_grid[m, k, a, p], on_grid[o, k, a, q]) for o in others
                         for p, q in itertools.permutations(SETS, 2)]
                row[a] = {**own, "reliable": own["lowest_of_six"] >= RELIABLE, "curve": curve,
                          "one_prompt": one_prompt(x[:, :, j], idx),
                          "without_shared_depth_curve": float(np.mean([spearman(resid[p], resid[q]) for p, q in COMBOS])),
                          "other_families": float(np.mean(cross))}
            row["pooled"] = set_agreement(x.reshape(len(x), -1), idx)
            out["F1_repeatability"][m][k] = row
        act = activity(s)
        out["F4_activity"][m] = {a: {"activity": one_prompt(act[:, :, j], idx),
                                     "lesion": out["F1_repeatability"][m]["zero"][a]["one_prompt"]}
                                 for a, j in parts.items()}
        for a in parts:
            v = out["F4_activity"][m][a]
            v["activity_higher"] = v["activity"] > v["lesion"]
    for k in KINDS:
        rng, p = random.Random(SEED), {}
        for f, (b, t) in PAIRS.items():
            x, y = lk[b, k].reshape(len(prompts), -1), lk[t, k].reshape(len(prompts), -1)
            r, p[f] = change_map(y - x, idx, rng)
            right = told_apart(x, y, idx, shape)
            out["F2_tuning"].setdefault(f, {})[k] = {
                "map_agreement": r, "p": p[f], "shape_correct_of_8": right, "shape_told_apart": right >= TOLD_APART,
                "old_rule_correct_of_8": told_apart(x, y, idx, lambda v: v)}
        for f, q in holm(p).items():
            v = out["F2_tuning"][f][k]
            v["p_holm"] = q
            v["change_map_repeats"] = v["map_agreement"] >= MAP_R and q < ALPHA
    out["F3_artifact"] = peak_test(extra)
    rng, out["F5_level"] = random.Random(SEED), {}
    for f, (b, t) in PAIRS.items():
        d = np.mean([lk[t, k].mean((1, 2)) - lk[b, k].mean((1, 2)) for k in KINDS], 0)
        ci = boot(d, rng)
        out["F5_level"][f] = {"change": float(d.mean()), "ci95": ci,
                              "reading": "less disturbed" if ci[1] < 0 else "more disturbed" if ci[0] > 0 else "undecided"}
    for k in KINDS:
        n = {a: sum(v[k][a]["reliable"] for v in out["F1_repeatability"].values()) for a in parts}
        maps = sum(v[k]["change_map_repeats"] for v in out["F2_tuning"].values())
        told = sum(v[k]["shape_told_apart"] for v in out["F2_tuning"].values())
        out["decisions"][k] = {
            "F1_attention_models_of_12": n["attention"], "F1_attention_confirmed": n["attention"] >= NEED_MODELS,
            "F1_mlp_models_of_12": n["mlp"], "F1_mlp_confirmed": n["mlp"] >= NEED_MODELS,
            "F2a_pairs_of_6": maps, "F2a_confirmed": maps >= NEED_PAIRS,
            "F2b_pairs_of_6": told, "F2b_confirmed": told >= NEED_PAIRS}
    n = {a: sum(v[a]["activity_higher"] for v in out["F4_activity"].values()) for a in parts}
    out["decisions"]["F3"] = {w: v["verdict"] for w, v in out["F3_artifact"].items()}
    out["decisions"]["F4"] = {**{f"{a}_models_of_12": v for a, v in n.items()},
                              "confirmed": min(n.values()) >= NEED_MODELS}
    out["decisions"]["F5_gemma"] = out["F5_level"]["gemma"]["reading"]
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("runs")
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()
    rep = analyze(a.runs)
    # decisions use full precision; only the stored numbers are rounded, so the hash can be compared
    text = json.dumps(json.loads(json.dumps(rep), parse_float=lambda x: round(float(x), 7) + 0.0),
                      indent=1, sort_keys=True) + "\n"
    a.out.write_bytes(text.encode())
    print(json.dumps(rep["decisions"], indent=1))
    print("report sha256", hashlib.sha256(text.encode()).hexdigest())
