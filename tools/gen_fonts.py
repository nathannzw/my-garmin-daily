#!/usr/bin/env python3
"""Regenerate the Noir watch-face fonts (BMFont .fnt + PNG sheets).

Fonts produced:
  - time.fnt    -- Cinzel digits + ":" at 112 px (large display time)
  - date.fnt    -- Cinzel caps/digits/punctuation at 32 px (date, values)
  - small.fnt   -- Cinzel alphabet at 22 px (seconds, steps, labels)
  - weather.fnt -- thin-line weather icons at 30 px, rendered from the
                   Material Icons font (Apache License 2.0)

Output is the AngelCode BMFont text format plus one sprite-sheet PNG per font,
which the Connect IQ resource compiler accepts via resources/fonts/fonts.xml
(also produced here, together with source/WeatherIcons.mc so the glyph
codepoints never drift between the font binary and the watch code).

Pipeline: knock every glyph out at a high supersample factor, centre the ink
vertically so all glyphs share a visual centre line, then downsample with
LANCZOS for crisp anti-aliased edges.

Usage:  python tools/gen_fonts.py
"""
import argparse
import os
import urllib.request

from PIL import Image, ImageDraw, ImageFont

CINZEL_VAR_URL = (
    "https://github.com/google/fonts/raw/main/ofl/cinzel/Cinzel%5Bwght%5D.ttf"
)
CINZEL_OFL_URL = "https://github.com/google/fonts/raw/main/ofl/cinzel/OFL.txt"

MATERIAL_FONT_URLS = [
    "https://cdn.jsdelivr.net/npm/material-design-icons@3.0.1/iconfont/MaterialIcons-Regular.ttf",
    "https://raw.githubusercontent.com/google/material-design-icons/master/font/MaterialIcons-Regular.ttf",
    "https://raw.githubusercontent.com/google/fonts/main/ofl/materialicons/MaterialIcons-Regular.ttf",
]
MATERIAL_CODEPOINTS_URL = (
    "https://cdn.jsdelivr.net/npm/material-design-icons@3.0.1/iconfont/codepoints"
)
MATERIAL_LICENSE_URL = (
    "https://raw.githubusercontent.com/google/material-design-icons/master/LICENSE"
)

OUT = "resources/fonts"
TOOLS = "tools"
SRC = "source"

# Glyph sets. NOTE: the .fnt files declare unicode=1, so ord() ids are fine.
CHARS_TIME = "0123456789:"
CHARS_TEXT = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 \u00B7/:.,%\u00B0"

# Weather glyphs (Material Icons ligature names -> constant names used by the
# watch code). Order here defines the emoji ordering in source/WeatherIcons.mc.
ICONS = [
    ("SUN", "wb_sunny"),
    ("PARTLY", "wb_cloudy"),
    ("CLOUD", "cloud_queue"),
    ("RAIN", "grain"),
    ("SNOW", "ac_unit"),
    ("STORM", "flash_on"),
    ("WIND", "filter_drama"),
]
ICON_SIZE = 30

SIZES = {
    "time":  (112, CHARS_TIME, "Cinzel"),
    "date":  (32,  CHARS_TEXT, "CinzelDate"),
    "small": (22,  CHARS_TEXT, "CinzelSmall"),
}

GAP = 2
B = (0, 0, 0)        # black background -> transparent after channel mapping
W = (255, 255, 255)  # white ink


def download(urls, dest):
    """Try a list of URLs until one works."""
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    if not os.path.exists(dest):
        last = None
        for url in urls if isinstance(urls, list) else [urls]:
            try:
                urllib.request.urlretrieve(url, dest)
                print(f"Downloaded {url}")
                return dest
            except Exception as exc:  # noqa: BLE001
                last = exc
        raise SystemExit(f"Download failed ({dest}): {last}")
    return dest


def ensure_cinzel(weight=500):
    """Download the Cinzel variable font and pin the requested weight."""
    raw = download([CINZEL_VAR_URL], os.path.join(TOOLS, "cinzel-var.ttf"))
    static = os.path.join(TOOLS, f"cinzel-{weight}.ttf")
    if not os.path.exists(static):
        from fontTools.ttLib import TTFont
        from fontTools.varLib.instancer import instantiateVariableFont

        print(f"Instantiating Cinzel wght={weight} ...")
        vf = TTFont(raw)
        static_font = instantiateVariableFont(vf, {"wght": weight})
        static_font.save(static)
    return static


def ensure_material():
    font = download(MATERIAL_FONT_URLS, os.path.join(TOOLS, "MaterialIcons-Regular.ttf"))
    cps = download([MATERIAL_CODEPOINTS_URL], os.path.join(TOOLS, "codepoints.txt"))
    return font, cps


def load_codepoints(path):
    mapping = {}
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or " " not in line:
                continue
            name, cp = line.split(None, 1)
            mapping[name] = int(cp, 16)
    return mapping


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


def build_weather(material_font, codepoints_file):
    cps = load_codepoints(codepoints_file)
    missing = [name for _, name in ICONS if name not in cps]
    if missing:
        raise SystemExit(f"Material Icons lacks: {missing}")

    chars = "".join(chr(cps[name]) for _, name in ICONS)
    print(f"Building weather icons ({ICON_SIZE}px) ...")
    check_coverage(material_font, chars)
    build_sheet(chars, ICON_SIZE, OUT, "weather", "WeatherIcons", material_font)

    os.makedirs(SRC, exist_ok=True)
    with open(os.path.join(SRC, "WeatherIcons.mc"), "w", encoding="utf-8") as fh:
        fh.write("//! AUTO-GENERATED by tools/gen_fonts.py -- do not hand-edit.\n")
        fh.write("//! Weather glyphs rendered from Material Icons (Apache License 2.0).\n")
        fh.write("module WeatherIcons {\n")
        for key, name in ICONS:
            fh.write(f'    const {key:7} = "\\u{cps[name]:04X}";  // {name}\n')
        fh.write("}\n")
    print("  source/WeatherIcons.mc")


def fonts_xml(entries):
    body = "\n".join(
        f'        <font id="{font_id}" filename="{fnt}" antialias="true"'
        + (f' filter="{flt}" />' if flt else " />")
        for font_id, fnt, flt in entries
    )
    return "<resources>\n    <fonts>\n" + body + "\n    </fonts>\n</resources>\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--weight", type=int, default=500)
    args = parser.parse_args()

    cinzel = ensure_cinzel(args.weight)
    check_coverage(cinzel, CHARS_TIME + CHARS_TEXT)
    for name, (size, chars, face) in SIZES.items():
        print(f"Building {name} ({size}px) ...")
        build_sheet(chars, size, OUT, name, face, cinzel)

    material, codepoints = ensure_material()
    build_weather(material, codepoints)

    with open(os.path.join(OUT, "fonts.xml"), "w", encoding="utf-8") as fh:
        fh.write(fonts_xml([
            ("TimeFont",    "time.fnt",    CHARS_TIME),
            ("DateFont",    "date.fnt",    None),
            ("SmallFont",   "small.fnt",   None),
            ("WeatherFont", "weather.fnt", None),
        ]))
    print("Wrote resources/fonts/fonts.xml")

    for url, dest in [
        (CINZEL_OFL_URL, os.path.join(OUT, "OFL-Cinzel.txt")),
        (MATERIAL_LICENSE_URL, os.path.join(OUT, "LICENSE-Material-Icons.txt")),
    ]:
        download([url], dest)
    print("Licenses in resources/fonts/")


if __name__ == "__main__":
    main()
