import hashlib
import json
import random
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))
import analyze_stage2 as A  # noqa: E402

ROOT = Path(__file__).parents[1]
RAW = (ROOT / "prompts/stage2.json").read_text(encoding="utf-8")
PROMPTS = json.loads(RAW)
LAYERS = {"gemma": 26, "llama": 28, "qwen": 36}


def write(tmp, rate, noise=0.2, artifact=False, drop=None):
    """rate[family] = (base, instruct) probability that a cell flips."""
    rng = random.Random(3)
    for fam, pair in A.PAIRS.items():
        comps = ["embed"] + [f"blocks.{i}.{x}" for i in range(LAYERS[fam]) for x in ("attn", "mlp")]
        own = {(c, k): rng.gauss(0, 1) for c in comps for k in A.KINDS}
        for side, m in enumerate(pair):
            if m == drop:
                continue
            ps = []
            for p in PROMPTS:
                res = []
                for c in comps:
                    for k in A.KINDS:
                        kl = 0.02 * 2.718 ** (own[c, k] + rng.gauss(0, noise))
                        if artifact and c == "blocks.2.mlp":
                            kl = {"ablate": 7.0}.get(k, 0.1)
                        res.append({"component": c, "perturbation": k, "kl": kl, "p_before": .5,
                                    "p_after": .4, "prediction_changed": rng.random() < rate[fam][side]})
                ps.append({"id": p["id"], "dti": {"margin_before": 1.0, "results": res}})
            d = tmp / m.replace("/", "_")
            d.mkdir(parents=True)
            (d / "scan.json").write_text(json.dumps({
                "model": m, "prompts_sha256": hashlib.sha256(RAW.encode()).hexdigest(), "bos": "legacy",
                "dtype": "float16", "quant": "none", "repeat_identical": True, "n_layers": LAYERS[fam],
                "scanner_sha256": "x", "prompts": ps}))


def test_planted_patterns_are_found(tmp_path):
    write(tmp_path, {"gemma": (.02, .3), "llama": (.2, .05), "qwen": (.1, .1)}, artifact=True)
    r = A.analyze(tmp_path)
    assert {f: v["verdict"] for f, v in r["H3_case4_patterns"].items()} == dict.fromkeys(A.PAIRS, "generalizes")
    assert r["H1_artifact"]["first_token_explains_artifact"]
    assert all(k["reliable"] for m in r["H2_reliability"].values() for k in m.values())


def test_absent_and_reversed_patterns(tmp_path):
    write(tmp_path, {"gemma": (.3, .05), "llama": (.1, .1), "qwen": (.05, .3)}, noise=3)
    r = A.analyze(tmp_path)
    h = r["H3_case4_patterns"]
    assert (h["gemma"]["verdict"], h["llama"]["verdict"], h["qwen"]["verdict"]) == (
        "reversed", "not supported", "changed")
    assert not any(k["reliable"] for m in r["H2_reliability"].values() for k in m.values())


def test_missing_model_stops(tmp_path):
    write(tmp_path, dict.fromkeys(A.PAIRS, (.1, .1)), drop="google/gemma-2-2b-it")
    with pytest.raises(SystemExit, match="missing"):
        A.analyze(tmp_path)


def test_statistics():
    assert A.sign_flip_p([1, 1, 1, 1], 1) == 1 / 16 and A.sign_flip_p([-1] * 4, 1) == 1
    assert A.holm({"a": .01, "b": .04}) == {"a": .02, "b": .04}
    assert A.spearman([1, 2, 3], [3, 2, 1]) == -1 and A.ranks([5, 5, 1]) == [1.5, 1.5, 0]


def test_prompts_are_balanced():
    from collections import Counter
    assert set(Counter(p["domain"] for p in PROMPTS).values()) == {15}
    assert set(Counter(p["item"] for p in PROMPTS).values()) == {3}
