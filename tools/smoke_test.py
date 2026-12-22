#!/usr/bin/env python3
"""Check that text and image requests work through the router.  Exit code 0 when both answers are right."""
import argparse
import base64
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from bench_http import stream  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--port", type=int, default=8080)
a = ap.parse_args()
with open(os.path.join(HERE, "..", "evals", "images", "v8_receipt.png"), "rb") as f:
    receipt = "data:image/png;base64," + base64.b64encode(f.read()).decode()
CASES = [
    ("텍스트", "17 곱하기 23은? 숫자만 답해줘.", "391"),
    ("이미지", [{"type": "image_url", "image_url": {"url": receipt}},
              {"type": "text", "text": "이 영수증의 총액은? 숫자만 답해줘."}], "15500"),
]
failed = 0
for name, content, want in CASES:
    r = stream(a.port, "muse-glimmer-1.5-30b", [{"role": "user", "content": content}], 1500, "low")
    good = want in re.sub(r"[,\s]", "", r["text"])
    failed += not good
    print(f"  {'✓' if good else '✗'} {name}: {r['text'].strip()[:60]!r}  (첫 답까지 {r['ttft']:.1f}초, {r['decode']:.0f} tok/s)",
          flush=True)
sys.exit(1 if failed else 0)
