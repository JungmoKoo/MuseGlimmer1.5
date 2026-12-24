# Shared by install.sh and bin/muse. Expects ROOT to be set.
# shellcheck shell=bash
source "$ROOT/config/versions.env"
export MUSE_MODELS="${MUSE_MODELS:-$ROOT/models}"
PORT="${MUSE_PORT:-8080}"
VENV="$ROOT/.venv-omlx"; PY="$VENV/bin/python"; STATE="$ROOT/state"

if [ -t 1 ]; then B=$'\e[1m'; G=$'\e[32m'; Y=$'\e[33m'; R=$'\e[31m'; N=$'\e[0m'; else B=; G=; Y=; R=; N=; fi
say()  { printf '%s\n' "${B}==> $*${N}"; }
ok()   { printf '%s\n' "  ${G}✓${N} $*"; }
warn() { printf '%s\n' "  ${Y}!${N} $*" >&2; }
die()  { printf '%s\n' "  ${R}✗${N} $*" >&2; exit 1; }

# Homebrew may be installed but missing from PATH in a fresh shell.
command -v brew >/dev/null 2>&1 || { [ -x /opt/homebrew/bin/brew ] && eval "$(/opt/homebrew/bin/brew shellenv)"; } || true

ram_gb() { echo $(( $(sysctl -n hw.memsize) / 1073741824 )); }

check_system() {
  [ "$(uname -s)" = Darwin ] && [ "$(uname -m)" = arm64 ] || die "Apple Silicon Mac에서만 동작합니다."
  local chip gen os; chip=$(sysctl -n machdep.cpu.brand_string); os=$(sw_vers -productVersion)
  gen=$(printf '%s' "$chip" | sed -nE 's/^Apple M([0-9]+).*/\1/p')
  if [ -n "$gen" ] && [ "$gen" -lt 3 ]; then die "$chip: 텍스트 엔진(Splash)은 M3 이상이 필요합니다."; fi
  [ "$(printf '26.4\n%s\n' "$os" | sort -V | head -1)" = 26.4 ] || die "macOS $os: 26.4 이상이 필요합니다. 먼저 업데이트해 주세요."
  if [ "$(ram_gb)" -lt 24 ]; then
    [ "${MUSE_FORCE:-0}" = 1 ] || die "메모리 $(ram_gb)GB: 24GB 이상이 필요합니다. (무시하려면 MUSE_FORCE=1)"
  fi
  ok "$chip, 메모리 $(ram_gb)GB, macOS $os"
  if [ -n "$gen" ] && [ "$gen" -lt 5 ]; then warn "속도는 M5 Pro에서 측정했습니다. ${chip}에서는 더 느릴 수 있습니다."; fi
}

# Macs under 32 GB let the GPU use too little memory by default. The setting is a ceiling and resets on reboot.
ensure_wired_limit() {
  [ "$(ram_gb)" -lt 32 ] || return 0
  local now; now=$(sysctl -n iogpu.wired_limit_mb)
  [ "$now" -ge "$WIRED_LIMIT_MB" ] && return 0
  if [ ! -t 0 ]; then  # started at login: the boot job of "muse autostart on" sets it, nobody can type a password here
    for _ in $(seq 1 60); do [ "$(sysctl -n iogpu.wired_limit_mb)" -ge "$WIRED_LIMIT_MB" ] && return 0; sleep 2; done
    die "GPU 메모리 한도가 낮습니다. 터미널에서 muse start 를 실행하세요."
  fi
  say "GPU 메모리 한도를 ${WIRED_LIMIT_MB}MB로 올립니다 (재부팅하면 원래대로 돌아갑니다). Mac 암호가 필요합니다."
  sudo sysctl "iogpu.wired_limit_mb=$WIRED_LIMIT_MB" >/dev/null || die "한도를 올리지 못했습니다. 직접 실행: sudo sysctl iogpu.wired_limit_mb=$WIRED_LIMIT_MB"
  ok "GPU 메모리 한도 ${WIRED_LIMIT_MB}MB"
}
