#!/bin/bash
# Run the two Pi agent tasks for one model.  Usage: evals/run_agentic.sh LABEL PI_MODEL
#   e.g. evals/run_agentic.sh muse muse-local/muse-glimmer-1.5-30b
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
LABEL="$1"; MODEL="$2"
W="$ROOT/evals/work/$LABEL"
rm -rf "$W"; mkdir -p "$W"
cp -R "$ROOT/evals/agentic/bugfix" "$W/bugfix"
cp -R "$ROOT/evals/agentic/report" "$W/report"
NOTE="패키지 설치나 인터넷 접속은 하지 마."
P1="이 폴더의 테스트(test_inventory.py)가 일부 실패해. 테스트 파일은 수정하지 말고 inventory.py만 고쳐서 'python3 -m unittest'가 모두 통과하게 해줘. $NOTE"
P2="이 폴더의 data.csv(열: name,department,salary)를 읽어서 부서별 평균 연봉을 높은 순으로 출력하는 report.py를 만들어줘. 규칙: 값 앞뒤 공백은 무시하고, salary가 비어 있는 행은 건너뛰어. 출력은 한 줄에 하나씩 '부서: 평균' 형식이고 평균은 소수점 첫째 자리까지 표시해 (예: 마케팅: 4210.3). 그 외 다른 출력은 하지 마. 만든 뒤 실행해서 확인해줘. $NOTE"
for task in bugfix report; do
  [ $task = bugfix ] && P="$P1" || P="$P2"
  cd "$W/$task"
  T0=$(date +%s)
  # 15-minute cap per task
  perl -e 'alarm shift; exec @ARGV' 900 pi -p --model "$MODEL" "$P" </dev/null > "$W/$task.log" 2>&1
  echo "$task exit=$? wall=$(( $(date +%s) - T0 ))s" | tee -a "$W/summary.txt"
done
python3 "$ROOT/evals/check_agentic.py" "$W" | tee -a "$W/summary.txt"
