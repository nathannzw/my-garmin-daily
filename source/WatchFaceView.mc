//! Noir — a dark, "quiet luxury" digital watch face for the Forerunner 570.
//!
//! Layout (390x390, centre 195,195; the step ring sits at r184 and every
//! element stays inside it):
//!   - top:        date + day of week
//!   - centre:     12-hour Cinzel time (112 px), seconds + SEC cue tucked
//!                 under it
//!   - sub-centre: "8,240 / 10,000 STEPS" on one line
//!   - bottom:     heart + HR · weather icon + °C · battery icon + level
//!   - AOD:        dimmed time + date only (no ring, icons, or sensors)
import Toybox.Graphics;
import Toybox.Lang;
import Toybox.Math;
import Toybox.WatchUi;
import Toybox.Time;
import Toybox.Time.Gregorian;
import Toybox.Weather;

class WatchFaceView extends WatchUi.WatchFace {

    var isLowPower = false;  // true while the always-on (dim) face is showing
    var cx = 0;              // centre 195
    var cy = 0;              // centre 195
    var screen = 0;          // min(bounding width, height) -- 390

    // day_of_week is 1=Sun..7=Sat, month is 1..12
    var dowNames = ["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"];
    var monNames = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN",
                    "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"];

    function initialize() {
        WatchFace.initialize();
    }

    function onLayout(dc as Dc) as Void {
        cx = dc.getWidth() / 2;
        cy = dc.getHeight() / 2;
        screen = dc.getWidth() < dc.getHeight() ? dc.getWidth() : dc.getHeight();
    }

    function onShow() as Void {}

    function onHide() as Void {}

    // AMOLED always-on has no partial updates: the system just calls onUpdate
    // about once a minute while sleeping, every second while awake.
    function onEnterSleep() as Void {
        isLowPower = true;
    }

    function onExitSleep() as Void {
        isLowPower = false;
    }

    function onUpdate(dc as Dc) as Void {
        dc.setColor(Theme.BG, Theme.BG);
        dc.clear();

        var info = Gregorian.info(Time.now(), Time.FORMAT_LOCAL);

        if (isLowPower) {
            drawLowPower(dc, info);
        } else {
            drawFull(dc, info, Data.refresh());
        }
    }

    // -------------------------------------------------------------- full face
    function drawFull(dc as Dc, info, data) {
        // 1) Date + day of week, top centre
        dc.setColor(Theme.SECONDARY, Graphics.COLOR_TRANSPARENT);
        dc.drawText(cx, 64, Theme.FONT_DATE, dateText(info),
                    Graphics.TEXT_JUSTIFY_CENTER | Graphics.TEXT_JUSTIFY_VCENTER);

        // 2) Step-goal ring (the only dial furniture -- no tick marks)
        drawStepRing(dc, data);

        // 3) Main time, 12-hour
        var timeText = twelveHour(info.hour).format("%d")
                       + ":" + info.min.format("%02d");
        dc.setColor(Theme.PRIMARY, Graphics.COLOR_TRANSPARENT);
        dc.drawText(cx, 150, Theme.FONT_TIME, timeText,
                    Graphics.TEXT_JUSTIFY_CENTER | Graphics.TEXT_JUSTIFY_VCENTER);

        // 4) Seconds + SEC cue, tucked directly under the time
        var secText = info.sec.format("%02d");
        var secW = dc.getTextWidthInPixels(secText, Theme.FONT_SMALL);
        var cueW = dc.getTextWidthInPixels("SEC", Theme.FONT_SMALL);
        var secGap = 6;
        var secStart = cx - (secW + secGap + cueW) / 2;
        dc.setColor(Theme.SECONDARY, Graphics.COLOR_TRANSPARENT);
        dc.drawText(secStart, 220, Theme.FONT_SMALL, secText,
                    Graphics.TEXT_JUSTIFY_LEFT | Graphics.TEXT_JUSTIFY_VCENTER);
        dc.setColor(Theme.DIM, Graphics.COLOR_TRANSPARENT);
        dc.drawText(secStart + secW + secGap, 220, Theme.FONT_SMALL, "SEC",
                    Graphics.TEXT_JUSTIFY_LEFT | Graphics.TEXT_JUSTIFY_VCENTER);

        // 5) Steps count + STEPS caption
        drawSteps(dc, data);

        // 6) Bottom row: heart + HR · weather icon + °C · battery icon + level
        drawBottomRow(dc, data);
    }

    // ------------------------------------------------------------ step ring
    function drawStepRing(dc as Dc, data) {
        var r = 184;
        dc.setPenWidth(3);
        dc.setColor(Theme.TRACK, Graphics.COLOR_TRANSPARENT);
        dc.drawCircle(cx, cy, r);

        var steps = data[:steps];
        var goal  = data[:stepGoal];
        if (steps == null || goal == null || steps <= 0 || goal <= 0) {
            dc.setPenWidth(1);
            return;
        }

        var frac = (steps as Number).toFloat() / (goal as Number).toFloat();
        if (frac > 1.0) { frac = 1.0; }
        var sweep = Math.round(frac * 360.0);

        dc.setColor(Theme.ACCENT, Graphics.COLOR_TRANSPARENT);
        if (sweep >= 359) {
            // Full ring: an arc with start == end would draw nothing.
            dc.drawCircle(cx, cy, r);
        } else if (sweep > 0) {
            // 0deg = 3 o'clock, so start at 90deg (12 o'clock) and sweep
            // clockwise so the ring fills like a clock.
            dc.drawArc(cx, cy, r, Graphics.ARC_CLOCKWISE, 90, 90 - sweep);
        }
        dc.setPenWidth(1);
    }

    // ------------------------------------------------------------ steps line
    // "8,240 / 10,000 STEPS" -- count (primary), gold slash, goal and
    // caption (secondary), all on one line so nothing floats between the
    // time zone and the complications row.
    function drawSteps(dc as Dc, data) {
        var steps = data[:steps];
        var goal  = data[:stepGoal];
        if (steps == null || goal == null || steps <= 0 || goal <= 0) {
            return;
        }
        var stepsStr = comma(steps as Number);
        var goalStr  = comma(goal as Number);

        var y = 252;
        var gap1 = 8;
        var gap2 = 6;
        var gap3 = 10;
        var stepsW = dc.getTextWidthInPixels(stepsStr, Theme.FONT_SMALL);
        var slashW = dc.getTextWidthInPixels("/", Theme.FONT_SMALL);
        var goalW  = dc.getTextWidthInPixels(goalStr, Theme.FONT_SMALL);
        var labelW = dc.getTextWidthInPixels("STEPS", Theme.FONT_SMALL);
        var totalW = stepsW + gap1 + slashW + gap2 + goalW + gap3 + labelW;
        var x = cx - totalW / 2;

        dc.setColor(Theme.PRIMARY, Graphics.COLOR_TRANSPARENT);
        dc.drawText(x, y, Theme.FONT_SMALL, stepsStr,
                    Graphics.TEXT_JUSTIFY_LEFT | Graphics.TEXT_JUSTIFY_VCENTER);
        x = x + stepsW + gap1;
        dc.setColor(Theme.ACCENT, Graphics.COLOR_TRANSPARENT);
        dc.drawText(x, y, Theme.FONT_SMALL, "/",
                    Graphics.TEXT_JUSTIFY_LEFT | Graphics.TEXT_JUSTIFY_VCENTER);
        x = x + slashW + gap2;
        dc.setColor(Theme.SECONDARY, Graphics.COLOR_TRANSPARENT);
        dc.drawText(x, y, Theme.FONT_SMALL, goalStr,
                    Graphics.TEXT_JUSTIFY_LEFT | Graphics.TEXT_JUSTIFY_VCENTER);
        x = x + goalW + gap3;
        dc.drawText(x, y, Theme.FONT_SMALL, "STEPS",
                    Graphics.TEXT_JUSTIFY_LEFT | Graphics.TEXT_JUSTIFY_VCENTER);
    }

    // ------------------------------------------------------------ bottom row
    // Three icon+value clusters in the style of the stock faces: a small gold
    // line icon carries the meaning, the value sits next to it. All three are
    // laid out with equal gaps and centred on the face as one group.
    function drawBottomRow(dc as Dc, data) {
        var hr = data[:hr];
        var hrText = hr != null ? (hr as Number).format("%d") : "--";
        var temp = data[:tempC];
        var tempText = temp != null
                       ? (temp as Number).format("%d") + "\u00B0" : "--\u00B0";
        var batt = data[:battery];
        var battText = batt != null ? (batt as Number).format("%d") : "--";

        var iconW = 28;  // IconFont advance
        var gapToValue = 8;
        var gapCluster = 20;
        var w1 = iconW + gapToValue
                 + dc.getTextWidthInPixels(hrText, Theme.FONT_DATE);
        var w2 = iconW + gapToValue
                 + dc.getTextWidthInPixels(tempText, Theme.FONT_DATE);
        var w3 = iconW + gapToValue
                 + dc.getTextWidthInPixels(battText, Theme.FONT_DATE);
        var total = w1 + w2 + w3 + 2 * gapCluster;
        var start = (screen - total) / 2.0;
        var x1 = start + w1 / 2.0;
        var x2 = x1 + w1 / 2.0 + gapCluster + w2 / 2.0;
        var x3 = x2 + w2 / 2.0 + gapCluster + w3 / 2.0;

        drawIconValue(dc, x1, Glyphs.HEART, hrText);
        drawIconValue(dc, x2, conditionIcon(data[:condition]), tempText);
        drawIconValue(dc, x3, Glyphs.BATTERY, battText);
    }

    //! One icon+value cluster centred horizontally on x, at y for the value.
    //! The icon is gold, drawn 2px higher so its optical centre lines up
    //! with the numerals; the value is primary.
    function drawIconValue(dc as Dc, x as Number, icon, value) {
        var y = 300;
        var valueW = dc.getTextWidthInPixels(value, Theme.FONT_DATE);
        var iconW = 0;
        var gap = 8;
        if (icon != null) {
            iconW = dc.getTextWidthInPixels(icon, Theme.FONT_ICON);
        }
        var startX = x - (iconW + (iconW > 0 ? gap : 0) + valueW) / 2;

        if (icon != null) {
            dc.setColor(Theme.ACCENT, Graphics.COLOR_TRANSPARENT);
            dc.drawText(startX, y - 2, Theme.FONT_ICON, icon,
                        Graphics.TEXT_JUSTIFY_LEFT | Graphics.TEXT_JUSTIFY_VCENTER);
            startX = startX + iconW + gap;
        }
        dc.setColor(Theme.PRIMARY, Graphics.COLOR_TRANSPARENT);
        dc.drawText(startX, y, Theme.FONT_DATE, value,
                    Graphics.TEXT_JUSTIFY_LEFT | Graphics.TEXT_JUSTIFY_VCENTER);
    }

    // ------------------------------------------------------- always-on (dim)
    function drawLowPower(dc as Dc, info) {
        var timeText = twelveHour(info.hour).format("%d")
                       + ":" + info.min.format("%02d");

        dc.setColor(Theme.DIM, Graphics.COLOR_TRANSPARENT);
        dc.drawText(cx, cy - 14, Theme.FONT_TIME, timeText,
                    Graphics.TEXT_JUSTIFY_CENTER | Graphics.TEXT_JUSTIFY_VCENTER);
        dc.drawText(cx, cy + 70, Theme.FONT_DATE, dateText(info),
                    Graphics.TEXT_JUSTIFY_CENTER | Graphics.TEXT_JUSTIFY_VCENTER);
    }

    // ------------------------------------------------------------- helpers
    //! Gregorian hour is 0..23; convert to 12-hour (0 -> 12).
    function twelveHour(hour) {
        var h = hour % 12;
        if (h == 0) { h = 12; }
        return h;
    }

    //! e.g. "THU · DEC 31"
    function dateText(info) {
        var dow = dowNames[(info.day_of_week as Number) - 1] as String;
        var mon = monNames[(info.month as Number) - 1] as String;
        var day = (info.day as Number).format("%d");
        return dow + " \u00B7 " + mon + " " + day;
    }

    //! "8240" -> "8,240"
    function comma(n as Number) {
        var s = n.format("%d");
        var out = "";
        for (var i = 0; i < s.length(); i++) {
            out = out + s.substring(i, i + 1);
            var rem = s.length() - i - 1;
            if (rem > 0 && rem % 3 == 0) {
                out = out + ",";
            }
        }
        return out;
    }

    //! Weather condition enum -> bundled line icon (see Glyphs.mc),
    //! null when there is nothing sensible to show.
    function conditionIcon(cond) {
        if (cond == Weather.CONDITION_CLEAR) { return Glyphs.SUN; }
        if (cond == Weather.CONDITION_PARTLY_CLOUDY) { return Glyphs.PARTLY; }
        if (cond == Weather.CONDITION_MOSTLY_CLOUDY) { return Glyphs.CLOUD; }
        if (cond == Weather.CONDITION_LIGHT_RAIN) { return Glyphs.RAIN; }
        if (cond == Weather.CONDITION_RAIN) { return Glyphs.RAIN; }
        if (cond == Weather.CONDITION_FREEZING_RAIN) { return Glyphs.RAIN; }
        if (cond == Weather.CONDITION_HAIL) { return Glyphs.RAIN; }
        if (cond == Weather.CONDITION_LIGHT_SNOW) { return Glyphs.SNOW; }
        if (cond == Weather.CONDITION_SNOW) { return Glyphs.SNOW; }
        if (cond == Weather.CONDITION_HEAVY_SNOW) { return Glyphs.SNOW; }
        if (cond == Weather.CONDITION_WINTRY_MIX) { return Glyphs.SNOW; }
        if (cond == Weather.CONDITION_THUNDERSTORMS) { return Glyphs.STORM; }
        if (cond == Weather.CONDITION_HURRICANE) { return Glyphs.STORM; }
        if (cond == Weather.CONDITION_TORNADO) { return Glyphs.STORM; }
        if (cond == Weather.CONDITION_WINDY) { return Glyphs.WIND; }
        if (cond == Weather.CONDITION_FOG) { return Glyphs.CLOUD; }
        if (cond == Weather.CONDITION_HAZY) { return Glyphs.CLOUD; }
        return null;
    }
}
