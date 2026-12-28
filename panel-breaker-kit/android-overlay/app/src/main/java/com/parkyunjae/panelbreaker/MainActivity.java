package com.parkyunjae.panelbreaker;

import android.os.Bundle;

import com.getcapacitor.BridgeActivity;

/**
 * Capacitor 기본 MainActivity 에 공유·백업 플러그인(PanelBreakerBridge)을 등록한다.
 * (registerPlugin 은 super.onCreate 전에 불러야 한다 — Capacitor 6 기준)
 */
public class MainActivity extends BridgeActivity {

    @Override
    public void onCreate(Bundle savedInstanceState) {
        registerPlugin(PanelBreakerBridgePlugin.class);
        super.onCreate(savedInstanceState);
    }
}
