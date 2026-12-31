#!/usr/bin/env python3
"""Render the README preview + launcher icon from the real watch-face assets.

Reuses the exact Cinzel static font and the compiled weather glyph sheet so
the mockup matches what the watch renders (at 2x scale for crispness).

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
WEATHER_SHEET = os.path.join(ROOT, "resources", "fonts", "weather_0.png")
WEATHER_FNT = os.path.join(ROOT, "resources", "fonts", "weather.fnt")
SUN_CP = 0xE430  # WeatherIcons.SUN

BG = (10, 10, 12)
PRIMARY = (234, 232, 227)
SECONDARY = (154, 150, 140)
GOLD = (201, 169, 106)
TRACK = (42, 42, 46)
TICK = (53, 55, 63)

S = 2  # preview scale


def font(px):
    return ImageFont.truetype(FONT_TTF, px)


def mid(draw, text, fnt, xy):
    """Draw text anchored at its middle at (x, y)."""
    draw.text(xy, text, font=fnt, anchor="mm")


def tinted_glyph(codepoint, scale, rgb):
    """Crop a glyph out of the compiled weather sheet and tint it."""
    x = w = 0
    for line in open(WEATHER_FNT, encoding="utf-8"):
        if line.startswith(f"char id={codepoint} "):
            parts = dict(p.split("=") for p in line.split()[1:])
            x, w = int(parts["x"]), int(parts["width"])
            break
    sheet = Image.open(WEATHER_SHEET).convert("L")
    glyph = sheet.crop((x, 0, x + w, 30))
    glyph = glyph.resize((w * scale, 30 * scale), Image.LANCZOS)
    img = Image.new("RGBA", glyph.size, rgb + (0,))
    img.putalpha(glyph)
    return img


def icon():
    bmp = Image.new("RGBA", (80, 80), (0, 0, 0, 0))
    d = ImageDraw.Draw(bmp)
    d.ellipse((1, 1, 78, 78), fill=BG)
    d.ellipse((0, 0, 79, 79), outline=(28, 28, 32), width=1)
    mid(d, "N", font(42), (40, 39))
    bmp.save(os.path.join(ROOT, "resources", "drawables", "launcher_icon.png"))
    print("launcher_icon.png (80x80)")


def preview():
    W = 780
    cx = cy = W // 2
    img = Image.new("RGBA", (W, W), BG + (255,))
    d = ImageDraw.Draw(img)

    # minute ticks: gold every 5 minutes
    for i in range(60):
        a = math.radians(90 - i * 6)
        c, s = math.cos(a), math.sin(a)
        major = i % 5 == 0
        r1, r2 = (166, 178) if major else (172, 176)
        d.line(
            [(cx + c * r1 * S, cy - s * r1 * S),
             (cx + c * r2 * S, cy - s * r2 * S)],
            fill=GOLD if major else TICK, width=2,
        )

    # step ring: track + 72% gold progress from 12 o'clock, clockwise
    d.ellipse((22, 22, W - 22, W - 22), outline=TRACK, width=6)
    d.arc((22, 22, W - 22, W - 22), start=-90, end=169, fill=GOLD, width=6)

    # date + gold dash
    mid(d, "THU \u00B7 DEC 31", font(32 * S), (cx, 116))
    d.rectangle((362, 162, 418, 166), fill=GOLD)

    # big time
    d.text((cx, 154 * S), "10:09", font=font(112 * S), anchor="mm", fill=PRIMARY)

    # seconds + AM/PM group
    f_sec = font(22 * S)
    sec = "45"
    ampm = "AM"
    sec_w = d.textlength(sec, font=f_sec)
    ampm_w = d.textlength(ampm, font=f_sec)
    gap = 8 * S
    start = cx - (sec_w + gap + ampm_w) / 2
    d.text((start + sec_w / 2, 236 * S), sec, font=f_sec, anchor="mm", fill=SECONDARY)
    d.text((start + sec_w + gap + ampm_w / 2, 236 * S), ampm, font=f_sec, anchor="mm", fill=GOLD)

    # steps line: 8,240 / 10,000
    steps = "8,240"
    goal = "10,000"
    f_st = font(22 * S)
    steps_w = d.textlength(steps, font=f_st)
    goal_w = d.textlength(goal, font=f_st)
    off = 10 * S
    d.text((cx - off - steps_w / 2, 266 * S), steps, font=f_st, anchor="mm", fill=PRIMARY)
    d.text((cx, 266 * S), "/", font=f_st, anchor="mm", fill=GOLD)
    d.text((cx + off + goal_w / 2, 266 * S), goal, font=f_st, anchor="mm", fill=SECONDARY)

    # bottom row: HR (+zone dash) · weather icon + temp · battery
    f_val = font(32 * S)
    f_lbl = font(22 * S)
    mid(d, "72", f_val, (108 * S, 302 * S))
    mid(d, "HR", f_lbl, (108 * S, 326 * S))
    d.rectangle((108 * S - 14, 340 * S - 2, 108 * S + 14, 340 * S + 2), fill=GOLD)

    icon = tinted_glyph(SUN_CP, S, GOLD)
    temp = "23\u00B0"
    temp_w = d.textlength(temp, font=f_val)
    total = icon.width + 12 + temp_w
    x = round(cx - total / 2)
    img.alpha_composite(icon, (int(x), 302 * S - icon.height // 2))
    d.text((x + icon.width + 12 + temp_w / 2, 302 * S), temp, font=f_val, anchor="mm", fill=PRIMARY)

    mid(d, "87%", f_val, (282 * S, 302 * S))
    mid(d, "BATT", f_lbl, (288 * S, 326 * S))

    out = os.path.join(ROOT, "assets", "preview.png")
    img.save(out)
    print(f"preview.png ({W}x{W})")


if __name__ == "__main__":
    icon()
    preview()
