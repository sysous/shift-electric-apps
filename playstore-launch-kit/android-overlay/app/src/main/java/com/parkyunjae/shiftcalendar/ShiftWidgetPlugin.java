package com.parkyunjae.shiftcalendar;

import android.content.Context;

import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;

/**
 * 웹앱 → 네이티브 다리.
 * 웹앱이 근무표 요약(JSON 문자열)을 payload 로 넘기면 SharedPreferences 에 저장하고
 * 홈 화면 위젯을 바로 다시 그린다.
 *
 *   (JS) window.Capacitor.nativePromise('ShiftWidget', 'sync', { payload: '...' })
 */
@CapacitorPlugin(name = "ShiftWidget")
public class ShiftWidgetPlugin extends Plugin {

    @PluginMethod
    public void sync(PluginCall call) {
        String payload = call.getString("payload", "");
        ShiftPlan.save(getContext(), payload);
        refreshWidgets();
        call.resolve(new JSObject().put("saved", true));
    }

    @PluginMethod
    public void clear(PluginCall call) {
        ShiftPlan.save(getContext(), "");
        refreshWidgets();
        call.resolve(new JSObject().put("cleared", true));
    }

    /** 웹앱이 "위젯 다리가 살아 있는지" 확인할 때 쓴다. */
    @PluginMethod
    public void ping(PluginCall call) {
        call.resolve(new JSObject().put("native", true));
    }

    private void refreshWidgets() {
        final Context context = getContext();
        if (context == null) return;
        if (getActivity() != null) {
            getActivity().runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    ShiftWidgetUi.updateAll(context);
                }
            });
        } else {
            ShiftWidgetUi.updateAll(context);
        }
    }
}
