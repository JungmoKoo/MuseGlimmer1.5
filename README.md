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

- [opencode](https://opencode.ai)를 쓰면 `pi` 대신 `opencode` 실행, 이미 설치돼 있으면 설치 과정에서 Muse가 자동 등록됨
- opencode까지 새로 설치: `./install.sh --opencode`

- 모델 20GB 자동 다운로드, 끊기면 `./install.sh` 재실행으로 이어받기
- 설치 중 Mac 암호 입력 필요할 수 있음 (GPU 메모리 한도 설정, Homebrew 설치)
- 설치 마지막에 텍스트·이미지 질문으로 동작 자동 확인

## Overview

- Meta의 30B 모델 [Muse Glimmer 1.5](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B)를 24GB 맥북에서 빠르게 구동하는 설치 패키지
- 엔진, 모델, 웹 채팅, 코딩 에이전트([Pi](https://pi.dev))를 한 번에 설치, [opencode](https://opencode.ai)도 지원
- 4비트 가중치 (Meta 공식 INT4 QAT), 이미지 입력, 128K 컨텍스트 지원
- 설치 후 인터넷 연결 없이 동작, 내 맥에서만 접속 가능

## Performance

### At a Glance

**Text**

| 구성 | 엔진 | 컨텍스트 | 속도 (tok/s) | 메모리 (GB) | 남는 메모리 (GB) |
|---|---|---:|---:|---:|---:|
| Baseline | llama.cpp | 32K | 17.4 | 16.5 | 7.5 |
| Step 1 | llama.cpp + 드래프터 | 32K | 20.3 | 19.0 | 5.0 |
| Step 2 | Splash + 드래프터 | 64K | 47.7 | 18.1 | 5.9 |
| **Final** | **Splash + 드래프터 + MLX 가중치** | **128K** | **47.2** | **17.3~17.8** | **6.2~6.7** |

**Image Input Enabled**

| 구성 | 엔진 | 컨텍스트 | 속도 (tok/s) | 메모리 (GB) | 남는 메모리 (GB) |
|---|---|---:|---:|---:|---:|
| Baseline | llama.cpp | 32K | 15.8 | 21.0 | 3.0 |
| Step 1 | llama.cpp + 드래프터 | 32K | 13.3 | 약 23.5 | 0.5, 스왑 발생 |
| Step 2 | 패치한 llama.cpp + 드래프터 | 64K | 21.0 | 미측정 | – |
| **Final** | **oMLX + 드래프터** | **16K** | **35.8** | **19.6~19.9** | **4.1~4.4** |
| **Final (긴 대화)** | **oMLX** | **128K** | **약 15** | **18.2~19.6** | **4.4~5.8** |

- **남는 메모리:** 24GB에서 엔진 사용량을 뺀 값, macOS와 다른 앱이 나눠 쓰는 몫
- **설치 패키지의 메모리 사용:** 텍스트 약 17.5GB, 이미지 최대 약 20GB (엔진은 한 번에 하나만 적재)
- **자동 반환:** 5분 동안 안 쓰면 약 16GB를 돌려줌, 다음 질문 때 약 3초 만에 다시 적재
- **이미지 사용 중에는 여유가 적음:** Chrome 등 큰 앱은 종료 권장

### Memory by Context Length

| 대화 길이 (토큰) | 텍스트 메모리 (GB) | 텍스트 속도 (tok/s) | 이미지 메모리 (GB) | 이미지 속도 (tok/s) |
|---:|---:|---:|---:|---:|
| 약 1,500 | 17.3 | 52 | 19.6 | 45 |
| 약 15,000 | 17.4 | 50 | 19.9 | 35 |
| 약 33,000 | 17.4 | 59 | 18.6 | 17 |
| 약 62,000 | 17.5 | 46 | 19.2 | 16 |
| 약 121,000 | 17.8 | 45 | 19.6 | 14 |

- **텍스트:** 1,400토큰에서 122,000토큰까지 늘려도 메모리 증가는 0.5GB
- **이미지:** 약 16,000토큰부터 드래프터를 내려 메모리 확보, 대신 속도 감소
- 속도는 길이별 1회 측정값, 답변 내용에 따라 달라짐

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
- 메모리: GPU 메모리 증가분과 엔진 프로세스 메모리의 합, 1GB는 1024³바이트 (활성 상태 보기와 같은 단위)
- 이미지 Step 1의 메모리는 계산값 (이미지 Baseline + 드래프터 증가분 2.5GB), Step 2는 빌드를 지워 측정 불가
- llama.cpp는 설정한 컨텍스트만큼 메모리를 미리 확보, 텍스트 Baseline을 128K로 설정하면 18.7GB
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
| 코딩 에이전트 | `pi` 또는 `opencode` |
| 이미지 질문 | 웹 채팅에 첨부 또는 `pi @사진.png "설명해줘"` |
| 더 빠른 답 | `pi --thinking low`, opencode v2는 `opencode run --model muse-local/muse-glimmer-1.5-30b#low "질문"` |
| 켜기 / 끄기 | `muse start` / `muse stop` |
| 재부팅해도 자동으로 켜기 | `muse autostart on` (해제는 `off`) |
| 상태 확인 | `muse status` |
| 속도 측정 | `muse bench` |

- **계속 켜두고 사용 가능:** 쉬는 동안 메모리 자동 반환, 시간 변경은 `muse stop` 후 `MUSE_IDLE=30m muse start` (`off`는 항상 적재)
- **자동 시작:** `muse autostart on`을 한 번 실행하면 부팅 때 GPU 메모리 한도를 올리고, 로그인 때 서버를 켬 (암호는 이때 한 번만 입력)
- **자동 시작을 쓰지 않으면:** 재부팅 후 `muse start` 실행 필요, 메모리 32GB 미만은 암호 재입력
- **잠자기:** 요청 처리 중과 마지막 요청 후 10분 동안만 맥이 잠들지 않게 유지
- **Pi 주의:** 명령 실행 전에 승인을 묻지 않음, 중요한 폴더에서는 사용 주의

### API

- OpenAI 호환 주소: `http://127.0.0.1:8080/v1`
- 모델 이름: `muse-glimmer-1.5-30b`
- API 키: 아무 값이나 가능

## How It Works

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/how-it-works-dark.svg">
  <img alt="웹 채팅, Pi와 opencode, API의 요청을 라우터(127.0.0.1:8080)가 받아 텍스트는 Splash(47 tok/s), 이미지는 oMLX와 드래프터(36 tok/s), 이미지가 있는 긴 대화는 드래프터 없는 oMLX(15 tok/s)로 전달. 첫 이미지에서 약 10초간 엔진을 전환하고, 마지막 이미지 3분 뒤 유휴 상태이면 Splash로 복귀" src="docs/assets/how-it-works-light.svg">
</picture>

- **엔진 자동 전환:** 24GB에는 엔진 하나만 적재 가능, 라우터가 요청을 보고 선택
- **긴 이미지 대화 기준:** 약 16,000토큰 이상
- **설치 직후 첫 이미지:** 약 30초 대기, 이후에는 약 10초
- **텍스트 엔진 복귀 조건:** 마지막 이미지 후 3분, 마지막 요청 후 1분 30초가 모두 지났을 때
- **유휴 시 메모리 반환:** 텍스트 엔진이 5분 동안 요청을 받지 않으면 모델을 메모리에서 내림, 대화는 디스크 캐시에서 복원
- **긴 입력:** 1만 토큰에 약 30초, 이어지는 질문은 추가된 부분만 처리

## Troubleshooting

| 증상 | 해결 |
|---|---|
| 시작 실패, `not enough free memory` | Chrome 등 메모리를 많이 쓰는 앱 종료 후 `muse start` |
| 갑자기 느려짐 | `muse status`로 엔진 확인, 텍스트만 쓸 때는 새 대화 시작 (이미지가 든 긴 대화는 약 15 tok/s가 정상) |
| `does not fit under the metal_cap`, `Metal memory budget` 오류 | 재부팅으로 GPU 메모리 한도가 초기화된 상태, `muse stop` 후 `muse start` |
| 포트 8080 사용 중 | `MUSE_PORT=8090 ./install.sh --no-start` 후 `MUSE_PORT=8090 muse start` |
| 다운로드 중단 | `./install.sh` 재실행 |
| 기타 오류 | `muse logs`로 기록 확인 |

## Data & Uninstall

- **대화 캐시:** 대화 내용이 `state/splash-cache`, `state/omlx-cache`에 저장됨 (각각 최대 16GB)
- **캐시 삭제:** `muse stop` 후 두 폴더 삭제
- **전체 삭제:** `muse uninstall` (모델, 캐시, 실행 환경, 자동 시작, Pi와 opencode 설정 제거)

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
- **에이전트:** [Pi](https://pi.dev), [opencode](https://opencode.ai)
- **모델:** [Meta](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B), [Shiftedx](https://huggingface.co/Shiftedx/Muse-Glimmer-1.5-30B-QAD-INT4-Vision-MLX), [Avifenesh](https://huggingface.co/Avifenesh/Muse-Glimmer-1.5-30B-INT4-assistant-MLX-g128)
- 모델과 엔진은 저장소에 포함하지 않음, 설치 시 원본 배포처에서 다운로드
- 모델 사용 시 함께 받는 `LICENSE`, `USAGE_POLICY.md` 준수 필요
