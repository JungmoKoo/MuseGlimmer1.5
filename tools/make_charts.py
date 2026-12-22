#!/usr/bin/env python3
"""Draw the README charts (docs/assets/*.svg, light and dark) from the measured numbers below.

Usage: python3 tools/make_charts.py        Sources: docs/RESULTS.md, docs/details/BENCHMARK_LLAMACPP.md
"""
import os
from html import escape

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "assets")
THEMES = {
    "light": dict(surface="#ffffff", ink="#191919", muted="#666666", axis="#c2c2c2", accent="#257de0", rest="#a8a8a8"),
    "dark": dict(surface="#0d1117", ink="#efefef", muted="#9c9c9c", axis="#474747", accent="#338ced", rest="#6a6a6a"),
}
FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
WIDTH, LEFT, BAR_X, BAR_MAX, BAR_H, ROW = 880, 24, 372, 420, 20, 34

# (stage, what changed, value, highlighted)
SPEED = ("Generation speed", "tokens per second, higher is better · M5 Pro 24 GB · 4-bit weights", [
    ("Text", [
        ("Baseline", "llama.cpp, no drafter", 17.4, False),
        ("Step 1", "+ DFlash2 drafter, 7 tokens", 20.3, False),
        ("Step 2", "engine changed to Splash", 47.7, False),
        ("Final", "+ MLX weights, 128K context", 47.2, True),
    ]),
    ("Image input enabled", [
        ("Baseline", "llama.cpp, no drafter", 15.8, False),
        ("Step 1", "+ DFlash2 (memory swap, dropped)", 13.3, False),
        ("Step 2", "patched llama.cpp (dropped)", 21.0, False),
        ("Final", "oMLX + DFlash2 drafter", 35.8, True),
    ]),
])
TASK_TIME = ("Time to answer the same 34 questions", "minutes, lower is better · M5 Pro 24 GB", [
    ("", [
        ("Baseline", "llama.cpp, effort high", 35.8, False),
        ("Splash", "effort high", 9.4, True),
        ("Splash", "effort medium", 5.1, True),
        ("Splash", "effort low", 2.1, True),
    ]),
])


def draw(chart, theme):
    title, subtitle, groups = chart
    c = THEMES[theme]
    top = max(row[2] for _, rows in groups for row in rows)
    body, y = [], 84

    def text(x, y, s, size=14, color="ink", weight=400):
        body.append(f'<text x="{x:g}" y="{y:g}" font-size="{size}" font-weight="{weight}" fill="{c[color]}">{escape(s)}</text>')

    text(LEFT, 36, title, 18, weight=600)
    text(LEFT, 58, subtitle, 13, "muted")
    for name, rows in groups:
        if name:
            text(LEFT, y + 16, name, 14, weight=600)
            y += 30
        first = y
        for stage, what, value, final in rows:
            mid, w, r = y + ROW / 2, value / top * BAR_MAX, 4
            text(LEFT, mid + 5, stage, 14, weight=600 if final else 400)
            text(LEFT + 76, mid + 5, what, 14, "muted")
            body.append(f'<path d="M{BAR_X} {mid - BAR_H / 2:g}h{w - r:.1f}a{r} {r} 0 0 1 {r} {r}v{BAR_H - 2 * r}'
                        f'a{r} {r} 0 0 1 -{r} {r}h-{w - r:.1f}z" fill="{c["accent" if final else "rest"]}"/>')
            text(BAR_X + w + 8, mid + 5, f"{value:.1f}", 14, weight=600 if final else 400)
            y += ROW
        body.append(f'<path d="M{BAR_X} {first}V{y}" stroke="{c["axis"]}" stroke-width="1"/>')
        y += 20
    alt = "; ".join(f"{n + ' ' if n else ''}{s} ({d}): {v}" for n, rows in groups for s, d, v, _ in rows)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {y}" width="{WIDTH}" height="{y}" role="img" '
            f'font-family="{FONT}">\n<title>{escape(title)}</title>\n<desc>{escape(alt)}</desc>\n'
            f'<rect width="{WIDTH}" height="{y}" fill="{c["surface"]}"/>\n' + "\n".join(body) + "\n</svg>\n")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name, chart in (("speed", SPEED), ("task-time", TASK_TIME)):
        for theme in THEMES:
            with open(os.path.join(OUT, f"{name}-{theme}.svg"), "w") as f:
                f.write(draw(chart, theme))
    print("wrote", ", ".join(sorted(os.listdir(OUT))))
