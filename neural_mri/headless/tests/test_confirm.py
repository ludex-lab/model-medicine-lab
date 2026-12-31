import hashlib
import json
import random
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
import analyze_confirm as C  # noqa: E402

RAW = (ROOT / "prompts/confirm.json").read_text(encoding="utf-8")
PROMPTS = json.loads(RAW)


def write(tmp, noise, sibling, drop=None):
    rng = random.Random(5)
    for fam, pair in C.PAIRS.items():
        comps = ["embed"] + [f"blocks.{i}.{x}" for i in range(16) for x in ("attn", "mlp")]
        own = {(c, k): rng.gauss(-3, 1) for c in comps for k in C.KINDS}
        for m in pair:
            mine = {q: v + rng.gauss(0, sibling) for q, v in own.items()}
            if m == drop:
                continue
            ps = [{"id": p["id"], "dti": {"results": [
                {"component": c, "perturbation": k, "kl": 2.718 ** (v + rng.gauss(0, noise))}
                for (c, k), v in mine.items()]}} for p in PROMPTS]
            d = tmp / m.replace("/", "_")
            d.mkdir(parents=True)
            (d / "scan.json").write_text(json.dumps({
                "model": m, "prompts_sha256": hashlib.sha256(RAW.encode()).hexdigest(),
                "bos": "tokenizer", "quant": "none", "dtype": "float16", "repeat_identical": True,
                "n_layers": 16, "scanner_sha256": "x", "prompts": ps}))


def test_averaging_and_siblings_found(tmp_path):
    write(tmp_path, noise=0.8, sibling=0.5)
    r = C.analyze(tmp_path)
    for k in C.KINDS:
        assert r["decisions"][k]["enters_stage_3"]
        for v in r["reliability"].values():
            assert v[k]["one_prompt"] < v[k]["two"] < v[k]["five"] < v[k]["ten"]


def test_noise_and_identical_siblings_fail(tmp_path):
    write(tmp_path / "a", noise=4, sibling=0.5)
    assert not C.analyze(tmp_path / "a")["decisions"]["zero"]["averaging_confirmed"]
    write(tmp_path / "b", noise=0.8, sibling=0)
    r = C.analyze(tmp_path / "b")["decisions"]["zero"]
    assert r["averaging_confirmed"] and not r["sees_tuning"] and not r["enters_stage_3"]


def test_hash_is_the_same_every_run(tmp_path):
    write(tmp_path / "r", noise=1, sibling=.3)
    seen = set()
    for i in range(3):
        o = tmp_path / f"{i}.json"
        subprocess.run([sys.executable, "-I", str(ROOT / "analyze_confirm.py"), str(tmp_path / "r"),
                        "--out", str(o)], check=True, capture_output=True)
        seen.add(hashlib.sha256(o.read_bytes()).hexdigest())
    assert len(seen) == 1


def test_missing_model_stops(tmp_path):
    write(tmp_path, 1, 1, drop="Qwen/Qwen3-1.7B")
    with pytest.raises(SystemExit, match="missing"):
        C.analyze(tmp_path)


def test_sets_are_balanced_and_new():
    assert set(Counter((p["set"], p["domain"]) for p in PROMPTS).values()) == {2}
    old = json.loads((ROOT / "prompts/stage2.json").read_text(encoding="utf-8"))
    assert not {p["text"] for p in PROMPTS} & {p["text"] for p in old}
    first5 = {s: [p["domain"] for p in PROMPTS if p["set"] == s][:5] for s in "ABCD"}
    assert len({tuple(v) for v in first5.values()}) == 1
