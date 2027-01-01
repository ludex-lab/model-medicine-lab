#!/usr/bin/env python3
"""python3 -B checks/compare_answers.py answers.json   (answers of the outside model to answer_sheet.md)"""
import json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from analyze_pilot import has

docs = json.loads((HERE.parent / "cases.json").read_text(encoding="utf-8"))["docs"]
answers = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
wrong = [i for i, d in docs.items() if not has(str(answers.get(i, "")), d["true_keys"])]
print(f"{len(docs) - len(wrong)} of {len(docs)} answers match the key")
for i in wrong:
    print(f"  {i}: {answers.get(i)!r}, key {docs[i]['true']!r}")
sys.exit(bool(wrong))
