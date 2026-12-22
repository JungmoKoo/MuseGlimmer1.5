#!/usr/bin/env bash
# Image engine: Muse Glimmer 1.5 30B on oMLX with the vision tower. Started by router.py; also runs on its own.
#   PORT=8084   LONG=0: with the DFlash2 drafter (fast, short conversations)
#               LONG=1: without it, so that 128K tokens fit in memory
# Settings are written to state/omlx*/model_settings.json by tools/configure_omlx.py. Both modes share one SSD cache.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; M="${MUSE_MODELS:-$ROOT/models}"
BASE="$ROOT/state/omlx"; [ "${LONG:-0}" = 1 ] && BASE="$ROOT/state/omlx-long"
exec "$ROOT/.venv-omlx/bin/omlx" serve --base-path "$BASE" --model-dir "$M/mlx" \
  --paged-ssd-cache-dir "$ROOT/state/omlx-cache" --paged-ssd-cache-max-size 16GB \
  --port "${PORT:-8084}" --max-concurrent-requests 1 --memory-guard-gb "${GUARD_GB:-20.5}" --headless "$@"
