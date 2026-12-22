# Muse Glimmer 1.5 30B, 24GB 맥북에서 빠르게 쓰기

Meta의 30B 모델 [Muse Glimmer 1.5](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B)를 인터넷 연결 없이 내 맥에서 돌리는 설치 패키지입니다.
명령어 하나로 엔진, 모델, 웹 채팅, 코딩 에이전트([Pi](https://pi.dev))까지 설치됩니다.

```bash
git clone https://github.com/JungmoKoo/MuseGlimmer1.5.git && cd MuseGlimmer1.5 && ./install.sh
```

- 모델 20GB를 내려받습니다. 중간에 끊기면 `./install.sh`를 다시 실행하세요. 이어받습니다.
- 도중에 Mac 암호를 물어볼 수 있습니다(GPU 메모리 한도 설정, Homebrew가 없을 때 설치).
- 설치가 끝나면 텍스트와 이미지 질문을 하나씩 던져 동작을 확인합니다.

## 필요한 사양

| 항목 | 조건 |
|---|---|
| 칩 | Apple M3 이상 |
| 메모리 | 24GB 이상 |
| macOS | 26.4 이상 |
| 디스크 여유 | 60GB 이상 (모델 20GB, 대화 캐시 최대 32GB) |

조건이 안 맞으면 설치 프로그램이 이유를 알려주고 멈춥니다.
**실제로 시험한 기기는 M5 Pro 24GB(macOS 27.3) 한 대입니다.** 다른 칩에서는 속도가 다르고, 특히 M3와 M4는 더 느릴 것으로 예상합니다.

## 사용법

| 하고 싶은 일 | 명령 |
|---|---|
| 브라우저에서 대화 | `muse chat` |
| 코딩 에이전트 | 작업 폴더에서 `pi` |
| 이미지 질문 | 웹 채팅에 첨부하거나 `pi @사진.png "설명해줘"` |
| 더 빠른 답 | `pi --thinking low` |
| 끄기 / 켜기 | `muse stop` / `muse start` |
| 상태 확인 | `muse status` |
| 이 맥의 속도 측정 | `muse bench` |
| 삭제 | `muse uninstall` |

- **재부팅한 뒤에는 `muse start`를 한 번 실행하세요.** 메모리가 32GB보다 작은 맥은 GPU 메모리 한도가 초기화되므로 암호를 다시 묻습니다.
- 다른 프로그램에서는 OpenAI 호환 주소 `http://127.0.0.1:8080/v1`, 모델 이름 `muse-glimmer-1.5-30b`를 쓰면 됩니다. API 키는 아무 값이나 됩니다.
- 이 서버는 내 맥에서만 접속됩니다.
- **Pi는 명령을 실행하기 전에 승인을 묻지 않습니다.** 중요한 폴더에서는 조심하세요.

## 성능 (M5 Pro 24GB)

| | 처음 구성 (llama.cpp) | 이 패키지 |
|---|---|---|
| 텍스트 생성 | 20.3 tok/s | **47 tok/s** |
| 이미지를 받을 수 있는 상태의 생성 | 15.8 tok/s | **35.8 tok/s** |
| 같은 34문항 풀이 (생각 강도 high) | 35.8분 | **9.4분** |
| 컨텍스트 | 64K | **128K** |

- 4비트 가중치(Meta 공식 INT4 QAT)를 씁니다.
- 생각 강도를 low로 낮추면 같은 34문항이 2.1분에 끝났고, 정답 수는 high와 비슷했습니다(32문항 중 31개 대 30개).
- 약 112,000토큰을 채운 상태에서도 앞·중간·뒤에 숨긴 암호를 모두 찾았습니다. 텍스트와 이미지 대화 모두 확인했습니다.

자세한 측정값은 [docs/RESULTS.md](docs/RESULTS.md)에 있습니다.

## 어떻게 동작하나

```
웹 채팅 / Pi / API ──> 라우터 :8080 ─┬─ 텍스트 ───────────> Splash (드래프터 사용, 가장 빠름)
                                    ├─ 이미지 ───────────> oMLX (이미지 인코더 + 드래프터)
                                    └─ 이미지 + 긴 대화 ─> oMLX (드래프터 없음, 128K까지)
```

- 24GB에는 엔진 하나만 들어갑니다. 라우터가 요청을 보고 알아서 바꿉니다.
- 첫 이미지는 엔진을 바꾸느라 10초쯤 기다립니다(설치 직후 처음 한 번은 30초쯤). 이미지를 쓰지 않으면 몇 분 뒤 빠른 텍스트 엔진으로 돌아갑니다.
- 긴 글을 한 번에 넣으면 1만 토큰에 30초쯤 걸립니다. 이어지는 질문은 새로 추가된 부분만 읽습니다.

## 문제가 생기면

| 증상 | 해결 |
|---|---|
| 켜지지 않음, `not enough free memory` | Chrome처럼 메모리를 많이 쓰는 앱을 닫고 `muse start` |
| 갑자기 느려짐 | `muse status`로 엔진 확인. 이미지가 든 긴 대화는 약 15 tok/s가 정상이며, 텍스트만 쓸 때는 새 대화를 여세요 |
| 포트 8080을 이미 사용 중 | `MUSE_PORT=8090 ./install.sh --no-start`로 Pi 주소를 바꾼 뒤 `MUSE_PORT=8090 muse start` |
| 그 밖의 오류 | `muse logs`로 기록 확인 |

**대화 내용은 디스크에 캐시로 남습니다** (`state/splash-cache`, `state/omlx-cache`, 각각 최대 16GB). 지우려면 `muse stop` 뒤에 두 폴더를 삭제하세요.

## 폴더 구성

| 경로 | 내용 |
|---|---|
| `install.sh`, `bin/muse` | 설치와 실행 |
| `server/` | 라우터와 두 엔진의 실행 설정 |
| `config/` | 고정한 버전, 모델 파일 목록과 SHA256 |
| `patches/` | oMLX의 긴 이미지 대화 메모리 문제를 고치는 패치 |
| `tools/`, `evals/` | 속도 측정 도구와 품질 시험 문항 |
| `docs/` | [결과](docs/RESULTS.md), [작업 기록](docs/WORKLOG.md), 상세 보고서 |

## 출처

이 저장소에는 모델이나 엔진이 들어 있지 않고, 설치할 때 원본 배포처에서 받습니다.
[Splash](https://github.com/incoai/splash) (Apache-2.0) · [oMLX](https://github.com/jundot/omlx) (Apache-2.0) · [Pi](https://pi.dev) · 모델: [Meta](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B), [Shiftedx](https://huggingface.co/Shiftedx/Muse-Glimmer-1.5-30B-QAD-INT4-Vision-MLX), [Avifenesh](https://huggingface.co/Avifenesh/Muse-Glimmer-1.5-30B-INT4-assistant-MLX-g128)

모델을 쓸 때는 함께 내려받는 `LICENSE`와 `USAGE_POLICY.md`를 따라야 합니다.
