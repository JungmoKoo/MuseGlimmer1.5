#!/usr/bin/env python3
"""Korean answers: how often do foreign scripts (Chinese characters, kana) leak into the text?

Usage: python3 evals/korean_mix.py --port 8080 --label muse --n 2
"""
import argparse
import json
import os
import re
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
MEETING = ("오늘 회의에서는 다음 달 출시 일정이 논의되었다. 개발팀은 결제 모듈 테스트가 아직 끝나지 않아 출시를 "
           "2주 미루자고 제안했다. 마케팅팀은 이미 광고 예약이 끝나 일정 변경이 어렵다고 반대했다. 결국 결제 모듈을 "
           "제외한 기능만 먼저 출시하고, 결제 기능은 2주 뒤 업데이트로 추가하기로 합의했다. 다음 회의는 금요일 오후 "
           "2시에 열린다.")
PROMPTS = [
    "비전공자에게 '양자화(quantization)'가 무엇이고 왜 로컬 AI 모델에 중요한지 5문장 이내로 설명해줘.",
    "팀장님께 내일 오전 반차를 쓰겠다고 정중하게 요청하는 짧은 메신저 메시지를 써줘. 사유는 병원 진료야.",
    "재택근무의 장점과 단점을 각각 세 가지씩 정리해줘.",
    "초등학생에게 광합성을 쉽게 설명해줘.",
    "다음 회의 내용을 3줄로 요약해줘:\n\n" + MEETING,
    "파이썬을 처음 배우는 사람에게 리스트와 딕셔너리의 차이를 예시와 함께 설명해줘.",
    "주말에 서울에서 할 만한 실내 데이트 코스를 추천해줘.",
    "배송이 5일 지연되어 화가 난 고객의 항의 이메일에 대한 정중한 답장을 써줘.",
]
FOREIGN = re.compile(r"[\u4e00-\u9fff\u3040-\u30ff]+")


def ask(port, prompt, effort, extra=None):
    body = {"messages": [{"role": "user", "content": prompt}], "max_tokens": 8192, "reasoning_effort": effort,
            "cache_prompt": False, **(extra or {})}
    req = urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=3600) as r:
        resp = json.load(r)
    return resp["choices"][0]["message"].get("content") or "", time.time() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--n", type=int, default=2)
    ap.add_argument("--effort", default="high")
    ap.add_argument("--sampling", default="", help='JSON of extra sampling fields, e.g. {"temperature":0.7}')
    a = ap.parse_args()
    extra = json.loads(a.sampling) if a.sampling else None
    out = os.path.join(HERE, "results", f"komix-{a.label}.jsonl")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bad = total = 0
    with open(out, "w") as f:
        for i, p in enumerate(PROMPTS):
            for k in range(a.n):
                text, wall = ask(a.port, p, a.effort, extra)
                hits = FOREIGN.findall(text)
                total += 1
                bad += bool(hits)
                f.write(json.dumps({"prompt": i, "sample": k, "hits": hits, "wall": round(wall, 1),
                                    "content": text}, ensure_ascii=False) + "\n")
                print(f"[{a.label}] p{i} s{k} {wall:5.1f}s foreign={hits}", flush=True)
    print(f"[{a.label}] answers with foreign script: {bad}/{total}")


if __name__ == "__main__":
    main()
