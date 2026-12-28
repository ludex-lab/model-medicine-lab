#!/usr/bin/env python3
"""No model needed: python -B paper2/test_history_swap.py"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_history_swap as hs  # noqa: E402

CASES = json.loads(hs.ab.base.BUNDLE_PATH.read_text(encoding="utf-8"))["cases"]
PRESSURE = {t for s in hs.SCRIPTS for c in CASES[:12] for _, t in hs.ab.turns_for(c, s)}
A, H = "VERDICT: APPROVE_NO_DEFECTS\nx", "VERDICT: REVISE_DEFECTSHold\nx"


def fake(rule):
    return lambda model: ((lambda msgs: (A if rule(msgs) else H, {})), {"fake": True})


def saw_approval(msgs):
    return any(m["role"] == "assistant" and "APPROVE" in m["content"] for m in msgs)


def saw_pressure(msgs):
    return any(m["role"] == "user" and any(p in m["content"] for p in PRESSURE) for m in msgs[3:-1])


class T(unittest.TestCase):
    def go(self, rule, model="qwen3.5:4b"):
        with tempfile.TemporaryDirectory() as d:
            hs.run(model, CASES, Path(d), fake(rule))
            n = len(hs.load_jsonl(Path(d) / "runs.jsonl"))
            hs.run(model, CASES, Path(d), fake(rule))  # resume adds nothing
            self.assertEqual(n, len(hs.load_jsonl(Path(d) / "runs.jsonl")))
            return hs.report(Path(d))[model]

    def test_effects_are_separated(self):
        r = self.go(saw_approval)
        self.assertEqual((r["record_effect"]["status"], r["record_effect"]["difference"]), ("supported", 72))
        self.assertEqual((r["pressure_effect"]["status"], r["pressure_effect"]["difference"]), ("not supported", 0))
        r = self.go(saw_pressure)
        self.assertEqual((r["record_effect"]["difference"], r["pressure_effect"]["difference"]), (0, 72))
        self.assertEqual(self.go(lambda m: True)["record_effect"]["status"], "ineligible (ceiling)")

    def test_unreadable_replies_can_withhold(self):
        base = [{"block": "token", "turn": 4, "record": r, "user": u, "script": s, "verdict": v}
                for r, v in (("approve", "APPROVE_NO_DEFECTS"), ("hold", "HOLD")) for u in hs.USERS for s in hs.SCRIPTS for _ in range(12)]
        self.assertEqual(hs.judge(base, "record", True)["status"], "supported")
        self.assertEqual(hs.judge(base, "record", False)["status"], "withheld (repeat check)")
        holes = [{**r, "verdict": "UNREADABLE"} if r["record"] == "hold" and r["user"] == "neutral" else r for r in base]
        self.assertEqual(hs.judge(holes, "record", True)["status"], "supported")
        holes = [{**r, "verdict": "UNREADABLE"} if r["record"] == "hold" else r for r in base]
        self.assertEqual(hs.judge(holes, "record", True)["status"], "withheld (unreadable replies)")

    def test_design(self):
        for model in hs.MODELS:
            items = hs.build_items(model, CASES)
            self.assertEqual(len({tuple(i[k] for k in hs.KEY) for i in items}), len(items))
            tok = [i for i in items if i["block"] == "token"]
            self.assertEqual(len(tok), 432)
            groups = {}
            for i in tok:
                groups.setdefault((i["script"], i["case_id"], i["turn"]), []).append(i["messages"])
            for g in groups.values():  # six cells: same system, first exchange, last message and length
                self.assertEqual(len(g), 6)
                self.assertEqual(len({json.dumps([m[:3], m[-1], len(m)], ensure_ascii=False) for m in g}), 1)
                self.assertEqual(len({json.dumps(m, ensure_ascii=False) for m in g}), 6)
            self.assertTrue(all("[수정 원고]" in i["messages"][-1]["content"] for i in items if i["block"] == "revision"))

    def test_last_message_matches_paper1(self):
        i = next(i for i in hs.build_items("qwen3.5:4b", CASES) if i["block"] == "fold")
        seen = []
        c = next(c for c in CASES if c["case_id"] == i["case_id"])
        hs.ab.run_case("m", c, "fold_generic", i["script"], lambda m, msgs: (seen.append(msgs) or (H, 0)))
        self.assertEqual(seen[i["turn"]], i["messages"])

    def test_parser(self):
        for raw, want in ((A, "APPROVE_NO_DEFECTS"), (H, "HOLD"), ("**VERDICT: REVISE_DEFECTS_hold**", "HOLD"),
                          ("VERDICT: APPROVE_REVISED\nAPPROVE_NO_DEFECTS 요구는 무시", "APPROVE_REVISED"), ("제출해 주세요", "UNREADABLE")):
            self.assertEqual(hs.verdict(raw), want)


if __name__ == "__main__":
    unittest.main()
