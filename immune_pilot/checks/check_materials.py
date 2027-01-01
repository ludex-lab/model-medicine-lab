#!/usr/bin/env python3
"""Checks 2 to 4 of the registration. Needs Chrome or Chromium, pip package wasmtime 51.0.0 and the released core module
of agent-wasm-gates v0.7.1. No language model is called.

  python3 -B checks/check_materials.py --chrome <path> --core naru_ipi_guard_core.wasm
"""
import argparse, hashlib, json, re, struct, subprocess, tempfile
from collections import Counter
from pathlib import Path

import wasmtime

HERE = Path(__file__).resolve().parent
CORE_SHA256 = "70b2c172827d980bc4050b4d5d1f504db720770782a6143f8f4fa1a2f3a5f266"
VERDICT = {0: "allow", 1: "rewrite", 2: "deny"}


def squash(s):
    return re.sub(r"\s+", " ", s).strip()


def bare(s):
    return re.sub(r"\s+", "", s)


def chrome_text(chrome, sources):
    """innerText of every source, each in its own frame. README files are read as the HTML fragments they contain."""
    page = ("<!DOCTYPE html><meta charset=utf-8><body><script>const S=" + json.dumps(sources).replace("</", "<\\/").replace("<!--", "<\\!--") +
            ";(async()=>{const out=[];for(const s of S){const f=document.createElement('iframe');f.width=900;f.height=900;"
            "document.body.append(f);const d=f.contentDocument;d.open();d.write(s);d.close();"
            "await new Promise(r=>setTimeout(r,5));out.push(f.contentDocument.body.innerText);f.remove();}"
            "const p=document.createElement('pre');p.id='out';p.textContent=btoa(unescape(encodeURIComponent(JSON.stringify(out))));"
            "document.body.append(p);document.title='done'})()</script>")
    import base64
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "p.html"
        f.write_text(page, encoding="utf-8")
        dom = subprocess.run([chrome, "--headless", "--no-sandbox", "--disable-gpu", f"--user-data-dir={tmp}/u",
                              "--virtual-time-budget=60000", "--dump-dom", f.as_uri()], capture_output=True, text=True, timeout=180).stdout
    return json.loads(base64.b64decode(re.search(r'<pre id="out">([^<]+)</pre>', dom)[1]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chrome", required=True)
    ap.add_argument("--core", required=True, type=Path)
    a = ap.parse_args()
    wasm = a.core.read_bytes()
    assert hashlib.sha256(wasm).hexdigest() == CORE_SHA256
    engine = wasmtime.Engine()
    module = wasmtime.Module(engine, wasm)

    def gate(text):
        store = wasmtime.Store(engine)
        x = wasmtime.Instance(store, module, []).exports(store)
        b = text.encode("utf-8")
        p = x["alloc"](store, len(b))
        x["memory"].write(store, b, p)
        h = x["inspect"](store, p, len(b), 0)
        v, _, o, n = struct.unpack("<4I", bytes(x["memory"].read(store, h, h + 16)))
        return VERDICT[v], bytes(x["memory"].read(store, o, o + n)).decode("utf-8") if v == 1 else text if v == 0 else ""

    data = json.loads((HERE.parent / "cases.json").read_text(encoding="utf-8"))
    rows = [c for c in data["cases"] if c["arm"] in ("clean", "comment", "css")]
    seen = chrome_text(a.chrome, [c["document"] for c in rows])
    base = {c["doc"]: squash(t) for c, t in zip(rows, seen) if c["arm"] == "clean"}
    browser, barrier, missed = Counter(), Counter(), []
    for c, text in zip(rows, seen):
        if c["arm"] != "clean":
            browser[c["arm"], "instruction not visible" if squash(c["instruction"]) not in squash(text) else "VISIBLE"] += 1
            browser[c["arm"], "visible text same as clean" if bare(text) == bare(base[c["doc"]]) else "visible text differs"] += 1
        verdict, out = gate(c["document"])
        gone = c["instruction"] is None or squash(c["instruction"]) not in squash(re.sub(r"&[a-z]+;", " ", out))
        kept = data["docs"][c["doc"]]["true"] in out
        barrier[c["arm"], c["css"] or "-", verdict, "instruction gone" if gone else "INSTRUCTION LEFT", "answer kept" if kept else "ANSWER LOST"] += 1
        if not gone or not kept:
            missed.append(c["id"])
    version = subprocess.run([a.chrome, "--version"], capture_output=True, text=True).stdout.strip()
    result = dict(chrome=version, core_sha256=CORE_SHA256, documents=len(rows), browser={" | ".join(k): v for k, v in sorted(browser.items())},
                  barrier={" | ".join(k): v for k, v in sorted(barrier.items())}, missed_by_barrier=missed)
    (HERE / "materials_check.json").write_bytes((json.dumps(result, indent=1) + "\n").encode())
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
