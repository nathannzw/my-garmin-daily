# Noir — my-garmin-daily

A clean, classy everyday watch face for the **Garmin Forerunner 570 (42mm)** — dark, stealth, "quiet luxury". Professional and premium, not sporty. Hand-built around the details I actually want on my wrist.

![Noir watch face preview](assets/preview.png)

## The face

- **Big custom-typeface time** — Cinzel (a Trajan-style classical serif) drawn 112 px tall, bundled as a real Connect IQ font — no generic built-in digits
- **12-hour time** with a `45 SEC` seconds line tucked right under the hours
- **Date + day of week** along the top: `THU · DEC 31`
- **Steps** — a thin gold progress ring around the dial plus the actual count on the face: `8,240 / 10,000 STEPS`
- **Weather, stock-face style** — a gold condition icon (sun / partly cloudy / cloud / rain / snow / storm / wind) next to the °C from your paired phone, no API key
- **Heart rate** with a gold heart icon, and **battery** with a gold battery icon — one clean icon row across the bottom
- **Always-on display** — a dim variant with only time + date, easy on the battery
- **Never crashes on missing data** — every sensor falls back to a quiet `--`

## Palette

| Token       | Hex       | Use                                             |
|-------------|-----------|-------------------------------------------------|
| Background  | `#0A0A0C` | full-screen fill                                 |
| Primary     | `#EAE8E3` | time + key values                                |
| Secondary   | `#9A968C` | date, seconds, goal count                        |
| Dim         | `#6E6C66` | always-on text, tertiary labels (`SEC`)          |
| Gold accent | `#C9A96A` | ring, icons, slash, details                      |
| Ring track  | `#3A3A42` | un-filled portion of the step ring               |

## Project layout

```
my-garmin-daily/
├── manifest.xml               # app type = watchface, product = fr57042mm
├── monkey.jungle              # build config
├── resources/
│   ├── strings/strings.xml    # app name ("Noir")
│   ├── fonts/                 # generated BMFonts + licenses
│   │   ├── fonts.xml
│   │   ├── time.fnt/.png      # Cinzel 112 px digits
│   │   ├── date.fnt/.png      # Cinzel 26 px caps/digits
│   │   ├── small.fnt/.png     # Cinzel 22 px
│   │   └── icons.fnt/.png     # bespoke line icons (weather, heart, battery)
│   └── drawables/
│       ├── drawables.xml
│       └── launcher_icon.png
├── source/
│   ├── WatchFaceApp.mc        # entry point
│   ├── WatchFaceView.mc       # lifecycle + drawing
│   ├── Theme.mc               # palette + font constants
│   ├── Glyphs.mc              # generated icon codepoint map
│   └── Data.mc                # throttled sensor reads
├── tools/
│   ├── gen_fonts.py           # regenerates all fonts + icons
│   └── preview.py             # regenerates the README image + launcher icon
└── assets/preview.png         # design preview
```

## Fonts & icons

- **Cinzel** (SIL OFL 1.1) is bundled as AngelCode BMFont sheets — see `resources/fonts/OFL-Cinzel.txt`
- The **nine line icons** (weather conditions, heart, battery) are drawn by `tools/gen_fonts.py` in the same 2 px gold-line language as the progress ring, so the whole face shares one visual system — no stock icon sets

`python tools/gen_fonts.py` rebuilds everything (downloads Cinzel, supersamples, downsamples, draws the icons, emits `fonts.xml` and `source/Glyphs.mc`). `python tools/preview.py` re-renders the README image directly from the same compiled glyph sheets, so the picture always matches the watch.

## One-time setup

1. **Garmin Developer account + key**
   - Sign in at [developer.garmin.com](https://developer.garmin.com/connect-iq/overview/)
   - Go to **Connect IQ → My Apps → Generate developer key** and download `developer_key.der`
   - Drop it in this project's root (it's git-ignored — never commit your key)

2. **Connect IQ SDK**
   - Download the **SDK Manager** from [developer.garmin.com/connect-iq/sdk/](https://developer.garmin.com/connect-iq/sdk/), sign in, install the latest SDK (includes Monkey C and the `fr57042mm` device definition)

3. **VS Code + Monkey C extension**
   - Install the [Monkey C](https://marketplace.visualstudio.com/items?itemName=garmin.monkey-c) extension
   - In its settings, point it at your **SDK install path** and your **`developer_key.der`**
   - Open this project, choose **Forerunner 570 42mm (Simulator)** → **Run**

4. **Phone** — install the **Connect IQ app**, pair the watch, and make sure weather is enabled in Garmin Connect (*Settings → your watch → Weather*)

## Build & run

**VS Code (primary):** open the project → pick **Forerunner 570 42mm (Simulator)** → **Run** — it compiles and opens the simulator automatically.

**CLI fallback:**

```bash
monkeyc -d fr57042mm -f monkey.jungle -o bin/watchface.prg -y developer_key.der
connectiq   # launches the simulator
```

**Sideload to the watch:** build the `.prg`, then side-load via the Connect IQ phone app (add-it-yourself), or use the simulator's *install to device* over USB.

## Notes

- AMOLED always-on uses `onEnterSleep()`/`onExitSleep()` — the dim face is time + date only (no ring, icons, or sensors)
- The dial has no decorative tick marks — just the step progress ring, kept clean on purpose
- Sensor reads (`ActivityMonitor`, `Weather`, `System`) are throttled to every 5 s in `Data.mc`; only the clock refreshes every second
- Weather is `Toybox.Weather.getCurrentConditions()` — paired-phone data, metric (°C)
- The battery icon carries the percent meaning, so the value is just `87` — no stray `%` glyph
