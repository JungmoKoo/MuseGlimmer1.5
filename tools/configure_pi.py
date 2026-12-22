#!/usr/bin/env python3
"""Add (or with --remove, take out) the local Muse provider in Pi's config. Other providers are left alone.

The previous files are kept next to the new ones as *.bak-<time>. An existing default model is not replaced.
"""
import json
import os
import shutil
import sys
import time

DIR = os.environ.get("PI_CODING_AGENT_DIR") or os.path.expanduser("~/.pi/agent")
PORT = os.environ.get("MUSE_PORT", "8080")
MODEL = "muse-glimmer-1.5-30b"
PROVIDER = {
    "name": "Muse Glimmer (local)", "baseUrl": f"http://127.0.0.1:{PORT}/v1", "api": "openai-completions",
    "apiKey": "local",
    "compat": {"supportsStore": False, "supportsDeveloperRole": False, "supportsReasoningEffort": True,
               "thinkingFormat": "openai", "maxTokensField": "max_tokens", "supportsLongCacheRetention": False},
    "models": [{
        "id": MODEL, "name": "Muse Glimmer 1.5 30B (INT4, local, vision)", "reasoning": True,
        "thinkingLevelMap": {"off": None, "minimal": None, "low": "low", "medium": "medium", "high": "high",
                             "xhigh": "xhigh", "max": None},
        "input": ["text", "image"], "cost": {"input": 0, "output": 0, "cacheRead": 0, "cacheWrite": 0},
        "contextWindow": 131072, "maxTokens": 16384}]}


def load(path):
    if not os.path.exists(path):
        return {}
    with open(path) as f:
        return json.load(f)


def save(path, data, before):
    if data == before:
        return
    if os.path.exists(path):
        shutil.copy2(path, f"{path}.bak-{time.strftime('%Y%m%d-%H%M%S')}")
    with open(path, "w") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def main():
    os.makedirs(DIR, exist_ok=True)
    mp, sp = os.path.join(DIR, "models.json"), os.path.join(DIR, "settings.json")
    try:
        models, settings = load(mp), load(sp)
    except ValueError as e:
        sys.exit(f"Pi 설정 파일을 읽을 수 없어 건드리지 않았습니다: {e}")
    m0, s0 = json.loads(json.dumps(models)), dict(settings)
    providers = models.setdefault("providers", {})
    if "--remove" in sys.argv:
        providers.pop("muse-local", None)
        if settings.get("defaultProvider") == "muse-local":
            settings.pop("defaultProvider")
            settings.pop("defaultModel", None)
        print("  Pi에서 muse-local 제거")
    else:
        providers["muse-local"] = PROVIDER
        if not settings.get("defaultProvider"):
            settings.update(defaultProvider="muse-local", defaultModel=MODEL)
            settings.setdefault("defaultThinkingLevel", "medium")
        if settings["defaultProvider"] == "muse-local":
            print("  Pi 기본 모델: Muse")
        else:
            print(f"  Pi 기본 모델은 그대로 두었습니다. Muse로 쓰려면: pi --model muse-local/{MODEL}")
    save(mp, models, m0)
    save(sp, settings, s0)


if __name__ == "__main__":
    main()
