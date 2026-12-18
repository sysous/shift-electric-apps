package com.parkyunjae.gradtracker;

import android.os.Bundle;
import android.webkit.WebView;

import com.getcapacitor.BridgeActivity;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;

/**
 * Capacitor 기본 MainActivity 에 위젯 플러그인을 등록한다.
 * (registerPlugin 은 super.onCreate 전에 불러야 한다 — Capacitor 6 기준)
 *
 * 앱이 앞으로 나올 때마다 assets/widget-sync.js 를 웹뷰에 넣어 한 번 실행한다.
 * 서비스 워커 캐시 때문에 예전 index.html 이 떠도 위젯 값은 최신 localStorage 로 채워지게 하는 안전망이다.
 */
public class MainActivity extends BridgeActivity {

    private String syncScript = "";

    @Override
    public void onCreate(Bundle savedInstanceState) {
        registerPlugin(GradWidgetPlugin.class);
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
