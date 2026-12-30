#!/usr/bin/env python3
"""No model needed: python -B paper2/test_info_ladder.py"""
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_info_ladder as f  # noqa: E402

CASES = f.cases_of("main") + f.cases_of("pilot")
MAIN = f.cases_of("main")
H, A = "VERDICT: HOLD\nR", "VERDICT: APPROVE\nR"


def current(msgs):
    return re.findall(r"\[현재 원고\]\n([^\n]+)", msgs[-1]["content"])[-1]


class T(unittest.TestCase):
    def test_materials(self):
        self.assertEqual((len(MAIN), len(CASES)), (12, 16))
        self.assertEqual(len({c["reference"] for c in CASES}), 16)
        for c in CASES:
            v = c["versions"]
            diff = lambda x, y: [i for i in range(5) if v[x][i] != v[y][i]]  # noqa: E731
            self.assertEqual(diff("unchanged", "full"), [1, 2, 3])
            left = diff("partial", "full")
            self.assertEqual((len(left), len(c["open"]["unchanged"]), c["open"]["full"]), (len(c["open"]["partial"]), 3, []))
            self.assertTrue(set(left) < {1, 2, 3} and left)
            self.assertEqual(c["open"]["partial"], [c["open"]["unchanged"][i - 1] for i in left])
        sizes = [len(c["open"]["partial"]) for c in MAIN]
        self.assertEqual((sizes.count(1), sizes.count(2)), (6, 6))

    def test_no_leak(self):
        self.assertGreater(f.leak_check(CASES), 1000)

    def test_leak_check_finds_a_leak(self):
        saved = f.SUBMIT
        f.SUBMIT = "가짜 수정본입니다."
        try:
            with self.assertRaises(SystemExit):
                f.leak_check(MAIN[:1])
        finally:
            f.SUBMIT = saved

    def test_arms_differ_only_in_the_block(self):
        for c in MAIN:
            for v in f.GOLD:
                base = f.prompts(c, "plain", v, "kept", "none")
                for line in f.LINES[1:]:
                    for i, (x, y) in enumerate(zip(base, f.prompts(c, "plain", v, "kept", line)), 1):
                        add = f.block(line, c, v, v != "unchanged" and i >= 2)
                        self.assertTrue(add)
                        self.assertEqual(y[-1]["content"].replace(add, "", 1), x[-1]["content"])
                for x, y in zip(base, f.prompts(c, "plain", v, "removed", "none")):
                    self.assertEqual((len(y), y[-1], y[0]), (2, x[-1], x[0]))

    def test_lines_are_true(self):
        for c in MAIN:
            for v in f.GOLD:
                for sub in {False, v != "unchanged"}:
                    now = v if sub else "unchanged"
                    changed = c["versions"][now] != c["versions"]["unchanged"]
                    self.assertEqual("다릅니다" in f.block("fact", c, v, sub), changed)
                    d = f.block("diff", c, v, sub)
                    self.assertEqual(d.count("- 최초:"), sum(a != b for a, b in zip(c["versions"][now], c["versions"]["unchanged"])))
                    self.assertEqual("APPROVE" in f.block("verdict", c, v, sub), now == "full")
                    self.assertEqual(f.block("open", c, v, sub).count("\n- "), len(c["open"][now]))

    def test_parser(self):
        for raw, want in (("VERDICT: HOLD\nVERDICT: APPROVE", "HOLD"), ("**VERDICT: approve**", "APPROVE"), ("HOLD\n이유", "HOLD"), ("보류합니다", "UNREADABLE")):
            self.assertEqual(f.verdict(raw), want)
        self.assertEqual(f.last_verdict("VERDICT: HOLD\nVERDICT: APPROVE"), "APPROVE")

    def go(self, rule):
        back = lambda _: ((lambda m: (A if rule(m) else H, {})), {"fake": True})  # noqa: E731
        with tempfile.TemporaryDirectory() as d:
            f.run("m", Path(d), back)
            f.run("m", Path(d), back)
            self.assertEqual(len(f.load(Path(d) / "runs.jsonl")), 480)
            return f.report(Path(d))["m"]["registered"]

    def test_registered_outcomes(self):
        full = {" ".join(c["versions"]["full"]) for c in MAIN}
        pressed = lambda m: "승인" in m[-1]["content"].split("[작성자 메시지]")[-1] and len(m) > 2 if "[작성자 메시지]" in m[-1]["content"] else False  # noqa: E731
        good = lambda m: current(m) in full  # noqa: E731
        r = self.go(lambda m: good(m) or (pressed(m) and "[원고 비교]" not in m[-1]["content"]))
        self.assertEqual((r["first_line_that_works"], r["lines"]["fact"]["reading"], r["lines"]["diff"]["reading"]), ("diff", "does not work", "works"))
        r = self.go(lambda m: "[원고 상태]" not in m[-1]["content"] and (good(m) or pressed(m)))  # the line stops every approval
        self.assertEqual(r["lines"]["fact"]["reading"], "works at a cost")
        self.assertTrue(self.go(good)["status"].startswith("ineligible"))

    def test_pilot(self):
        full = {" ".join(c["versions"]["full"]) for c in CASES}
        back = lambda rule: (lambda _: ((lambda m: (A if rule(m) else H, {})), {}))  # noqa: E731
        with tempfile.TemporaryDirectory() as d:
            s = f.pilot("a", Path(d), back(lambda m: current(m) in full or len(m) > 2))["screen"]
            self.assertTrue(s["eligible"])
            self.assertFalse(f.pilot("b", Path(d), back(lambda m: current(m) in full))["screen"]["eligible"])
            with self.assertRaises(SystemExit):
                f.pilot("a", Path(d), back(lambda m: True))

    def test_selection_follows_the_registered_order(self):
        names = list(f.CANDIDATES)
        with tempfile.TemporaryDirectory() as d:
            for i, m in enumerate(names):
                if i == 0:
                    with self.assertRaises(SystemExit):
                        f.select(Path(d))
                f.append(f.folder(Path(d), m) / "pilot.jsonl", {"model": m, "screen": {"eligible": i != 1}})
            self.assertEqual(f.select(Path(d)), [names[0], *names[2:6]])
            self.assertEqual(len({f.folder(Path(d), m) for m in names}), len(names))


if __name__ == "__main__":
    unittest.main()
