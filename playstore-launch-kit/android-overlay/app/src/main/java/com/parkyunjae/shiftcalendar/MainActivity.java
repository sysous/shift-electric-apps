package com.parkyunjae.shiftcalendar;

import android.os.Bundle;
import android.webkit.WebView;

import com.getcapacitor.BridgeActivity;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;

/**
 * Capacitor 기본 MainActivity 에 위젯·사진인식 플러그인만 등록한다.
 * (registerPlugin 은 super.onCreate 전에 불러야 한다 — Capacitor 6 기준)
 *
 * 앱이 앞으로 나올 때마다 assets/widget-sync.js 를 웹뷰에 넣어 한 번 실행한다.
 * 서비스 워커 캐시 때문에 예전 index.html 이 떠도 위젯 값은 채워지게 하는 안전망이다.
 */
public class MainActivity extends BridgeActivity {

    private String syncScript = "";

    @Override
    public void onCreate(Bundle savedInstanceState) {
        registerPlugin(ShiftWidgetPlugin.class);
        // v1.4.0 — 근무표 사진 읽기(ML Kit 한국어, 오프라인)
        registerPlugin(ShiftOcrPlugin.class);
        // v1.5.0 — 달력 캡쳐 PNG·요약 글 공유 (FileProvider + ACTION_SEND → 카카오톡 등)
        registerPlugin(ShiftSharePlugin.class);
        super.onCreate(savedInstanceState);
        syncScript = readAsset("widget-sync.js");
    }

    @Override
    public void onResume() {
        super.onResume();
        final WebView webView = getBridge() != null ? getBridge().getWebView() : null;
        if (webView == null || syncScript.length() == 0) return;
        webView.postDelayed(new Runnable() {
            @Override
            public void run() {
                try {
                    webView.evaluateJavascript(syncScript, null);
                } catch (Throwable ignored) {
                }
            }
        }, 1200);
    }

    private String readAsset(String name) {
        InputStream in = null;
        try {
            in = getAssets().open(name);
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            byte[] buf = new byte[4096];
            int n;
            while ((n = in.read(buf)) > 0) out.write(buf, 0, n);
            return new String(out.toByteArray(), "UTF-8");
        } catch (Exception e) {
            return "";
        } finally {
            if (in != null) {
                try {
                    in.close();
                } catch (Exception ignored) {
                }
            }
        }
    }
}
