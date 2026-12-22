#!/usr/bin/env python3
"""Write oMLX's per-model settings for this Mac: one profile with the drafter, one without (long conversations)."""
import json
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
MODELS = os.path.abspath(os.environ.get("MUSE_MODELS") or os.path.join(ROOT, "models"))
TARGET, DRAFT = "Muse-Glimmer-1.5-30B-INT4-g128", "Muse-Glimmer-1.5-30B-DFlash2-g128"

for profile, drafter in (("omlx", True), ("omlx-long", False)):
    base = os.path.join(ROOT, "state", profile)
    os.makedirs(base, exist_ok=True)
    settings = {"version": 4, "models": {
        TARGET: {"temperature": 1.0, "top_p": 0.95, "top_k": 64, "max_context_window": 131072,
                 "dflash_enabled": drafter, "dflash_draft_model": os.path.join(MODELS, "mlx", DRAFT),
                 "dflash_draft_quant_enabled": False, "dflash_block_size": 8, "dflash_verify_mode": "adaptive",
                 "turboquant_kv_enabled": False},
        DRAFT: {"is_hidden": True}}}
    with open(os.path.join(base, "model_settings.json"), "w") as f:
        json.dump(settings, f, indent=1)
print("oMLX profiles written")
