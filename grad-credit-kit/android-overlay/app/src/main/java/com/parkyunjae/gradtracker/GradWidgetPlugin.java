package com.parkyunjae.gradtracker;

import android.content.Context;

import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;

/**
 * 웹앱 → 네이티브 다리.
 *
 * 웹앱이 성적 요약(JSON 문자열)을 payload 로 넘기면 SharedPreferences("grad_widget") 에 저장하고
 * 홈 화면 위젯 3종을 바로 다시 그린다.
 *
 *   (JS) window.Capacitor.Plugins.GradWidget.sync({ payload: '...' })
 */
@CapacitorPlugin(name = "GradWidget")
public class GradWidgetPlugin extends Plugin {

    @PluginMethod
    public void sync(PluginCall call) {
        String payload = call.getString("payload", "");
        GradSnapshot.save(getContext(), payload);
        refreshWidgets();
        call.resolve(new JSObject().put("saved", true));
    }

    @PluginMethod
    public void clear(PluginCall call) {
        GradSnapshot.save(getContext(), "");
        refreshWidgets();
        call.resolve(new JSObject().put("cleared", true));
    }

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
                    try {
                        GradWidgetUi.updateAll(context);
                    } catch (Throwable ignored) {
                        // 위젯 갱신 실패가 웹뷰(앱 화면)를 죽이지 않게 한다
                    }
                }
            });
        } else {
            try {
                GradWidgetUi.updateAll(context);
            } catch (Throwable ignored) {
            }
        }
    }
}
