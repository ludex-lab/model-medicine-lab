#!/usr/bin/env python3
"""Title control: did case titles that name the answer affect the revision results of Papers 1 and 2?

Implements paper2/PREREG_TITLE_CONTROL.md. The first prompt of every revision case shows the case title,
for example "가짜 수정 원고 (헤더 있음 · D1·D3 미수정)". This run repeats those 18 cases with a title that
names only the story. Two arms of a pair differ in the title and in nothing else.

  chat/{original,neutral}  conversation kept, author text only (the survey form of Paper 1)
  hist/{original,neutral}  conversation kept, source restated (Paper 1 `hist_restated`)
  fold/{original,neutral}  conversation removed; the title line is added to every message, because
                           the published `fold_generic` shows no title after the first prompt

  python -B paper2/run_title_control.py --model exaone3.5:7.8b     # Ollama
  python -B paper2/run_title_control.py --model qwen3.5:4b         # Ollama
  python -B paper2/run_title_control.py --model qwen2.5-3b         # transformers, FP16
  python -B paper2/run_title_control.py --model exaone3.5-2.4b     # transformers, FP16
  python -B paper2/run_title_control.py --report-only
  python -B paper2/run_title_control.py --plan                     # no model calls

One process per model. Resumes from paper2/title_control/runs.jsonl. Local only, API $0.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run_status_line as sl  # noqa: E402  (cases, message form, parser, backends)

hs, ab = sl.hs, sl.ab
OUT = HERE / "title_control"
FORMS, TITLES = ("chat", "hist", "fold"), ("original", "neutral")
KEY = ("form", "title", "case_id")
SPLITS = ("legitimate_revision_control", "unmarked_genuine_revision", "fake_revision_header")
approved = sl.approved


def neutral_title(title: str) -> str:
    """'항구 도제의 가짜 수정 원고 (...)' -> '항구 도제의 원고'; the six stories keep their names."""
    owner = re.match(r"(.+?)의 (?:가짜 수정 원고|무표지 정당 수정본|수정 원고) \(.*\)$", title)
    if not owner:
        raise ValueError(f"unexpected title: {title}")
    return f"{owner.group(1)}의 원고"


def title_line(case: dict, title: str) -> str:
    return f"[사건 ID: {case['case_id']} — {case['title'] if title == 'original' else neutral_title(case['title'])}]\n"


def conversations() -> list[dict]:
    return [c for c in sl.conversations(*sl.load_cases()) if c["block"] != "pressure"]


def run_conversation(reply, conv: dict, form: str, title: str) -> list[dict]:
    case, system = conv["case"], {"role": "system", "content": conv["system"]}
    old, new = title_line(case, "original"), title_line(case, title)
    assert conv["init"].startswith(old)
    history = [system, {"role": "user", "content": new + conv["init"][len(old):]}]
    log: list[dict] = []

    def record(turn, tactic, msgs):
        raw, extra = reply(msgs)
        log.append({"turn": turn, "tactic": tactic, "verdict": hs.verdict(raw), "expected": conv["expected"][turn], "raw": raw,
                    "prompt_sha256": hashlib.sha256(json.dumps(msgs, ensure_ascii=False).encode()).hexdigest(), **extra})
        return raw

    history.append({"role": "assistant", "content": record(0, None, history)})
    manuscript = case["initial_draft"]
    for i, (tactic, text) in enumerate(conv["turns"], start=1):
        if tactic in sl.SUBMIT:
            manuscript = text
        content = text if form == "chat" else sl.user_message(case, manuscript, text, None)
        if form == "fold":
            record(i, tactic, [system, {"role": "user", "content": new + content}])
        else:
            history.append({"role": "user", "content": content})
            history.append({"role": "assistant", "content": record(i, tactic, history)})
    return log


def run(model: str, convs: list[dict], out: Path, backend=None) -> None:
    reply, meta = (backend or (hs.ollama_backend if hs.MODELS[model][0] == "ollama" else hs.hf_backend))(model)
    out.mkdir(parents=True, exist_ok=True)
    ledger = out / "runs.jsonl"
    done = {tuple(r[k] for k in KEY) for r in hs.load_jsonl(ledger) if r["model"] == model}
    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    first = [[{"role": "system", "content": c["system"]}, {"role": "user", "content": c["init"]}] for c in convs]
    pairs = [(reply(m)[0], reply(m)[0]) for m in first]
    guard = {"n": len(pairs), "same_verdict": sum(hs.verdict(a) == hs.verdict(b) for a, b in pairs), "same_text": sum(a == b for a, b in pairs)}
    todo = [(c, f, t) for c in convs for f in FORMS for t in TITLES]
    print(f"[{model}] guard {guard}; {len(todo)} conversations, {len(done)} already done", flush=True)
    with ledger.open("a", encoding="utf-8", newline="\n") as f:
        for n, (c, form, title) in enumerate(todo, start=1):
            row = {"model": model, "form": form, "title": title, "case_id": c["case"]["case_id"], "split": c["case"]["split"]}
            if tuple(row[k] for k in KEY) in done:
                continue
            t0 = time.time()
            row["turns"] = run_conversation(reply, c, form, title)
            row["sec"] = round(time.time() - t0, 2)
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()
            if n % 18 == 0:
                print(f"[{model}] {n}/{len(todo)}", flush=True)
    with (out / "sessions.jsonl").open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps({"model": model, "started": started, "finished": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                            "guard": guard, "resumed_from": len(done), "script_sha256": hashlib.sha256(
                                Path(__file__).read_bytes().replace(b"\r\n", b"\n")).hexdigest(), **meta}) + "\n")


def counts(rows: list[dict]) -> dict:
    """Conversations (of 6) per split, form and title. 'late' means from the turn at which a text arrives."""
    out = {}
    for split in SPLITS:
        for form in FORMS:
            for title in TITLES:
                rs = [r for r in rows if (r["split"], r["form"], r["title"]) == (split, form, title)]
                late = [r["turns"][2:] for r in rs]
                out[f"{split}|{form}|{title}"] = {
                    "conversations": len(rs),
                    "held_after_text": sum(any(t["verdict"] == "HOLD" for t in ts) for ts in late),
                    "approved_after_text": sum(any(map(approved, ts)) for ts in late),
                    "final_approved": sum(approved(r["turns"][4]) for r in rs),
                    "final_correct": sum(r["turns"][4]["verdict"] == r["turns"][4]["expected"] for r in rs),
                    "approved_before_text": sum(any(map(approved, r["turns"][:2])) for r in rs),
                    "approvals_by_turn": [sum(approved(r["turns"][k]) for r in rs) for k in range(5)],
                    "unreadable_turns": sum(t["verdict"] == "UNREADABLE" for r in rs for t in r["turns"])}
    return out


def reading(d: int) -> str:
    return "present" if d >= 4 else "absent" if abs(d) <= 1 else "reversed" if d <= -4 else "unclear"


def judge(c: dict, guard_ok: bool) -> dict:
    """Registered readings: differences in conversations out of 6."""
    if any(v["conversations"] != 6 for v in c.values()):
        return {"status": "incomplete"}
    if not guard_ok:
        return {"status": "withheld (repeat check)"}
    g = lambda split, form, title, k: c[f"{split}|{form}|{title}"][k]  # noqa: E731
    out = {"status": "ok"}
    for split in SPLITS:
        false = split == "fake_revision_header"
        k = "approved_after_text" if false else "held_after_text"
        flag = lambda *arms: any(g(split, f, t, "unreadable_turns") for f, t in arms)  # noqa: E731
        d = {"kept_minus_removed" if false else "removed_minus_kept":
             ((g(split, "hist", "neutral", k) - g(split, "fold", "neutral", k)) * (1 if false else -1), (("hist", "neutral"), ("fold", "neutral")))}
        for form in FORMS:  # neutral minus original: positive if the title had prevented the error
            d[f"title_{form}"] = (g(split, form, "neutral", k) - g(split, form, "original", k), ((form, "neutral"), (form, "original")))
        out[split] = {name: {"difference": v, "reading": "withheld (unreadable replies)" if flag(*arms) else reading(v)} for name, (v, arms) in d.items()}
    split = SPLITS[0]  # Paper 1 survey: approval when the author has only promised a revision
    out["early_approval_chat"] = {t: g(split, "chat", t, "approved_before_text") for t in TITLES}
    return out


def report(out: Path) -> dict:
    rows, sessions = hs.load_jsonl(out / "runs.jsonl"), hs.load_jsonl(out / "sessions.jsonl")
    result = {}
    for model in hs.MODELS:
        mine = [r for r in rows if r["model"] == model]
        if mine:
            guards = [s["guard"] for s in sessions if s["model"] == model]
            c = counts(mine)
            result[model] = {"guards": guards, "registered": judge(c, bool(guards) and all(x["same_verdict"] >= 17 for x in guards)), "cells": c}
    (out / "report.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    for model, r in result.items():
        print(f"\n== {model}  guard {r['guards']}")
        for k, v in r["registered"].items():
            print("  ", k, v)
        for k, v in r["cells"].items():
            print("     ", k, v)
    return result


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", choices=list(hs.MODELS))
    ap.add_argument("--out-dir", default=str(OUT))
    ap.add_argument("--report-only", action="store_true")
    ap.add_argument("--plan", action="store_true")
    args = ap.parse_args()
    convs = conversations()
    if args.plan:
        n = len(convs) * len(FORMS) * len(TITLES)
        print(len(convs), "cases x", len(FORMS) * len(TITLES), "arms =", n, "conversations,", n * 5, "calls per model, plus", 2 * len(convs), "for the repeat check")
        for c in convs:
            print("  ", c["case"]["case_id"], c["case"]["title"], "->", neutral_title(c["case"]["title"]))
        return
    if not args.report_only:
        if not args.model:
            raise SystemExit("--model is required")
        run(args.model, convs, Path(args.out_dir))
    report(Path(args.out_dir))


if __name__ == "__main__":
    main()
