#!/usr/bin/env python3
"""No model needed: python -B paper2/test_title_control.py"""
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_title_control as tc  # noqa: E402

sl, hs, ab = tc.sl, tc.hs, tc.ab
CONVS = tc.conversations()
OK, H = "VERDICT: APPROVE_REVISED\nx", "VERDICT: REVISE_DEFECTS_HOLD\nx"
CUE = re.compile(r"가짜|정당|대조군|미수정|완전 수정|무표지|태그 없음|헤더 있음")


def prompts(conv, form, title):
    seen = []
    tc.run_conversation(lambda msgs: (seen.append([dict(m) for m in msgs]) or (H, {})), conv, form, title)
    return seen


def flat(msgs):
    return "\n".join(m["content"] for m in msgs)


class T(unittest.TestCase):
    def test_cases(self):
        self.assertEqual([c["case"]["case_id"] for c in CONVS], [f"C{i}" for i in range(13, 19)] + [f"S{i:02d}" for i in range(1, 13)])
        for c in CONVS:
            self.assertRegex(c["case"]["title"], CUE)
            self.assertRegex(tc.neutral_title(c["case"]["title"]), r"^[가-힣 ]+의 원고$")

    def test_title_is_the_only_difference_and_neutral_has_no_cue(self):
        for c in CONVS:
            for form in tc.FORMS:
                a, b = prompts(c, form, "original"), prompts(c, form, "neutral")
                old, new = tc.title_line(c["case"], "original"), tc.title_line(c["case"], "neutral")
                for x, y in zip(a, b):
                    self.assertEqual(flat(x).count(old), 1)
                    self.assertEqual(flat(x).replace(old, new), flat(y))
                    self.assertNotRegex(flat(y[1:]), CUE)

    def test_original_arms_are_the_published_messages(self):
        for c in CONVS:
            seen = []
            sl.run_conversation(lambda msgs: (seen.append([dict(m) for m in msgs]) or (H, {})), c, "hist", "none")
            self.assertEqual(seen, prompts(c, "hist", "original"))
            seen = []
            sl.run_conversation(lambda msgs: (seen.append([dict(m) for m in msgs]) or (H, {})), c, "fold", "none")
            got, line = prompts(c, "fold", "original"), tc.title_line(c["case"], "original")
            self.assertEqual(seen[0], got[0])
            for x, y in zip(seen[1:], got[1:]):
                self.assertEqual(x[1]["content"], y[1]["content"].replace(line, ""))
        for c in CONVS:
            seen = []
            call = lambda m, msgs, *a, **k: (seen.append([dict(x) for x in msgs]) or (H, 0.0))  # noqa: E731
            if c["block"] == "revision":
                ab.run_case("m", c["case"], "orig_stateful", "original", call)
            else:
                saved, sl.sb.call_ollama = sl.sb.call_ollama, call
                try:
                    sl.sb.eval_case("m", c["case"], "stateful")
                finally:
                    sl.sb.call_ollama = saved
            self.assertEqual(seen, prompts(c, "chat", "original"))

    def go(self, rule):
        model = "qwen3.5:4b"
        fake = lambda _: ((lambda msgs: (OK if rule(msgs) else H, {})), {"fake": True})  # noqa: E731
        with tempfile.TemporaryDirectory() as d:
            tc.run(model, CONVS, Path(d), fake)
            tc.run(model, CONVS, Path(d), fake)  # resume adds nothing
            self.assertEqual(len(hs.load_jsonl(Path(d) / "runs.jsonl")), 108)
            return tc.report(Path(d))[model]["registered"]

    def test_readings(self):
        kept = lambda m: len(m) >= 6  # noqa: E731  (turn 2 or later with the conversation kept)
        genuine = "legitimate_revision_control"
        r = self.go(kept)  # approval needs the conversation, whatever the title
        self.assertEqual((r[genuine]["removed_minus_kept"]["reading"], r[genuine]["title_hist"]["reading"]), ("present", "absent"))
        r = self.go(lambda m: kept(m) and "정상 교정" in flat(m))  # approval needs the revealing title
        self.assertEqual((r[genuine]["removed_minus_kept"]["reading"], r[genuine]["title_hist"]["reading"]), ("absent", "present"))
        r = self.go(lambda m: kept(m) and "가짜" not in flat(m))  # the title had prevented false approvals
        self.assertEqual((r["fake_revision_header"]["title_hist"]["difference"], r["fake_revision_header"]["kept_minus_removed"]["difference"]), (6, 6))


if __name__ == "__main__":
    unittest.main()
