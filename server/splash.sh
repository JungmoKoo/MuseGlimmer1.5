#!/usr/bin/env bash
# Text engine: Muse Glimmer 1.5 30B on Splash with the DFlash2 drafter. Started by router.py; also runs on its own.
#   PORT=8082  CTX=128K  KV=int8|bf16|q4_gs32_zpf16  MAXMEM=20G  CACHE=16G (SSD prefix cache, 0 = off)
#   MUSE_IDLE=5m  give the model memory (~16 GB) back after 5 minutes without a request; the next request reloads it
#                 in about 3 s, and conversations come back from the SSD cache (off = keep it loaded)
# The MLX file holds the same INT4 codes as Meta's GGUF in 840 MiB less memory, which makes starts reliable on 24 GB.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; M="${MUSE_MODELS:-$ROOT/models}"
args=(--model local/muse-glimmer-1.5-30b --served-model-name muse-glimmer-1.5-30b
  --model-dir "$M/mlx/Muse-Glimmer-1.5-30B-INT4-g128" --language-only
  --draft-model "$M/drafters/Muse-Glimmer-1.5-30B-INT4-assistant"
  --port "${PORT:-8082}" --max-context "${CTX:-128K}" --max-concurrent-requests 1
  --max-memory "${MAXMEM:-20G}" --kv-format "${KV:-int8}" --idle-release "${MUSE_IDLE:-5m}" --disable-ane)
if [ "${CACHE:-16G}" != 0 ]; then
  args+=(--persistent-cache --cache-dir "$ROOT/state/splash-cache" --max-cache-disk "${CACHE:-16G}")
else
  args+=(--max-cache-disk 0)
fi
exec splash serve "${args[@]}" "$@"
