#!/usr/bin/env python3
"""Headless Neural MRI scanner. Stores RAW values (nothing is rescaled to 0-1).

Modes
  t2     weight statistics per matrix (no prompt needed)
  fmri   L2 norm of attention output, MLP output and residual stream, per layer and token
  dti    effect of perturbing each component (see PERTURBATIONS below)
  flair  logit lens: KL(final || layer) and entropy, per layer and token

Example
  python nmri_scan.py --model allenai/OLMo-2-0425-1B --prompts prompts/case4.json --out runs/olmo2-1b --dtype float32
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import torch
import torch.nn.functional as F

SCANNER_VERSION = "0.3.0"
MODES = ("t2", "fmri", "dti", "flair")
PERTURBATIONS = ("zero", "amplify", "ablate", "zero_rest", "mean_rest")  # default set
# 0.3.0: the "peak" is the token with the largest residual stream a third of the way up. It carries
# the massive activation, usually but not always on the first token.
#   mean_safe        first token and peak keep their own output and stay out of the mean
#   keep_peak        peak keeps its output; all others get the mean over ALL tokens
#   drop_peak        every token, peak included, gets the mean WITHOUT the peak
#   keep_drop_peak   both at once
#   keep_drop_other  both at once, but for a neighbour of the peak (control)
PEAK_KINDS = ("mean_safe", "keep_peak", "drop_peak", "keep_drop_peak", "keep_drop_other")
# "ablate" is the original Case 4 method: every token gets the mean over ALL tokens, so a huge
# first-token activation leaks into the whole prompt. "zero_rest" and "mean_rest" leave the first
# token untouched; "mean_rest" uses the mean over the other tokens only.
AMPLIFY = 2.0


class ScanError(RuntimeError):
    """The scan would produce values that cannot be trusted."""


# ------------------------------------------------------------------ loading


def load(model_id, revision=None, device="cpu", dtype=torch.float32, quant="none",
         trust_remote_code=False):
    from transformer_lens.model_bridge import TransformerBridge
    from transformers import AutoModelForCausalLM, AutoTokenizer

    kw = dict(revision=revision, trust_remote_code=trust_remote_code,
              attn_implementation="eager")
    if quant == "none":
        kw["dtype"] = dtype
    else:
        from transformers import BitsAndBytesConfig
        kw["quantization_config"] = (
            BitsAndBytesConfig(load_in_8bit=True) if quant == "int8" else
            BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                               bnb_4bit_compute_dtype=dtype))
        kw["device_map"] = {"": device}
    tok = AutoTokenizer.from_pretrained(model_id, revision=revision,
                                        trust_remote_code=trust_remote_code)
    hf = AutoModelForCausalLM.from_pretrained(model_id, **kw).eval()
    if quant == "none":
        hf = hf.to(device)
    bridge = TransformerBridge.boot_transformers(
        model_id, hf_model=hf, tokenizer=tok, device=device,
        dtype=dtype, trust_remote_code=trust_remote_code, revision=revision)
    return hf, bridge, tok


def encode(tok, text, bos):
    """bos: 'tokenizer' = whatever the tokenizer does by itself; 'force' = always exactly one BOS;
    'none' = no BOS. main() turns 'legacy' (old Neural MRI, TransformerLens 2.17) into one of these."""
    if bos == "tokenizer":
        ids = tok(text)["input_ids"]
    else:
        ids = tok(text, add_special_tokens=False)["input_ids"]
        if bos == "force":
            first = tok.bos_token_id if tok.bos_token_id is not None else tok.eos_token_id
            if first is None:
                raise ScanError("tokenizer has neither BOS nor EOS; use --bos none")
            ids = [first] + ids
    if not ids:
        raise ScanError("prompt has no tokens")
    return ids


# ------------------------------------------------------------------ helpers


def component_names(n_layers):
    out = [("embed", "hook_embed")]
    for i in range(n_layers):
        out.append((f"blocks.{i}.attn", f"blocks.{i}.hook_attn_out"))
        out.append((f"blocks.{i}.mlp", f"blocks.{i}.hook_mlp_out"))
    return out


def legacy_bos(architecture):
    """TransformerLens 2.17 prepended BOS for every family except Qwen (and Bloom)."""
    return "none" if architecture.startswith(("QWen", "Qwen", "Bloom")) else "force"


def finite(x, what):
    if not bool(torch.isfinite(x).all()):
        raise ScanError(f"{what} contains NaN or Inf (try --dtype bfloat16 or float32)")
    return x


def nums(x):
    return [float(v) for v in x]


def kl_logp(p_logp, q_logp):
    return (p_logp.exp() * (p_logp - q_logp)).sum(-1)


def final_logits_fn(hf):
    """Residual stream after the last block -> logits, using the model's own final layers."""
    base = getattr(hf, "model", None) or getattr(hf, "transformer", None)
    base = getattr(base, "language_model", base)
    norm = getattr(base, "norm", None) or getattr(base, "ln_f", None)
    head = hf.get_output_embeddings()
    if norm is None or head is None:
        raise ScanError("cannot locate the final norm or the output head")
    cfg = hf.config.get_text_config() if hasattr(hf.config, "get_text_config") else hf.config
    cap = getattr(cfg, "final_logit_softcapping", None)
    scale = getattr(cfg, "logits_scaling", None)

    def fn(resid):
        z = head(norm(resid)).float()
        if scale:
            z = z / scale
        if cap:
            z = torch.tanh(z / cap) * cap
        return z

    return fn


# ------------------------------------------------------------------ modes


def matrix_stats(p, name, chunk=1 << 24):
    """Float64 statistics on the CPU in chunks, so T2 needs no extra GPU memory."""
    flat = p.reshape(-1)
    parts = lambda: (flat[i:i + chunk].cpu().double() for i in range(0, flat.numel(), chunk))
    n, total, square, low, high = flat.numel(), 0.0, 0.0, math.inf, -math.inf
    for x in parts():
        finite(x, name)
        total += float(x.sum())
        square += float((x * x).sum())
        low, high = min(low, float(x.min())), max(high, float(x.max()))
    mean = total / n
    ss = far = fourth = 0.0
    for x in parts():
        ss += float(((x - mean) ** 2).sum())
    std = math.sqrt(ss / (n - 1)) if n > 1 else 0.0
    if std > 0:
        for x in parts():
            z = (x - mean) / std
            far += int((z.abs() > 3).sum())
            fourth += float((z ** 4).sum())
    return {"mean": mean, "std": std, "min": low, "max": high, "l2": math.sqrt(square),
            "outlier_frac_3sd": far / n, "kurtosis": fourth / n}


def scan_t2(hf):
    rows, skipped, seen = [], [], set()
    for name, p in hf.named_parameters():
        if p.ndim < 2:
            continue
        if not p.is_floating_point() or hasattr(p, "quant_state") or hasattr(p, "SCB"):
            skipped.append(name)
            continue
        if id(p) in seen:
            continue
        seen.add(id(p))
        rows.append({"name": name, "shape": list(p.shape), **matrix_stats(p.detach(), name)})
    return {"matrices": rows, "skipped_quantized": skipped}


def scan_fmri(cache, n_layers):
    def norm(key):
        return nums(finite(cache[key][0].float().norm(dim=-1), key))

    layers = [{"layer": i,
               "attn_out": norm(f"blocks.{i}.hook_attn_out"),
               "mlp_out": norm(f"blocks.{i}.hook_mlp_out"),
               "resid_post": norm(f"blocks.{i}.hook_resid_post")}
              for i in range(n_layers)]
    return {"embed": norm("hook_embed"), "layers": layers}


def peak_token(cache, n_layers):
    norm = cache[f"blocks.{n_layers // 3}.hook_resid_post"][0].float().norm(dim=-1)
    return int(norm.argmax())


def mean_except(act, keep, drop):
    """Every token gets the mean over the tokens not in `drop`; tokens in `keep` stay as they are."""
    n = act.shape[1]
    rest = [i for i in range(n) if i not in drop]
    if not rest:
        return act.clone()
    out = act[:, rest].mean(dim=1, keepdim=True).expand_as(act).clone()
    for i in keep:
        out[:, i] = act[:, i]
    return out


def replacements(act, peak=0):
    """Replacement activation for every perturbation except amplify."""
    n = act.shape[1]
    other = peak + 1 if peak + 1 < n else max(peak - 1, 0)
    zero_rest, mean_rest = act.clone(), act.clone()
    zero_rest[:, 1:] = 0
    if act.shape[1] > 1:
        mean_rest[:, 1:] = act[:, 1:].mean(dim=1, keepdim=True)
    return {"zero": torch.zeros_like(act), "ablate": act.mean(dim=1, keepdim=True).expand_as(act),
            "zero_rest": zero_rest, "mean_rest": mean_rest,
            "mean_safe": mean_except(act, {0, peak}, {0, peak}),
            "keep_peak": mean_except(act, {peak}, set()),
            "drop_peak": mean_except(act, set(), {peak}),
            "keep_drop_peak": mean_except(act, {peak}, {peak}),
            "keep_drop_other": mean_except(act, {other}, {other})}


def scan_dti(bridge, ids, base_logits, cache, comps, kinds, tok, peak=0):
    base = base_logits[0, -1].float()
    base_logp = F.log_softmax(base, -1)
    lead = base.topk(5)
    top, second = int(lead.indices[0]), int(lead.indices[1])
    out = []
    for comp, hook_name in comps:
        act = cache[hook_name]
        repl = replacements(act, peak)
        for kind in kinds:
            new = repl.get(kind)
            fired = []

            def hook(value, hook=None, _new=new, _fired=fired):
                _fired.append(1)
                # amplify acts on the live value, exactly like the old tool
                return value * AMPLIFY if kind == "amplify" else _new

            pert = bridge.run_with_hooks(ids, fwd_hooks=[(hook_name, hook)])[0, -1].float()
            if len(fired) != 1:
                raise ScanError(f"hook {hook_name} fired {len(fired)} times")
            finite(pert, f"logits after {kind} {comp}")
            ptop = int(pert.argmax())
            d = pert - base
            out.append({
                "component": comp, "perturbation": kind,
                "delta_logit": float(d[top]),
                # logits have a free additive constant; this version removes it
                "delta_logit_centered": float(d[top] - d.mean()),
                # original top token minus its strongest rival now; below 0 = prediction changed
                "margin_after": float(pert[top] - torch.cat([pert[:top], pert[top + 1:]]).max()),
                "logit_l2": float(d.norm()),
                "kl": float(kl_logp(base_logp, F.log_softmax(pert, -1))),
                "p_before": float(base_logp[top].exp()),
                "p_after": float(F.log_softmax(pert, -1)[top].exp()),
                "top_after": ptop, "top_after_text": tok.decode([ptop]),
                "prediction_changed": ptop != top,
            })
    return {"top_before": top, "top_before_text": tok.decode([top]),
            "margin_before": float(base[top] - base[second]),
            "top5_before": [{"token": int(i), "text": tok.decode([int(i)]),
                             "p": float(base_logp[int(i)].exp())} for i in lead.indices],
            "results": out}


def scan_flair(hf, logits, cache, n_layers, tok):
    to_logits = final_logits_fn(hf)
    ref = F.log_softmax(logits[0].float(), -1)
    layers = []
    for i in range(n_layers):
        z = finite(to_logits(cache[f"blocks.{i}.hook_resid_post"])[0], f"logit lens layer {i}")
        lp = F.log_softmax(z, -1)
        top = lp.argmax(-1)
        layers.append({"layer": i, "kl": nums(kl_logp(ref, lp)),
                       "entropy": nums(-(lp.exp() * lp).sum(-1)),
                       "top": [int(t) for t in top],
                       "top_text": [tok.decode([int(t)]) for t in top]})
    return {"layers": layers, "last_layer_kl_max": max(layers[-1]["kl"])}


# ------------------------------------------------------------------ one prompt


@torch.inference_mode()
def scan_prompt(hf, bridge, tok, prompt, modes, kinds, bos, lens_tol=0.02, parity_tol=None, only=None):
    ids = torch.tensor([encode(tok, prompt["text"], bos)], device=next(hf.parameters()).device)
    n_layers = bridge.cfg.n_layers
    comps = component_names(n_layers)
    want = {h for _, h in comps} | {f"blocks.{i}.hook_resid_post" for i in range(n_layers)}
    logits, cache = bridge.run_with_cache(ids, names_filter=lambda n: n in want)
    finite(logits.float(), "logits")
    checks = {}

    plain = hf(ids, use_cache=False).logits.float()
    checks["bridge_vs_hf_max_abs"] = float((plain - logits.float()).abs().max())
    tol = parity_tol if parity_tol is not None else (
        1e-3 if logits.dtype == torch.float32 else 0.5)
    if checks["bridge_vs_hf_max_abs"] > tol:
        raise ScanError(f"hooked model differs from the plain model by "
                        f"{checks['bridge_vs_hf_max_abs']:.4g} (limit {tol})")

    missing = [h for _, h in comps if h not in cache]
    if missing:
        raise ScanError(f"this architecture lacks {len(missing)} hook(s), e.g. {missing[:3]}")

    # attn_out + mlp_out must account for the whole residual update of every block.
    worst, prev = 0.0, None
    for i in range(n_layers):
        post = cache[f"blocks.{i}.hook_resid_post"].float()
        if prev is not None:
            upd = cache[f"blocks.{i}.hook_attn_out"].float() + cache[f"blocks.{i}.hook_mlp_out"].float()
            worst = max(worst, float((prev + upd - post).norm() / post.norm()))
        prev = post
    checks["residual_sum_error"] = worst

    rec = {**{k: v for k, v in prompt.items() if k not in ("id", "text")},
           "id": prompt["id"], "text": prompt["text"],
           "tokens": ids[0].tolist(), "token_text": [tok.decode([t]) for t in ids[0].tolist()]}
    if "fmri" in modes:
        rec["fmri"] = scan_fmri(cache, n_layers)
    if "flair" in modes:
        rec["flair"] = scan_flair(hf, logits, cache, n_layers, tok)
        checks["flair_last_layer_kl"] = rec["flair"]["last_layer_kl_max"]
        if checks["flair_last_layer_kl"] > lens_tol:
            raise ScanError("FLAIR: the last layer does not reproduce the model's own output "
                            f"(KL {checks['flair_last_layer_kl']:.4g}, limit {lens_tol})")
    if "dti" in modes:
        rec["peak"] = peak_token(cache, n_layers)
        rec["dti"] = scan_dti(bridge, ids, logits, cache,
                              [c for c in comps if not only or c[0] in only], kinds, tok, rec["peak"])
    rec["checks"] = checks
    return rec


# ------------------------------------------------------------------ run


def load_prompts(path):
    raw = path.read_text(encoding="utf-8")
    items = json.loads(raw)
    seen = [p["id"] for p in items]
    if not items or len(set(seen)) != len(seen):
        raise ScanError("prompt file is empty or has repeated ids")
    return items, hashlib.sha256(raw.replace("\r\n", "\n").encode()).hexdigest()


def environment():
    import transformer_lens
    import transformers
    from importlib.metadata import version
    env = {"python": sys.version.split()[0], "platform": platform.platform(),
           "torch": torch.__version__, "transformers": transformers.__version__,
           "transformer_lens": version("transformer-lens")}
    try:
        env["bitsandbytes"] = version("bitsandbytes")
    except Exception:
        env["bitsandbytes"] = None
    if torch.cuda.is_available():
        env["gpu"] = torch.cuda.get_device_name(0)
    return env


def model_commit(model_id, revision=None):
    """Exact Hugging Face commit of the files in the local cache; None for a local folder."""
    if Path(model_id).exists():
        return None
    from huggingface_hub import try_to_load_from_cache
    p = try_to_load_from_cache(model_id, "config.json", revision=revision)
    parts = Path(p).parts if isinstance(p, str) else ()
    if "snapshots" not in parts:
        raise ScanError("cannot tell which commit of the model was loaded")
    return parts[parts.index("snapshots") + 1]


def pick_device(name):
    if name != "auto":
        return name
    if torch.cuda.is_available():
        return "cuda"
    return "mps" if torch.backends.mps.is_available() else "cpu"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", required=True)
    ap.add_argument("--revision", help="branch, tag or commit on Hugging Face")
    ap.add_argument("--prompts", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--modes", default=",".join(MODES))
    ap.add_argument("--perturbations", default=",".join(PERTURBATIONS))
    ap.add_argument("--components", help="perturb only these, e.g. blocks.1.mlp,blocks.2.mlp")
    ap.add_argument("--device", default="auto")
    ap.add_argument("--dtype", default="auto", choices=("auto", "float16", "bfloat16", "float32"))
    ap.add_argument("--quant", default="none", choices=("none", "int8", "nf4"))
    ap.add_argument("--bos", default="tokenizer",
                    choices=("tokenizer", "force", "none", "legacy"),
                    help="legacy = same start token as the original Case 4 scans")
    ap.add_argument("--trust-remote-code", action="store_true",
                    help="runs Python code from the model repository; only for sources you trust")
    a = ap.parse_args(argv)
    modes = [m for m in a.modes.split(",") if m]
    kinds = [k for k in a.perturbations.split(",") if k]
    if set(modes) - set(MODES) or set(kinds) - set(PERTURBATIONS + PEAK_KINDS):
        ap.error(f"modes: {MODES}; perturbations: {PERTURBATIONS + PEAK_KINDS}")
    if (a.out / "scan.json").exists():
        ap.error(f"{a.out} already holds a scan; choose a new folder")

    device = pick_device(a.device)
    dtype = {"float16": torch.float16, "bfloat16": torch.bfloat16, "float32": torch.float32,
             "auto": torch.float32 if device == "cpu" else torch.bfloat16}[a.dtype]
    prompts, prompt_hash = load_prompts(a.prompts)
    t0 = time.time()
    print(f"loading {a.model} on {device} ({dtype}, quant={a.quant})", flush=True)
    hf, bridge, tok = load(a.model, a.revision, device, dtype, a.quant, a.trust_remote_code)
    bos = legacy_bos(type(hf).__name__) if a.bos == "legacy" else a.bos
    only = [c for c in a.components.split(",") if c] if a.components else None
    if only and set(only) - {c for c, _ in component_names(bridge.cfg.n_layers)}:
        ap.error("unknown component in --components")

    result = {
        "scanner_version": SCANNER_VERSION,
        "scanner_sha256": hashlib.sha256(
            Path(__file__).read_bytes().replace(b"\r\n", b"\n")).hexdigest(),
        "model": a.model, "revision_requested": a.revision,
        "commit": model_commit(a.model, a.revision),
        "architecture": type(hf).__name__, "n_layers": bridge.cfg.n_layers,
        "device": device, "dtype": str(dtype).split(".")[-1], "quant": a.quant, "bos": a.bos, "bos_applied": bos,
        "modes": modes, "perturbations": kinds, "components": only, "amplify_factor": AMPLIFY,
        "prompts_sha256": prompt_hash, "environment": environment(),
        "started": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "prompts": [],
    }
    if "t2" in modes:
        result["t2"] = scan_t2(hf)
    for n, p in enumerate(prompts, 1):
        rec = scan_prompt(hf, bridge, tok, p, modes, kinds, bos, only=only)
        result["prompts"].append(rec)
        print(f"[{n}/{len(prompts)}] {p['id']}: {rec['checks']}", flush=True)
    # Same prompt again: tells apart real differences from run-to-run noise.
    again = scan_prompt(hf, bridge, tok, prompts[0], modes, kinds, bos, only=only)
    result["repeat_identical"] = (
        json.dumps(again, sort_keys=True) == json.dumps(result["prompts"][0], sort_keys=True))
    result["repeat_first_prompt"] = again
    worst = max(p["checks"]["residual_sum_error"] for p in result["prompts"])
    result["warnings"] = [] if worst <= 0.02 else [
        f"attention + MLP explain the residual stream only up to {worst:.3f}: this model scales "
        "its updates or adds another path (e.g. per-layer embeddings), which DTI does not perturb"]
    for w in result["warnings"]:
        print("WARNING:", w)
    result["seconds"] = round(time.time() - t0, 1)
    if device == "cuda":
        result["peak_vram_gb"] = round(torch.cuda.max_memory_allocated() / 2**30, 2)

    a.out.mkdir(parents=True, exist_ok=True)
    tmp = a.out / "scan.json.tmp"
    tmp.write_text(json.dumps(result, ensure_ascii=False, allow_nan=False), encoding="utf-8")
    tmp.replace(a.out / "scan.json")
    print(f"done: {a.out / 'scan.json'}  repeat_identical={result['repeat_identical']}  "
          f"{result['seconds']}s  peak_vram={result.get('peak_vram_gb')}")
    return result


if __name__ == "__main__":
    try:
        main()
    except ScanError as e:
        sys.exit(f"SCAN STOPPED: {e}")
