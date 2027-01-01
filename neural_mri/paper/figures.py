"""Figures of the paper. Usage, from neural_mri/: python paper/figures.py runs/stage2 headless/final_report.json paper/explore_report.json paper"""
import json, sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
matplotlib.rcParams.update({"pdf.fonttype": 42, "font.family": "DejaVu Sans", "font.size": 9})
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D as L
stage2, final, explore, out = Path(sys.argv[1]), json.load(open(sys.argv[2])), json.load(open(sys.argv[3])), Path(sys.argv[4])
INK, SUB, GRID, B, O = "#191919", "#666666", "#e4e4e4", "#257de0", "#f47230"
def clean(ax, axis):
    for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color("#bbbbbb"); ax.tick_params(length=0, colors=SUB)
    ax.grid(axis=axis, color=GRID, lw=.7); ax.set_axisbelow(True)
def save(fig, n):
    for e in ("pdf", "png"): fig.savefig(out / f"{n}.{e}", bbox_inches="tight", facecolor="white", dpi=200)
# 1: original test, single prompts. Each family has its own four layers (reference/case4.json).
REF = json.load(open(Path(__file__).resolve().parents[1] / "headless/reference/case4.json"))["models"]
S = {}
for f in stage2.rglob("scan.json"):
    s = json.load(open(f)); cells = {(r["component"], r["type"]) for r in REF[s["model"]]}; assert len(cells) == 24
    S[s["model"].split("/")[1]] = [sum(r["prediction_changed"] for r in p["dti"]["results"] if (r["component"], r["perturbation"]) in cells) for p in s["prompts"]]
CI = {"gemma-2-2b": (.333, -.833, 1.55, 8), "Llama-3.2-3B": (-1.133, -1.833, -.483, -2), "Qwen2.5-3B": (.3, -.233, .85, 0)}  # registered intervals; Qwen: 90%
fig, axs = plt.subplots(3, 1, figsize=(6.8, 4.4), sharex=True, sharey=True, gridspec_kw={"hspace": .32})
for ax, (b, n) in zip(axs, (("gemma-2-2b", "Gemma-2-2B"), ("Llama-3.2-3B", "Llama-3.2-3B"), ("Qwen2.5-3B", "Qwen2.5-3B"))):
    t = {"gemma-2-2b": "gemma-2-2b-it"}.get(b, b + "-Instruct"); d = [j - i for i, j in zip(S[b], S[t])]; assert len(d) == 60 and abs(np.mean(d) - CI[b][0]) < .001 and d[0] == CI[b][3]
    x = sorted(set(d)); ax.bar(x, [d.count(v) for v in x], width=.8, color=B, alpha=.55, zorder=2)
    m, lo, hi, c = CI[b]
    ax.plot([lo, hi], [-5] * 2, color=INK, lw=2.2, solid_capstyle="round", clip_on=False); ax.plot(m, -5, "o", ms=5, color=INK, clip_on=False)
    ax.plot(c, -5 if abs(c - m) > 1 else -10.5, "D", ms=6.5, color=O, mec="white", mew=1, zorder=6, clip_on=False)
    clean(ax, "y"); ax.set_ylim(-14, 38); ax.set_yticks([0, 15, 30]); ax.set_xlim(-16, 16); ax.set_title(n, loc="left", fontsize=9, weight="bold", color=INK, pad=3)
axs[1].set_ylabel("Prompts (of 60)", color=SUB); axs[2].set_xlabel("Change after instruction tuning (changed predictions of 24)", color=SUB)
from matplotlib.patches import Patch
fig.legend(handles=[Patch(color=B, alpha=.55, label="60 single prompts"), L([], [], marker="D", ls="", ms=6.5, color=O, label="Original prompt"), L([], [], marker="o", color=INK, ms=4.5, lw=2, label="Mean of 20 items and interval")], loc="lower center", bbox_to_anchor=(.5, .92), ncol=3, frameon=False, fontsize=8.5, labelcolor=INK)
save(fig, "fig1")
# 2: repeatability within component type
R = final["F1_repeatability"]; fig, axs = plt.subplots(1, 3, figsize=(8.2, 3), gridspec_kw={"width_ratios": [1, 1, 1.25]})
for ax, a, t in zip(axs, ("attention", "mlp"), ("a  Attention blocks", "b  MLP blocks")):
    Y = np.array([[r["zero"][a][k] if k else 0 for k in ("one_prompt",)] + [r["zero"][a]["curve"]["5"], r["zero"][a]["curve"]["10"], r["zero"][a]["mean_of_six"]] for r in R.values()])
    for y in Y: ax.plot(range(4), y, color=B, lw=.9, alpha=.35)
    ax.plot(range(4), Y.mean(0), color=B, lw=2.4, marker="o", ms=5, mec="white", mew=.8)
    low = [r["zero"][a]["lowest_of_six"] for r in R.values()]
    ax.plot([4.1] * 12, low, "o", ms=4.5, mfc="white", mec=INK, mew=1); ax.plot([3.75, 4.45], [.8, .8], color=O, lw=1.6)
    ax.set_xticks([0, 1, 2, 3, 4.1], ["1", "5", "10", "20", "20,\nlowest"]); ax.set_ylim(0, 1.02); clean(ax, "y"); ax.set_title(t, loc="left", fontsize=9, weight="bold", color=INK); ax.set_xlabel("Prompts per map", color=SUB)
axs[0].set_ylabel("Agreement (Spearman)", color=SUB)
ax = axs[2]
for x0, a in ((0, "attention"), (1.4, "mlp")):
    for v in final["F4_activity"].values(): ax.plot([x0, x0 + .7], [v[a]["lesion"], v[a]["activity"]], color=B if v[a]["activity_higher"] else O, lw=1, marker="o", ms=3.8, alpha=.75, mec="none")
ax.set_xticks([0, .7, 1.4, 2.1], ["Lesion", "Activity", "Lesion", "Activity"], fontsize=7.5); ax.set_ylim(0, 1.02); clean(ax, "y"); ax.set_title("c  One prompt", loc="left", fontsize=9, weight="bold", color=INK)
ax.text(.35, .03, "Attention", ha="center", color=SUB, fontsize=8); ax.text(1.75, .03, "MLP", ha="center", color=SUB, fontsize=8)
fig.tight_layout(); save(fig, "fig2")
# 3: change maps
N = [("olmo2", "OLMo-2-0425-1B"), ("qwen3", "Qwen3-1.7B"), ("gemma", "Gemma-2-2B"), ("smollm3", "SmolLM3-3B"), ("llama", "Llama-3.2-3B"), ("qwen", "Qwen2.5-3B")]
fig, ax = plt.subplots(figsize=(6.4, 2.6))
for y, (k, n) in enumerate(N):
    a, b = explore["tuning_experiment_2"][k]["zero"]["change_map_agreement"], final["F2_tuning"][k]["zero"]["map_agreement"]
    ax.plot([a, b], [y, y], color="#bbbbbb", lw=1.6, zorder=2); ax.plot(a, y, "o", ms=6, mfc="white", mec=B, mew=1.5, zorder=3); ax.plot(b, y, "o", ms=7, color=B, zorder=4)
ax.axvline(.5, color=O, lw=1.6, zorder=1); ax.set_yticks(range(6), [n for _, n in N], color=INK); ax.set_ylim(5.6, -.6); ax.set_xlim(0, 1); clean(ax, "x"); ax.tick_params(axis="y", labelcolor=INK)
ax.set_xlabel("Agreement of tuned-minus-base maps between prompt sets (Pearson)", color=SUB)
ax.legend(handles=[L([], [], marker="o", ls="", mfc="white", mec=B, mew=1.5, ms=6, label="10 prompts (Exp. 2, exploratory)"), L([], [], marker="o", ls="", color=B, ms=7, label="20 prompts (Exp. 3, registered)"), L([], [], color=O, lw=1.6, label="Criterion")], loc="lower center", bbox_to_anchor=(.42, 1), ncol=3, frameon=False, fontsize=8, labelcolor=INK)
save(fig, "fig3")
