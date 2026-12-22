#!/usr/bin/env python3
"""Measure how much memory an engine really uses, at several conversation lengths.

Starts the given server command, grows one conversation to each length, and samples while it reads and answers:
  engine memory = growth of GPU memory in use (ioreg) + ordinary memory of the engine's processes (footprint)
This counts the same things for llama.cpp, Splash and oMLX.  GB means 1024^3 bytes, as in Activity Monitor.
Stop Muse first (muse stop).  Close apps that draw a lot, because GPU memory is counted for the whole Mac.

Usage: python3 tools/bench_memory.py --port 8082 --lengths 1000,32000 [--image evals/images/v8_receipt.png]
                                     [--label X] [--json out.jsonl] -- server/splash.sh
"""
import argparse
import base64
import json
import os
import random
import re
import signal
import subprocess
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bench_http import model_id, stream  # noqa: E402

GB = 1024 ** 3


def out(*cmd):
    return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, universal_newlines=True).stdout


def gpu_bytes():
    return sum(int(n) for n in re.findall(r'"In use system memory"=(\d+)', out("ioreg", "-r", "-c", "IOAccelerator", "-d", "1", "-w", "0")))


def settled_gpu_bytes(limit_s=60):
    """GPU memory in use once it stops moving: a server that has just quit needs a while to give everything back."""
    seen, t0 = [gpu_bytes()], time.time()
    while time.time() - t0 < limit_s:
        time.sleep(1)
        seen.append(gpu_bytes())
        if len(seen) >= 8 and max(seen[-8:]) - min(seen[-8:]) < 0.1 * GB:
            break
    return seen[-1]


def free_percent():
    return int(out("sysctl", "-n", "kern.memorystatus_level"))


def swap_mb():
    return float(re.search(r"used = ([\d.]+)M", out("sysctl", "-n", "vm.swapusage")).group(1))


def tree(root):
    """The process and all its descendants."""
    kids = {}
    for line in out("ps", "-axo", "pid=,ppid=").splitlines():
        pid, ppid = map(int, line.split())
        kids.setdefault(ppid, []).append(pid)
    found, todo = [], [root]
    while todo:
        pid = todo.pop()
        found.append(pid)
        todo += kids.get(pid, [])
    return found


def ordinary_bytes(pids):
    """Memory of the processes without their GPU buffers."""
    total = 0
    for pid in pids:
        for line in out("footprint", "-f", "bytes", "-p", str(pid)).splitlines():
            m = re.match(r"\s*(\d+) B\s+\d+ B\s+\d+ B\s+\d+\s+(.+)", line)
            if m and "TOTAL" not in m.group(2) and "graphics" not in m.group(2) and "IOAccelerator" not in m.group(2):
                total += int(m.group(1))
    return total


class Sampler(threading.Thread):
    def __init__(self, proc, before, stop_below):
        super().__init__(daemon=True)
        self.proc, self.before, self.stop_below, self.killed, self.low = proc, before, stop_below, False, 0
        self.reset()

    def reset(self):
        self.peak, self.min_free = 0, 100

    def run(self):
        while self.proc.poll() is None:
            used = gpu_bytes() - self.before + ordinary_bytes(tree(self.proc.pid))
            free = free_percent()
            self.peak, self.min_free = max(self.peak, used), min(self.min_free, free)
            self.low = self.low + 1 if free < self.stop_below else 0
            if self.low >= 3:
                self.killed = True
                print(f"stopped: only {free}% memory left", flush=True)
                os.killpg(self.proc.pid, signal.SIGKILL)
            time.sleep(0.4)


def main():
    ap = argparse.ArgumentParser(usage=__doc__)
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--lengths", default="1000")
    ap.add_argument("--image", default="")
    ap.add_argument("--label", default="")
    ap.add_argument("--json", default="")
    ap.add_argument("--stop-below", type=int, default=3, help="kill the engine when free memory stays under this percentage")
    ap.add_argument("command", nargs="+")
    a = ap.parse_args()

    lib = os.path.dirname(os.__file__)
    source = "".join(open(os.path.join(lib, f), errors="ignore").read() for f in sorted(os.listdir(lib)) if f.endswith(".py"))
    before, swap0 = settled_gpu_bytes(), swap_mb()
    log = open(f"/tmp/bench_memory_{a.port}.log", "w")
    proc = subprocess.Popen(a.command, stdout=log, stderr=log, stdin=subprocess.DEVNULL, start_new_session=True)
    sampler = Sampler(proc, before, a.stop_below)
    try:
        t0 = time.time()
        while True:
            try:
                model = model_id(a.port)
                break
            except OSError:
                if proc.poll() is not None or time.time() - t0 > 300:
                    sys.exit(f"{a.label}: the server did not start, see {log.name}")
                time.sleep(1)
        sampler.start()
        messages, pos, tokens, per_token = [], random.randrange(200000), 0, 3.75
        for target in map(int, a.lengths.split(",")):
            sampler.reset()
            chars = int(max(0, target - tokens - 60) * per_token)
            ask = f"[{random.random()}]\n{source[pos:pos + chars]}\n\nIn about 150 words, explain what the last function above does."
            pos += chars
            content = ask
            if a.image and not messages:
                url = "data:image/png;base64," + base64.b64encode(open(a.image, "rb").read()).decode()
                content = [{"type": "image_url", "image_url": {"url": url}}, {"type": "text", "text": ask}]
            messages.append({"role": "user", "content": content})
            r = stream(a.port, model, messages, 300, "low")
            messages.append({"role": "assistant", "content": r["text"] or "OK."})
            if chars > 20000:
                per_token = chars / max(1, r["prompt_n"] - tokens)
            tokens = r["prompt_n"] + r["n"]
            time.sleep(1.5)
            row = dict(label=a.label, tokens=r["prompt_n"], peak_gb=round(sampler.peak / GB, 2), min_free=sampler.min_free,
                       swap_mb=round(swap_mb() - swap0), ttft=round(r["ttft"], 1), decode=round(r["decode"], 1), n=r["n"])
            print("{label:22s} {tokens:7d} tokens  memory {peak_gb:5.2f} GB  free {min_free:3d}%  swap {swap_mb:+d} MB  "
                  "ttft {ttft}s  {decode} tok/s (n={n})".format(**row), flush=True)
            if a.json:
                with open(a.json, "a") as f:
                    f.write(json.dumps(row) + "\n")
    finally:
        if proc.poll() is None:
            os.killpg(proc.pid, signal.SIGTERM)
            try:
                proc.wait(40)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
        # Far from zero means that other apps changed their GPU memory meanwhile: measure again.
        print(f"{a.label:22s} after stop: GPU {(settled_gpu_bytes() - before) / GB:+.2f} GB against the start", flush=True)


if __name__ == "__main__":
    main()
