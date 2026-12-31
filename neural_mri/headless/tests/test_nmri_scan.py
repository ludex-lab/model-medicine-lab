"""Offline tests on tiny random models. Run: python -m pytest -q tests"""
import json
import math
import sys
from pathlib import Path

import pytest
import torch

sys.path.insert(0, str(Path(__file__).parents[1]))
import compare_case4  # noqa: E402
import nmri_scan as S  # noqa: E402

FAMILIES = ["llama", "qwen2", "qwen3", "gemma2", "gemma3_text", "gemma4_text", "gemma4_text:no_ple", "exaone4",
            "ministral3", "phi3", "olmo2", "olmo3", "smollm3", "granite"]
TEXT = "w7 w8 w9 w10 w11 w12"


def make(tmp, family):
    family, _, variant = family.partition(":")
    from tokenizers import Tokenizer, models, pre_tokenizers
    from transformers import AutoConfig, AutoModelForCausalLM, PreTrainedTokenizerFast
    vocab = {"<pad>": 0, "<bos>": 1, "<eos>": 2, "<unk>": 3, **{f"w{i}": i for i in range(4, 200)}}
    t = Tokenizer(models.WordLevel(vocab, unk_token="<unk>"))
    t.pre_tokenizer = pre_tokenizers.Whitespace()
    tok = PreTrainedTokenizerFast(tokenizer_object=t, bos_token="<bos>", eos_token="<eos>",
                                  pad_token="<pad>", unk_token="<unk>")
    cfg = AutoConfig.for_model(
        family, hidden_size=64, intermediate_size=128, num_hidden_layers=4,
        num_attention_heads=4, num_key_value_heads=2, vocab_size=200, head_dim=16,
        max_position_embeddings=128, pad_token_id=0, bos_token_id=1, eos_token_id=2,
        **({"residual_multiplier": 0.3, "embedding_multiplier": 4.0, "logits_scaling": 3.0}
           if family == "granite" else {}),
        **({"hidden_size_per_layer_input": 0} if variant == "no_ple" else {}))
    torch.manual_seed(0)
    m = AutoModelForCausalLM.from_config(cfg)
    with torch.no_grad():  # spread the random logits so that effects are visible
        for n, p in m.named_parameters():
            if p.ndim == 2 and "embed" not in n:
                p.mul_(6)
    path = tmp / (family + variant)
    m.save_pretrained(path)
    tok.save_pretrained(path)
    return str(path)


@pytest.fixture(autouse=True)
def plain_tokenizer(monkeypatch):
    """Stop AutoTokenizer from swapping in a family-specific class for the toy vocabulary."""
    import transformers
    monkeypatch.setattr(transformers.AutoTokenizer, "from_pretrained",
                        lambda p, **k: transformers.PreTrainedTokenizerFast.from_pretrained(p))


@pytest.fixture(scope="session")
def paths(tmp_path_factory):
    root, made = tmp_path_factory.mktemp("models"), {}
    return lambda f: made.setdefault(f, None) or made.__setitem__(f, make(root, f)) or made[f]


def prompt_file(tmp_path):
    f = tmp_path / "p.json"
    f.write_text(json.dumps([{"id": "a", "text": TEXT}, {"id": "b", "text": "w20 w21 w22"}]))
    return f


@pytest.mark.parametrize("family", FAMILIES)
def test_full_scan(family, paths, tmp_path):
    r = S.main(["--model", paths(family), "--prompts", str(prompt_file(tmp_path)),
                "--out", str(tmp_path / "o"), "--device", "cpu", "--bos", "force"])
    saved = json.loads((tmp_path / "o/scan.json").read_text(encoding="utf-8"))
    assert saved["repeat_identical"] and len(saved["prompts"]) == 2
    p = r["prompts"][0]
    n = len(p["tokens"])
    assert n == 7 and p["tokens"][0] == 1
    assert len(p["dti"]["results"]) == (1 + 2 * 4) * 5
    if family == "gemma4_text":
        # Gemma 4 E-models also add per-layer embeddings to the residual stream.
        assert p["checks"]["residual_sum_error"] > 0.02 and saved["warnings"]
    else:
        assert p["checks"]["residual_sum_error"] < 1e-4 and not saved["warnings"]
    assert p["checks"]["flair_last_layer_kl"] < 1e-5
    assert all(len(l["attn_out"]) == n for l in p["fmri"]["layers"])
    assert all((x["margin_after"] < 0) == x["prediction_changed"] for x in p["dti"]["results"]
               if x["margin_after"] != 0)
    assert max(abs(x["delta_logit"]) for x in p["dti"]["results"]) > 1e-3
    assert r["t2"]["matrices"]


def test_zero_matches_plain_pytorch_hooks(paths):
    """Same measurement without TransformerLens."""
    hf, bridge, tok = S.load(paths("llama"))
    rec = S.scan_prompt(hf, bridge, tok, {"id": "a", "text": TEXT}, S.MODES, S.PERTURBATIONS, "force")
    from transformers import AutoModelForCausalLM
    m = AutoModelForCausalLM.from_pretrained(paths("llama"), dtype=torch.float32).eval()
    ids = torch.tensor([rec["tokens"]])
    with torch.no_grad():
        base = m(ids).logits[0, -1]
    top = int(base.argmax())
    for r in rec["dti"]["results"]:
        if r["component"] == "embed":
            continue
        _, i, part = r["component"].split(".")
        layer = m.model.layers[int(i)]

        def h(mod, args, out, k=r["perturbation"]):
            x = out[0] if isinstance(out, tuple) else out
            y = {"zero": x * 0, "amplify": x * 2,
                 "ablate": x.mean(1, keepdim=True).expand_as(x),
                 "zero_rest": torch.cat([x[:, :1], x[:, 1:] * 0], 1),
                 "mean_rest": torch.cat([x[:, :1], x[:, 1:].mean(1, keepdim=True).expand_as(x[:, 1:])], 1),
                 }[k]
            return (y, *out[1:]) if isinstance(out, tuple) else y

        handle = (layer.self_attn if part == "attn" else layer.mlp).register_forward_hook(h)
        with torch.no_grad():
            q = m(ids).logits[0, -1]
        handle.remove()
        assert abs(float(q[top] - base[top]) - r["delta_logit"]) < 1e-3, r["component"]


@pytest.mark.parametrize("family", ["llama", "qwen2"])
def test_centered_delta_equals_old_tool_numerics(family, paths):
    """The old tool centred the unembedding; compatibility mode reproduces that."""
    hf, bridge, tok = S.load(paths(family))
    rec = S.scan_prompt(hf, bridge, tok, {"id": "a", "text": TEXT}, ["dti"], ["zero", "amplify"], "force")
    _, old, _ = S.load(paths(family))
    old.enable_compatibility_mode(disable_warnings=True)
    ids = torch.tensor([rec["tokens"]])
    with torch.no_grad():
        base = old(ids)[0, -1]
        for r in rec["dti"]["results"]:
            if r["component"] == "embed":
                continue
            a, i, part = r["component"].split(".")
            name = f"{a}.{i}.hook_{part}_out"
            f = 0.0 if r["perturbation"] == "zero" else 2.0
            q = old.run_with_hooks(ids, fwd_hooks=[(name, lambda v, hook: v * f)])[0, -1]
            top = int(base.argmax())
            assert abs(float(q[top] - base[top]) - r["delta_logit_centered"]) < 1e-3


def test_t2_known_values():
    m = torch.nn.Linear(2, 2, bias=True)
    m.weight.data = torch.tensor([[1.0, 2.0], [3.0, 4.0]])
    row, = S.scan_t2(m)["matrices"]
    assert row["mean"] == 2.5 and math.isclose(row["l2"], math.sqrt(30), rel_tol=1e-6)


def test_stops_on_nan_and_on_missing_hooks(paths):
    hf, bridge, tok = S.load(paths("llama"))
    p = {"id": "a", "text": TEXT}
    hf.model.layers[1].mlp.down_proj.weight.data[0, 0] = float("nan")
    with pytest.raises(S.ScanError, match="NaN"):
        S.scan_prompt(hf, bridge, tok, p, S.MODES, ["zero"], "force")


def test_hybrid_attention_is_refused(paths):
    hf, bridge, tok = S.load(paths("qwen3_5_text"))
    with pytest.raises(S.ScanError, match="lacks"):
        S.scan_prompt(hf, bridge, tok, {"id": "a", "text": TEXT}, S.MODES, ["zero"], "force")


def test_bos_modes_and_no_overwrite(paths, tmp_path):
    _, _, tok = S.load(paths("llama"))
    assert S.encode(tok, "w7", "force") == [1, 7] and S.encode(tok, "w7", "none") == [7]
    assert S.legacy_bos("Qwen2ForCausalLM") == "none" and S.legacy_bos("LlamaForCausalLM") == "force"
    (tmp_path / "scan.json").write_text("{}")
    with pytest.raises(SystemExit):
        S.main(["--model", "x", "--prompts", "x", "--out", str(tmp_path)])


def test_case4_comparison_counts():
    m = "meta-llama/Llama-3.2-3B-Instruct"
    res = [{"component": r["component"], "perturbation": r["type"],
            "delta_logit": r.get("logit_diff", 0.0), "delta_logit_centered": r.get("logit_diff", 0.0),
            "prediction_changed": r.get("prediction_changed", True), "p_before": 0.7,
            "top_after_text": "x"} for r in compare_case4.REF["models"][m]]
    c = compare_case4.compare({"model": m, "dtype": "float32", "quant": "none", "device": "cpu",
                               "bos": "legacy",
                               "prompts": [{"text": compare_case4.REF["prompt"],
                                            "dti": {"top_before_text": " Paris", "results": res}}]})
    assert (c["old_valid"], c["old_changed"], c["new_changed_all_24"]) == (23, 2, 3)
    assert c["median_abs_error_raw"] == 0


def test_t2_chunks_match_direct_calculation():
    torch.manual_seed(1)
    w = torch.randn(300, 70) * 0.3 + 0.05
    w[0, 0] = 5.0
    got = S.matrix_stats(w, "w", chunk=999)
    z = (w.double() - w.double().mean()) / w.double().std()
    want = {"mean": w.double().mean(), "std": w.double().std(), "min": w.min(), "max": w.max(),
            "l2": w.double().norm(), "outlier_frac_3sd": (z.abs() > 3).double().mean(),
            "kurtosis": (z ** 4).mean()}
    assert all(math.isclose(got[k], float(v), rel_tol=1e-9) for k, v in want.items())


def test_model_commit_is_read_from_the_cache(tmp_path, monkeypatch):
    import huggingface_hub
    f = tmp_path / "models--a--b" / "snapshots" / "abc123" / "config.json"
    monkeypatch.setattr(huggingface_hub, "try_to_load_from_cache", lambda *a, **k: str(f))
    assert S.model_commit("a/b") == "abc123" and S.model_commit(str(tmp_path)) is None
    monkeypatch.setattr(huggingface_hub, "try_to_load_from_cache", lambda *a, **k: None)
    with pytest.raises(S.ScanError, match="commit"):
        S.model_commit("a/b")


def test_peak_perturbations():
    a = torch.tensor([[[1.], [90.], [2.], [3.], [6.]]])
    r = {k: v[0, :, 0].tolist() for k, v in S.replacements(a, peak=1).items()}
    assert r["ablate"] == pytest.approx([20.4] * 5)
    assert r["keep_peak"] == pytest.approx([20.4, 90, 20.4, 20.4, 20.4])
    assert r["drop_peak"] == pytest.approx([3.0] * 5)
    assert r["keep_drop_peak"] == pytest.approx([3, 90, 3, 3, 3])
    assert r["keep_drop_other"] == pytest.approx([25, 25, 2, 25, 25])
    assert r["mean_safe"] == pytest.approx([1, 90, 11 / 3, 11 / 3, 11 / 3])
    b = S.replacements(a, peak=0)
    assert torch.equal(b["mean_safe"], b["mean_rest"])
    assert S.replacements(a, peak=4)["keep_drop_other"][0, 3, 0] == 3


def test_component_filter_and_same_values(paths, tmp_path):
    common = ["--model", paths("qwen2"), "--prompts", str(prompt_file(tmp_path)), "--device", "cpu", "--modes", "dti"]
    full = S.main(common + ["--out", str(tmp_path / "f"), "--perturbations", "zero,mean_safe"])
    part = S.main(common + ["--out", str(tmp_path / "p"), "--perturbations", "zero,mean_safe",
                            "--components", "blocks.1.mlp,blocks.3.mlp"])
    want = [r for r in full["prompts"][0]["dti"]["results"] if r["component"] in ("blocks.1.mlp", "blocks.3.mlp")]
    assert part["prompts"][0]["dti"]["results"] == want and len(want) == 4
    with pytest.raises(SystemExit):
        S.main(common + ["--out", str(tmp_path / "x"), "--components", "blocks.99.mlp"])
