#!/usr/bin/env python3
"""Render the README preview + launcher icon from the real watch-face assets.

Reads the compiled .fnt advance tables (so text widths match the watch
exactly) and the compiled icon sheet, then lays everything out at 2x scale
with the same coordinates as source/WatchFaceView.mc.

Outputs:
  assets/preview.png                    (780x780 face mockup)
  resources/drawables/launcher_icon.png (80x80 launcher icon)

Usage:  python tools/preview.py
"""
import math
import os
import re

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_TTF = os.path.join(ROOT, "tools", "cinzel-500.ttf")
ICON_SHEET = os.path.join(ROOT, "resources", "fonts", "icons_0.png")
ICON_FNT = os.path.join(ROOT, "resources", "fonts", "icons.fnt")

GLYPHS = {
    "SUN": 0xE430,
    "PARTLY": 0xE42D,
    "CLOUD": 0xE2C2,
    "RAIN": 0xE3EA,
    "SNOW": 0xEB3B,
    "STORM": 0xE3E7,
    "WIND": 0xE3DD,
    "HEART": 0xE87D,
    "BATTERY": 0xE1A4,
}

BG = (10, 10, 12)
PRIMARY = (234, 232, 227)
SECONDARY = (154, 150, 140)
DIM = (110, 108, 102)
GOLD = (201, 169, 106)
TRACK = (58, 58, 66)

S = 2  # preview scale: 1 device px -> 2 image px
CX = 195  # device units


def load_adv(fnt_name):
    """char -> xadvance from a compiled .fnt file."""
    adv = {}
    path = os.path.join(ROOT, "resources", "fonts", fnt_name)
    for line in open(path, encoding="utf-8"):
        if line.startswith("char id"):
            parts = dict(p.split("=") for p in line.split()[1:])
            adv[chr(int(parts["id"]))] = int(parts["xadvance"])
    return adv


def width(s, adv):
    return sum(adv[c] for c in s)


def font(px):
    return ImageFont.truetype(FONT_TTF, px)


def icon(cp, rgb=GOLD):
    """Crop one glyph out of the compiled icon sheet, tinted, scaled 2x."""
    codepoint = cp if isinstance(cp, int) else GLYPHS[cp]
    for line in open(ICON_FNT, encoding="utf-8"):
        if line.startswith(f"char id={codepoint} "):
            parts = dict(p.split("=") for p in line.split()[1:])
            x, w = int(parts["x"]), int(parts["width"])
            break
    sheet = Image.open(ICON_SHEET).convert("L")
    glyph = sheet.crop((x, 0, x + w, ICON_CELL_SIZE)).resize(
        (w * S, ICON_CELL_SIZE * S), Image.LANCZOS)
    img = Image.new("RGBA", glyph.size, rgb + (0,))
    img.putalpha(glyph)
    return img


def icon_width(cp):
    codepoint = cp if isinstance(cp, int) else GLYPHS[cp]
    for line in open(ICON_FNT, encoding="utf-8"):
        if line.startswith(f"char id={codepoint} "):
            parts = dict(p.split("=") for p in line.split()[1:])
            return int(parts["xadvance"])
    return 0


ICON_CELL_SIZE = icon_width("SUN") if icon_width("SUN") else 28


def launcher_icon():
    bmp = Image.new("RGBA", (80, 80), (0, 0, 0, 0))
    d = ImageDraw.Draw(bmp)
    d.ellipse((1, 1, 78, 78), fill=BG)
    d.ellipse((0, 0, 79, 79), outline=(28, 28, 32), width=1)
    d.text((40, 39), "N", font=font(42), anchor="mm", fill=GOLD)
    out = os.path.join(ROOT, "resources", "drawables", "launcher_icon.png")
    bmp.save(out)
    print("launcher_icon.png (80x80)")


def preview():
    img = Image.new("RGBA", (780, 780), BG + (255,))
    d = ImageDraw.Draw(img)

    a_small = load_adv("small.fnt")
    a_date = load_adv("date.fnt")
    f_time = font(112 * S)
    f_small = font(22 * S)
    f_date = font(26 * S)

    # step ring: track + progress arc (8,240 / 10,000 = 82.4% -> exact sweep)
    d.ellipse((22, 22, 758, 758), outline=TRACK, width=6)
    sweep = round(8240 / 10000 * 360)
    d.arc((22, 22, 758, 758), start=-90, end=-90 + sweep, fill=GOLD, width=6)

    # date
    d.text((CX * S, 64 * S), "THU \u00B7 DEC 31", font=f_date, anchor="mm",
           fill=SECONDARY)

    # main time (12-hour)
    d.text((CX * S, 150 * S), "10:09", font=f_time, anchor="mm", fill=PRIMARY)

    # seconds + SEC cue, glued under the time (45 secondary, SEC dim)
    sec_text = "45"
    cue_text = "SEC"
    sec_w = width(sec_text, a_small)
    cue_w = width(cue_text, a_small)
    sec_gap = 6
    sec_start = CX * S - (sec_w + sec_gap + cue_w) * S / 2
    d.text((sec_start, 220 * S), sec_text, font=f_small, anchor="lm",
           fill=SECONDARY)
    d.text((sec_start + (sec_w + sec_gap) * S, 220 * S), cue_text,
           font=f_small, anchor="lm", fill=DIM)

    # steps line: "8,240 / 10,000 STEPS" — one row, optically centred
    steps_text = "8,240"
    slash_text = "/"
    goal_text = "10,000"
    label_text = "STEPS"
    steps_w = width(steps_text, a_small)
    slash_w = width(slash_text, a_small)
    goal_w = width(goal_text, a_small)
    label_w = width(label_text, a_small)
    total_w = steps_w + 8 + slash_w + 6 + goal_w + 10 + label_w
    x_cur = CX * S - total_w * S / 2
    y_steps = 252 * S
    d.text((x_cur, y_steps), steps_text, font=f_small, anchor="lm",
           fill=PRIMARY)
    x_cur += (steps_w + 8) * S
    d.text((x_cur, y_steps), slash_text, font=f_small, anchor="lm", fill=GOLD)
    x_cur += (slash_w + 6) * S
    d.text((x_cur, y_steps), goal_text, font=f_small, anchor="lm",
           fill=SECONDARY)
    x_cur += (goal_w + 10) * S
    d.text((x_cur, y_steps), label_text, font=f_small, anchor="lm",
           fill=SECONDARY)

    # bottom row: heart + HR · sun + °C · battery + level
    values = [("HEART", "72"), ("SUN", "23\u00B0"), ("BATTERY", "87")]
    icon_gap = 8
    cluster_gap = 20
    ws = [ICON_CELL_SIZE + icon_gap + width(v, a_date) for _, v in values]
    total = sum(ws) + 2 * cluster_gap
    start = (2 * CX - total) / 2.0
    x1 = start + ws[0] / 2.0
    x2 = x1 + ws[0] / 2.0 + cluster_gap + ws[1] / 2.0
    x3 = x2 + ws[1] / 2.0 + cluster_gap + ws[2] / 2.0

    def cluster(cx_dev, glyph, value):
        icw = ICON_CELL_SIZE
        vw = width(value, a_date)
        x0 = cx_dev - (icw + icon_gap + vw) / 2
        ic = icon(glyph)
        img.alpha_composite(ic, (round(x0 * S), 298 * S - 14 * S))
        d.text(((x0 + icw + icon_gap) * S, 300 * S), value, font=f_date,
               anchor="lm", fill=PRIMARY)

    cluster(x1, "HEART", "72")
    cluster(x2, "SUN", "23\u00B0")
    cluster(x3, "BATTERY", "87")

    out = os.path.join(ROOT, "assets", "preview.png")
    img.convert("RGB").save(out)
    print(f"preview.png (780x780)")


if __name__ == "__main__":
    launcher_icon()
    preview()
