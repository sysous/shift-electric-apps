package com.parkyunjae.shiftcalendar;

import android.content.Context;
import android.content.SharedPreferences;
import android.graphics.Color;

import org.json.JSONObject;

/**
 * 근무 색 — 사용자가 앱에서 고른 주·야·비·휴 색을 위젯에 적용한다(1.2.1).
 *
 * 앱(설정 → 근무 색)이 ShiftWidget.sync 로 보내는 payload 안에 colors 가 들어 있다.
 *
 *   "colors": {
 *     "D": {"bg": "#E9A23B", "fg": "#111827"},   주 — 원 배경 + 원 안 글자색 (v1.5.1 앰버)
 *     "N": {"bg": "#263547", "fg": "#FFFFFF"},   야 — 네이비-슬레이트
 *     "O": {"fg": "#0F766E"},                    비 — 딥 틸 글자색
 *     "H": {"fg": "#64748B"}                     휴 — 슬레이트
 *   }
 *
 * 예전 앱(1.2.0 이하)이나 자산 스크립트(widget-sync.js)는 {"D":"#FFD600", …} 처럼
 * 색 하나만 보낼 수도 있는데, 그때는 여기서 글자색을 계산해 준다.
 *
 * 글자색 규칙(앱과 같음): 밝은 색이면 어두운 글자(#111827), 어두운 색이면 흰 글자.
 * 비·휴'처럼 원 없이 흰 카드 위에 글자만 쓰는 경우에는 너무 밝은 색을 같은 색감으로
 * 조금 어둡게 해서 가독성이 깨지지 않게 한다.
 */
final class ShiftColors {

    static final String KEY = "colors";

    /* 앱 v1.5.1 새 브랜드 톤과 같은 기본값 (딥 틸 / 앰버 / 네이비-슬레이트)
       — 설정에서 아무것도 고르지 않았을 때 위젯이 쓰는 색. 모양·치수는 그대로. */
    static final int DEFAULT_DAY_DISC = 0xFFE9A23B;   // 주 앰버 (#E9A23B)
    static final int DEFAULT_DAY_INK = 0xFF111827;
    static final int DEFAULT_NIGHT_DISC = 0xFF263547; // 야 네이비-슬레이트 (#263547)
    static final int DEFAULT_NIGHT_INK = 0xFFFFFFFF;
    static final int DEFAULT_OFF_INK = 0xFF0F766E;    // 비 딥 틸 (#0F766E)
    static final int DEFAULT_REST_INK = 0xFF64748B;   // 휴 슬레이트 (#64748B)

    private static final int WHITE = 0xFFFFFFFF;

    final int dayDisc;
    final int dayInk;
    final int nightDisc;
    final int nightInk;
    final int offInk;
    final int restInk;

    private ShiftColors(int dayDisc, int dayInk, int nightDisc, int nightInk, int offInk, int restInk) {
        this.dayDisc = dayDisc;
        this.dayInk = dayInk;
        this.nightDisc = nightDisc;
        this.nightInk = nightInk;
        this.offInk = offInk;
        this.restInk = restInk;
    }

    static ShiftColors defaults() {
        return new ShiftColors(DEFAULT_DAY_DISC, DEFAULT_DAY_INK, DEFAULT_NIGHT_DISC,
                DEFAULT_NIGHT_INK, DEFAULT_OFF_INK, DEFAULT_REST_INK);
    }

    /** 위젯이 쓰는 색 — 저장된 값이 없거나 깨졌으면 기본값. */
    static ShiftColors load(Context context) {
        if (context == null) return defaults();
        try {
            SharedPreferences p = context.getSharedPreferences(ShiftPlan.PREFS, Context.MODE_PRIVATE);
            String raw = p.getString(KEY, null);
            if (raw == null || raw.trim().length() == 0) return defaults();
            return parse(raw);
        } catch (Throwable t) {
            return defaults();
        }
    }

    /**
     * 웹앱이 보낸 payload 에서 colors 만 떼어 저장한다.
     * colors 가 없으면(예전 앱) 저장된 값을 그대로 둔다 — 색이 갑자기 기본값으로 돌아가지 않게.
     */
    static boolean save(Context context, String payloadJson) {
        if (context == null || payloadJson == null) return false;
        String colors = null;
        try {
            JSONObject o = new JSONObject(payloadJson);
            JSONObject c = o.optJSONObject("colors");
            if (c != null && c.length() > 0) colors = c.toString();
        } catch (Throwable t) {
            colors = null;
        }
        if (colors == null) return false;
        try {
            SharedPreferences p = context.getSharedPreferences(ShiftPlan.PREFS, Context.MODE_PRIVATE);
            p.edit().putString(KEY, colors).apply();
            return true;
        } catch (Throwable t) {
            return false;
        }
    }

    static ShiftColors parse(String json) {
        int dDisc = DEFAULT_DAY_DISC;
        int dInk = DEFAULT_DAY_INK;
        int nDisc = DEFAULT_NIGHT_DISC;
        int nInk = DEFAULT_NIGHT_INK;
        int oInk = DEFAULT_OFF_INK;
        int hInk = DEFAULT_REST_INK;
        JSONObject o = null;
        try {
            o = new JSONObject(json);
        } catch (Throwable t) {
            o = null;
        }
        if (o != null) {
            /* 주 — 원 배경 + 글자색 */
            JSONObject day = o.optJSONObject("D");
            int dayColor = parseColor(o.opt("D"), 0);
            if (day != null) {
                dDisc = parseColor(day.opt("bg"), DEFAULT_DAY_DISC);
                dInk = parseColor(day.opt("fg"), contrastInk(dDisc));
            } else if (dayColor != 0) {
                dDisc = dayColor;
                dInk = contrastInk(dayColor);
            }
            /* 야 */
            JSONObject night = o.optJSONObject("N");
            int nightColor = parseColor(o.opt("N"), 0);
            if (night != null) {
                nDisc = parseColor(night.opt("bg"), DEFAULT_NIGHT_DISC);
                nInk = parseColor(night.opt("fg"), contrastInk(nDisc));
            } else if (nightColor != 0) {
                nDisc = nightColor;
                nInk = contrastInk(nightColor);
            }
            /* 비 · 휴 — 글자색만 */
            JSONObject off = o.optJSONObject("O");
            int offColor = parseColor(o.opt("O"), 0);
            if (off != null) oInk = parseColor(off.opt("fg"), DEFAULT_OFF_INK);
            else if (offColor != 0) oInk = inkOnLight(offColor);

            JSONObject rest = o.optJSONObject("H");
            int restColor = parseColor(o.opt("H"), 0);
            if (rest != null) hInk = parseColor(rest.opt("fg"), DEFAULT_REST_INK);
            else if (restColor != 0) hInk = inkOnLight(restColor);
        }
        return new ShiftColors(dDisc, dInk, nDisc, nInk, oInk, hInk);
    }

    /* ---------- 근무 코드별 색 ---------- */

    /** 원 배경색. 비·휴는 원이 없으므로 0. */
    int discOf(String code) {
        if (ShiftPlan.DAY.equals(code)) return dayDisc;
        if (ShiftPlan.NIGHT.equals(code)) return nightDisc;
        return 0;
    }

    /** 원 안에 쓰는 글자색(주·야). */
    int inkOnDisc(String code) {
        if (ShiftPlan.NIGHT.equals(code)) return nightInk;
        return dayInk;
    }

    /** 흰 카드 위에 글자로 쓸 때의 색 — 이전 위젯(오늘/이번 주)과 비·휴 뱃지. */
    int inkOnCard(String code) {
        if (ShiftPlan.DAY.equals(code)) return inkOnLight(dayDisc);
        if (ShiftPlan.NIGHT.equals(code)) return inkOnLight(nightDisc);
        if (ShiftPlan.OFF.equals(code)) return offInk;
        if (ShiftPlan.REST.equals(code)) return restInk;
        return 0;
    }

    /* ---------- 색 계산 ---------- */

    /** "#RRGGBB" / "#AARRGGBB" / 이미 색인 값 → int. 실패하면 fallback. */
    static int parseColor(Object value, int fallback) {
        if (value == null) return fallback;
        if (value instanceof Number) return ((Number) value).intValue();
        String s = String.valueOf(value).trim();
        if (s.length() == 0) return fallback;
        try {
            if (s.charAt(0) == '#') {
                if (s.length() == 7) return 0xFF000000 | Integer.parseInt(s.substring(1), 16);
                if (s.length() == 9) return (int) Long.parseLong(s.substring(1), 16);
                if (s.length() == 4) {
                    int r = Integer.parseInt(s.substring(1, 2), 16) * 17;
                    int g = Integer.parseInt(s.substring(2, 3), 16) * 17;
                    int b = Integer.parseInt(s.substring(3, 4), 16) * 17;
                    return 0xFF000000 | (r << 16) | (g << 8) | b;
                }
            }
            return Color.parseColor("#" + s);
        } catch (Throwable t) {
            return fallback;
        }
    }

    /** 배경색에 맞는 글자색 — 밝은 배경엔 #111827, 어두운 배경엔 흰색(최소 4.5:1). */
    static int contrastInk(int bg) {
        int ink = 0xFF111827;
        if (ratio(bg, ink) < ratio(bg, WHITE)) ink = WHITE;
        if (ratio(bg, ink) >= 4.5) return ink;
        if (ratio(bg, 0xFF000000) > ratio(bg, ink)) return 0xFF000000;
        return ink;
    }

    /** 흰 바탕 위 글씨용 — 너무 밝으면 같은 색감으로 조금씩 어둡게 해 3.2:1 을 넘긴다. */
    static int inkOnLight(int color) {
        int c = color | 0xFF000000;
        if (ratio(c, WHITE) >= 3.2) return c;
        for (int i = 0; i < 24; i++) {
            c = mix(c, 0xFF000000, 0.14f);
            if (ratio(c, WHITE) >= 3.2) break;
        }
        return c;
    }

    /** color 를 toward 쪽으로 amount(0~1) 만큼 섞는다. */
    static int mix(int color, int toward, float amount) {
        float k = Math.max(0f, Math.min(1f, amount));
        int r = Math.round(Color.red(color) * (1 - k) + Color.red(toward) * k);
        int g = Math.round(Color.green(color) * (1 - k) + Color.green(toward) * k);
        int b = Math.round(Color.blue(color) * (1 - k) + Color.blue(toward) * k);
        return Color.rgb(r, g, b);
    }

    /** 알파만 바꾼다. */
    static int withAlpha(int color, int alpha) {
        int a = Math.max(0, Math.min(255, alpha));
        return (color & 0x00FFFFFF) | (a << 24);
    }

    /** WCAG 대비비. */
    static double ratio(int a, int b) {
        double la = luminance(a);
        double lb = luminance(b);
        if (la < lb) {
            double t = la;
            la = lb;
            lb = t;
        }
        return (la + 0.05) / (lb + 0.05);
    }

    static double luminance(int color) {
        return 0.2126 * channel(Color.red(color))
                + 0.7152 * channel(Color.green(color))
                + 0.0722 * channel(Color.blue(color));
    }

    private static double channel(int v) {
        double c = v / 255.0;
        return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
    }
}
