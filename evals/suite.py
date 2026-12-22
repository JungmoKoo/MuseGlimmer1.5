"""Eval items: Muse Glimmer vs Qwen4 on this PC. Every item except the two writing items is graded automatically."""

ANS = "\n\nGive the final answer on the last line in the form 'ANSWER: <answer>'."
ANS_KO = "\n\n마지막 줄에 'ANSWER: <답>' 형식으로 최종 답을 적어줘."
CODE = ("\n\nRespond with a single ```python code block that contains the complete implementation "
        "(imports included). Do not include tests or example usage.")

ITEMS = []


def add(id, cat, prompt, grade, **kw):
    ITEMS.append({"id": id, "cat": cat, "prompt": prompt, "grade": grade, **kw})


# ---------------------------------------------------------------- coding (hidden unit tests)
add("c1", "code", "Write a Python function `parse_duration(s: str) -> int` that converts an ISO-8601 duration to total "
    "seconds. Support weeks (W), days (D) and, after a 'T', hours (H), minutes (M), seconds (S); integer values only. "
    "Raise ValueError for malformed input, including an empty string, a bare 'P' or 'PT', hours/minutes/seconds "
    "without 'T', or days/weeks after 'T'." + CODE, "code", tests="""
assert parse_duration("P3DT4H12M") == 274320
assert parse_duration("PT45S") == 45
assert parse_duration("P1W") == 604800
assert parse_duration("PT1H30M5S") == 5405
assert parse_duration("P0D") == 0
for bad in ["", "3D", "P", "PT", "P1H", "PT1D", "P1DT", "PXD"]:
    try:
        parse_duration(bad)
    except ValueError:
        pass
    else:
        raise AssertionError("no ValueError for %r" % bad)
""")
add("c2", "code", "Implement a Python class `LRUCache` with `__init__(self, capacity: int)`, `get(self, key) -> int` "
    "(returns -1 if missing) and `put(self, key, value) -> None`. Both operations must be O(1); when the capacity is "
    "exceeded, evict the least recently used key. `get` and `put` both count as a use." + CODE, "code", tests="""
c = LRUCache(2); c.put(1, 1); c.put(2, 2); assert c.get(1) == 1; c.put(3, 3); assert c.get(2) == -1
c.put(4, 4); assert c.get(1) == -1; assert c.get(3) == 3; assert c.get(4) == 4
c = LRUCache(1); c.put(1, 1); c.put(1, 10); assert c.get(1) == 10; c.put(2, 2); assert c.get(1) == -1
c = LRUCache(2); c.put(1, 1); c.put(2, 2); c.put(1, 5); c.put(3, 3); assert c.get(2) == -1 and c.get(1) == 5
""")
add("c3", "code", "Write `merge_intervals(intervals: list[list[int]]) -> list[list[int]]` that merges overlapping "
    "intervals and returns them sorted by start as a list of [start, end] lists. Intervals that touch "
    "(e.g. [1,2] and [2,3]) count as overlapping. The input may be unsorted or empty." + CODE, "code", tests="""
assert merge_intervals([[1,3],[2,6],[8,10],[15,18]]) == [[1,6],[8,10],[15,18]]
assert merge_intervals([[1,4],[4,5]]) == [[1,5]]
assert merge_intervals([]) == []
assert merge_intervals([[5,7],[1,2],[2,3]]) == [[1,3],[5,7]]
assert merge_intervals([[1,10],[2,3],[4,5]]) == [[1,10]]
""")
add("c4", "code", "Write `evaluate(expr: str) -> float` that evaluates an arithmetic expression with +, -, *, /, "
    "parentheses, unary minus, decimal numbers and arbitrary whitespace, using normal precedence and left "
    "associativity. Do not use eval(), exec() or any parsing library." + CODE, "code", no_eval=True, tests="""
assert evaluate("2+3*4") == 14
assert evaluate("(2+3)*4") == 20
assert evaluate("-3+5") == 2
assert abs(evaluate("2*(3+(4-1))/3") - 4.0) < 1e-9
assert evaluate("10/4") == 2.5
assert evaluate("-(2+3)*2") == -10
assert evaluate(" 7 - -2 ") == 9
assert evaluate("2-3-4") == -5
assert evaluate("100/10/5") == 2
assert abs(evaluate("3.5*2") - 7.0) < 1e-9
""")
add("c5", "code", "Write `chosung(s: str) -> str` that replaces every precomposed Hangul syllable (U+AC00-U+D7A3) with "
    "its initial consonant as a Hangul Compatibility Jamo character (e.g. '한' -> 'ㅎ', U+314E). Every other "
    "character (spaces, Latin letters, digits, punctuation, standalone jamo) stays unchanged." + CODE, "code", tests="""
assert chosung("대한민국") == "ㄷㅎㅁㄱ"
assert chosung("안녕 Hi!") == "ㅇㄴ Hi!"
assert chosung("까치") == "ㄲㅊ"
assert chosung("") == ""
assert chosung("쌍쌍바 123") == "ㅆㅆㅂ 123"
assert chosung("ㄱㄴ") == "ㄱㄴ"
assert chosung("힣가") == "ㅎㄱ"
""")
add("c6", "code", "Write `full_justify(words: list[str], max_width: int) -> list[str]`. Pack words greedily, as many "
    "per line as fit. Pad each line to exactly max_width characters by distributing extra spaces between words as "
    "evenly as possible; when they do not divide evenly, the gaps on the left get more spaces than those on the "
    "right. The last line, and any line with a single word, is left-justified (one space between words) and padded "
    "with spaces on the right. Each word is at most max_width long." + CODE, "code", tests="""
assert full_justify(["This","is","an","example","of","text","justification."], 16) == ["This    is    an","example  of text","justification.  "]
assert full_justify(["What","must","be","acknowledgment","shall","be"], 16) == ["What   must   be","acknowledgment  ","shall be        "]
assert full_justify(["Science","is","what","we","understand","well","enough","to","explain","to","a","computer.","Art","is","everything","else","we","do"], 20) == ["Science  is  what we","understand      well","enough to explain to","a  computer.  Art is","everything  else  we","do                  "]
""")
add("c7", "code", "Write `shortest_path(graph: dict, start, end) -> tuple` using Dijkstra's algorithm. `graph` maps a "
    "node to a dict {neighbor: non-negative weight}; a node may appear only as a neighbor and not as a key. Return "
    "(total_cost, path_as_list_of_nodes). If end is unreachable return (None, []). If start == end return "
    "(0, [start])." + CODE, "code", tests="""
g = {'A': {'B': 1, 'C': 4}, 'B': {'C': 2, 'D': 5}, 'C': {'D': 1}, 'D': {}}
assert shortest_path(g, 'A', 'D') == (4, ['A','B','C','D'])
assert shortest_path(g, 'A', 'A') == (0, ['A'])
assert shortest_path(g, 'D', 'A') == (None, [])
g2 = {'s': {'a': 7, 'b': 2}, 'a': {'t': 1}, 'b': {'a': 3, 't': 8}, 't': {}}
assert shortest_path(g2, 's', 't') == (6, ['s','b','a','t'])
assert shortest_path({'x': {'y': 2}}, 'x', 'y') == (2, ['x','y'])
""")
add("c8", "code", "Write `count_islands(grid: list[str]) -> int`. Each string is a row; '#' is land and '.' is water. "
    "Land cells connect in all 8 directions (diagonals included). Return the number of islands. The grid may be "
    "empty." + CODE, "code", tests="""
assert count_islands(["#..#", ".#..", "....", "##.#"]) == 4
assert count_islands([]) == 0
assert count_islands(["#"]) == 1
assert count_islands(["#.#", ".#.", "#.#"]) == 1
assert count_islands(["##..", "....", "..##"]) == 2
assert count_islands(["." * 50] * 50) == 0
assert count_islands(["#" * 60] * 60) == 1
""")

# ---------------------------------------------------------------- math and reasoning (exact answers)
add("m1", "math", "How many integers from 1 to 1000 inclusive are divisible by 3 or by 5, but not by 15?" + ANS,
    "num", answer=401)
add("m2", "math", "What is the sum of the decimal digits of 2^100?" + ANS, "num", answer=115)
add("m3", "math", "What is the remainder when 7^2026 is divided by 1000?" + ANS, "num", answer=649)
add("m4", "math", "What is the smallest positive integer n such that n! ends with at least 100 zeros?" + ANS,
    "num", answer=405)
add("m5", "math", "A staircase has 12 steps. You can climb 1, 2 or 3 steps at a time. In how many different ways "
    "can you reach the top?" + ANS, "num", answer=927)
add("m6", "math", "Two fair six-sided dice are rolled. What is the probability that the sum is a prime number? "
    "Give the answer as a reduced fraction." + ANS, "frac", answer="5/12")
add("m7", "math", "어떤 수에 3을 곱하고 7을 더한 값은, 그 수의 5배에서 9를 뺀 값과 같다. 그 수는 얼마인가?" + ANS_KO,
    "num", answer=8)
add("m8", "math", "How many positive integers less than 10000 have digits that sum to 9?" + ANS, "num", answer=220)
add("m9", "math", "On an island, knights always tell the truth and knaves always lie. A says: \"B is a knave.\" "
    "B says: \"A and C are both knights.\" C says: \"A is a knave.\" Determine what each of A, B and C is. "
    "Use the form 'A=knight, B=knave, C=knave'." + ANS, "kk", answer={"a": "knight", "b": "knave", "c": "knave"})
add("m10", "math", "A fair six-sided die is rolled repeatedly. What is the expected number of rolls needed until "
    "every face has appeared at least once? Give a decimal number." + ANS, "num", answer=14.7, tol=0.01)

# ---------------------------------------------------------------- knowledge and Korean (multiple choice)
MC = "\n\n마지막 줄에 'ANSWER: <알파벳>' 형식으로 답해줘."
MC_EN = "\n\nGive the final answer on the last line as 'ANSWER: <letter>'."
add("k1", "know", "다음 중 맞춤법이 올바른 문장은?\nA) 그럼 내일 뵈요.\nB) 그럼 내일 봬요.\nC) 그럼 내일 뵙요.\n"
    "D) 그럼 내일 뷔요." + MC, "mc", answer="B")
add("k2", "know", "사자성어 '금상첨화(錦上添花)'의 뜻으로 가장 알맞은 것은?\nA) 어려운 일이 겹쳐 일어남\n"
    "B) 좋은 일 위에 또 좋은 일이 더해짐\nC) 겉은 화려하나 속은 빈약함\nD) 남의 공을 가로챔" + MC, "mc", answer="B")
add("k3", "know", "세종대왕이 훈민정음을 반포(공표)한 해는?\nA) 1392년\nB) 1443년\nC) 1446년\nD) 1592년" + MC,
    "mc", answer="C")
add("k4", "know", "Which element has atomic number 74?\nA) Tantalum\nB) Tungsten\nC) Rhenium\nD) Osmium" + MC_EN,
    "mc", answer="B")
add("k5", "know", "다음 글을 읽고 물음에 답하시오.\n\n민수는 아침에 우산을 챙기지 않았다. 오후에 비가 쏟아지자 그는 "
    "편의점 처마 밑에서 한참을 기다렸다. 결국 그는 친구에게 전화를 걸었고, 20분 뒤 친구가 우산 두 개를 들고 "
    "나타났다.\n\n친구가 우산을 두 개 가져온 이유로 가장 적절한 것은?\nA) 비가 너무 많이 와서\nB) 민수에게 하나를 "
    "주려고\nC) 우산이 고장 날까 봐\nD) 편의점에 팔려고" + MC, "mc", answer="B")
add("k6", "know", "In which year was the Peace of Westphalia, which ended the Thirty Years' War, signed?\nA) 1618\n"
    "B) 1648\nC) 1688\nD) 1715" + MC_EN, "mc", answer="B")
add("k7", "know", "다음 중 높임 표현이 가장 자연스러운 문장은?\nA) 할머니께서 집에 있으시다.\nB) 할머니께서 집에 "
    "계시다.\nC) 할머니가 집에 있다.\nD) 할머니께서 집에 있다." + MC, "mc", answer="B")
add("k8", "know", "If the distance between two point masses is doubled, the gravitational force between them "
    "becomes:\nA) twice as large\nB) half as large\nC) one quarter as large\nD) unchanged" + MC_EN, "mc", answer="C")

# ---------------------------------------------------------------- instruction following (format checks)
add("i1", "inst", "Return ONLY a JSON object, with no code fence and no other text, describing a fictional cat. "
    "Keys: \"name\" (string), \"age\" (integer), \"toys\" (array of exactly 3 strings).", "json_cat")
add("i2", "inst", "봄에 대해 정확히 세 문장으로 써줘. 모든 문장은 '다.'로 끝나야 하고, 그 세 문장 말고 다른 말은 "
    "하지 마.", "three_da")
add("i3", "inst", "List exactly 5 different fruits in reverse alphabetical order, in lowercase, separated by "
    "commas. Output nothing else.", "fruits")
add("i4", "inst", "In fewer than 20 words, explain why the sky is blue. Output only the explanation.", "short")
add("i5", "inst", "Write the word 'banana' backwards, then count how many times the letter 'a' appears in "
    "'banana'. Output only '<reversed>|<count>' with nothing else.", "exact", answer="ananab|3")
add("i6", "inst", "다음 문장을 영어로 번역하되, 번역문만 모두 대문자로 출력해: '오늘은 날씨가 정말 좋다.'",
    "upper_weather")

# ---------------------------------------------------------------- writing (blind-judged by Claude)
add("w1", "write", "비전공자에게 '양자화(quantization)'가 무엇이고 왜 로컬 AI 모델에 중요한지 5문장 이내로 "
    "설명해줘.", "judge")
add("w2", "write", "팀장님께 내일 오전 반차를 쓰겠다고 정중하게 요청하는 짧은 메신저 메시지를 써줘. 사유는 병원 "
    "진료야.", "judge")

# ---------------------------------------------------------------- vision (synthetic images, known answers)
add("v1", "vision", "How many red circles are in this image?" + ANS, "num", answer=7, image="v1_shapes.png")
add("v2a", "vision", "Which category has the highest bar?" + MC_EN.replace("<letter>", "<category letter>"), "mc",
    answer="B", image="v2_bars.png")
add("v2b", "vision", "Read the chart: what is the value of bar D, to the nearest integer?" + ANS, "num", answer=38,
    tol=2, image="v2_bars.png")
add("v3", "vision", "Compute the total cost of all items in the table (sum of Qty × Unit price)." + ANS, "num",
    answer=51.0, tol=0.01, image="v3_table.png")
add("v4", "vision", "이미지에 적힌 문장을 한 글자도 틀리지 않게 그대로 옮겨 적어줘." + ANS_KO, "ocr",
    answer="오늘 회의는 오후 3시 30분에 제2회의실에서 열립니다.", image="v4_korean.png")
add("v5", "vision", "What time does this clock show?\n\nGive the final answer on the last line as 'ANSWER: H:MM'.",
    "time", answer="4:40", image="v5_clock.png")
add("v6", "vision", "What is the color of the cell in row 3, column 2 of this grid (rows counted from the top, "
    "columns from the left)?" + ANS, "word", answer="orange", image="v6_grid.png")
add("v7", "vision", "Solve the problem shown in the image." + ANS, "num", answer=888, image="v7_math.png")
add("v8", "vision", "이 영수증의 합계 금액(원)은 얼마야? 단가 × 수량을 모두 더해서 계산해줘." + ANS_KO, "num",
    answer=15500, image="v8_receipt.png")
# Four hidden-pictures items (v9a-d) of the original runs are left out: that image is not ours to redistribute.
