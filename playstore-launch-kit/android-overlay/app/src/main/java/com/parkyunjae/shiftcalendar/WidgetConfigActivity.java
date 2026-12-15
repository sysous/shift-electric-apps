package com.parkyunjae.shiftcalendar;

import android.app.Activity;
import android.content.Intent;
import android.os.Bundle;
import android.view.View;
import android.widget.Button;
import android.widget.RadioButton;
import android.widget.Switch;
import android.widget.Toast;

/**
 * 위젯 설정 화면 (v1.3.0).
 *
 * 홈 화면 위젯의 ⚙ 를 누르면 이 화면이 열린다. 여기서 고른 값은 모든 위젯에 함께 적용된다
 * (위젯마다 따로 두면 12개를 하나하나 맞춰야 해서 오히려 불편하다).
 *
 * 저장하면 ShiftWidgetUi.updateAll() 로 홈 화면 위젯 12종을 곧바로 다시 그린다.
 */
public class WidgetConfigActivity extends Activity {

    private RadioButton bg100;
    private RadioButton bg85;
    private RadioButton bg65;
    private RadioButton bg0;
    private RadioButton light;
    private RadioButton dark;
    private Switch holiday;
    private Switch memo;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        try {
            setContentView(R.layout.activity_widget_config);
        } catch (Throwable t) {
            finish();
            return;
        }

        bg100 = (RadioButton) findViewById(R.id.cfg_bg_100);
        bg85 = (RadioButton) findViewById(R.id.cfg_bg_85);
        bg65 = (RadioButton) findViewById(R.id.cfg_bg_65);
        bg0 = (RadioButton) findViewById(R.id.cfg_bg_0);
        light = (RadioButton) findViewById(R.id.cfg_theme_light);
        dark = (RadioButton) findViewById(R.id.cfg_theme_dark);
        holiday = (Switch) findViewById(R.id.cfg_holiday);
        memo = (Switch) findViewById(R.id.cfg_memo);

        loadCurrent();

        Button save = (Button) findViewById(R.id.cfg_save);
        if (save != null) {
            save.setOnClickListener(new View.OnClickListener() {
                @Override
                public void onClick(View v) {
                    applyAndClose();
                }
            });
        }

        Button openApp = (Button) findViewById(R.id.cfg_open_app);
        if (openApp != null) {
            openApp.setOnClickListener(new View.OnClickListener() {
                @Override
                public void onClick(View v) {
                    /* 근무 패턴·색상은 앱에서 바꾼다 — 저장하지 않은 값은 그대로 두고 앱만 연다 */
                    try {
                        Intent i = new Intent(WidgetConfigActivity.this, MainActivity.class);
                        i.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP);
                        startActivity(i);
                    } catch (Throwable ignored) {
                    }
                }
            });
        }
    }

    private void loadCurrent() {
        int alpha = WidgetPrefs.bgAlpha(this);
        if (alpha == WidgetPrefs.ALPHA_NONE) {
            if (bg0 != null) bg0.setChecked(true);
        } else if (alpha == WidgetPrefs.ALPHA_HALF) {
            if (bg65 != null) bg65.setChecked(true);
        } else if (alpha == WidgetPrefs.ALPHA_SOFT) {
            if (bg85 != null) bg85.setChecked(true);
        } else {
            if (bg100 != null) bg100.setChecked(true);
        }
        if (WidgetPrefs.dark(this)) {
            if (dark != null) dark.setChecked(true);
        } else {
            if (light != null) light.setChecked(true);
        }
        if (holiday != null) holiday.setChecked(WidgetPrefs.showHoliday(this));
        if (memo != null) memo.setChecked(WidgetPrefs.showMemo(this));
    }

    private int pickedAlpha() {
        if (bg0 != null && bg0.isChecked()) return WidgetPrefs.ALPHA_NONE;
        if (bg65 != null && bg65.isChecked()) return WidgetPrefs.ALPHA_HALF;
        if (bg85 != null && bg85.isChecked()) return WidgetPrefs.ALPHA_SOFT;
        return WidgetPrefs.ALPHA_SOLID;
    }

    private void applyAndClose() {
        boolean isDark = dark != null && dark.isChecked();
        boolean showHoliday = holiday == null || holiday.isChecked();
        boolean showMemo = memo == null || memo.isChecked();
        WidgetPrefs.save(this, pickedAlpha(), isDark, showHoliday, showMemo);
        try {
            ShiftWidgetUi.updateAll(this);
        } catch (Throwable ignored) {
            /* 갱신이 실패해도 설정은 저장됐다 — 다음 갱신(자정·앱 실행)에 반영된다 */
        }
        try {
            Toast.makeText(this, getString(R.string.cfg_saved), Toast.LENGTH_SHORT).show();
        } catch (Throwable ignored) {
        }
        finish();
    }
}
