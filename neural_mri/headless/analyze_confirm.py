#!/usr/bin/env python3
"""Pre-registered confirmation analysis (PREREG_CONFIRM.md). Standard library only.

Usage: python -I analyze_confirm.py RUNS_DIR --out confirm_report.json
"""
import argparse
import hashlib
import itertools
import json
import math
import statistics as st
from pathlib import Path

from importlib.util import module_from_spec, spec_from_file_location

HERE = Path(__file__).resolve().parent
_spec = spec_from_file_location("stage2", HERE / "analyze_stage2.py")
_stage2 = module_from_spec(_spec)
_spec.loader.exec_module(_stage2)
spearman, table = _stage2.spearman, _stage2.table

PAIRS = {
    **_stage2.PAIRS,
    "olmo2": ("allenai/OLMo-2-0425-1B", "allenai/OLMo-2-0425-1B-Instruct"),
    "qwen3": ("Qwen/Qwen3-1.7B-Base", "Qwen/Qwen3-1.7B"),
    "smollm3": ("HuggingFaceTB/SmolLM3-3B-Base", "HuggingFaceTB/SmolLM3-3B"),
}
KINDS = ("zero", "mean_rest")
SETS = "ABCD"
RELIABLE, NEED_MODELS = 0.80, 10
TOLD_APART, NEED_PAIRS = 7, 4


def load(root, prompts, prompt_hash):
    want, got = {m for p in PAIRS.values() for m in p}, {}
    for f in sorted(Path(root).rglob("scan.json")):
        s = json.loads(f.read_text(encoding="utf-8"))
        if s["prompts_sha256"] != prompt_hash:
            continue
        if s["model"] not in want or s["model"] in got:
            raise SystemExit(f"unexpected or repeated model {s['model']}")
        if s["bos"] != "tokenizer" or s["quant"] != "none" or s["dtype"] not in ("float16", "bfloat16"):
            raise SystemExit(f"{f}: wrong settings")
        if not s["repeat_identical"] or [p["id"] for p in s["prompts"]] != [p["id"] for p in prompts]:
            raise SystemExit(f"{f}: incomplete, reordered or not repeatable")
        if any({r["perturbation"] for r in p["dti"]["results"]} != set(KINDS) or
               len(p["dti"]["results"]) != 2 * (2 * s["n_layers"] + 1) for p in s["prompts"]):
            raise SystemExit(f"{f}: wrong DTI cells")
        got[s["model"]] = s
    if set(got) != want:
        raise SystemExit(f"missing models: {sorted(want - set(got))}")
    if len({s["scanner_sha256"] for s in got.values()}) != 1:
        raise SystemExit("scans come from different scanner versions")
    return got


def mean(rows):
    return [st.fmean(c) for c in zip(*rows)]


def analyze(root):
    raw = (HERE / "prompts/confirm.json").read_text(encoding="utf-8")
    prompts = json.loads(raw)
    scans = load(root, prompts, hashlib.sha256(raw.replace("\r\n", "\n").encode()).hexdigest())
    out = {"reliability": {}, "siblings": {}, "decisions": {},
           "dtype": {m: s["dtype"] for m, s in scans.items()}}
    avg = {}
    for m, s in scans.items():
        t = table(s)
        out["reliability"][m] = {}
        for k in KINDS:
            one = {p["id"]: [math.log(r["kl"] + 1e-6) for (c, kk), r in sorted(t[p["id"]].items())
                             if kk == k] for p in prompts}
            members = {x: [one[p["id"]] for p in prompts if p["set"] == x] for x in SETS}
            avg[m, k] = {x: mean(v) for x, v in members.items()}
            ten = [spearman(avg[m, k][a], avg[m, k][b]) for a, b in itertools.combinations(SETS, 2)]
            # smaller averages: the first n prompts of each set, in file order
            curve = {n: st.fmean(spearman(mean(members[a][:n]), mean(members[b][:n]))
                                 for a, b in itertools.combinations(SETS, 2)) for n in (2, 5)}
            single = st.fmean(spearman(x, y) for a, b in itertools.combinations(SETS, 2)
                              for x in members[a] for y in members[b])
            out["reliability"][m][k] = {
                "one_prompt": single, "two": curve[2], "five": curve[5], "ten": st.fmean(ten),
                "ten_lowest_of_six": min(ten), "reliable": min(ten) >= RELIABLE}
    for fam, pair in PAIRS.items():
        out["siblings"][fam] = {}
        for k in KINDS:
            right = 0
            for held in SETS:
                centre = {m: mean([avg[m, k][x] for x in SETS if x != held]) for m in pair}
                for m, sib in (pair, pair[::-1]):
                    v = avg[m, k][held]
                    right += math.dist(v, centre[m]) < math.dist(v, centre[sib])
            out["siblings"][fam][k] = {"correct_of_8": right, "told_apart": right >= TOLD_APART,
                                       "base_tuned_spearman": spearman(
                                           mean(avg[pair[0], k].values()), mean(avg[pair[1], k].values()))}
    for k in KINDS:
        n = sum(v[k]["reliable"] for v in out["reliability"].values())
        q = sum(v[k]["told_apart"] for v in out["siblings"].values())
        out["decisions"][k] = {"reliable_models_of_12": n, "averaging_confirmed": n >= NEED_MODELS,
                               "pairs_told_apart_of_6": q, "sees_tuning": q >= NEED_PAIRS,
                               "enters_stage_3": n >= NEED_MODELS and q >= NEED_PAIRS}
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("runs")
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()
    rep = analyze(a.runs)
    # keys sorted and values rounded, so the hash can be compared between machines
    text = json.dumps(json.loads(json.dumps(rep), parse_float=lambda x: round(float(x), 9)),
                      indent=1, sort_keys=True) + "\n"
    a.out.write_bytes(text.encode())
    print(json.dumps(rep["decisions"], indent=1))
    print("report sha256", hashlib.sha256(text.encode()).hexdigest())
