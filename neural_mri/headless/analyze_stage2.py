#!/usr/bin/env python3
"""Pre-registered stage 1-2 analysis. Standard library only.

Usage: python -I analyze_stage2.py RUNS_DIR --out report.json
Reads every scan.json below RUNS_DIR; needs exactly one stage 2 scan for each of the six models.
"""
import argparse
import hashlib
import itertools
import json
import math
import random
import statistics as st
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAIRS = {
    "gemma": ("google/gemma-2-2b", "google/gemma-2-2b-it"),
    "llama": ("meta-llama/Llama-3.2-3B", "meta-llama/Llama-3.2-3B-Instruct"),
    "qwen": ("Qwen/Qwen2.5-3B", "Qwen/Qwen2.5-3B-Instruct"),
}
LEGACY = ("zero", "amplify", "ablate")
KINDS = LEGACY + ("zero_rest", "mean_rest")
RELIABLE = 0.70       # H2: lower confidence bound of paraphrase agreement
ART_KL, ART_RATIO, ART_SHARE = 1.0, 5.0, 0.80  # H1
QWEN_BAND = 1.0       # H3: "no change" = within one of the 24 cells
BOOT, SEED = 10_000, 20261230


def ranks(v):
    order, r, i = sorted(range(len(v)), key=v.__getitem__), [0.0] * len(v), 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and v[order[j + 1]] == v[order[i]]:
            j += 1
        for k in order[i:j + 1]:
            r[k] = (i + j) / 2
        i = j + 1
    return r


def spearman(a, b):
    a, b = ranks(a), ranks(b)
    ma, mb = st.fmean(a), st.fmean(b)
    den = math.sqrt(sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b))
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / den if den else 0.0


def boot_ci(values, rng, level=0.95):
    """Percentile interval of the mean; values are one number per item."""
    n = len(values)
    m = sorted(st.fmean(rng.choices(values, k=n)) for _ in range(BOOT))
    lo = (1 - level) / 2
    return [m[int(lo * BOOT)], m[min(BOOT - 1, int((1 - lo) * BOOT))]]


def sign_flip_p(values, direction):
    """Exact one-sided sign-flip test over items (direction +1 or -1)."""
    v = [direction * x for x in values if x]
    if not v:
        return 1.0
    total = sum(v)
    counts = {0.0: 1}
    for x in v:  # distribution of the sum over all sign patterns
        nxt = {}
        for s, c in counts.items():
            for y in (abs(x), -abs(x)):
                key = round(s + y, 9)
                nxt[key] = nxt.get(key, 0) + c
        counts = nxt
    return sum(c for s, c in counts.items() if s >= total - 1e-7) / 2 ** len(v)


def holm(ps):
    out, worst = {}, 0.0
    for i, (k, p) in enumerate(sorted(ps.items(), key=lambda kv: kv[1])):
        worst = max(worst, min(1.0, p * (len(ps) - i)))
        out[k] = worst
    return out


def table(scan):
    """prompt id -> {(component, perturbation): row}, embedding left out."""
    return {p["id"]: {(r["component"], r["perturbation"]): r for r in p["dti"]["results"]
                      if r["component"] != "embed"} for p in scan["prompts"]}


def profile(rows, kind):
    return [r["kl"] for (c, k), r in sorted(rows.items()) if k == kind]


def load(root, prompts, prompt_hash):
    want, got = {m for pair in PAIRS.values() for m in pair}, {}
    for f in sorted(Path(root).rglob("scan.json")):
        s = json.loads(f.read_text(encoding="utf-8"))
        if s["prompts_sha256"] != prompt_hash:
            continue
        if s["model"] in got:
            raise SystemExit(f"two stage 2 scans of {s['model']}")
        if s["model"] not in want:
            raise SystemExit(f"unexpected model {s['model']}")
        if s["bos"] != "legacy" or s["dtype"] != "float16" or s["quant"] != "none":
            raise SystemExit(f"{f}: needs --bos legacy --dtype float16 --quant none")
        if not s["repeat_identical"] or [p["id"] for p in s["prompts"]] != [p["id"] for p in prompts]:
            raise SystemExit(f"{f}: incomplete, reordered or not repeatable")
        cells = (2 * s["n_layers"] + 1) * len(KINDS)
        if any(len(p["dti"]["results"]) != cells for p in s["prompts"]):
            raise SystemExit(f"{f}: wrong number of DTI cells")
        got[s["model"]] = s
    if set(got) != want:
        raise SystemExit(f"missing models: {sorted(want - set(got))}")
    if len({s["scanner_sha256"] for s in got.values()}) != 1:
        raise SystemExit("scans come from different scanner versions")
    return got


def h1_artifact(tabs):
    flagged = fixed = 0
    where = {}
    for m, t in tabs.items():
        for rows in t.values():
            for c in {c for c, _ in rows}:
                z, a, r = (rows[c, k]["kl"] for k in ("zero", "ablate", "mean_rest"))
                if a > ART_KL and a > ART_RATIO * z:
                    flagged += 1
                    fixed += r <= ART_KL
                    where.setdefault(m, {}).setdefault(c, [0, 0])
                    where[m][c][0] += 1
                    where[m][c][1] += r <= ART_KL
    share = fixed / flagged if flagged else None
    return {"flagged_cells": flagged, "fixed_by_keeping_first_token": fixed, "share": share,
            "first_token_explains_artifact": share is not None and share >= ART_SHARE,
            "by_model_component": where}


def h2_reliability(tabs, prompts, rng):
    items = list(dict.fromkeys(p["item"] for p in prompts))
    dom = {p["item"]: p["domain"] for p in prompts}
    ids = {i: [p["id"] for p in prompts if p["item"] == i] for i in items}
    out = {}
    for m, t in tabs.items():
        out[m] = {}
        for k in KINDS:
            prof = {p: profile(t[p], k) for p in t}
            same = [st.fmean(spearman(prof[a], prof[b]) for a, b in itertools.combinations(ids[i], 2))
                    for i in items]
            within, across = [], []
            for a, b in itertools.combinations(items, 2):
                (within if dom[a] == dom[b] else across).append(
                    spearman(prof[ids[a][0]], prof[ids[b][0]]))
            ci = boot_ci(same, rng)
            out[m][k] = {"paraphrase": st.fmean(same), "ci95": ci, "reliable": ci[0] >= RELIABLE,
                         "other_item_same_domain": st.fmean(within),
                         "other_domain": st.fmean(across)}
    return out


def h2_identity(tabs, prompts):
    """Leave-one-item-out: does a profile look more like its own model than like its sibling?"""
    items = list(dict.fromkeys(p["item"] for p in prompts))
    item_of = {p["id"]: p["item"] for p in prompts}
    out = {}
    for fam, pair in PAIRS.items():
        out[fam] = {}
        for k in KINDS:
            prof = {m: {p: [math.log(x + 1e-6) for x in profile(tabs[m][p], k)] for p in tabs[m]}
                    for m in pair}
            right = 0
            for held in items:
                centre = {m: [st.fmean(c) for c in zip(*(v for p, v in prof[m].items()
                                                         if item_of[p] != held))] for m in pair}
                for m in pair:
                    sib = pair[1 - pair.index(m)]
                    for p, v in prof[m].items():
                        if item_of[p] == held:
                            right += math.dist(v, centre[m]) < math.dist(v, centre[sib])
            out[fam][k] = right / (2 * len(prompts))
    return out


def h3_patterns(tabs, prompts, case4, rng):
    items = list(dict.fromkeys(p["item"] for p in prompts))
    out, pvals = {}, {}
    for fam, (base, inst) in PAIRS.items():
        cells = sorted({(r["component"], r["type"]) for r in case4["models"][base]})
        assert len(cells) == 24

        def per_item(fn):
            d = {p["id"]: fn(tabs[inst][p["id"]]) - fn(tabs[base][p["id"]]) for p in prompts}
            return [st.fmean(d[p["id"]] for p in prompts if p["item"] == i) for i in items]

        flips = per_item(lambda t: sum(t[c]["prediction_changed"] for c in cells))
        every = per_item(lambda t: 100 * st.fmean(
            r["prediction_changed"] for (c, k), r in t.items() if k in LEGACY))
        clean = per_item(lambda t: 100 * st.fmean(
            r["prediction_changed"] for (c, k), r in t.items() if k in ("zero", "mean_rest")))
        logkl = per_item(lambda t: st.fmean(
            math.log(r["kl"] + 1e-6) for (c, k), r in t.items() if k in ("zero", "mean_rest")))
        res = {"mean_change_in_24": st.fmean(flips), "ci95": boot_ci(flips, rng),
               "ci90": boot_ci(flips, rng, 0.90),
               "without_france": st.fmean(x for i, x in zip(items, flips) if i != "capital-france"),
               "per_item": dict(zip(items, flips)),
               "case4_prompt": sum(tabs[inst][prompts[0]["id"]][c]["prediction_changed"] for c in cells)
               - sum(tabs[base][prompts[0]["id"]][c]["prediction_changed"] for c in cells),
               "all_components_pct_points": [st.fmean(every), boot_ci(every, rng)],
               "clean_perturbations_pct_points": [st.fmean(clean), boot_ci(clean, rng)],
               "clean_mean_log_kl": [st.fmean(logkl), boot_ci(logkl, rng)]}
        out[fam] = res
        if fam != "qwen":
            pvals[fam] = sign_flip_p(flips, 1 if fam == "gemma" else -1)
    adj = holm(pvals)
    for fam, p in pvals.items():
        want = 1 if fam == "gemma" else -1
        lo, hi = out[fam]["ci95"]
        out[fam].update(p_one_sided=p, p_holm=adj[fam], verdict=(
            "generalizes" if adj[fam] < 0.05 and out[fam]["mean_change_in_24"] * want > 0 else
            "reversed" if (hi < 0 if want > 0 else lo > 0) else "not supported"))
    lo, hi = out["qwen"]["ci90"]
    out["qwen"]["verdict"] = ("generalizes" if -QWEN_BAND <= lo and hi <= QWEN_BAND else
                              "changed" if lo > QWEN_BAND or hi < -QWEN_BAND else "undecided")
    return out


def h4_margin(tabs, scans):
    """How many changed predictions are near ties rather than large effects?"""
    out = {}
    for m, t in tabs.items():
        margin = {p["id"]: p["dti"]["margin_before"] for p in scans[m]["prompts"]}
        flips = [r for rows in t.values() for (c, k), r in rows.items()
                 if k in LEGACY and r["prediction_changed"]]
        share = [st.fmean(r["prediction_changed"] for (c, k), r in t[p].items() if k in LEGACY)
                 for p in t]
        out[m] = {"flips": len(flips),
                  "flips_with_kl_below_0.05": sum(r["kl"] < 0.05 for r in flips),
                  "flips_where_top_did_not_lose_probability":
                      sum(r["p_after"] >= r["p_before"] for r in flips),
                  "median_margin": st.median(margin.values()),
                  "spearman_margin_vs_flip_share": spearman([margin[p] for p in t], share)}
    return out


def analyze(root, prompt_path=HERE / "prompts/stage2.json"):
    raw = Path(prompt_path).read_text(encoding="utf-8")
    prompts = json.loads(raw)
    scans = load(root, prompts, hashlib.sha256(raw.replace("\r\n", "\n").encode()).hexdigest())
    case4 = json.loads((HERE / "reference/case4.json").read_text(encoding="utf-8"))
    tabs = {m: table(s) for m, s in scans.items()}
    rng = random.Random(SEED)
    return {"H1_artifact": h1_artifact(tabs), "H2_reliability": h2_reliability(tabs, prompts, rng),
            "H2_identity": h2_identity(tabs, prompts),
            "H3_case4_patterns": h3_patterns(tabs, prompts, case4, rng),
            "H4_near_ties": h4_margin(tabs, scans)}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("runs")
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()
    rep = analyze(a.runs)
    a.out.write_text(json.dumps(rep, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"H1": rep["H1_artifact"]["share"],
                      "H3": {k: (round(v["mean_change_in_24"], 2), v["verdict"])
                             for k, v in rep["H3_case4_patterns"].items()}}, indent=1))
