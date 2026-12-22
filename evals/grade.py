#!/usr/bin/env python3
"""Grade eval results.  Usage: python3 evals/grade.py muse qwen4 [--blind]

--blind writes evals/results/blind_writing.md (writing answers in random order) and keeps the
key in evals/results/blind_key.json, so the writing items can be judged without knowing the model.
"""
import json
import math
import os
import random
import re
import subprocess
import sys
import tempfile
import unicodedata
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from suite import ITEMS  # noqa: E402

BY_ID = {i["id"]: i for i in ITEMS}


def last_answer(text):
    m = re.findall(r"ANSWER\s*[:：]\s*(.+)", text)
    if not m:
        return None
    a = m[-1].strip().strip("*`").strip()
    return a


def to_num(s):
    if s is None:
        return None
    s = s.replace(",", "").replace("원", "").replace("$", "").strip()
    m = re.search(r"-?\d+(?:\.\d+)?(?:/\d+)?", s)
    if not m:
        return None
    v = m.group(0)
    return float(Fraction(v)) if "/" in v else float(v)


def extract_code(text):
    blocks = re.findall(r"```(?:python|py)?\s*\n(.*?)```", text, re.S)
    return blocks[-1] if blocks else None


def run_code(code, tests):
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "t.py")
        open(p, "w").write(code + "\n\n" + tests + "\nprint('ALL_PASS')\n")
        try:
            r = subprocess.run([sys.executable, "-I", p], capture_output=True, text=True, timeout=20, cwd=d)
        except subprocess.TimeoutExpired:
            return False, "timeout"
        ok = "ALL_PASS" in r.stdout
        return ok, ("" if ok else (r.stderr.strip().splitlines() or ["?"])[-1][:120])


def grade(item, rec):
    """-> (score 0/1, note)"""
    text = rec.get("content", "")
    if rec.get("error"):
        return 0, "error: " + rec["error"][:80]
    g = item["grade"]
    if g == "code":
        code = extract_code(text)
        if not code:
            return 0, "no code block"
        if item.get("no_eval") and re.search(r"(?<![\w.])(eval|exec)\s*\(", code):
            return 0, "used eval/exec"
        ok, err = run_code(code, item["tests"])
        return int(ok), err
    ans = last_answer(text)
    if g == "num":
        v = to_num(ans)
        ok = v is not None and abs(v - item["answer"]) <= item.get("tol", 1e-6)
        return int(ok), f"got {ans!r}"
    if g == "frac":
        try:
            ok = Fraction(ans.replace(" ", "")) == Fraction(item["answer"])
        except Exception:  # noqa: BLE001
            ok = False
        return int(ok), f"got {ans!r}"
    if g == "kk":
        got = dict(re.findall(r"([ABC])\s*=\s*(knight|knave)", ans or "", re.I))
        got = {k.lower(): v.lower() for k, v in got.items()}
        return int(got == item["answer"]), f"got {ans!r}"
    if g == "mc":
        m = re.search(r"[A-D]", (ans or "").upper())
        return int(bool(m) and m.group(0) == item["answer"]), f"got {ans!r}"
    if g == "word":
        return int(item["answer"] in (ans or "").lower()), f"got {ans!r}"
    if g == "time":
        m = re.search(r"(\d{1,2}):(\d{2})", ans or "")
        return int(bool(m) and f"{int(m.group(1)) % 12 or 12}:{m.group(2)}" == item["answer"]), f"got {ans!r}"
    if g == "point":
        m = re.findall(r"-?\d+(?:\.\d+)?", ans or "")
        if len(m) < 2:
            return 0, f"got {ans!r}"
        x, y = float(m[0]), float(m[1])
        dist = math.hypot(x - item["answer"][0], y - item["answer"][1])
        return int(dist <= 25), f"got ({x:.0f},{y:.0f}) dist {dist:.0f}px"
    if g == "ocr":
        norm = lambda s: re.sub(r"\s+", "", unicodedata.normalize("NFC", s or "")).strip("'\"“”")
        a, b = norm(ans), norm(item["answer"])
        return int(a == b), f"got {ans!r}"
    if g == "exact":
        return int(text.strip() == item["answer"]), f"got {text.strip()[:40]!r}"
    if g == "json_cat":
        try:
            o = json.loads(text.strip())
            ok = (isinstance(o, dict) and set(o) == {"name", "age", "toys"} and isinstance(o["name"], str)
                  and isinstance(o["age"], int) and not isinstance(o["age"], bool) and isinstance(o["toys"], list)
                  and len(o["toys"]) == 3 and all(isinstance(t, str) for t in o["toys"]))
            return int(ok), "" if ok else "schema mismatch"
        except Exception:  # noqa: BLE001
            return 0, f"not pure JSON: {text.strip()[:40]!r}"
    if g == "three_da":
        t = text.strip()
        parts = [p for p in re.split(r"(?<=다\.)\s*", t) if p.strip()]
        ok = len(parts) == 3 and all(p.strip().endswith("다.") for p in parts) and t.count(".") == 3
        return int(ok), f"{len(parts)} parts: {t[:60]!r}"
    if g == "fruits":
        t = text.strip()
        xs = [x.strip() for x in t.split(",")]
        ok = (len(xs) == 5 and len(set(xs)) == 5 and all(re.fullmatch(r"[a-z ]+", x) for x in xs)
              and xs == sorted(xs, reverse=True) and "\n" not in t)
        return int(ok), f"{t[:60]!r}"
    if g == "short":
        n = len(text.split())
        return int(0 < n < 20), f"{n} words"
    if g == "upper_weather":
        t = text.strip()
        letters = [c for c in t if c.isalpha()]
        ok = (bool(letters) and all(c.isupper() for c in letters) and all(ord(c) < 128 for c in letters)
              and "WEATHER" in t and "TODAY" in t)
        return int(ok), f"{t[:60]!r}"
    if g == "judge":
        return None, "judged separately"
    raise ValueError(g)


def load(label):
    p = os.path.join(HERE, "results", f"{label}.jsonl")
    recs = {}
    for line in open(p):
        if line.strip():
            r = json.loads(line)
            recs[r["id"]] = r
    return recs


def main():
    labels = [a for a in sys.argv[1:] if not a.startswith("--")]
    res = {lab: load(lab) for lab in labels}
    cats = ["code", "math", "know", "inst", "vision"]
    names = {"code": "코딩", "math": "수학·추론", "know": "지식·한국어", "inst": "지시 따르기", "vision": "이미지"}
    table = {lab: {c: [0, 0] for c in cats} for lab in labels}
    detail = []
    for item in ITEMS:
        if item["cat"] not in cats:
            continue
        row = [item["id"]]
        for lab in labels:
            rec = res[lab].get(item["id"])
            if rec is None:
                row.append("-")
                continue
            s, note = grade(item, rec)
            table[lab][item["cat"]][0] += s
            table[lab][item["cat"]][1] += 1
            row.append(f"{'O' if s else 'X'} {rec.get('gen_tokens', '?')}tok {rec.get('wall', '?')}s {note}")
        detail.append(row)
    print("| 영역 | " + " | ".join(labels) + " |")
    print("|---|" + "---|" * len(labels))
    tot = {lab: [0, 0] for lab in labels}
    for c in cats:
        cells = []
        for lab in labels:
            s, n = table[lab][c]
            tot[lab][0] += s
            tot[lab][1] += n
            cells.append(f"{s}/{n}")
        print(f"| {names[c]} | " + " | ".join(cells) + " |")
    print("| **합계** | " + " | ".join(f"**{tot[lab][0]}/{tot[lab][1]}**" for lab in labels) + " |")
    print()
    for lab in labels:
        recs = [r for r in res[lab].values() if not r.get("error")]
        wall = sum(r.get("wall", 0) for r in recs)
        toks = sum(r.get("gen_tokens") or 0 for r in recs)
        trunc = sum(1 for r in recs if r.get("finish") == "length")
        print(f"{lab}: total wall {wall / 60:.1f} min, generated {toks} tok, mean {toks / max(wall, 1):.1f} tok/s "
              f"(incl. prefill), truncated {trunc}")
    print()
    for row in detail:
        print(" | ".join(row))
    if "--blind" in sys.argv:
        key = {}
        out = ["# Blind writing comparison\n"]
        rnd = random.Random()
        for item in ITEMS:
            if item["grade"] != "judge":
                continue
            order = labels[:]
            rnd.shuffle(order)
            key[item["id"]] = order
            out.append(f"## {item['id']}: {item['prompt']}\n")
            for k, lab in enumerate(order):
                out.append(f"### Response {k + 1}\n\n{res[lab][item['id']]['content'].strip()}\n")
        open(os.path.join(HERE, "results", "blind_writing.md"), "w").write("\n".join(out))
        json.dump(key, open(os.path.join(HERE, "results", "blind_key.json"), "w"))
        print("\nwrote results/blind_writing.md (key in results/blind_key.json)")


if __name__ == "__main__":
    main()
