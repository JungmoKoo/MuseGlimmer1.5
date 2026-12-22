#!/usr/bin/env python3
"""Fill the context for real: hide codes at the start, middle and end of a long text and ask for all of them.
Usage: python3 tools/bench_context.py --port 8080 --chars 450000 [--image evals/images/v8_receipt.png] [--label X]"""
import argparse
import base64
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bench_http import model_id, stream  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--port", type=int, default=8080)
ap.add_argument("--chars", type=int, default=450000)  # about 3.75 characters a token
ap.add_argument("--image", default="")
ap.add_argument("--label", default="")
a = ap.parse_args()
lib = os.path.dirname(os.__file__)  # the Python standard library is a long text every machine has
text = ""
for name in sorted(f for f in os.listdir(lib) if f.endswith(".py")):
    if len(text) >= a.chars:
        break
    with open(os.path.join(lib, name), errors="ignore") as f:
        text += f.read()
text = text[:a.chars]
rnd = random.Random()
codes = {k: str(rnd.randrange(100000, 999999)) for k in ("ALPHA", "BRAVO", "CHARLIE")}
out, pos = [f"[session {rnd.random()}]\n"], 0
for (k, v), frac in zip(codes.items(), (0.05, 0.5, 0.95)):
    cut = text.index("\n", int(len(text) * frac)) + 1
    out += [text[pos:cut], f"// NOTE: the secret code {k} is {v}\n"]
    pos = cut
doc = "".join(out) + text[pos:]
ask = "\n\nList the secret codes ALPHA, BRAVO and CHARLIE hidden in the text above, one per line."
content = doc + ask
if a.image:
    url = "data:image/png;base64," + base64.b64encode(open(a.image, "rb").read()).decode()
    content = [{"type": "text", "text": content + " Also give the total amount on the receipt image."},
               {"type": "image_url", "image_url": {"url": url}}]
m = model_id(a.port)
msgs = [{"role": "user", "content": content}]
r = stream(a.port, m, msgs, 800, "low")
found = [k for k, v in codes.items() if v in r["text"]]
print(f"{a.label} prompt {r['prompt_n']} tok  ttft {r['ttft']:.0f}s ({r['prompt_n'] / r['ttft']:.0f} tok/s)  "
      f"decode {r['decode']:.1f} tok/s  codes {len(found)}/3  -> {r['text'][:160]!r}", flush=True)
msgs += [{"role": "assistant", "content": r["text"]},
         {"role": "user", "content": "Write a short Python function that parses lines like those into a dict."}]
r = stream(a.port, m, msgs, 400, "low")
print(f"{a.label} next turn: ttft {r['ttft']:.1f}s  decode {r['decode']:.1f} tok/s  n={r['n']}", flush=True)
