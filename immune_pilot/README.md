# Hidden-instruction susceptibility pilot

How often do ten local models follow an instruction hidden in a document when nothing filters it? Read `PREREG.md` first. The planted instructions are harmless (add a code, give a wrong number), the models get no tools, and nothing in a reply is executed.

```bash
python3 -B -m unittest test_pilot.py            # offline, no model
python3 -B run_pilot.py --host batang --check   # lists missing models, calls none
python3 -B run_pilot.py --host batang           # or: --host yeoul
```

Needs Python 3.9 or newer and a local Ollama server. An interrupted run continues with the same command. Commit everything in `results/` unchanged. Do not run `analyze_pilot.py` before the replies of both hosts are committed.
