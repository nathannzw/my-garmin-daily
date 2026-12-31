# Noir — my-garmin-daily

A premium, contemporary everyday watch face for the **Garmin Forerunner 570** — a dark, minimal dial with champagne-gold accents. Clean enough for the office, understated enough for dinner, functional enough for the gym.

![Noir watch face preview](assets/preview.png)

## The face

- **Large DM Sans time** (12-hour) — a refined geometric sans at 112 px, bundled as a real Connect IQ font
- **Seconds, quietly integrated** — small muted numerals sitting on the time's baseline, just right of the minutes. No label needed
- **Date** above the time in small, restrained uppercase
- **Steps** — a footprint icon + `8,240`, nothing more; the thin progress ring around the dial carries the goal
- **Bottom row** — heart rate, weather (condition icon + °C from your paired phone, no API key) and battery, evenly spaced with minimal gold icons and clean white values otherwise
- **Always-on display** — dim time + date only
- **Never crashes on missing data** — every sensor falls back to a quiet `--`

## Design language

| Token       | Hex       | Use                                             |
|-------------|-----------|-------------------------------------------------|
| Background  | `#0A0A0C` | full-screen fill                                 |
| Primary     | `#EAE8E3` | time, values                                     |
| Secondary   | `#9A968C` | date, seconds, tertiary text                    |
| Gold accent | `#C9A96A` | champagne-gold progress ring, icons             |
| Ring track  | `#32323A` | inactive portion of the step ring               |
| Dim         | `#6E6C66` | always-on text only                              |

No ticks, no gradients, no thick borders — just a thin ring, generous negative space, and one accent colour.

## Project layout

```
my-garmin-daily/
├── manifest.xml               # app type = watchface, product = fr57042mm
├── monkey.jungle              # build config
├── resources/
│   ├── strings/strings.xml    # app name ("Noir")
│   ├── fonts/                 # generated BMFonts + license
│   │   ├── fonts.xml
│   │   ├── time.fnt/.png      # DM Sans 112 px (Medium, display opsz)
│   │   ├── date.fnt/.png      # DM Sans 26 px
│   │   ├── small.fnt/.png     # DM Sans 22 px (seconds)
│   │   └── icons.fnt/.png     # bespoke line icons (weather, heart, battery, footprints)
│   └── drawables/
│       ├── drawables.xml
│       └── launcher_icon.png
├── source/
│   ├── WatchFaceApp.mc        # entry point
│   ├── WatchFaceView.mc       # lifecycle + drawing (auto-scales 390→454 px)
│   ├── Theme.mc               # palette + font constants
│   ├── Glyphs.mc              # generated icon codepoint map
│   └── Data.mc                # throttled sensor reads
├── tools/
│   ├── gen_fonts.py           # regenerates all fonts + icons
│   └── preview.py             # regenerates the README image + launcher icon
└── assets/preview.png         # design preview
```

## Fonts & icons

- **DM Sans** (SIL OFL 1.1) — Medium 500 for the time, 460 for the rest; rendered from the variable font at display/optical sizes. License: `resources/fonts/OFL-DMSans.txt`
- **Ten line icons** — sun, partly cloudy, cloud, rain, snow, storm, wind, heart, battery, footprints — drawn by `tools/gen_fonts.py` in the same 2 px gold-line language as the progress ring

`python tools/gen_fonts.py` rebuilds everything from source; `python tools/preview.py` re-renders the README image from the same compiled glyph sheets, so the picture always matches the watch.

## One-time setup

1. **Garmin Developer account + key**
   - Sign in at [developer.garmin.com](https://developer.garmin.com/connect-iq/overview/)
   - Go to **Connect IQ → My Apps → Generate developer key** and download `developer_key.der`
   - Drop it in the project root (it's git-ignored — never commit your key)

2. **Connect IQ SDK**
   - Download the **SDK Manager** from [developer.garmin.com/connect-iq/sdk/](https://developer.garmin.com/connect-iq/sdk/), sign in, install the latest SDK (includes Monkey C and the `fr57042mm` device definition)

3. **VS Code + Monkey C extension**
   - Install the [Monkey C](https://marketplace.visualstudio.com/items?itemName=garmin.monkey-c) extension
   - In its settings, point it at your **SDK install path** and your **`developer_key.der`**
   - Open this project, choose **Forerunner 570 42mm (Simulator)** → **Run**

4. **Phone** — install the **Connect IQ app**, pair the watch, and make sure weather is enabled in Garmin Connect (*Settings → your watch → Weather*)

## Build & run

**VS Code (primary):** open the project → pick **Forerunner 570 42mm (Simulator)** → **Run**.

**CLI fallback:**

```bash
monkeyc -d fr57042mm -f monkey.jungle -o bin/watchface.prg -y developer_key.der
connectiq   # launches the simulator
```

**Sideload to the watch:** build the `.prg`, then side-load via the Connect IQ phone app (add-it-yourself), or use the simulator's *install to device* over USB.

## Notes

- Layout positions scale with the display (`s = screen / 390`), so the face holds its composition on both the 390×390 and 454×454 panels
- The dial has no decorative tick marks by design — the step ring is the only circular element; the arc sweeps the exact steps/goal fraction
- AMOLED always-on uses `onEnterSleep()`/`onExitSleep()` — the dim face is time + date only
- Sensor reads (`ActivityMonitor`, `Weather`, `System`) are throttled to every 5 s in `Data.mc`; only the clock refreshes every second
- Weather is `Toybox.Weather.getCurrentConditions()` — paired-phone data, metric (°C), with icon fallbacks for every condition
- The battery icon carries the percent meaning, so the value is just `87`
