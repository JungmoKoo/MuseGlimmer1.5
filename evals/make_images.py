#!/usr/bin/env python3
"""Generate the synthetic images for the vision part of the eval (deterministic, answers known)."""
import json
import math
import os
import random

from PIL import Image, ImageDraw, ImageFont

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "images")
os.makedirs(OUT, exist_ok=True)
KO = "/System/Library/Fonts/AppleSDGothicNeo.ttc"
EN = "/System/Library/Fonts/Helvetica.ttc"
HAND = "/System/Library/Fonts/Supplemental/Chalkboard.ttc"
if not os.path.exists(HAND):
    HAND = "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf"


def font(path, size):
    return ImageFont.truetype(path, size)


truth = {}
rng = random.Random(7)

# V1: count shapes (7 red circles, 4 blue circles, 5 green squares), no overlaps
im = Image.new("RGB", (800, 600), "white")
d = ImageDraw.Draw(im)
placed = []
def free_spot(r):
    for _ in range(10000):
        x, y = rng.randint(r + 10, 800 - r - 10), rng.randint(r + 10, 600 - r - 10)
        if all(math.hypot(x - px, y - py) > r + pr + 15 for px, py, pr in placed):
            placed.append((x, y, r))
            return x, y
    raise RuntimeError
for color, kind, n in (("red", "circle", 7), ("blue", "circle", 4), ("green", "square", 5)):
    for _ in range(n):
        r = rng.randint(25, 45)
        x, y = free_spot(r)
        if kind == "circle":
            d.ellipse((x - r, y - r, x + r, y + r), fill=color)
        else:
            d.rectangle((x - r, y - r, x + r, y + r), fill=color)
im.save(f"{OUT}/v1_shapes.png")
truth["v1"] = 7

# V2: bar chart without value labels (axis ticks every 10)
vals = {"A": 23, "B": 41, "C": 17, "D": 38, "E": 29, "F": 12}
im = Image.new("RGB", (800, 600), "white")
d = ImageDraw.Draw(im)
f = font(EN, 22)
x0, y0, top, scale = 90, 520, 70, 9.0  # 1 unit = 9 px, 50 -> 450 px
d.line((x0, y0, 760, y0), fill="black", width=2)
d.line((x0, y0, x0, top), fill="black", width=2)
for v in range(0, 51, 10):
    y = y0 - v * scale
    d.line((x0 - 8, y, x0, y), fill="black", width=2)
    d.line((x0, y, 760, y), fill=(220, 220, 220), width=1)
    d.text((x0 - 45, y - 12), str(v), fill="black", font=f)
for i, (k, v) in enumerate(vals.items()):
    bx = x0 + 30 + i * 110
    d.rectangle((bx, y0 - v * scale, bx + 70, y0 - 1), fill=(70, 120, 200))
    d.text((bx + 27, y0 + 10), k, fill="black", font=f)
d.text((300, 20), "Monthly sales (units)", fill="black", font=font(EN, 26))
im.save(f"{OUT}/v2_bars.png")
truth["v2a"] = "B"
truth["v2b"] = 38

# V3: table, total = sum(qty * price)
rows = [("Notebook", 3, 4.50), ("Pen", 10, 1.20), ("Stapler", 1, 12.00), ("Folder", 6, 2.25)]
im = Image.new("RGB", (700, 330), "white")
d = ImageDraw.Draw(im)
f = font(EN, 26)
cols = [40, 330, 480]
d.text((cols[0], 30), "Item", fill="black", font=f)
d.text((cols[1], 30), "Qty", fill="black", font=f)
d.text((cols[2], 30), "Unit price ($)", fill="black", font=f)
d.line((30, 75, 670, 75), fill="black", width=2)
for i, (n, q, p) in enumerate(rows):
    y = 95 + i * 55
    d.text((cols[0], y), n, fill="black", font=f)
    d.text((cols[1], y), str(q), fill="black", font=f)
    d.text((cols[2], y), f"{p:.2f}", fill="black", font=f)
im.save(f"{OUT}/v3_table.png")
truth["v3"] = round(sum(q * p for _, q, p in rows), 2)  # 13.5 + 12 + 12 + 13.5 = 51.0

# V4: Korean OCR
ko_text = "오늘 회의는 오후 3시 30분에 제2회의실에서 열립니다."
im = Image.new("RGB", (900, 160), "white")
d = ImageDraw.Draw(im)
d.text((30, 55), ko_text, fill="black", font=font(KO, 36))
im.save(f"{OUT}/v4_korean.png")
truth["v4"] = ko_text

# V5: analog clock at 4:40
im = Image.new("RGB", (500, 500), "white")
d = ImageDraw.Draw(im)
cx, cy, R = 250, 250, 200
d.ellipse((cx - R, cy - R, cx + R, cy + R), outline="black", width=6)
f = font(EN, 34)
for h in range(1, 13):
    a = math.radians(h * 30 - 90)
    tx, ty = cx + 160 * math.cos(a), cy + 160 * math.sin(a)
    d.text((tx - 12 * len(str(h)), ty - 18), str(h), fill="black", font=f)
for m in range(60):
    a = math.radians(m * 6 - 90)
    r1 = 185 if m % 5 else 175
    d.line((cx + r1 * math.cos(a), cy + r1 * math.sin(a), cx + 195 * math.cos(a), cy + 195 * math.sin(a)),
           fill="black", width=2)
hh, mm = 4, 40
ha = math.radians((hh % 12 + mm / 60) * 30 - 90)
ma = math.radians(mm * 6 - 90)
d.line((cx, cy, cx + 100 * math.cos(ha), cy + 100 * math.sin(ha)), fill="black", width=12)
d.line((cx, cy, cx + 165 * math.cos(ma), cy + 165 * math.sin(ma)), fill="black", width=6)
d.ellipse((cx - 10, cy - 10, cx + 10, cy + 10), fill="black")
im.save(f"{OUT}/v5_clock.png")
truth["v5"] = "4:40"

# V6: 4x4 color grid, ask row 3 col 2
palette = ["red", "blue", "green", "yellow", "purple", "orange", "black", "pink",
           "brown", "gray", "cyan", "white", "navy", "lime", "maroon", "olive"]
names = {"red": "red", "blue": "blue", "green": "green", "yellow": "yellow", "purple": "purple", "orange": "orange",
         "black": "black", "pink": "pink", "brown": "brown", "gray": "gray", "cyan": "cyan", "white": "white",
         "navy": "navy", "lime": "lime", "maroon": "maroon", "olive": "olive"}
order = palette[:]
rng.shuffle(order)
# keep the asked cell an unambiguous color
grid = [order[r * 4:(r + 1) * 4] for r in range(4)]
grid[2][1] = "orange" if grid[2][1] != "orange" else grid[2][1]
im = Image.new("RGB", (480, 480), "white")
d = ImageDraw.Draw(im)
for r in range(4):
    for c in range(4):
        d.rectangle((40 + c * 100, 40 + r * 100, 130 + c * 100, 130 + r * 100), fill=grid[r][c], outline="black", width=3)
im.save(f"{OUT}/v6_grid.png")
truth["v6"] = grid[2][1]

# V7: arithmetic in a handwriting-like font
im = Image.new("RGB", (600, 200), "white")
d = ImageDraw.Draw(im)
d.text((60, 60), "37 × 24 = ?", fill=(30, 30, 120), font=font("/System/Library/Fonts/Supplemental/Arial Unicode.ttf", 64))
im.save(f"{OUT}/v7_math.png")
truth["v7"] = 888

# V8: Korean receipt
items = [("김밥", 3500, 2), ("라면", 4000, 1), ("콜라", 1500, 3)]
im = Image.new("RGB", (520, 420), (252, 252, 245))
d = ImageDraw.Draw(im)
fk = font(KO, 26)
d.text((180, 25), "영 수 증", fill="black", font=font(KO, 32))
d.text((40, 90), "품목", fill="black", font=fk)
d.text((220, 90), "단가", fill="black", font=fk)
d.text((380, 90), "수량", fill="black", font=fk)
d.line((30, 130, 490, 130), fill="black", width=2)
for i, (n, p, q) in enumerate(items):
    y = 150 + i * 50
    d.text((40, y), n, fill="black", font=fk)
    d.text((220, y), f"{p:,}원", fill="black", font=fk)
    d.text((395, y), str(q), fill="black", font=fk)
d.line((30, 310, 490, 310), fill="black", width=2)
d.text((40, 330), "합계: ______ 원", fill="black", font=fk)
im.save(f"{OUT}/v8_receipt.png")
truth["v8"] = sum(p * q for _, p, q in items)  # 7000 + 4000 + 4500 = 15500

json.dump(truth, open(f"{OUT}/truth.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps(truth, ensure_ascii=False))
