//! Noir — a contemporary, "quiet luxury" digital watch face for the
//! Forerunner 570. Dark face, champagne-gold accents, generous negative
//! space: office-appropriate, gym-appropriate.
//!
//! All positions scale with the display (s = screen / 390), so the layout
//! holds on both the 390x390 and 454x454 panels; font sizes are fixed.
//!   - top:        date + day of week, small uppercase sans
//!   - centre:     12-hour DM Sans time (112 px); seconds sit alongside
//!                 it on the baseline, small and muted
//!   - sub-centre: footprint icon + step count -- the ring shows progress
//!   - bottom:     heart + HR · weather icon + degC · battery icon + level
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
    var cx = 0;              // centre x
    var cy = 0;              // centre y
    var screen = 390;        // min(bounding width, height)
    var s = 1.0;             // layout scale factor (screen / 390)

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
        s = screen / 390.0;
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
        // 1) Date + day of week, small uppercase sans at the top
        dc.setColor(Theme.SECONDARY, Graphics.COLOR_TRANSPARENT);
        dc.drawText(cx, 64 * s, Theme.FONT_DATE, dateText(info),
                    Graphics.TEXT_JUSTIFY_CENTER | Graphics.TEXT_JUSTIFY_VCENTER);

        // 2) Thin champagne-gold step-progress ring
        drawStepRing(dc, data);

        // 3) Time block: big HH:MM with muted seconds on its baseline
        drawTime(dc, info);

        // 4) Footprint icon + step count (the ring carries the progress)
        drawSteps(dc, data);

        // 5) Bottom row: heart + HR · weather + degC · battery + level
        drawBottomRow(dc, data);
    }

    // ------------------------------------------------------------- time block
    function drawTime(dc as Dc, info) {
        var timeY = 150 * s;
        var timeText = twelveHour(info.hour).format("%d")
                       + ":" + info.min.format("%02d");
        var timeW = dc.getTextWidthInPixels(timeText, Theme.FONT_TIME);

        dc.setColor(Theme.PRIMARY, Graphics.COLOR_TRANSPARENT);
        dc.drawText(cx, timeY, Theme.FONT_TIME, timeText,
                    Graphics.TEXT_JUSTIFY_CENTER | Graphics.TEXT_JUSTIFY_VCENTER);

        // Seconds: smaller, muted, sitting on the time baseline just right
        // of the minutes. The 33px offset aligns the two baselines.
        dc.setColor(Theme.SECONDARY, Graphics.COLOR_TRANSPARENT);
        dc.drawText(cx + timeW / 2 + 6 * s, timeY + 33, Theme.FONT_SMALL,
                    info.sec.format("%02d"),
                    Graphics.TEXT_JUSTIFY_LEFT | Graphics.TEXT_JUSTIFY_VCENTER);
    }

    // ------------------------------------------------------------ step ring
    function drawStepRing(dc as Dc, data) {
        var r = 184 * s;
        dc.setPenWidth(2);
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
            // 0deg = 3 o'clock; start at 90deg (12 o'clock) and sweep
            // clockwise so the ring fills like a clock.
            dc.drawArc(cx, cy, r, Graphics.ARC_CLOCKWISE, 90, 90 - sweep);
        }
        dc.setPenWidth(1);
    }

    // ------------------------------------------------ footprint + step count
    function drawSteps(dc as Dc, data) {
        var steps = data[:steps];
        var goal  = data[:stepGoal];
        if (steps == null || goal == null || steps <= 0 || goal <= 0) {
            return;
        }

        var y = 252 * s;
        var stepsStr = comma(steps as Number);
        var iconW = dc.getTextWidthInPixels(Glyphs.STEPS, Theme.FONT_ICON);
        var gap = 5 * s;
        var valueW = dc.getTextWidthInPixels(stepsStr, Theme.FONT_DATE);
        var startX = cx - (iconW + gap + valueW) / 2;

        dc.setColor(Theme.ACCENT, Graphics.COLOR_TRANSPARENT);
        dc.drawText(startX, y - 2, Theme.FONT_ICON, Glyphs.STEPS,
                    Graphics.TEXT_JUSTIFY_LEFT | Graphics.TEXT_JUSTIFY_VCENTER);
        dc.setColor(Theme.PRIMARY, Graphics.COLOR_TRANSPARENT);
        dc.drawText(startX + iconW + gap, y, Theme.FONT_DATE, stepsStr,
                    Graphics.TEXT_JUSTIFY_LEFT | Graphics.TEXT_JUSTIFY_VCENTER);
    }

    // ------------------------------------------------------------ bottom row
    // Three icon+value clusters, evenly spaced and centred as one group.
    function drawBottomRow(dc as Dc, data) {
        var hr = data[:hr];
        var hrText = hr != null ? (hr as Number).format("%d") : "--";
        var temp = data[:tempC];
        var tempText = temp != null
                       ? (temp as Number).format("%d") + "\u00B0" : "--\u00B0";
        var batt = data[:battery];
        var battText = batt != null ? (batt as Number).format("%d") : "--";

        var iconW = 28;  // IconFont advance
        var gapToValue = 8 * s;
        var gapCluster = 14 * s;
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

        // optical centering: the wider sun/degC cluster skews the row's
        // perceived axis, so shift the row right and the centre a touch more
        x1 = x1 + 6 * s;
        x2 = x2 + 8 * s;
        x3 = x3 + 6 * s;

        drawIconValue(dc, x1, Glyphs.HEART, hrText);
        drawIconValue(dc, x2, conditionIcon(data[:condition]), tempText);
        drawIconValue(dc, x3, Glyphs.BATTERY, battText);
    }

    //! One icon+value cluster centred horizontally on x; the value sits at y,
    //! the gold icon 2px higher so its optical centre lines up.
    function drawIconValue(dc as Dc, x as Number, icon, value) {
        var y = 314 * s;
        var valueW = dc.getTextWidthInPixels(value, Theme.FONT_DATE);
        var iconW = 0;
        var gap = 8 * s;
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
        dc.drawText(cx, cy - 14 * s, Theme.FONT_TIME, timeText,
                    Graphics.TEXT_JUSTIFY_CENTER | Graphics.TEXT_JUSTIFY_VCENTER);
        dc.drawText(cx, cy + 70 * s, Theme.FONT_DATE, dateText(info),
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
