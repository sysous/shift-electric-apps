package com.parkyunjae.churchdiary;

import android.content.Intent;
import android.os.Bundle;
import android.webkit.WebView;

import com.getcapacitor.BridgeActivity;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;

/**
 * Capacitor 기본 MainActivity 에 위젯·공유 플러그인(ChurchDiaryBridge)을 등록한다.
 * (registerPlugin 은 super.onCreate 전에 불러야 한다 — Capacitor 6 기준)
 *
 * 앱이 앞으로 나올 때마다 assets/widget-sync.js 를 웹뷰에 넣어 한 번 실행한다.
 * 서비스 워커 캐시 때문에 예전 index.html 이 떠도 위젯 값은 최신 localStorage 로 채워지게 하는 안전망이다.
 *
 * 위젯을 누르면 Intent extra(widget_screen = today/todo/qt/read)로 앱이 열리고,
 * 웹앱의 window.__churchDiaryOpenTab(tab) 을 불러 그 화면으로 바로 이동한다.
 */
public class MainActivity extends BridgeActivity {

    static final String EXTRA_SCREEN = "widget_screen";

    private String syncScript = "";
    private String pendingScreen = null;

    @Override
    public void onCreate(Bundle savedInstanceState) {
        registerPlugin(ChurchDiaryBridgePlugin.class);
        super.onCreate(savedInstanceState);
        syncScript = readAsset("widget-sync.js");
        captureScreen(getIntent());
    }

    @Override
    public void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        captureScreen(intent);
    }

    private void captureScreen(Intent intent) {
        try {
            if (intent != null && intent.hasExtra(EXTRA_SCREEN)) {
                pendingScreen = intent.getStringExtra(EXTRA_SCREEN);
                intent.removeExtra(EXTRA_SCREEN);
            }
        } catch (Throwable ignored) {
        }
    }

    @Override
    public void onResume() {
        super.onResume();
        final WebView webView = getBridge() != null ? getBridge().getWebView() : null;
        if (webView == null) return;
        final String script = buildInject();
        if (script.length() == 0) return;
        webView.postDelayed(new Runnable() {
            @Override
            public void run() {
                try {
                    webView.evaluateJavascript(script, null);
                } catch (Throwable ignored) {
                }
            }
        }, 1200);
    }

    private String buildInject() {
        String screen = pendingScreen;
        pendingScreen = null;
        StringBuilder sb = new StringBuilder();
        if (syncScript != null && syncScript.length() > 0) sb.append(syncScript).append(";\n");
        if (screen != null && screen.length() > 0) {
            String safe = screen.replaceAll("[^a-z]", "");
            if (safe.length() > 0) {
                sb.append("(function(){var n=0;var t=setInterval(function(){try{if(window.__churchDiaryOpenTab){window.__churchDiaryOpenTab('")
                  .append(safe)
                  .append("');clearInterval(t);}else if(++n>20){clearInterval(t);}}catch(e){clearInterval(t);}},250);})();");
            }
        }
        return sb.toString();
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
