# Muse Glimmer 1.5 30B, MacBook Accel

## 🚀 Quick Start

**1. 설치** (터미널에 복사 후 붙여넣기)

```bash
git clone https://github.com/JungmoKoo/MuseGlimmer1.5.git && cd MuseGlimmer1.5 && ./install.sh
```

**2. 브라우저에서 대화**

```bash
muse chat
```

**3. 코딩 에이전트** (작업할 폴더에서 실행)

```bash
pi
```

- 모델 20GB 자동 다운로드, 끊기면 `./install.sh` 재실행으로 이어받기
- 설치 중 Mac 암호 입력 필요할 수 있음 (GPU 메모리 한도 설정, Homebrew 설치)
- 설치 마지막에 텍스트·이미지 질문으로 동작 자동 확인

## Overview

- Meta의 30B 모델 [Muse Glimmer 1.5](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B)를 24GB 맥북에서 빠르게 구동하는 설치 패키지
- 엔진, 모델, 웹 채팅, 코딩 에이전트([Pi](https://pi.dev))를 한 번에 설치
- 4비트 가중치 (Meta 공식 INT4 QAT), 이미지 입력, 128K 컨텍스트 지원
- 설치 후 인터넷 연결 없이 동작, 내 맥에서만 접속 가능

## Performance

### Generation Speed

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/speed-dark.svg">
  <img alt="단계별 생성 속도(tok/s). 텍스트: Baseline 17.4, Step 1 20.3, Step 2 47.7, Final 47.2. 이미지 입력: Baseline 15.8, Step 1 13.3, Step 2 21.0, Final 35.8" src="docs/assets/speed-light.svg">
</picture>

- **텍스트:** 17.4 → 47.2 tok/s, **2.7배**
- **이미지 입력:** 15.8 → 35.8 tok/s, **2.3배**
- 텍스트의 Final은 Step 2와 속도 차이 없음, 메모리를 840MB 줄여 128K 컨텍스트 확보
- 이미지의 Step 1·2는 시도 후 채택하지 않은 구성

### Task Time

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/task-time-dark.svg">
  <img alt="같은 34문항을 푼 시간(분). llama.cpp high 35.8, Splash high 9.4, Splash medium 5.1, Splash low 2.1" src="docs/assets/task-time-light.svg">
</picture>

- **같은 생각 강도(high):** 35.8분 → 9.4분, **3.8배**
- **강도별 정답 수 (32문항 채점):** low 31, medium 31, high 30으로 비슷한 수준
- 평소에는 low, 어려운 문제에는 medium이나 high 권장

### Notes

- 측정 기기: M5 Pro 24GB 한 대
- llama.cpp의 17.4, 20.3, 15.8, 13.3은 이전 측정 도구의 값으로, 프롬프트와 생각 강도가 조금 다름
- 34문항은 텍스트 Step 2 구성에서 측정
- 128K 검증: 약 112,000토큰 입력에서 숨긴 암호 3개를 모두 찾음 (텍스트, 이미지 대화 각각)
- 상세 결과: [docs/RESULTS.md](docs/RESULTS.md), llama.cpp 단계: [docs/details/BENCHMARK_LLAMACPP.md](docs/details/BENCHMARK_LLAMACPP.md)

## Requirements

| 항목 | 조건 |
|---|---|
| 칩 | Apple M3 이상 |
| 메모리 | 24GB 이상 |
| macOS | 26.4 이상 |
| 디스크 여유 | 60GB 이상 (모델 20GB, 대화 캐시 최대 32GB) |

- 조건 미달 시 이유를 표시하고 설치 중단
- M5 Pro 외의 칩은 미검증, M3·M4는 더 느릴 것으로 예상

## Usage

| 작업 | 명령 |
|---|---|
| 브라우저 대화 | `muse chat` |
| 코딩 에이전트 | `pi` |
| 이미지 질문 | 웹 채팅에 첨부 또는 `pi @사진.png "설명해줘"` |
| 더 빠른 답 | `pi --thinking low` |
| 켜기 / 끄기 | `muse start` / `muse stop` |
| 상태 확인 | `muse status` |
| 속도 측정 | `muse bench` |

- **재부팅 후:** `muse start` 실행 필요, 메모리 32GB 미만은 암호 재입력
- **Pi 주의:** 명령 실행 전에 승인을 묻지 않음, 중요한 폴더에서는 사용 주의

### API

- OpenAI 호환 주소: `http://127.0.0.1:8080/v1`
- 모델 이름: `muse-glimmer-1.5-30b`
- API 키: 아무 값이나 가능

## How It Works

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/how-it-works-dark.svg">
  <img alt="웹 채팅, Pi, API의 요청을 라우터(127.0.0.1:8080)가 받아 텍스트는 Splash(47 tok/s), 이미지는 oMLX와 드래프터(36 tok/s), 이미지가 있는 긴 대화는 드래프터 없는 oMLX(15 tok/s)로 전달. 첫 이미지에서 약 10초간 엔진을 전환하고, 마지막 이미지 3분 뒤 유휴 상태이면 Splash로 복귀" src="docs/assets/how-it-works-light.svg">
</picture>

- **엔진 자동 전환:** 24GB에는 엔진 하나만 적재 가능, 라우터가 요청을 보고 선택
- **긴 이미지 대화 기준:** 약 16,000토큰 이상
- **설치 직후 첫 이미지:** 약 30초 대기, 이후에는 약 10초
- **텍스트 엔진 복귀 조건:** 마지막 이미지 후 3분, 마지막 요청 후 1분 30초가 모두 지났을 때
- **긴 입력:** 1만 토큰에 약 30초, 이어지는 질문은 추가된 부분만 처리

## Troubleshooting

| 증상 | 해결 |
|---|---|
| 시작 실패, `not enough free memory` | Chrome 등 메모리를 많이 쓰는 앱 종료 후 `muse start` |
| 갑자기 느려짐 | `muse status`로 엔진 확인, 텍스트만 쓸 때는 새 대화 시작 (이미지가 든 긴 대화는 약 15 tok/s가 정상) |
| 포트 8080 사용 중 | `MUSE_PORT=8090 ./install.sh --no-start` 후 `MUSE_PORT=8090 muse start` |
| 다운로드 중단 | `./install.sh` 재실행 |
| 기타 오류 | `muse logs`로 기록 확인 |

## Data & Uninstall

- **대화 캐시:** 대화 내용이 `state/splash-cache`, `state/omlx-cache`에 저장됨 (각각 최대 16GB)
- **캐시 삭제:** `muse stop` 후 두 폴더 삭제
- **전체 삭제:** `muse uninstall` (모델, 캐시, 실행 환경, Pi 설정 제거)

## Project Structure

| 경로 | 내용 |
|---|---|
| `install.sh`, `bin/muse` | 설치, 실행 명령 |
| `server/` | 라우터, 엔진 실행 설정 |
| `config/` | 고정 버전, 모델 파일 목록과 SHA256 |
| `patches/` | oMLX의 긴 이미지 대화 메모리 문제 패치 |
| `tools/`, `evals/` | 설치·측정·그래프 도구, 품질 시험 문항 |
| `docs/` | [측정 결과](docs/RESULTS.md), [작업 기록](docs/WORKLOG.md), 상세 보고서 |

## Credits & License

- **엔진:** [Splash](https://github.com/incoai/splash) (Apache-2.0), [oMLX](https://github.com/jundot/omlx) (Apache-2.0)
- **에이전트:** [Pi](https://pi.dev)
- **모델:** [Meta](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B), [Shiftedx](https://huggingface.co/Shiftedx/Muse-Glimmer-1.5-30B-QAD-INT4-Vision-MLX), [Avifenesh](https://huggingface.co/Avifenesh/Muse-Glimmer-1.5-30B-INT4-assistant-MLX-g128)
- 모델과 엔진은 저장소에 포함하지 않음, 설치 시 원본 배포처에서 다운로드
- 모델 사용 시 함께 받는 `LICENSE`, `USAGE_POLICY.md` 준수 필요
