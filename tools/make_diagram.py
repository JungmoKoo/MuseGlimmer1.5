#!/usr/bin/env python3
"""Draw the README "How It Works" diagram (docs/assets/how-it-works-{light,dark}.svg).

Usage: python3 tools/make_diagram.py       Each route keeps one color: text, image, image + long chat.
"""
import os
from html import escape

from make_charts import FONT, OUT, THEMES

EXTRA = {
    "light": dict(panel="#f6f8fa", border="#d9dde2", hub="#191919", hub_ink="#ffffff", hub_muted="#c2c2c2",
                  text="#257de0", image="#f47230", long="#00b894"),
    "dark": dict(panel="#161b22", border="#30363d", hub="#e8e8e8", hub_ink="#191919", hub_muted="#555555",
                 text="#338ced", image="#e76624", long="#00a888"),
}
ICONS = {
    "chat": "M3 5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v7a2 2 0 0 1-2 2H9l-4 3.5V14a2 2 0 0 1-2-2z",
    "terminal": "M4 5.5l4.5 4.5L4 14.5M10.5 14.5H16",
    "code": "M7 5l-5 5 5 5M13 5l5 5-5 5",
    "branch": "M2 10h16M6 10c4 0 4-6 8-6h4M6 10c4 0 4 6 8 6h4",
    "lines": "M3 5h14M3 10h14M3 15h8",
    "picture": "M4 3h12a1 1 0 0 1 1 1v12a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1z"
               "M3 14l4-4 3.5 3.5L13 11l4 4M11.8 7a1.2 1.2 0 1 0 2.4 0a1.2 1.2 0 1 0-2.4 0",
    "layers": "M10 3l7 3.5-7 3.5-7-3.5zM3 10l7 3.5 7-3.5M3 13.5l7 3.5 7-3.5",
}
WIDTH, HEIGHT = 880, 548
ROWS = (165, 249, 333)
CLIENTS = [("chat", "Web chat", "muse chat"), ("terminal", "Pi, opencode", "coding agents"), ("code", "API", "OpenAI compatible")]
ENGINES = [("text", "lines", "Text", "Splash", "with drafter, up to 128K", "47"),
           ("image", "picture", "Image", "oMLX", "vision + drafter", "36"),
           ("long", "layers", "Image + long chat", "oMLX", "no drafter, up to 128K", "15")]


def draw(theme):
    c = {**THEMES[theme], **EXTRA[theme]}
    b = []

    def text(x, y, s, size=14, color="ink", weight=400, anchor="start"):
        b.append(f'<text x="{x:g}" y="{y:g}" font-size="{size}" font-weight="{weight}" fill="{c[color]}" '
                 f'text-anchor="{anchor}">{escape(s)}</text>')

    def box(x, y, w, h, fill, stroke=None, r=10):
        line = f' stroke="{c[stroke]}"' if stroke else ""
        b.append(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{r:g}" fill="{c[fill]}"{line}/>')

    def path(d, color, width=2.0, extra=""):
        b.append(f'<path d="{d}" fill="none" stroke="{c[color]}" stroke-width="{width}" stroke-linecap="round" '
                 f'stroke-linejoin="round"{extra}/>')

    def icon(name, x, y, color, scale=1.0):
        path(ICONS[name], color, 1.7, f' transform="translate({x:g} {y:g}) scale({scale})"')

    def arrow(x, y, color):  # head only, tip at (x, y)
        b.append(f'<path d="M{x} {y}l-8 -4.5v9z" fill="{c[color]}"/>')

    text(24, 36, "Request routing", 18, weight=600)
    text(24, 58, "One address for every client; the router picks the engine. Speeds measured on an M5 Pro 24 GB.", 13, "muted")

    # clients -> router
    hub_x, hub_w, mid = 242, 128, ROWS[1]
    for i, ((ic, name, note), y) in enumerate(zip(CLIENTS, ROWS)):
        box(24, y - 29, 176, 58, "surface", "border")
        icon(ic, 38, y - 10, "ink")
        text(70, y - 3, name, 14, weight=600)
        text(70, y + 15, note, 12, "muted")
        end = mid + (i - 1) * 20
        path(f"M200 {y}C222 {y} 214 {end} {hub_x - 8} {end}", "axis")
        arrow(hub_x, end, "axis")
    # router -> engines
    box(546, 90, 310, 292, "panel", "border", 14)
    text(562, 113, "One engine in memory at a time", 12.5, "muted", 600)
    for i, ((color, ic, cond, name, note, speed), y) in enumerate(zip(ENGINES, ROWS)):
        start = mid + (i - 1) * 20
        path(f"M{hub_x + hub_w} {start}C{hub_x + hub_w + 24} {start} {hub_x + hub_w + 10} {y} 404 {y}H552", color)
        arrow(560, y, color)
        box(400, y - 14, 136, 28, "surface", color, 14)
        text(468, y + 4.5, cond, 12.5, weight=600, anchor="middle")
        box(560, y - 35, 282, 70, "surface", "border")
        b.append(f'<rect x="572" y="{y - 20}" width="40" height="40" rx="10" fill="{c[color]}" fill-opacity="0.14"/>')
        icon(ic, 582, y - 10, color)
        text(624, y - 3, name, 15, weight=600)
        text(624, y + 16, note, 12, "muted")
        text(828, y - 1, speed, 20, weight=600, anchor="end")
        text(828, y + 16, "tok/s", 12, "muted", anchor="end")
    box(hub_x, mid - 58, hub_w, 116, "hub", r=14)
    cx = hub_x + hub_w / 2
    icon("branch", cx - 13, mid - 43, "hub_ink", 1.3)
    text(cx, mid + 12, "Router", 16, "hub_ink", 600, "middle")
    text(cx, mid + 33, "127.0.0.1:8080", 12, "hub_muted", anchor="middle")

    # switching timeline
    top = 432
    text(24, top, "Automatic switching", 18, weight=600)
    text(204, top, "timeline, not to scale", 13, "muted")
    bar = top + 46
    parts = [(24, 250, "text", "Text chat", "Splash"), (252, 338, "axis", "Switch", "about 10 s"),
             (340, 640, "image", "Image chat", "oMLX"), (642, 728, "axis", "Switch", "13–26 s"),
             (730, 856, "text", "Text chat", "Splash")]
    for x0, x1, color, name, note in parts:
        box(x0, bar, x1 - x0, 12, color, r=4)
        text((x0 + x1) / 2, bar + 32, name, 13, weight=600, anchor="middle")
        text((x0 + x1) / 2, bar + 49, note, 12, "muted", anchor="middle")
    for x, label, anchor in ((251, "First image", "middle"), (500, "Last image", "middle"), (641, "3 min later, when idle", "middle")):
        path(f"M{x} {bar - 12}V{bar - 3}", "muted", 1.5)
        text(x, bar - 18, label, 12, "ink", anchor=anchor)

    desc = ("Web chat, Pi, opencode and API clients call one router at 127.0.0.1:8080. Text goes to Splash (47 tok/s), images to oMLX with "
            "a drafter (36 tok/s), long chats with images to oMLX without a drafter (15 tok/s). Only one engine is in memory. The "
            "first image triggers a switch of about 10 seconds; 3 minutes after the last image, when idle, Splash returns.")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="{WIDTH}" height="{HEIGHT}" '
            f'role="img" font-family="{FONT}">\n<title>How it works</title>\n<desc>{escape(desc)}</desc>\n'
            f'<rect width="{WIDTH}" height="{HEIGHT}" fill="{c["surface"]}"/>\n' + "\n".join(b) + "\n</svg>\n")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for theme in THEMES:
        with open(os.path.join(OUT, f"how-it-works-{theme}.svg"), "w") as f:
            f.write(draw(theme))
    print("wrote how-it-works-light.svg, how-it-works-dark.svg")
