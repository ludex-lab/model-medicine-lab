#!/usr/bin/env python3
"""Compare new scans with the published Case 4 numbers.

Usage: python compare_case4.py runs/a/scan.json runs/b/scan.json ...
"""
import json
import sys
from pathlib import Path

REF = json.loads((Path(__file__).parent / "reference/case4.json").read_text(encoding="utf-8"))


def compare(scan):
    old_rows = REF["models"].get(scan["model"])
    if old_rows is None:
        raise SystemExit(f"{scan['model']} is not a Case 4 model")
    if scan["bos"] != "legacy":
        raise SystemExit("scan again with --bos legacy; otherwise the token sequence differs")
    p = next(p for p in scan["prompts"] if p["text"] == REF["prompt"])
    new = {(r["component"], r["perturbation"]): r for r in p["dti"]["results"]}
    rows, old_n = [], 0
    for o in old_rows:
        n = new[(o["component"], o["type"])]
        ok = "error" not in o
        old_n += ok
        rows.append({
            "component": o["component"], "perturbation": o["type"],
            "old": o["logit_diff"] if ok else None,
            "new_raw": n["delta_logit"], "new_centered": n["delta_logit_centered"],
            "old_changed": o["prediction_changed"] if ok else None,
            "new_changed": n["prediction_changed"],
            "new_top": n["top_after_text"]})
    done = [r for r in rows if r["old"] is not None]

    def err(key):
        return sorted(abs(r["old"] - r[key]) for r in done)

    raw, cen = err("new_raw"), err("new_centered")
    return {
        "model": scan["model"], "dtype": scan["dtype"], "quant": scan["quant"],
        "device": scan["device"], "old_valid": old_n,
        "old_top": old_rows[0]["original_token"], "new_top": p["dti"]["top_before_text"],
        "old_p": old_rows[0]["original_prob"], "new_p": p["dti"]["results"][0]["p_before"],
        "old_changed": sum(r["old_changed"] for r in done),
        "new_changed_same_rows": sum(r["new_changed"] for r in done),
        "new_changed_all_24": sum(r["new_changed"] for r in rows),
        "changed_flag_agrees": sum(r["old_changed"] == r["new_changed"] for r in done),
        "median_abs_error_raw": raw[len(raw) // 2],
        "median_abs_error_centered": cen[len(cen) // 2],
        "rows": rows}


def main(paths):
    if not paths:
        raise SystemExit(__doc__)
    for path in paths:
        c = compare(json.loads(Path(path).read_text(encoding="utf-8")))
        print(f"\n{c['model']}  {c['dtype']} quant={c['quant']} {c['device']}")
        print(f"  before perturbing: old {c['old_top']!r} {c['old_p']:.4f} | "
              f"new {c['new_top']!r} {c['new_p']:.4f}")
        print(f"  prediction changed: old {c['old_changed']}/{c['old_valid']} | new "
              f"{c['new_changed_same_rows']}/{c['old_valid']} on the same rows, "
              f"{c['new_changed_all_24']}/24 in all; flag agrees "
              f"{c['changed_flag_agrees']}/{c['old_valid']}")
        print(f"  median |old - new| delta logit: raw {c['median_abs_error_raw']:.3f}, "
              f"centered {c['median_abs_error_centered']:.3f}")
        for r in c["rows"]:
            if r["old"] is None or r["old_changed"] != r["new_changed"]:
                old = "missing" if r["old"] is None else f"{r['old']:+.3f} changed={r['old_changed']}"
                print(f"    differs: {r['component']} {r['perturbation']}: old {old} | new "
                      f"{r['new_centered']:+.3f} changed={r['new_changed']} -> {r['new_top']!r}")


if __name__ == "__main__":
    main(sys.argv[1:])
