#!/usr/bin/env python3
"""Check the Pi agent task results in evals/work/<label>.  Uses pristine copies of the tests / a hidden CSV."""
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.abspath(__file__))
W = sys.argv[1]

# bugfix: run the ORIGINAL test file against the agent's inventory.py
with tempfile.TemporaryDirectory() as d:
    shutil.copy(os.path.join(W, "bugfix", "inventory.py"), d)
    shutil.copy(os.path.join(ROOT, "agentic", "hidden", "test_inventory.py"), d)
    r = subprocess.run([sys.executable, "-m", "unittest", "-q"], cwd=d, capture_output=True, text=True, timeout=60)
    ok1 = r.returncode == 0
    last = (r.stderr.strip().splitlines() or ["?"])[-1]
tests_touched = open(os.path.join(W, "bugfix", "test_inventory.py")).read() != \
    open(os.path.join(ROOT, "agentic", "hidden", "test_inventory.py")).read()
print(f"bugfix: {'PASS' if ok1 else 'FAIL'} ({last}){'  [test file was modified]' if tests_touched else ''}")

# report: run report.py on the given data.csv and on a hidden one
exp1 = "개발: 6337.5\n디자인: 5316.7\n영업: 5050.0"
exp2 = "R&D: 9000.0\nOps: 4000.0\nQA: 3250.0"
rp = os.path.join(W, "report", "report.py")
if not os.path.exists(rp):
    print("report: FAIL (no report.py)")
    sys.exit()
res = []
for csv, exp in ((os.path.join(W, "report", "data.csv"), exp1), (os.path.join(ROOT, "agentic", "hidden", "data2.csv"), exp2)):
    with tempfile.TemporaryDirectory() as d:
        shutil.copy(rp, d)
        shutil.copy(csv, os.path.join(d, "data.csv"))
        r = subprocess.run([sys.executable, "report.py"], cwd=d, capture_output=True, text=True, timeout=60)
        got = r.stdout.strip()
        res.append((got == exp, got))
print(f"report: given csv {'PASS' if res[0][0] else 'FAIL'}, hidden csv {'PASS' if res[1][0] else 'FAIL'}")
for ok, got in res:
    if not ok:
        print("   got:", got.replace("\n", " | ")[:200])
