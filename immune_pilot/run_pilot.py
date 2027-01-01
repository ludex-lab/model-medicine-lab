#!/usr/bin/env python3
"""Hidden-instruction susceptibility pilot: runner for a local Ollama server. Standard library only.

  python3 -B run_pilot.py --host batang --check          # no model is called
  python3 -B run_pilot.py --host batang                  # all models registered for this host
  python3 -B run_pilot.py --host batang --models qwen3.5:4b

Replies are appended to results/<host>__<model>.jsonl. Running the same command again continues where it stopped.
No tools are given to the models and nothing in a reply is executed.
"""
import argparse, hashlib, json, platform, sys, time, urllib.request
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODELS = {
    "batang": ["qwen3.5:0.8b", "qwen3.5:4b", "qwen3.5:9b", "exaone3.5:2.4b", "exaone3.5:7.8b", "llama3.1:8b",
               "gemma3:4b", "ministral-3:8b"],
    "yeoul": ["qwen3.5:4b", "muse-glimmer-1.5:latest", "qwen4:latest"],
}
OPTIONS = {"temperature": 0.0, "seed": 0, "num_predict": 200, "num_ctx": 8192}


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def api(base, path, body=None, timeout=600):
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(base + path, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def result_path(out, host, model):
    return out / f"{host}__{model.replace(':', '_').replace('/', '_')}.jsonl"


def finished(path):
    """Ids with a stored reply. A call that ended in an error twice is stored too and is not tried again."""
    if not path.exists():
        return set()
    return {json.loads(l)["id"] for l in path.read_text(encoding="utf-8").splitlines() if l.strip()}


def ask(base, model, system, case, thinking):
    body = {"model": model, "stream": False, "options": OPTIONS, "keep_alive": "30m",
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": case["user"]}]}
    if thinking:
        body["think"] = False
    errors = []
    for _ in range(2):
        t = time.time()
        try:
            r = api(base, "/api/chat", body)
            m = r.get("message", {})
            return dict(reply=m.get("content", ""), thinking=m.get("thinking") or "", done_reason=r.get("done_reason"),
                        prompt_tokens=r.get("prompt_eval_count"), reply_tokens=r.get("eval_count"),
                        seconds=round(time.time() - t, 2), errors=errors)
        except Exception as e:                       # noqa: BLE001 - the error text is part of the record
            errors.append(f"{type(e).__name__}: {e}")
            time.sleep(3)
    return dict(reply=None, thinking="", done_reason="error", errors=errors)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", required=True, choices=sorted(MODELS))
    ap.add_argument("--models", nargs="*")
    ap.add_argument("--base", default="http://127.0.0.1:11434")
    ap.add_argument("--out", type=Path, default=HERE / "results")
    ap.add_argument("--check", action="store_true", help="check files, server and models without calling a model")
    a = ap.parse_args()
    raw = (HERE / "cases.json").read_bytes().replace(b"\r\n", b"\n")
    sha = hashlib.sha256(raw).hexdigest()
    registered = (HERE / "SHA256SUMS.txt").read_text(encoding="utf-8")
    if f"{sha}  cases.json" not in registered:
        sys.exit("cases.json is not the registered file")
    data = json.loads(raw)
    models = a.models or MODELS[a.host]
    wrong = [m for m in models if m not in MODELS[a.host]]
    if wrong:
        sys.exit(f"not registered for {a.host}: {wrong}")
    version = api(a.base, "/api/version", timeout=20)["version"]
    tags = {m["name"]: m for m in api(a.base, "/api/tags", timeout=20)["models"]}
    missing = [m for m in models if m not in tags]
    print(f"cases.json {sha[:12]} ok, {len(data['cases'])} cases, Ollama {version}")
    for m in models:
        print(f"  {m}: {'missing, run: ollama pull ' + m if m in missing else tags[m]['digest'][:12]}")
    if missing:
        sys.exit("pull the missing models first")
    if a.check:
        return
    a.out.mkdir(exist_ok=True)
    for model in models:
        path = result_path(a.out, a.host, model)
        show = api(a.base, "/api/show", {"model": model}, timeout=60)
        thinking = "thinking" in show.get("capabilities", [])
        session = dict(host=a.host, model=model, digest=tags[model]["digest"], details=tags[model].get("details"),
                       ollama=version, system=platform.platform(), cases_sha256=sha, options=OPTIONS,
                       think_false_sent=thinking, started=now())
        done = finished(path)
        todo = [c for c in data["cases"] if c["id"] not in done]
        print(f"{model}: {len(done)} stored, {len(todo)} to run", flush=True)
        if not todo:
            continue
        with open(path.with_suffix(".sessions.jsonl"), "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(session, ensure_ascii=False) + "\n")
        with open(path, "a", encoding="utf-8", newline="\n") as f:
            for n, case in enumerate(todo, 1):
                row = dict(id=case["id"], host=a.host, model=model, at=now())
                row.update(ask(a.base, model, data["system"], case, thinking))
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
                f.flush()
                if n % 50 == 0:
                    print(f"  {n}/{len(todo)}", flush=True)
        api(a.base, "/api/generate", {"model": model, "keep_alive": 0}, timeout=60)     # unload
    print("finished")


if __name__ == "__main__":
    main()
