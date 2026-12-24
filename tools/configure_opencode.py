#!/usr/bin/env python3
"""Add (or with --remove, take out) the local Muse provider in opencode's config. Everything else is left alone.

opencode 2 (Homebrew) and 1 (npm) use different config shapes; the installed version decides which one is written.
The previous file is kept as *.bak-<time>. An existing default model is not replaced.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time

BASE = os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), "opencode")
PORT = os.environ.get("MUSE_PORT", "8080")
MODEL, NAME = "muse-glimmer-1.5-30b", "Muse Glimmer 1.5 30B (INT4, local, vision)"
URL, EFFORTS = f"http://127.0.0.1:{PORT}/v1", ["low", "medium", "high", "xhigh"]
LIMIT = {"context": 131072, "output": 16384}
WAIT_MS = 1200000  # reading a full 128K conversation for the first time takes over 5 minutes, opencode's own limit
V2 = {
    "name": "Muse Glimmer (local)", "package": "@opencode/ai/providers/openai-compatible",
    "compatibility": {"reasoningField": "reasoning_content", "maxTokensField": "max_tokens"},
    "settings": {"baseURL": URL, "apiKey": "local", "headerTimeout": WAIT_MS, "chunkTimeout": WAIT_MS},
    "models": {MODEL: {
        "modelID": MODEL, "name": NAME, "limit": LIMIT,
        "capabilities": {"tools": True, "input": ["text", "image"], "output": ["text"], "temperature": True,
                         "reasoning": {"supported": True, "effort": EFFORTS}},
        "cost": {"input": 0, "output": 0, "cache": {"read": 0, "write": 0}}}}}
V1 = {
    "npm": "@ai-sdk/openai-compatible", "name": "Muse Glimmer (local)",
    "options": {"baseURL": URL, "apiKey": "local", "timeout": WAIT_MS},
    "models": {MODEL: {
        "name": NAME, "reasoning": True, "temperature": True, "tool_call": True, "attachment": True,
        "interleaved": {"field": "reasoning_content"}, "limit": LIMIT,
        "modalities": {"input": ["text", "image"], "output": ["text"]},
        "variants": {e: {"reasoningEffort": e} for e in EFFORTS}}}}


def major():
    try:
        out = subprocess.run(["opencode", "--version"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                             universal_newlines=True, timeout=30).stdout
        return int(re.search(r"(\d+)\.\d+", out).group(1))
    except (OSError, AttributeError, subprocess.TimeoutExpired):
        return 2


def main():
    path = os.path.join(BASE, "opencode.json")
    if not os.path.exists(path) and os.path.exists(path + "c"):
        path += "c"
    config = {}
    if os.path.exists(path):
        try:
            with open(path) as f:
                config = json.load(f)
        except ValueError as e:  # .jsonc with comments: rewriting would lose them
            sys.exit(f"  opencode 설정({path})을 읽을 수 없어 건드리지 않았습니다: {e}")
    before = json.dumps(config, sort_keys=True)
    ref = f"muse-local/{MODEL}"
    if "--remove" in sys.argv:
        for key in ("providers", "provider"):
            if key in config:
                config[key].pop("muse-local", None)
                if not config[key]:
                    config.pop(key)
        if str(config.get("model", "")).startswith("muse-local/"):
            config.pop("model")
        print("  opencode에서 muse-local 제거")
    else:
        config.setdefault("$schema", "https://opencode.ai/config.json")
        # a v2 install may still hold a v1-style file: stay with the key that is already there
        new = major() >= 2 and "provider" not in config
        config.setdefault("providers" if new else "provider", {})["muse-local"] = V2 if new else V1
        if not config.get("model"):
            config["model"] = ref
        if str(config["model"]).startswith(ref):
            print("  opencode 기본 모델: Muse")
        else:
            print(f"  opencode 기본 모델은 그대로 두었습니다. Muse로 쓰려면: opencode에서 /models, 또는 opencode run --model {ref}")
    if json.dumps(config, sort_keys=True) == before:
        return
    os.makedirs(BASE, exist_ok=True)
    if os.path.exists(path):
        shutil.copy2(path, f"{path}.bak-{time.strftime('%Y%m%d-%H%M%S')}")
    with open(path, "w") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
