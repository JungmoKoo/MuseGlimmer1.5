#!/usr/bin/env python3
"""Run every eval item against a running server and save raw responses (resumable).

Usage: python3 evals/run.py --port 8080 --label muse [--effort high] [--max-tokens 8192] [--only c1,m2]
"""
import argparse
import base64
import json
import mimetypes
import os
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from suite import ITEMS  # noqa: E402


def server_model(port):
    with urllib.request.urlopen(f"http://127.0.0.1:{port}/v1/models", timeout=30) as r:
        m = json.load(r)["data"][0]
    return m["id"], m.get("owned_by") == "llamacpp"


def ask(port, item, effort, max_tokens):
    content = item["prompt"]
    if item.get("image"):
        path = os.path.join(HERE, "images", item["image"])
        mime = mimetypes.guess_type(path)[0] or "image/png"
        b64 = base64.b64encode(open(path, "rb").read()).decode()
        content = [{"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}},
                   {"type": "text", "text": item["prompt"]}]
    body = {"messages": [{"role": "user", "content": content}], "max_tokens": max_tokens,
            "reasoning_effort": effort}
    body["model"], is_llama = server_model(port)
    if is_llama:
        body["cache_prompt"] = False
    req = urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=3600) as r:
        resp = json.load(r)
    wall = time.time() - t0
    ch = resp["choices"][0]
    msg = ch["message"]
    t = resp.get("timings") or {}
    n = t.get("predicted_n") or resp.get("usage", {}).get("completion_tokens", 0)
    return {"id": item["id"], "content": msg.get("content") or "", "reasoning": msg.get("reasoning_content") or msg.get("reasoning") or "",
            "finish": ch.get("finish_reason"), "wall": round(wall, 1), "gen_tokens": n,
            "tok_s": round(t.get("predicted_per_second") or n / wall, 1), "prompt_tokens": t.get("prompt_n"),
            "prompt_s": round(t.get("prompt_ms", 0) / 1000, 1)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--effort", default="high")
    ap.add_argument("--max-tokens", type=int, default=8192)
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    out = os.path.join(HERE, "results", f"{a.label}.jsonl")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    done = set()
    if os.path.exists(out):
        done = {json.loads(line)["id"] for line in open(out) if line.strip()}
    only = set(filter(None, a.only.split(",")))
    for item in ITEMS:
        if item["id"] in done or (only and item["id"] not in only):
            continue
        try:
            rec = ask(a.port, item, a.effort, a.max_tokens)
        except Exception as e:  # noqa: BLE001 - record and continue
            rec = {"id": item["id"], "error": repr(e), "content": ""}
        rec["label"] = a.label
        with open(out, "a") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print(f"[{a.label}] {item['id']:5s} {rec.get('gen_tokens')} tok  {rec.get('tok_s')} tok/s  "
              f"wall {rec.get('wall')}s  finish={rec.get('finish')} {rec.get('error', '')}", flush=True)


if __name__ == "__main__":
    main()
