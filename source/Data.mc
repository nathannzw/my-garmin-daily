import Toybox.Lang;
import Toybox.System;
import Toybox.ActivityMonitor;
import Toybox.UserProfile;
import Toybox.Weather;
import Toybox.Math;
import Toybox.Time;

//! Throttled sensor bundle. Refresh is called once per second from the view,
//! but the actual device reads happen at most every REFRESH_SEC seconds so we
//! don't hammer sensors; only the clock is fresh every second.
module Data {

    var cache = {
        :lastRefresh => 0,
        :hr          => null,   // Number or null
        :hrZone      => 0,      // 0..5 (0 = unknown)
        :steps       => null,   // Number or null
        :stepGoal    => null,   // Number or null
        :battery     => null,   // Number (percent) or null
        :tempC       => null,   // Number (Celsius) or null
        :condition   => null    // weather condition enum or null
    };

    const REFRESH_SEC = 5;

    function refresh() {
        var nowSec = Time.now().value();
        if (nowSec - cache[:lastRefresh] < REFRESH_SEC) {
            return cache; // not due yet
        }
        cache[:lastRefresh] = nowSec;

        // Steps, goal and current heart rate (one activity info read).
        var info = ActivityMonitor.getInfo();
        if (info != null) {
            cache[:steps]    = info.steps;
            cache[:stepGoal] = info.stepGoal;

            var hr = info.currentHeartRate;
            if (hr != null) {
                cache[:hr]     = hr;
                cache[:hrZone] = hrToZone(hr);
            } else {
                cache[:hr]     = null;
                cache[:hrZone] = 0;
            }
        } else {
            cache[:steps]    = null;
            cache[:stepGoal] = null;
            cache[:hr]       = null;
            cache[:hrZone]   = 0;
        }

        // Battery percent.
        var stats = System.getSystemStats();
        if (stats != null && stats.battery != null) {
            cache[:battery] = Math.round(stats.battery);
        } else {
            cache[:battery] = null;
        }

        // Weather from the paired phone (Celsius; no API key or permission).
        var cond = Weather.getCurrentConditions();
        if (cond != null && cond.temperature != null) {
            cache[:tempC]     = Math.round(cond.temperature);
            cache[:condition] = cond.condition;
        } else {
            cache[:tempC]     = null;
            cache[:condition] = null;
        }

        return cache;
    }

    //! Map current HR against the generic sport zones (5 upper bounds) to 1..5;
    //! 0 when zones or a reading are unavailable.
    function hrToZone(hr) {
        var zones = UserProfile.getHeartRateZones(
            UserProfile.HR_ZONE_SPORT_GENERIC);
        if (zones == null || zones.size() < 5) {
            return 0;
        }
        for (var i = 0; i < zones.size(); i++) {
            if (hr <= zones[i]) {
                return i + 1;
            }
        }
        return zones.size();
    }
}
