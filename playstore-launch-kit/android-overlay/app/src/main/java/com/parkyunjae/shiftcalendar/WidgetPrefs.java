package com.parkyunjae.shiftcalendar;

import android.content.Context;
import android.content.SharedPreferences;

/**
 * 위젯 겉모습 설정 (v1.3.0) — 위젯의 ⚙ 아이콘을 누르면 열리는 설정 화면이 저장한다.
 *
 *   · 배경 투명도 : 100%(불투명) / 85%(약간 투명) / 65%(반투명) / 0%(완전 투명)
 *   · 글자 테마   : 라이트(흰 카드) / 다크
 *   · 공휴일 이름 표시 ON/OFF
 *   · 메모 점(•) 표시 ON/OFF
 *   · 글자 크기   : 기본(100%) / 크게(110%) / 더 크게(120%)   ← v1.3.2
 *
 * 값은 근무표와 같은 SharedPreferences(ShiftPlan.PREFS)에 따로 저장한다.
 * 앱이 근무표를 다시 보내도(ShiftWidget.sync) 이 설정은 건드리지 않는다.
 */
final class WidgetPrefs {

    static final String KEY_BG = "w_bg_alpha";
    static final String KEY_THEME = "w_theme";
    static final String KEY_HOLIDAY = "w_show_holiday";
    static final String KEY_MEMO = "w_show_memo";
    /** v1.3.2 — 글자 크기 배율(%). 위젯 레이아웃의 기준 sp 에 곱한다. */
    static final String KEY_TEXT_SCALE = "w_text_scale";

    static final int TEXT_BASE = 100;
    static final int TEXT_LARGE = 110;
    static final int TEXT_XLARGE = 120;

    static final int ALPHA_SOLID = 100;
    static final int ALPHA_SOFT = 85;
    static final int ALPHA_HALF = 65;
    static final int ALPHA_NONE = 0;

    static final String THEME_LIGHT = "light";
    static final String THEME_DARK = "dark";

    private WidgetPrefs() {
    }

    private static SharedPreferences prefs(Context context) {
        return context.getSharedPreferences(ShiftPlan.PREFS, Context.MODE_PRIVATE);
    }

    /* ---------- 읽기 ---------- */

    static int bgAlpha(Context context) {
        int v;
        try {
            v = prefs(context).getInt(KEY_BG, ALPHA_SOLID);
        } catch (Throwable t) {
            return ALPHA_SOLID;
        }
        return normalizeAlpha(v);
    }

    static boolean dark(Context context) {
        try {
            return THEME_DARK.equals(prefs(context).getString(KEY_THEME, THEME_LIGHT));
        } catch (Throwable t) {
            return false;
        }
    }

    static boolean showHoliday(Context context) {
        try {
            return prefs(context).getBoolean(KEY_HOLIDAY, true);
        } catch (Throwable t) {
            return true;
        }
    }

    static boolean showMemo(Context context) {
        try {
            return prefs(context).getBoolean(KEY_MEMO, true);
        } catch (Throwable t) {
            return true;
        }
    }

    /** 글자 크기 배율 (1.0 = 기본). 저장값은 100·110·120 의 % 값이다. */
    static float textScale(Context context) {
        return normalizeTextScale(textScalePercent(context)) / 100f;
    }

    /** 글자 크기 % 값 (100·110·120 중 하나). */
    static int textScalePercent(Context context) {
        int v;
        try {
            v = prefs(context).getInt(KEY_TEXT_SCALE, TEXT_BASE);
        } catch (Throwable t) {
            return TEXT_BASE;
        }
        return normalizeTextScale(v);
    }

    /* ---------- 저장 ---------- */

    static void save(Context context, int alpha, boolean dark, boolean holiday, boolean memo) {
        save(context, alpha, dark, holiday, memo, textScalePercent(context));
    }

    static void save(Context context, int alpha, boolean dark, boolean holiday, boolean memo,
                     int textScalePercent) {
        try {
            prefs(context).edit()
                    .putInt(KEY_BG, normalizeAlpha(alpha))
                    .putString(KEY_THEME, dark ? THEME_DARK : THEME_LIGHT)
                    .putBoolean(KEY_HOLIDAY, holiday)
                    .putBoolean(KEY_MEMO, memo)
                    .putInt(KEY_TEXT_SCALE, normalizeTextScale(textScalePercent))
                    .apply();
        } catch (Throwable ignored) {
        }
    }

    /** 100·110·120 중 가까운 값으로 맞춘다(예전 값·깨진 값 방어). */
    static int normalizeTextScale(int v) {
        if (v >= TEXT_XLARGE - 5) return TEXT_XLARGE;   // 115 이상 → 더 크게
        if (v >= TEXT_LARGE - 5) return TEXT_LARGE;     // 105 이상 → 크게
        return TEXT_BASE;
    }

    /** 100·85·65·0 중 가까운 값으로 맞춘다(예전 값·깨진 값 방어). */
    static int normalizeAlpha(int v) {
        if (v <= 10) return ALPHA_NONE;
        if (v >= 95) return ALPHA_SOLID;
        if (v >= 80) return ALPHA_SOFT;
        if (v >= 55) return ALPHA_HALF;
        return ALPHA_SOLID;
    }

    /* ---------- 화면에 쓸 drawable 고르기 ---------- */

    static int cardDrawable(Context context) {
        boolean d = dark(context);
        int a = bgAlpha(context);
        if (a == ALPHA_NONE) return d ? R.drawable.w_card_dark_0 : R.drawable.w_card_0;
        if (a == ALPHA_HALF) return d ? R.drawable.w_card_dark_65 : R.drawable.w_card_65;
        if (a == ALPHA_SOFT) return d ? R.drawable.w_card_dark_85 : R.drawable.w_card_85;
        return d ? R.drawable.w_card_dark : R.drawable.w_card;
    }

    /** 이전/다음 달 칸 배경 */
    static int cellOutDrawable(Context context) {
        return dark(context) ? R.drawable.w_cell_out_dark : R.drawable.w_cell_out;
    }

    /** 오늘 칸 배경 — 파스텔 파랑 + 파란 테두리 */
    static int cellTodayDrawable(Context context) {
        return dark(context) ? R.drawable.w_cell_today_dark : R.drawable.w_cell_today;
    }
}
