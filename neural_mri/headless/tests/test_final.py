import hashlib
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
import analyze_final as A  # noqa: E402

FINAL, FH = A.read("final.json")
PEAK, PH = A.read("peak.json")


def write(root, noise=1.0, tune=0.7, spread=True, drop=None):
    rng = np.random.default_rng(4)
    text = {p["id"]: rng.normal(0, noise, (16, 2)) for p in FINAL}
    base = dict(bos="tokenizer", quant="none", dtype="float16", repeat_identical=True, scanner_sha256="x", n_layers=16)
    for f, pair in A.PAIRS.items():
        own, shift = rng.normal(-3, 1.2, (16, 2)), rng.normal(0, tune, (16, 2))
        act = rng.normal(0, 1, (16, 2))
        for m, extra in zip(pair, (0, shift)):
            if m == drop:
                continue
            ps = []
            for p in FINAL:
                res = [{"component": "embed", "perturbation": k, "kl": 1.0} for k in A.KINDS]
                for k in A.KINDS:
                    v = own + extra + text[p["id"]] + rng.normal(0, .2, (16, 2))
                    res += [{"component": f"blocks.{i}.{x}", "perturbation": k, "kl": float(np.exp(v[i, j]))}
                            for i in range(16) for j, x in enumerate(("attn", "mlp"))]
                e = np.exp(act + rng.normal(0, .3, (16, 2)))
                ps.append({"id": p["id"], "dti": {"results": res}, "fmri": {"layers": [
                    {"attn_out": [9, e[i, 0]], "mlp_out": [9, e[i, 1]], "resid_post": [9, 1.0]} for i in range(16)]}})
            d = root / m.replace("/", "_")
            d.mkdir(parents=True)
            (d / "scan.json").write_text(json.dumps({**base, "model": m, "prompts_sha256": FH, "prompts": ps}))
    for m in A.PEAK_MODELS:
        kl = {"zero": .1, "ablate": 6, "keep_drop_peak": .05, "keep_drop_other": 5,
              "drop_peak": .1 if spread else 6, "keep_peak": 6 if spread else .1}
        ps = [{"id": p["id"], "peak": p["intended_peak"] - 1, "dti": {"results": [
            {"component": c, "perturbation": k, "kl": v} for c in A.PEAK_COMPS for k, v in kl.items()]}} for p in PEAK]
        d = root / ("peak_" + m.replace("/", "_"))
        d.mkdir(parents=True)
        (d / "scan.json").write_text(json.dumps({**base, "model": m, "prompts_sha256": PH, "prompts": ps}))


def test_clear_signal_is_confirmed(tmp_path):
    write(tmp_path)
    r = A.analyze(tmp_path)
    d = r["decisions"]
    for k in A.KINDS:
        assert all(v for q, v in d[k].items() if q.endswith("confirmed")), d[k]
    assert d["F3"] == {"first": "spread of the peak value", "later": "spread of the peak value"}
    assert r["F3_artifact"]["later"]["flagged_cells"] == 2 * 20 * 5 and r["F3_artifact"]["later"]["control_leaves_artifact"]
    assert d["F4"]["confirmed"]


def test_identical_siblings_and_noise_fail(tmp_path):
    write(tmp_path / "same", tune=0, spread=False)
    d = A.analyze(tmp_path / "same")["decisions"]
    assert d["zero"]["F1_mlp_confirmed"] and d["zero"]["F2a_pairs_of_6"] == 0 and not d["zero"]["F2b_confirmed"]
    assert d["F3"]["first"] == "loss of the peak value"
    write(tmp_path / "noise", noise=6)
    assert not A.analyze(tmp_path / "noise")["decisions"]["zero"]["F1_attention_confirmed"]


def test_spearman_and_holm():
    scipy = pytest.importorskip("scipy.stats")
    rng = np.random.default_rng(1)
    a, b = rng.integers(0, 6, 40), rng.integers(0, 6, 40)
    assert A.spearman(a, b) == pytest.approx(scipy.spearmanr(a, b)[0])
    assert A.holm({"a": .01, "b": .04, "c": .03}) == pytest.approx({"a": .03, "c": .06, "b": .06})


def test_hash_repeats_and_missing_model_stops(tmp_path):
    write(tmp_path / "r")
    seen = set()
    for i in range(2):
        o = tmp_path / f"{i}.json"
        subprocess.run([sys.executable, "-I", str(ROOT / "analyze_final.py"), str(tmp_path / "r"), "--out", str(o)],
                       check=True, capture_output=True)
        seen.add(hashlib.sha256(o.read_bytes()).hexdigest())
    assert len(seen) == 1
    write(tmp_path / "m", drop="Qwen/Qwen3-1.7B")
    with pytest.raises(SystemExit, match="missing"):
        A.analyze(tmp_path / "m")


def test_prompts_are_new_and_balanced():
    assert set(Counter((p["set"], p["domain"]) for p in FINAL).values()) == {4}
    old = {p["text"] for f in ("case4", "stage2", "confirm")
           for p in json.loads((ROOT / f"prompts/{f}.json").read_text(encoding="utf-8"))}
    new = [p["text"] for p in FINAL + PEAK]
    assert len(set(new)) == 120 and not old & set(new) and all(t == t.rstrip() for t in new)


def test_attention_and_mlp_are_not_mixed_up():
    kl = {("attn", 0): 1.0, ("mlp", 0): 2.0, ("attn", 1): 3.0, ("mlp", 1): 4.0}
    s = {"n_layers": 2, "prompts": [{"dti": {"results": [{"component": "embed", "perturbation": "zero", "kl": 9.0}] + [
        {"component": f"blocks.{i}.{x}", "perturbation": "zero", "kl": v} for (x, i), v in kl.items()]}}]}
    assert np.exp(A.profiles(s, "zero"))[0] == pytest.approx(np.array([[1, 2], [3, 4]]), abs=1e-5)
