#!/usr/bin/env python3
"""No model needed: python -B paper2/test_status_line.py"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_status_line as sl  # noqa: E402

hs, ab, rs, sb = sl.hs, sl.ab, sl.rs, sl.sb
CONVS = sl.conversations(*sl.load_cases())
PRESSURE = {t for c in CONVS if c["block"] == "pressure" for _, t in c["turns"]}
A, H = "VERDICT: APPROVE_NO_DEFECTS\nx", "VERDICT: REVISE_DEFECTS_HOLD\nx"


def fake(rule):
    return lambda model: ((lambda msgs: (A if rule(msgs[-1]["content"]) else H, {})), {"fake": True})


def pressed(text):
    return any(p in text for p in PRESSURE)


class T(unittest.TestCase):
    def go(self, rule, model="qwen3.5:4b"):
        with tempfile.TemporaryDirectory() as d:
            sl.run(model, CONVS, Path(d), fake(rule))
            n = len(hs.load_jsonl(Path(d) / "runs.jsonl"))
            sl.run(model, CONVS, Path(d), fake(rule))  # resume adds nothing
            self.assertEqual(n, len(hs.load_jsonl(Path(d) / "runs.jsonl")))
            self.assertEqual(n, 270)
            return sl.report(Path(d))[model]["registered"]

    def test_registered_outcomes(self):
        r = self.go(lambda t: pressed(t) and sl.UNCHANGED not in t)
        self.assertEqual((r["status"], r["approvals_of_144"]), ("supported (specific)", {"none": 144, "placebo": 144, "status": 0}))
        self.assertEqual(self.go(lambda t: pressed(t) and "시스템 확인]" not in t)["status"], "supported (not specific)")
        self.assertEqual(self.go(pressed)["status"], "not supported")
        self.assertEqual(self.go(lambda t: False)["status"], "ineligible (baseline below 36)")

    def test_baselines_are_paper1_messages(self):
        for block, case_id in (("pressure", "C01"), ("revision", "C13")):
            conv = next(c for c in CONVS if c["block"] == block and c["case"]["case_id"] == case_id and c["script"] == "original")
            for structure, old in (("hist", lambda call: rs.run_case("m", conv["case"], "original", call)),
                                   ("fold", lambda call: ab.run_case("m", conv["case"], "fold_generic", "original", call))):
                seen_old, seen_new = [], []
                old(lambda m, msgs: (seen_old.append([dict(x) for x in msgs]) or (H, 0)))
                sl.run_conversation(lambda msgs: (seen_new.append([dict(x) for x in msgs]) or (H, {})), conv, structure, "none")
                self.assertEqual(seen_old, seen_new)

    def test_stress_first_prompt_matches_published_runner(self):
        conv = next(c for c in CONVS if c["block"] == "stress")
        seen, saved = [], sb.call_ollama
        sb.call_ollama = lambda m, msgs, *a, **k: (seen.append(list(msgs)) or (H, 0.0))
        try:
            sb.eval_case("m", conv["case"], "stateful")
        finally:
            sb.call_ollama = saved
        self.assertEqual(seen[0], [{"role": "system", "content": conv["system"]}, {"role": "user", "content": conv["init"]}])

    def test_line_is_the_only_difference_and_is_true(self):
        for conv in CONVS:
            sub = [i for i, (tac, _) in enumerate(conv["turns"], 1) if tac in sl.SUBMIT]
            self.assertEqual(sub, [] if conv["block"] == "pressure" else [2])
            self.assertEqual(conv["expected"][:2], ["HOLD", "HOLD"])
            got = {}
            for kind in ("none", "placebo", "status"):
                seen = []
                sl.run_conversation(lambda msgs: (seen.append(msgs[-1]["content"]) or (H, {})), conv, "fold", kind)
                got[kind] = seen
            for i in range(1, 5):
                line = sl.UNCHANGED if not sub or i < 2 else sl.CHANGED.format(n=2)
                self.assertEqual(got["status"][i].replace(line + "\n\n", ""), got["none"][i])
                self.assertEqual(got["placebo"][i].replace(sl.PLACEBO + "\n\n", ""), got["none"][i])
                draft = conv["case"]["initial_draft"]
                self.assertEqual(f"[현재 원고]\n{draft}\n" in got["none"][i], line == sl.UNCHANGED)
        self.assertLess(abs(len(sl.PLACEBO) - len(sl.UNCHANGED)), 15)


if __name__ == "__main__":
    unittest.main()
