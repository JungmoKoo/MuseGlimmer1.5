#!/usr/bin/env bash
# One-command setup of Muse Glimmer 1.5 30B on an Apple Silicon Mac (24 GB or more).
#   ./install.sh [--no-pi] [--opencode] [--no-start]      Safe to run again: finished steps are skipped, downloads resume.
#   MUSE_MODELS=/path   keep the model files elsewhere        MUSE_PORT=8080   server port
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
source "$ROOT/server/common.sh"
WITH_PI=1; WITH_OC=0; START=1
for a in "$@"; do case "$a" in --no-pi) WITH_PI=0;; --opencode) WITH_OC=1;; --no-start) START=0;; *) die "알 수 없는 옵션: $a";; esac; done

say "1/7 사양 확인"
check_system
if [ ! -d "$MUSE_MODELS/.verified" ]; then
  free=$(df -g "$ROOT" | awk 'NR==2 {print $4}')
  [ "$free" -ge 60 ] || die "디스크 여유 ${free}GB: 60GB 이상이 필요합니다 (모델 20GB, 대화 캐시 최대 32GB)."
fi

say "2/7 Homebrew 프로그램 (Splash, uv)"
if ! command -v brew >/dev/null; then
  warn "Homebrew가 없어 공식 설치 프로그램을 실행합니다. Mac 암호를 물어봅니다."
  /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
  eval "$(/opt/homebrew/bin/brew shellenv)"
fi
command -v uv >/dev/null || brew install uv
if ! command -v splash >/dev/null; then brew tap incoai/tap; brew install incoai/tap/splash; fi
v=$(brew list --versions splash 2>/dev/null | awk '{print $2}')
if [ "$v" = "$SPLASH_TESTED" ]; then ok "Splash $v"; else warn "Splash ${v:-알 수 없음}: 시험한 버전은 $SPLASH_TESTED 입니다. 문제가 생기면 알려주세요."; fi

say "3/7 이미지 엔진 (oMLX $OMLX_VERSION)"
[ -x "$PY" ] || uv venv -q --python 3.12 "$VENV"
uv pip install -q --python "$PY" --no-deps -r "$ROOT/config/requirements-omlx.txt"
target="$VENV/lib/python3.12/site-packages/omlx/patches/mlx_vlm_muse_glimmer_compat/vendor/mlx_vlm/models/muse_glimmer/muse_glimmer.py"
if grep -q LazyPromptEmbeds "$target"; then ok "긴 이미지 대화 패치: 이미 적용됨"; else
  patch -s "$target" "$ROOT/patches/omlx-0.8.8-muse-lazy-embeds.patch"; ok "긴 이미지 대화 패치 적용"
fi
"$PY" "$ROOT/tools/configure_omlx.py" >/dev/null; ok "oMLX $OMLX_VERSION"

say "4/7 모델 다운로드 (약 20GB, 끊기면 다시 실행해 이어받기)"
"$PY" "$ROOT/tools/download_models.py"

say "5/7 코딩 에이전트 (Pi, opencode)"
if [ "$WITH_PI" = 1 ]; then
  if ! command -v pi >/dev/null; then
    command -v npm >/dev/null || brew install node
    npm install -g --silent "@earendil-works/pi-coding-agent@$PI_VERSION"
  fi
  "$PY" "$ROOT/tools/configure_pi.py"; ok "Pi $(pi --version 2>/dev/null)"
else ok "Pi 건너뜀 (--no-pi)"; fi
if [ "$WITH_OC" = 1 ] && ! command -v opencode >/dev/null; then brew install opencode; fi
if command -v opencode >/dev/null; then
  if "$PY" "$ROOT/tools/configure_opencode.py"; then ok "opencode $(opencode --version 2>/dev/null | grep -o '[0-9][0-9.]*' | head -1)"
  else warn "opencode 설정은 건너뛰었습니다."; fi
else ok "opencode 없음 (함께 설치하려면 ./install.sh --opencode)"; fi

say "6/7 muse 명령"
dir="${MUSE_BIN_DIR:-$(brew --prefix)/bin}"; link="$dir/muse"
if [ -e "$link" ] && [ "$(readlink "$link" || true)" != "$ROOT/bin/muse" ]; then
  if [ -L "$link" ] && [[ "$(readlink "$link")" == */bin/muse ]]; then ln -sf "$ROOT/bin/muse" "$link"; ok "$link (이전 설치를 대체)"
  else warn "$link 가 이미 있어 만들지 않았습니다. 대신 $ROOT/bin/muse 를 쓰세요."; fi
else ln -sf "$ROOT/bin/muse" "$link"; ok "$link"; fi

say "7/7 시작과 동작 확인"
if [ "$START" = 1 ]; then "$ROOT/bin/muse" test; else ok "건너뜀 (--no-start). 켜려면: muse start"; fi

cat <<DONE

${G}${B}설치가 끝났습니다.${N}
  muse chat     브라우저에서 대화
  pi            작업 폴더에서 코딩 에이전트
  muse stop     끄기 (메모리 약 18GB 반환)
  muse start    다시 켜기 (재부팅 후에도 이 명령)
  muse autostart on   재부팅해도 자동으로 켜지게 하기
DONE
