#!/usr/bin/env python3
"""Render the README preview + launcher icon from the real watch-face assets.

Reads the compiled .fnt advance tables (so text widths match the watch
exactly), draws with the same DM Sans statics the generator produced, and
mirrors source/WatchFaceView.mc coordinates at 2x scale.

Outputs:
  assets/preview.png                    (780x780 face mockup)
  resources/drawables/launcher_icon.png (80x80 launcher icon)

Usage:  python tools/preview.py
"""
import os

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TIME_TTF = os.path.join(ROOT, "tools", "dmsans-500-40.ttf")   # wght 500
TEXT_TTF = os.path.join(ROOT, "tools", "dmsans-460-14.ttf")   # wght 460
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
    "STEPS": 0xE61A,
}

BG = (10, 10, 12)
PRIMARY = (234, 232, 227)
SECONDARY = (154, 150, 140)
DIM = (110, 108, 102)
GOLD = (201, 169, 106)
TRACK = (50, 50, 58)

S = 2        # preview scale: 1 device px -> 2 image px
CX = 195     # device units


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


def icon(cp, rgb=GOLD):
    """Crop one glyph out of the compiled icon sheet, tinted, scaled 2x."""
    codepoint = cp if isinstance(cp, int) else GLYPHS[cp]
    for line in open(ICON_FNT, encoding="utf-8"):
        if line.startswith(f"char id={codepoint} "):
            parts = dict(p.split("=") for p in line.split()[1:])
            x, w = int(parts["x"]), int(parts["width"])
            break
    sheet = Image.open(ICON_SHEET).convert("L")
    glyph = sheet.crop((x, 0, x + w, 28)).resize((w * S, 56), Image.LANCZOS)
    img = Image.new("RGBA", glyph.size, rgb + (0,))
    img.putalpha(glyph)
    return img


def icon_width(cp):
    codepoint = cp if isinstance(cp, int) else GLYPHS[cp]
    for line in open(ICON_FNT, encoding="utf-8"):
        if line.startswith(f"char id={codepoint} "):
            return int(line.split()[1].split("=")[1])
    return 28


def f_time(px):
    return ImageFont.truetype(TIME_TTF, px)


def f_text(px):
    return ImageFont.truetype(TEXT_TTF, px)


def launcher_icon():
    bmp = Image.new("RGBA", (80, 80), (0, 0, 0, 0))
    d = ImageDraw.Draw(bmp)
    d.ellipse((1, 1, 78, 78), fill=BG)
    d.ellipse((0, 0, 79, 79), outline=(28, 28, 32), width=1)
    d.text((40, 38), "N", font=f_time(40), anchor="mm", fill=GOLD)
    out = os.path.join(ROOT, "resources", "drawables", "launcher_icon.png")
    bmp.save(out)
    print("launcher_icon.png (80x80)")


def preview():
    img = Image.new("RGBA", (780, 780), BG + (255,))
    d = ImageDraw.Draw(img)

    a_time = load_adv("time.fnt")
    a_small = load_adv("small.fnt")
    a_date = load_adv("date.fnt")
    ftime = f_time(112 * S)
    fsmall = f_text(22 * S)
    fdate = f_text(26 * S)

    # thin champagne-gold step ring (8,240 / 10,000 = 82.4% exact sweep)
    d.ellipse((26, 26, 754, 754), outline=TRACK, width=4)
    sweep = round(8240 / 10000 * 360)
    d.arc((26, 26, 754, 754), start=-90, end=-90 + sweep, fill=GOLD, width=4)

    # date, small uppercase sans at the top
    d.text((CX * S, 64 * S), "THU \u00B7 DEC 31", font=fdate, anchor="mm",
           fill=SECONDARY)

    # big time + seconds sitting on its baseline, to the right
    time_text = "10:09"
    time_w = width(time_text, a_time)
    d.text((CX * S, 150 * S), time_text, font=ftime, anchor="mm", fill=PRIMARY)
    sec_x = (CX + time_w / 2 + 6) * S
    d.text((sec_x, (150 + 33) * S), "45", font=fsmall, anchor="lm",
           fill=SECONDARY)

    # footprint icon + step count
    steps_str = "8,240"
    steps_y = 252 * S
    gap = 5 * S
    steps_w = width(steps_str, a_date)
    start_x = CX - (28 + gap / S + steps_w) / 2.0
    ic = icon("STEPS")
    img.alpha_composite(ic, (round(start_x * S), (252 - 2) * S - 14 * S))
    d.text(((start_x + 28 + gap / S) * S, steps_y), steps_str, font=fdate,
           anchor="lm", fill=PRIMARY)

    # bottom row: heart + HR · sun + degC · battery + level (evenly spaced,
    # then optically shifted like source/WatchFaceView.mc)
    values = [("HEART", "72"), ("SUN", "23\u00B0"), ("BATTERY", "87")]
    icon_gap = 8
    cluster_gap = 14
    ws = [28 + icon_gap + width(v, a_date) for _, v in values]
    total = sum(ws) + 2 * cluster_gap
    row_start = (2 * CX - total) / 2.0
    x1 = row_start + ws[0] / 2.0
    x2 = x1 + ws[0] / 2.0 + cluster_gap + ws[1] / 2.0
    x3 = x2 + ws[1] / 2.0 + cluster_gap + ws[2] / 2.0
    x1 += 6
    x2 += 8
    x3 += 6

    def cluster(cx_dev, glyph, value):
        vw = width(value, a_date)
        x0 = cx_dev - (28 + icon_gap + vw) / 2
        ic = icon(glyph)
        img.alpha_composite(ic, (round(x0 * S), (314 - 2) * S - 14 * S))
        d.text(((x0 + 28 + icon_gap) * S, 314 * S), value, font=fdate,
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
