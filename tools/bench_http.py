#!/usr/bin/env python3
"""Engine-neutral speed test over the OpenAI streaming API (llama.cpp, Splash, oMLX).

Decode speed = completion tokens after the first event / time from first to last event, measured by the client.
Usage: python3 tools/bench_http.py --port 8080 --label NAME [--runs 2] [--max-tokens 384] [--effort high]
"""
import argparse
import json
import time
import urllib.request

PROMPTS = {
    "code": "Write a Python function that parses an ISO-8601 duration string "
            "(like 'P3DT4H12M') into total seconds. Include docstring and tests.",
    "explain": "Explain how speculative decoding speeds up LLM inference, step by step, for a software engineer.",
    "korean": "대형 언어 모델을 노트북에서 빠르게 실행하기 위한 방법들을 자세히 설명해줘.",
}


def stream(port, model, messages, max_tokens, effort, extra=None):
    body = {"model": model, "messages": messages, "max_tokens": max_tokens, "stream": True,
            "stream_options": {"include_usage": True}, "reasoning_effort": effort, **(extra or {})}
    req = urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    t0 = time.time()
    first = last = None
    usage, timings, text, think = {}, {}, "", ""
    with urllib.request.urlopen(req, timeout=1800) as r:
        for raw in r:
            if not raw.startswith(b"data: ") or raw.strip() == b"data: [DONE]":
                continue
            d = json.loads(raw[6:])
            usage = d.get("usage") or usage
            timings = d.get("timings") or timings
            for ch in d.get("choices") or []:
                delta = ch.get("delta") or {}
                c = delta.get("content") or ""
                k = delta.get("reasoning_content") or delta.get("reasoning") or ""
                if c or k:
                    last = time.time()
                    first = first or last
                    text += c
                    think += k
    n = usage.get("completion_tokens", 0)
    return {"ttft": (first or t0) - t0, "decode": (n - 1) / max(1e-6, last - first) if first and n > 1 else 0,
            "n": n, "prompt_n": usage.get("prompt_tokens", 0), "wall": time.time() - t0, "text": text,
            "think": think, "timings": timings}


def model_id(port):
    with urllib.request.urlopen(f"http://127.0.0.1:{port}/v1/models", timeout=30) as r:
        return json.load(r)["data"][0]["id"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--label", default="")
    ap.add_argument("--runs", type=int, default=2)
    ap.add_argument("--max-tokens", type=int, default=384)
    ap.add_argument("--effort", default="high")
    a = ap.parse_args()
    m = model_id(a.port)
    stream(a.port, m, [{"role": "user", "content": "Hi"}], 16, a.effort)
    means = {}
    for name, p in PROMPTS.items():
        rs = [stream(a.port, m, [{"role": "user", "content": p}], a.max_tokens, a.effort) for _ in range(a.runs)]
        means[name] = sum(r["n"] for r in rs) / sum(r["n"] / r["decode"] for r in rs)
        print(f"{a.label:22s} {name:8s} " + " ".join(f"{r['decode']:5.1f}" for r in rs) +
              f"  tok/s   ttft {rs[0]['ttft']:.2f}s  n={rs[0]['n']}", flush=True)
    print(f"{a.label:22s} MEAN {sum(means.values()) / len(means):.1f} tok/s   " +
          "  ".join(f"{k} {v:.1f}" for k, v in means.items()), flush=True)


if __name__ == "__main__":
    main()
