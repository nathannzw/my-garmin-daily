import Toybox.Application;
import Toybox.WatchUi;

//! Entry point for the Noir watch face.
class WatchFaceApp extends Application.AppBase {

    function initialize() {
        AppBase.initialize();
    }

    //! Called when the app starts; this face keeps no persistent state.
    function onStart(state as Dictionary?) as Void {
    }

    //! Called when the app stops; nothing to persist.
    function onStop(state as Dictionary?) as Void {
    }

    //! Return the initial (and only) view of the watch face.
    function getInitialView() {
        return [ new WatchFaceView() ];
    }
}
