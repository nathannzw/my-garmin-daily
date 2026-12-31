//! Noir — a dark, "quiet luxury" digital watch face for the Forerunner 570.
//!
//! Layout (390x390, centre 195,195, keep text inside ~r172):
//!   - top:       date + day of week, small gold dash underneath
//!   - dial:      minute ticks (gold every 5 min) + step-goal progress ring
//!   - centre:    12-hour Cinzel time
//!   - sub-centre: seconds + AM/PM, then "8,240 / 10,000" steps
//!   - bottom:    HR (+zone dot) · weather icon + °C · battery %
//!   - AOD:       dimmed time + date only (no ticks/ring/icons/sensors)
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

    // day_of_week is 1=Sun..7=Sat, month is 1..12
    var dowNames = ["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"];
    var monNames = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN",
                    "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"];

    function initialize() {
        WatchFace.initialize();
    }

    function onLayout(dc as Dc) as Void {
        cx = dc.getWidth() / 2;   // 195
        cy = dc.getHeight() / 2;  // 195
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
        // 1) Date + day of week, top centre, with a small gold dash below
        dc.setColor(Theme.SECONDARY, Graphics.COLOR_TRANSPARENT);
        dc.drawText(cx, 58, Theme.FONT_DATE, dateText(info),
                    Graphics.TEXT_JUSTIFY_CENTER | Graphics.TEXT_JUSTIFY_VCENTER);
        dc.setColor(Theme.ACCENT, Graphics.COLOR_TRANSPARENT);
        dc.fillRectangle(cx - 14, 82, 28, 2);

        // 2) Dial detail: minute ticks + step-goal ring
        drawTicks(dc);
        drawStepRing(dc, data);

        // 3) Main time, 12-hour
        var timeText = twelveHour(info.hour).format("%d")
                       + ":" + info.min.format("%02d");
        dc.setColor(Theme.PRIMARY, Graphics.COLOR_TRANSPARENT);
        dc.drawText(cx, 154, Theme.FONT_TIME, timeText,
                    Graphics.TEXT_JUSTIFY_CENTER | Graphics.TEXT_JUSTIFY_VCENTER);

        // 4) Seconds + AM/PM, then the steps line
        drawSeconds(dc, info);
        drawSteps(dc, data);

        // 5) Bottom row: HR · weather · battery
        drawHr(dc, data);
        drawWeather(dc, data);
        drawBattery(dc, data);
    }

    // ------------------------------------------------------------ dial ticks
    // 60 fine ticks; gold and longer every 5 minutes -- subtle watch-maker
    // detail that also anchors the progress ring visually.
    function drawTicks(dc as Dc) as Void {
        dc.setPenWidth(1);
        for (var i = 0; i < 60; i++) {
            var a = 90.0 - i * 6.0;
            var rad = a * Math.PI / 180.0;
            var cosA = Math.cos(rad);
            var sinA = Math.sin(rad);
            var r1 = 172.0;
            var r2 = 176.0;
            if (i % 5 == 0) {
                r1 = 166.0;
                r2 = 178.0;
                dc.setColor(Theme.ACCENT, Graphics.COLOR_TRANSPARENT);
            } else {
                dc.setColor(Theme.TICK, Graphics.COLOR_TRANSPARENT);
            }
            dc.drawLine(cx + (cosA * r1).toNumber(), cy - (sinA * r1).toNumber(),
                        cx + (cosA * r2).toNumber(), cy - (sinA * r2).toNumber());
        }
        dc.setPenWidth(1);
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

    // ------------------------------------------------------- seconds + AM/PM
    // Group centred as one unit so odd digit counts don't wander.
    function drawSeconds(dc as Dc, info) {
        var secText = info.sec.format("%02d");
        var ampmText = (info.hour as Number) < 12 ? "AM" : "PM";
        var secW = dc.getTextWidthInPixels(secText, Theme.FONT_SMALL);
        var divW = dc.getTextWidthInPixels(ampmText, Theme.FONT_SMALL);
        var gap = 8;
        var startX = cx - (secW + gap + divW) / 2;

        dc.setColor(Theme.SECONDARY, Graphics.COLOR_TRANSPARENT);
        dc.drawText(startX, 236, Theme.FONT_SMALL, secText,
                    Graphics.TEXT_JUSTIFY_LEFT | Graphics.TEXT_JUSTIFY_VCENTER);
        dc.setColor(Theme.ACCENT, Graphics.COLOR_TRANSPARENT);
        dc.drawText(startX + secW + gap, 236, Theme.FONT_SMALL, ampmText,
                    Graphics.TEXT_JUSTIFY_LEFT | Graphics.TEXT_JUSTIFY_VCENTER);
    }

    // ------------------------------------------------------------ steps line
    // "8,240 / 10,000" -- count (primary), gold slash, goal (secondary).
    function drawSteps(dc as Dc, data) {
        var steps = data[:steps];
        var goal  = data[:stepGoal];
        if (steps == null || goal == null || steps <= 0 || goal <= 0) {
            return;
        }
        var stepsStr = comma(steps as Number);
        var goalStr  = comma(goal as Number);

        dc.setColor(Theme.PRIMARY, Graphics.COLOR_TRANSPARENT);
        dc.drawText(cx - 10, 266, Theme.FONT_SMALL, stepsStr,
                    Graphics.TEXT_JUSTIFY_RIGHT | Graphics.TEXT_JUSTIFY_VCENTER);
        dc.setColor(Theme.ACCENT, Graphics.COLOR_TRANSPARENT);
        dc.drawText(cx, 266, Theme.FONT_SMALL, "/",
                    Graphics.TEXT_JUSTIFY_CENTER | Graphics.TEXT_JUSTIFY_VCENTER);
        dc.setColor(Theme.SECONDARY, Graphics.COLOR_TRANSPARENT);
        dc.drawText(cx + 10, 266, Theme.FONT_SMALL, goalStr,
                    Graphics.TEXT_JUSTIFY_LEFT | Graphics.TEXT_JUSTIFY_VCENTER);
    }

    // ------------------------------------------------------------ bottom row
    function drawHr(dc as Dc, data) {
        var hr = data[:hr];
        var hrText = hr != null ? (hr as Number).format("%d") : "--";

        dc.setColor(Theme.PRIMARY, Graphics.COLOR_TRANSPARENT);
        dc.drawText(108, 302, Theme.FONT_DATE, hrText,
                    Graphics.TEXT_JUSTIFY_CENTER | Graphics.TEXT_JUSTIFY_VCENTER);

        dc.setColor(Theme.SECONDARY, Graphics.COLOR_TRANSPARENT);
        dc.drawText(108, 326, Theme.FONT_SMALL, "HR",
                    Graphics.TEXT_JUSTIFY_CENTER | Graphics.TEXT_JUSTIFY_VCENTER);

        // gold dash under the label while a zone is known (echoes the
        // date dash -- deliberately not a dot, which reads as "°")
        var zone = data[:hrZone];
        if (zone != null && zone > 0) {
            dc.setColor(Theme.ACCENT, Graphics.COLOR_TRANSPARENT);
            dc.fillRectangle(108 - 7, 340, 14, 2);
        }
    }

    // Weather: a thin-line condition icon (sun/cloud/rain/...) in gold next
    // to the temperature. Falls back to a bare "--°" when unavailable.
    function drawWeather(dc as Dc, data) {
        var temp = data[:tempC];
        var icon = conditionIcon(data[:condition]);
        var tempText = temp != null
                       ? (temp as Number).format("%d") + "\u00B0" : "--\u00B0";
        var tempW = dc.getTextWidthInPixels(tempText, Theme.FONT_DATE);
        var iconW = 0;
        var gap = 6;
        if (icon != null) {
            iconW = dc.getTextWidthInPixels(icon, Theme.FONT_WEATHER);
        }
        var startX = cx - (iconW + (iconW > 0 ? gap : 0) + tempW) / 2;

        if (icon != null) {
            dc.setColor(Theme.ACCENT, Graphics.COLOR_TRANSPARENT);
            dc.drawText(startX, 302, Theme.FONT_WEATHER, icon,
                        Graphics.TEXT_JUSTIFY_LEFT | Graphics.TEXT_JUSTIFY_VCENTER);
            startX = startX + iconW + gap;
        }
        dc.setColor(Theme.PRIMARY, Graphics.COLOR_TRANSPARENT);
        dc.drawText(startX, 302, Theme.FONT_DATE, tempText,
                    Graphics.TEXT_JUSTIFY_LEFT | Graphics.TEXT_JUSTIFY_VCENTER);
    }

    function drawBattery(dc as Dc, data) {
        var batt = data[:battery];
        var battText = batt != null
                       ? (batt as Number).format("%d") + "%" : "--";

        dc.setColor(Theme.PRIMARY, Graphics.COLOR_TRANSPARENT);
        dc.drawText(282, 302, Theme.FONT_DATE, battText,
                    Graphics.TEXT_JUSTIFY_CENTER | Graphics.TEXT_JUSTIFY_VCENTER);
        dc.setColor(Theme.SECONDARY, Graphics.COLOR_TRANSPARENT);
        // nudge the label under the digit group (not the "%" glyph)
        dc.drawText(288, 326, Theme.FONT_SMALL, "BATT",
                    Graphics.TEXT_JUSTIFY_CENTER | Graphics.TEXT_JUSTIFY_VCENTER);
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

    //! Weather condition enum -> bundled thin-line icon (see WeatherIcons.mc),
    //! null when there is nothing sensible to show.
    function conditionIcon(cond) {
        if (cond == Weather.CONDITION_CLEAR) { return WeatherIcons.SUN; }
        if (cond == Weather.CONDITION_PARTLY_CLOUDY) { return WeatherIcons.PARTLY; }
        if (cond == Weather.CONDITION_MOSTLY_CLOUDY) { return WeatherIcons.CLOUD; }
        if (cond == Weather.CONDITION_LIGHT_RAIN) { return WeatherIcons.RAIN; }
        if (cond == Weather.CONDITION_RAIN) { return WeatherIcons.RAIN; }
        if (cond == Weather.CONDITION_FREEZING_RAIN) { return WeatherIcons.RAIN; }
        if (cond == Weather.CONDITION_HAIL) { return WeatherIcons.RAIN; }
        if (cond == Weather.CONDITION_LIGHT_SNOW) { return WeatherIcons.SNOW; }
        if (cond == Weather.CONDITION_SNOW) { return WeatherIcons.SNOW; }
        if (cond == Weather.CONDITION_HEAVY_SNOW) { return WeatherIcons.SNOW; }
        if (cond == Weather.CONDITION_WINTRY_MIX) { return WeatherIcons.SNOW; }
        if (cond == Weather.CONDITION_THUNDERSTORMS) { return WeatherIcons.STORM; }
        if (cond == Weather.CONDITION_HURRICANE) { return WeatherIcons.STORM; }
        if (cond == Weather.CONDITION_TORNADO) { return WeatherIcons.STORM; }
        if (cond == Weather.CONDITION_WINDY) { return WeatherIcons.WIND; }
        if (cond == Weather.CONDITION_FOG) { return WeatherIcons.CLOUD; }
        if (cond == Weather.CONDITION_HAZY) { return WeatherIcons.CLOUD; }
        return null;
    }
}
