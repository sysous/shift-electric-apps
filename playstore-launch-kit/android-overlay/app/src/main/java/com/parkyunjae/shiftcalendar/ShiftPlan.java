package com.parkyunjae.shiftcalendar;

import android.content.Context;
import android.content.SharedPreferences;

import org.json.JSONException;
import org.json.JSONObject;

import java.util.Calendar;
import java.util.HashMap;
import java.util.Iterator;
import java.util.Map;
import java.util.TimeZone;

/**
 * 홈 화면 위젯이 쓰는 근무표 계산.
 *
 * 웹앱(localStorage)의 값은 WebView 안에만 있어서 네이티브가 읽을 수 없다.
 * 그래서 웹앱이 sc.cfg / sc.d.* 를 아래 형태의 JSON 한 덩어리로 보내 주고
 * (ShiftWidgetPlugin), 위젯은 그걸 SharedPreferences 에서 읽어 직접 계산한다.
 *
 *   {"cycle":"주주야비","start":"2026-12-01","offset":1,
 *    "overrides":{"2026-12-20":"휴"}, "memo":{"2026-12-15":"야간 인수인계"}}
 *
 * 계산 규칙은 웹앱의 patternCode()/getShift() 와 똑같다.
 *   - sc.d.키 가 있으면 그 값이 우선(직접 고친 날)
 *   - 없으면 시작일로부터 (offset + 경과일) % cycle.length
 *   - 시작일보다 앞선 날은 미지정
 */
final class ShiftPlan {

    static final String PREFS = "shift_widget";
    static final String PREF_KEY = "snapshot";

    /** 비번(쉬는 날) 코드 */
    static final String OFF = "비";

    static final String[] DOW = {"일", "월", "화", "수", "목", "금", "토"};

    final String cycle;
    final String start;
    final int offset;
    final Map<String, String> overrides;
    final Map<String, String> memos;

    private ShiftPlan(String cycle, String start, int offset,
                      Map<String, String> overrides, Map<String, String> memos) {
        this.cycle = cycle == null ? "" : cycle;
        this.start = start == null ? "" : start;
        this.offset = offset;
        this.overrides = overrides;
        this.memos = memos;
    }

    static Map<String, String> newMap() {
        return new HashMap<String, String>();
    }

    static ShiftPlan empty() {
        return new ShiftPlan("", "", 0, newMap(), newMap());
    }

    static ShiftPlan load(Context context) {
        SharedPreferences p = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
        return parse(p.getString(PREF_KEY, null));
    }

    static void save(Context context, String json) {
        SharedPreferences p = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
        if (json == null || json.trim().length() == 0) {
            p.edit().remove(PREF_KEY).apply();
        } else {
            p.edit().putString(PREF_KEY, json).apply();
        }
    }

    static ShiftPlan parse(String json) {
        if (json == null || json.trim().length() == 0) return empty();
        try {
            JSONObject o = new JSONObject(json);
            Map<String, String> ov = readMap(o.optJSONObject("overrides"));
            Map<String, String> memos = readMap(o.optJSONObject("memo"));
            return new ShiftPlan(o.optString("cycle", ""), o.optString("start", ""), o.optInt("offset", 0), ov, memos);
        } catch (JSONException e) {
            return empty();
        }
    }

    private static Map<String, String> readMap(JSONObject src) {
        Map<String, String> out = newMap();
        if (src == null) return out;
        Iterator<String> it = src.keys();
        while (it.hasNext()) {
            String k = it.next();
            String v = src.optString(k, "");
            if (k != null && k.length() == 10 && v != null && v.length() > 0) out.put(k, v);
        }
        return out;
    }

    /** 패턴(주기 + 시작일)이 있어야 날짜 계산이 된다. */
    boolean configured() {
        return cycle.length() > 0 && start.length() == 10;
    }

    String memoAt(Calendar when) {
        String m = memos.get(keyOf(when));
        return m == null ? "" : m;
    }

    /** 그 날의 근무 코드. 미지정이면 빈 문자열. */
    String codeAt(Calendar when) {
        String key = keyOf(when);
        String manual = overrides.get(key);
        if (manual != null && manual.length() > 0) return manual;
        if (!configured()) return "";
        int sy;
        int sm;
        int sd;
        try {
            sy = Integer.parseInt(start.substring(0, 4));
            sm = Integer.parseInt(start.substring(5, 7));
            sd = Integer.parseInt(start.substring(8, 10));
        } catch (NumberFormatException e) {
            return "";
        }
        long diff = dayNumber(when) - dayNumber(sy, sm, sd);
        if (diff < 0) return "";
        int len = cycle.length();
        int idx = (int) ((offset + diff) % len);
        if (idx < 0) idx += len;
        return String.valueOf(cycle.charAt(idx));
    }

    /** 오늘부터 비번까지 남은 날 (오늘이 비번이면 0). 없으면 -1. */
    int daysToNextOff(Calendar today, int limit) {
        for (int i = 0; i <= limit; i++) {
            if (OFF.equals(codeAt(addDays(today, i)))) return i;
        }
        return -1;
    }

    /* ---------- 날짜 도우미 ---------- */

    static Calendar addDays(Calendar base, int n) {
        Calendar c = (Calendar) base.clone();
        c.add(Calendar.DAY_OF_MONTH, n);
        return c;
    }

    /** 그 주의 일요일 */
    static Calendar startOfWeek(Calendar today) {
        Calendar c = (Calendar) today.clone();
        c.add(Calendar.DAY_OF_MONTH, -(c.get(Calendar.DAY_OF_WEEK) - Calendar.SUNDAY));
        return c;
    }

    static String keyOf(Calendar c) {
        return keyOf(c.get(Calendar.YEAR), c.get(Calendar.MONTH) + 1, c.get(Calendar.DAY_OF_MONTH));
    }

    static String keyOf(int y, int m, int d) {
        String mm = (m < 10 ? "0" : "") + m;
        String dd = (d < 10 ? "0" : "") + d;
        return y + "-" + mm + "-" + dd;
    }

    /** UTC 자정 기준 일 수차 — 서머타임·시간대 영향 없이 날짜만 비교하려고 UTC 를 쓴다. */
    static long dayNumber(Calendar c) {
        return dayNumber(c.get(Calendar.YEAR), c.get(Calendar.MONTH) + 1, c.get(Calendar.DAY_OF_MONTH));
    }

    static long dayNumber(int y, int m, int d) {
        Calendar u = Calendar.getInstance(TimeZone.getTimeZone("UTC"));
        u.clear();
        u.set(y, m - 1, d, 0, 0, 0);
        return Math.round(u.getTimeInMillis() / 86400000.0);
    }
}
