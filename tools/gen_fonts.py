#!/usr/bin/env python3
"""Regenerate the Noir watch-face fonts (BMFont .fnt + PNG sheets).

Fonts produced:
  - time.fnt    -- DM Sans digits + ":" at 112 px (large display time)
  - date.fnt    -- DM Sans caps/digits/punctuation at 26 px (date, values)
  - small.fnt   -- DM Sans alphabet at 22 px (seconds)
  - icons.fnt   -- bespoke thin-line icons at 28 px, drawn here with the
                   same 2 px stroke language as the dial ring:
                   sun / partly / cloud / rain / snow / storm / wind /
                   heart / battery / footprints

Output is the AngelCode BMFont text format plus one sprite-sheet PNG per font,
which the Connect IQ resource compiler accepts via resources/fonts/fonts.xml
(also produced here, together with source/Glyphs.mc so the glyph codepoints
never drift between the font binary and the watch code).

Text pipeline: knock every glyph out at a high supersample factor, centre the
ink vertically so all glyphs share a visual centre line, then downsample with
LANCZOS for crisp anti-aliased edges.

Usage:  python tools/gen_fonts.py
"""
import argparse
import math
import os
import urllib.request

from PIL import Image, ImageDraw, ImageFont

DM_SANS_VAR_URL = (
    "https://github.com/google/fonts/raw/main/ofl/dmsans/"
    "DMSans%5Bopsz%2Cwght%5D.ttf"
)
DM_SANS_OFL_URL = "https://github.com/google/fonts/raw/main/ofl/dmsans/OFL.txt"

OUT = "resources/fonts"
TOOLS = "tools"
SRC = "source"

# Glyph sets. NOTE: the .fnt files declare unicode=1, so ord() ids are fine.
CHARS_TIME = "0123456789:"
CHARS_TEXT = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 \u00B7/:.,%\u00B0"

# (name, size, face label, weight, optical size)
SIZES = [
    ("time",  112, "DMSans",      500, 40),  # large display numerals
    ("date",  26,  "DMSansDate",  460, 14),  # date line + data values
    ("small", 22,  "DMSansSmall", 460, 14),  # seconds
]

# Icon glyphs: (module constant, private-use codepoint, tl;dr comment).
# Codepoints are free choices; they only need to match source/Glyphs.mc.
ICON_LIST = [
    ("SUN",     0xE430, "clear sky"),
    ("PARTLY",  0xE42D, "partly cloudy"),
    ("CLOUD",   0xE2C2, "cloudy"),
    ("RAIN",    0xE3EA, "rain"),
    ("SNOW",    0xEB3B, "snow"),
    ("STORM",   0xE3E7, "thunderstorms"),
    ("WIND",    0xE3DD, "wind"),
    ("HEART",   0xE87D, "heart rate"),
    ("BATTERY", 0xE1A4, "battery"),
    ("STEPS",   0xE61A, "footprints / steps"),
]

ICON_CELL = 28          # square cell per glyph (advance = cell size)
ICON_STROKE = 2         # matches the ring/ticks stroke language
GAP = 2
B = (0, 0, 0)           # black background -> transparent after channel mapping
W = (255, 255, 255)     # white ink


def ensure_dmsans(weight=500, opsz=40):
    """Download the DM Sans variable font, pin weight + optical size."""
    os.makedirs(TOOLS, exist_ok=True)
    static = os.path.join(TOOLS, f"dmsans-{weight}-{opsz}.ttf")
    if os.path.exists(static):
        return static

    raw = os.path.join(TOOLS, "dmsans-var.ttf")
    if not os.path.exists(raw):
        print(f"Downloading DM Sans (OFL 1.1) {DM_SANS_VAR_URL}")
        urllib.request.urlretrieve(DM_SANS_VAR_URL, raw)
        print(f"  saved {raw} ({os.path.getsize(raw) // 1024} KB)")

    from fontTools.ttLib import TTFont
    from fontTools.varLib.instancer import instantiateVariableFont

    print(f"Instantiating DM Sans wght={weight} opsz={opsz} ...")
    vf = TTFont(raw)
    static_font = instantiateVariableFont(vf, {"wght": weight, "opsz": opsz})
    static_font.save(static)
    return static


def check_coverage(font_path, chars):
    from fontTools.ttLib import TTFont

    cmap = TTFont(font_path).getBestCmap()
    missing = [ch for ch in set(chars) if ord(ch) not in cmap]
    if missing:
        raise SystemExit(f"Font lacks glyphs for: {repr(missing)}")
    print(f"  coverage OK for {len(set(chars))} glyphs")


def build_sheet(chars, size_px, out, name, face, font_path):
    supersample = 3 if size_px >= 64 else 6
    s = size_px * supersample
    font = ImageFont.truetype(font_path, s)

    # Measure the true ink bounds of each glyph on a scratch canvas.
    temp = s + 40
    ink_centers = {}
    for ch in chars:
        img = Image.new("RGB", (temp, temp), B)
        ImageDraw.Draw(img).text(
            (temp // 2, temp // 2), ch, font=font, fill=W, anchor="mm"
        )
        bbox = img.getbbox()
        if bbox:
            ink_centers[ch] = (bbox[1] + bbox[3]) / 2.0
    if not ink_centers:
        raise SystemExit(f"No ink rendered for {name}!")
    ref_center = sum(ink_centers.values()) / len(ink_centers)

    # Advance widths scale down with the glyph height.
    advances = {}
    for ch in chars:
        adv = max(1, int(font.getlength(ch)))
        advances[ch] = max(1, round(adv / s * size_px))

    sheet_w = sum(advances[ch] + GAP for ch in chars) - GAP
    sheet = Image.new("RGB", (sheet_w, size_px), B)

    x_positions = {}
    x_cur = 0
    for ch in chars:
        shift = ref_center - ink_centers.get(ch, ref_center)
        draw_y = int(s // 2 + 2 + shift)
        big = Image.new("RGB", (advances[ch] * supersample + 4, s + 4), B)
        ImageDraw.Draw(big).text(
            ((advances[ch] * supersample) // 2 + 2, draw_y), ch,
            font=font, fill=W, anchor="mm",
        )
        small = big.resize((advances[ch], size_px), Image.LANCZOS)
        sheet.paste(small, (x_cur, 0))
        x_positions[ch] = (x_cur, advances[ch])
        x_cur += advances[ch] + GAP

    png_name = f"{name}_0.png"
    sheet.save(os.path.join(out, png_name))
    print(f"  {png_name}: {sheet_w}x{size_px}")

    lines = [
        f'info face="{face}" size={size_px} bold=0 italic=0 charset="" unicode=1 '
        f"stretchH=100 aa=1 padding=0,0,0,0 spacing={GAP},{GAP} outline=0",
        f"common lineHeight={size_px} base={size_px} scaleW={sheet_w} "
        f"scaleH={size_px} pages=1 packed=0",
        f'page id=0 file="{png_name}"',
        f"chars count={len(x_positions)}",
    ]
    for ch, (x, w) in x_positions.items():
        lines.append(
            f"char id={ord(ch)} x={x} y=0 width={w} height={size_px} "
            f"xoffset=0 yoffset=0 xadvance={w} page=0 chnl=15"
        )
    with open(os.path.join(out, f"{name}.fnt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"  {name}.fnt ({len(x_positions)} glyphs)")


# --------------------------------------------------------------- icon drawing
# Each icon is a hand-drawn thin-line glyph (2 px stroke) in a square cell,
# so the whole family shares one visual language with the gold ring.
#
# Technique: shapes are drawn FILLED on a supersampled mask, the silhouette's
# edge is extracted (FIND_EDGES) and dilated to the desired stroke, then
# downsampled for anti-aliased ink. Cloud puffs therefore union into one
# clean contour with no internal seams.

from PIL import ImageFilter  # noqa: E402

ICON_SS = 4                      # supersample factor for icon rendering
ICON_STROKE_TOTAL = 2 * ICON_SS  # target 2 device px


def icon_canvas():
    img = Image.new("RGB", (ICON_CELL, ICON_CELL), B)
    return img


def icon_mask():
    return Image.new("L", (ICON_CELL * ICON_SS, ICON_CELL * ICON_SS), 0)


def stamp(img, draw_fn):
    """Draw draw_fn filled on a supersampled mask, then burn its dilated
    outline into the RGB canvas as anti-aliased white ink.

    Dilation uses a Gaussian blur + threshold rather than MaxFilter, so the
    stroke grows with a round kernel (no square faceting on circles)."""
    mask = icon_mask()
    draw_fn(ImageDraw.Draw(mask), ICON_SS)

    edges = mask.filter(ImageFilter.FIND_EDGES)
    blurred = edges.filter(ImageFilter.GaussianBlur(ICON_STROKE_TOTAL / 2))
    thick = blurred.point(lambda v: 255 if v >= 14 else 0)
    aa = thick.resize((ICON_CELL, ICON_CELL), Image.LANCZOS)

    ink = Image.new("RGB", (ICON_CELL, ICON_CELL), W)
    img.paste(ink, (0, 0), aa)


def m_line(md, s, pts):
    md.line([(s * x, s * y) for x, y in pts], fill=255, width=s)


def m_ring(md, s, cx, cy, r):
    md.ellipse((s * (cx - r), s * (cy - r), s * (cx + r), s * (cy + r)),
               outline=255, width=s)


def m_ring_rays(md, s, cx, cy, r1, r2, n=8, start=0.0):
    for i in range(n):
        a = start + i * 2 * math.pi / n
        m_line(md, s, [(cx + r1 * math.cos(a), cy + r1 * math.sin(a)),
                       (cx + r2 * math.cos(a), cy + r2 * math.sin(a))])


def m_disc(md, s, cx, cy, r):
    md.ellipse((s * (cx - r), s * (cy - r), s * (cx + r), s * (cy + r)),
               fill=255)


def m_cloud(md, s, left_cx, base_y, r_small, r_big, x0=None, x1=None):
    # two puffs resting on a flat base, filled as one union; the base is
    # inset on the left and ends flush with the right puff so the silhouette
    # stays balanced (no squared-off shoulder)
    right_cx = left_cx + 5 + max(0, r_big - r_small)
    if x0 is None:
        x0 = left_cx - r_small + 1.5
    if x1 is None:
        x1 = right_cx + r_big - 0.5
    m_disc(md, s, left_cx, base_y - r_small, r_small)
    m_disc(md, s, right_cx, base_y - r_big, r_big)
    md.rectangle((s * x0, s * (base_y - 2), s * x1, s * (base_y + 1)),
                 fill=255)


def m_bezier_pts(p0, c0, c1, p1, n=16):
    pts = []
    for i in range(n + 1):
        t = i / float(n)
        mt = 1 - t
        pts.append((
            mt**3 * p0[0] + 3 * mt**2 * t * c0[0]
            + 3 * mt * t**2 * c1[0] + t**3 * p1[0],
            mt**3 * p0[1] + 3 * mt**2 * t * c0[1]
            + 3 * mt * t**2 * c1[1] + t**3 * p1[1],
        ))
    return pts


def m_quad_pts(p0, c, p1, n=10):
    pts = []
    for i in range(n + 1):
        t = i / float(n)
        mt = 1 - t
        pts.append((
            mt**2 * p0[0] + 2 * mt * t * c[0] + t**2 * p1[0],
            mt**2 * p0[1] + 2 * mt * t * c[1] + t**2 * p1[1],
        ))
    return pts


def draw_sun(d):
    def f(md, s):
        m_ring(md, s, 14, 14, 5)
        m_ring_rays(md, s, 14, 14, 8.5, 11.5)
    stamp(d, f)


def draw_partly(d):
    def f(md, s):
        # small sun, clear of the cloud (no overlapping rays -> no fused spur)
        cx, cy, r = 6.5, 8, 3
        m_ring(md, s, cx, cy, r)
        m_line(md, s, [(cx, cy - r), (cx, cy - r - 2.5)])            # up
        m_line(md, s, [(cx - r, cy), (cx - r - 2.5, cy)])            # left
        m_line(md, s, [(cx - 0.707 * r, cy - 0.707 * r),
                       (cx - 0.707 * (r + 2.5), cy - 0.707 * (r + 2.5))])
        m_cloud(md, s, 13, 20.5, 4, 5)  # cloud under/right of the sun
    stamp(d, f)


def draw_cloud(d):
    def f(md, s):
        m_cloud(md, s, 9, 21.5, 5, 6)
    stamp(d, f)


def draw_rain(d):
    def f(md, s):
        m_cloud(md, s, 9, 18, 4.5, 5.5)
        m_line(md, s, [(8.5, 20.5), (7, 25.5)])
        m_line(md, s, [(13, 20.5), (11.5, 25.5)])
        m_line(md, s, [(17.5, 20.5), (16, 25.5)])
    stamp(d, f)


def draw_snow(d):
    def f(md, s):
        m_cloud(md, s, 9, 18, 4.5, 5.5)
        cx, cy, r = 13.5, 23, 4.25
        for i in range(3):
            a = math.pi / 6 + i * math.pi / 3  # no straight-vertical arm
            m_line(md, s, [(cx - r * math.cos(a), cy - r * math.sin(a)),
                           (cx + r * math.cos(a), cy + r * math.sin(a))])
    stamp(d, f)


def draw_storm(d):
    def f(md, s):
        m_cloud(md, s, 9, 18, 4.5, 5.5)
        # bolt hangs just below the cloud with a small clean gap
        m_line(md, s, [(16.5, 20), (12, 23), (15.5, 23), (11.5, 26.5)])
    stamp(d, f)


def draw_wind(d):
    def f(md, s):
        # three S-curves, staggered length and phase, growing amplitude
        top = m_quad_pts((4, 8), (9, 4), (15, 8))
        top += m_quad_pts((15, 8), (21, 12), (24, 8))[1:]
        mid = m_quad_pts((5, 14), (10, 11.5), (16, 14))
        mid += m_quad_pts((16, 14), (21.5, 16.5), (24, 14))[1:]
        low = m_quad_pts((6, 20), (12.5, 18.5), (20, 20))[0:9]
        low += m_quad_pts((20, 20), (24, 21), (25.5, 20))[1:]
        for pts in (top, mid, low):
            m_line(md, s, pts)
    stamp(d, f)


def draw_heart(d):
    def f(md, s):
        pts = m_bezier_pts((14, 10.5), (9.5, 4.5), (4, 7.5), (4, 12.5))
        pts += m_bezier_pts((4, 12.5), (4, 17.5), (8.5, 22), (14, 25.5))[1:]
        pts += m_bezier_pts((14, 25.5), (19.5, 22), (24, 17.5), (24, 12.5))[1:]
        pts += m_bezier_pts((24, 12.5), (24, 7.5), (18.5, 4.5), (14, 10.5))[1:]
        m_line(md, s, pts)
    stamp(d, f)


def draw_battery(d):
    def f(md, s):
        # open body + open terminal nub (outline only, like the heart) with
        # one thin filled charge bar -- keeps the optical weight near the
        # other line icons instead of reading as a solid slug
        md.rounded_rectangle((3 * s, 8.5 * s, 21 * s, 19.5 * s), radius=3 * s,
                             outline=255, width=s)
        md.rounded_rectangle((21.8 * s, 11 * s, 24.8 * s, 17 * s),
                             radius=1.2 * s, outline=255, width=s)
        md.rectangle((6 * s, 11.5 * s, 8 * s, 16.5 * s), fill=255)
    stamp(d, f)


def draw_steps(d):
    def f(md, s):
        # two staggered footprints walking up-right; clear toe separation
        for (fx, fy) in ((16, 7), (6, 14)):
            md.rounded_rectangle((fx * s, fy * s, (fx + 5) * s, (fy + 10) * s),
                                 radius=2.5 * s, outline=255, width=s)
            for i in range(5):
                tx = fx + 0.4 + i * 1.05
                md.ellipse(((tx - 0.7) * s, (fy - 3.4) * s,
                            (tx + 0.7) * s, (fy - 2.0) * s), fill=255)
    stamp(d, f)


ICON_DRAWERS = {
    "SUN": draw_sun,
    "PARTLY": draw_partly,
    "CLOUD": draw_cloud,
    "RAIN": draw_rain,
    "SNOW": draw_snow,
    "STORM": draw_storm,
    "WIND": draw_wind,
    "HEART": draw_heart,
    "BATTERY": draw_battery,
    "STEPS": draw_steps,
}


def build_icon_sheet():
    count = len(ICON_LIST)
    sheet_w = count * ICON_CELL
    sheet = Image.new("RGB", (sheet_w, ICON_CELL), B)
    for i, (key, _cp, _note) in enumerate(ICON_LIST):
        cell = icon_canvas()
        ICON_DRAWERS[key](cell)
        sheet.paste(cell, (i * ICON_CELL, 0))

    png_name = "icons_0.png"
    sheet.save(os.path.join(OUT, png_name))
    print(f"  {png_name}: {sheet_w}x{ICON_CELL}")

    lines = [
        f'info face="Icons" size={ICON_CELL} bold=0 italic=0 charset="" '
        f"unicode=1 stretchH=100 aa=1 padding=0,0,0,0 spacing=0,0 outline=0",
        f"common lineHeight={ICON_CELL} base={ICON_CELL} scaleW={sheet_w} "
        f"scaleH={ICON_CELL} pages=1 packed=0",
        f'page id=0 file="{png_name}"',
        f"chars count={count}",
    ]
    for i, (_key, cp, _note) in enumerate(ICON_LIST):
        lines.append(
            f"char id={cp} x={i * ICON_CELL} y=0 width={ICON_CELL} "
            f"height={ICON_CELL} xoffset=0 yoffset=0 xadvance={ICON_CELL} "
            f"page=0 chnl=15"
        )
    with open(os.path.join(OUT, "icons.fnt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"  icons.fnt ({count} glyphs)")

    with open(os.path.join(SRC, "Glyphs.mc"), "w", encoding="utf-8") as fh:
        fh.write("//! AUTO-GENERATED by tools/gen_fonts.py -- do not hand-edit.\n")
        fh.write("//! Bespoke line glyphs: weather + heart + battery.\n")
        fh.write("module Glyphs {\n")
        for key, cp, note in ICON_LIST:
            fh.write(f'    const {key:9} = "\\u{cp:04X}";  // {note}\n')
        fh.write("}\n")
    print("  source/Glyphs.mc")


def fonts_xml(entries):
    body = "\n".join(
        f'        <font id="{font_id}" filename="{fnt}" antialias="true"'
        + (f' filter="{flt}" />' if flt else " />")
        for font_id, fnt, flt in entries
    )
    return "<resources>\n    <fonts>\n" + body + "\n    </fonts>\n</resources>\n"


def main():
    for name, size, face, weight, opsz in SIZES:
        print(f"Building {name} ({size}px, wght {weight}) ...")
        font_path = ensure_dmsans(weight, opsz)
        check_coverage(font_path, CHARS_TIME + CHARS_TEXT)
        build_sheet(CHARS_TIME if name == "time" else CHARS_TEXT,
                    size, OUT, name, face, font_path)

    print(f"Building bespoke line icons ({ICON_CELL}px cells) ...")
    build_icon_sheet()

    with open(os.path.join(OUT, "fonts.xml"), "w", encoding="utf-8") as fh:
        fh.write(fonts_xml([
            ("TimeFont",  "time.fnt",  CHARS_TIME),
            ("DateFont",  "date.fnt",  None),
            ("SmallFont", "small.fnt", None),
            ("IconFont",  "icons.fnt", None),
        ]))
    print("Wrote resources/fonts/fonts.xml")

    ofl_path = os.path.join(OUT, "OFL-DMSans.txt")
    if not os.path.exists(ofl_path):
        print("Downloading DM Sans license ...")
        urllib.request.urlretrieve(DM_SANS_OFL_URL, ofl_path)
    print(f"License: {ofl_path}")


if __name__ == "__main__":
    main()
