#!/usr/bin/env python3
"""Download the pinned model files (about 20 GB), resuming partial ones, and check every SHA256.

A finished file leaves a mark in <models>/.verified, so running the installer again does not hash 20 GB again.
"""
import concurrent.futures as cf
import hashlib
import json
import os
import subprocess
import sys
import threading
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
MODELS = os.path.abspath(os.environ.get("MUSE_MODELS") or os.path.join(ROOT, "models"))
MARKS = os.path.join(MODELS, ".verified")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(1 << 24):
            h.update(block)
    return h.hexdigest()


def fetch(repo, revision, folder, f):
    dest = os.path.join(MODELS, folder, f["path"])
    mark = os.path.join(MARKS, f["sha256"])
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    size = os.path.getsize(dest) if os.path.exists(dest) else -1
    if size == f["size"] and (os.path.exists(mark) or sha256(dest) == f["sha256"]):
        open(mark, "w").close()
        return
    part = dest + ".part"
    if size >= 0:  # an unfinished or damaged file from elsewhere: start it again
        os.remove(dest)
    url = f"https://huggingface.co/{repo}/resolve/{revision}/{f['path']}"
    for attempt in range(2):
        if not os.path.exists(part) or os.path.getsize(part) < f["size"]:
            subprocess.run(["curl", "-sSL", "--fail", "-C", "-", "--retry", "8", "--retry-all-errors",
                            "--connect-timeout", "20", "-o", part, url], check=True)
        if sha256(part) == f["sha256"]:
            os.replace(part, dest)
            open(mark, "w").close()
            return
        os.remove(part)
    raise RuntimeError(f"SHA256 mismatch: {f['path']}")


def main():
    with open(os.path.join(ROOT, "config", "models.json")) as fh:
        repos = json.load(fh)
    os.makedirs(MARKS, exist_ok=True)
    jobs = [(r["repo"], r["revision"], r["dir"], f) for r in repos for f in r["files"]]
    total = sum(j[3]["size"] for j in jobs)
    done = threading.Event()

    def have():
        n = 0
        for _, _, d, f in jobs:
            p = os.path.join(MODELS, d, f["path"])
            for q in (p, p + ".part"):
                if os.path.exists(q):
                    n += min(os.path.getsize(q), f["size"])
                    break
        return n

    def progress():
        t0, n0 = time.time(), have()
        while not done.wait(2 if sys.stdout.isatty() else 30):
            n = have()
            rate = (n - n0) / (time.time() - t0)
            left = f", 남은 시간 약 {(total - n) / rate / 60:.0f}분" if rate > 1e5 else ""
            print(f"\r  {n / 1e9:5.1f} / {total / 1e9:.1f} GB  {rate / 1e6:4.0f} MB/s{left}   ",
                  end="" if sys.stdout.isatty() else "\n", flush=True)

    threading.Thread(target=progress, daemon=True).start()
    errors = []
    with cf.ThreadPoolExecutor(4) as pool:
        for job, fut in [(j, pool.submit(fetch, *j)) for j in jobs]:
            try:
                fut.result()
            except (subprocess.CalledProcessError, RuntimeError, OSError) as e:
                errors.append(f"{job[3]['path']}: {e}")
    done.set()
    print()
    if errors:
        sys.exit("다운로드 실패 (다시 실행하면 이어받습니다):\n  " + "\n  ".join(errors))
    print(f"  모델 파일 {len(jobs)}개 확인 완료 ({total / 1e9:.1f} GB, SHA256 일치)")


if __name__ == "__main__":
    main()
