package com.parkyunjae.gradtracker;

import android.content.Context;
import android.content.SharedPreferences;

import org.json.JSONArray;
import org.json.JSONObject;

import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Calendar;
import java.util.Date;
import java.util.List;
import java.util.Locale;

/**
 * 홈 화면 위젯이 쓰는 값 한 덩어리.
 *
 * 웹앱(localStorage)은 WebView 안에만 있어서 네이티브가 읽을 수 없다.
 * 그래서 웹앱이 화면이 바뀔 때마다 아래 모양의 JSON 을 GradWidget 플러그인으로 보내고,
 * 네이티브는 SharedPreferences("grad_widget") 에 그대로 저장한다. 위젯은 이 값을 읽어 그린다.
 *
 *   {"v":1,"school":"한국대학교","major":"전기공학과","scale":"4.5",
 *    "gpa":3.98,"majorGpa":4.01,"earned":92,"reqTotal":130,"pct":70.8,
 *    "remaining":38,"semsLeft":3,"needSems":3,"gradDate":"2028-02-20","dday":429,
 *    "cats":[{"name":"전공필수","got":22,"need":24,"left":2,"pct":91.7}, ...]}
 *
 * 계산은 웹앱(calc())이 이미 끝낸 값을 그대로 받는다 — 위젯과 앱의 숫자가 어긋나지 않게.
 * D-day 만 날짜가 바뀌면 달라지므로 위젯을 그릴 때 gradDate 로 다시 계산한다.
 */
final class GradSnapshot {

    static final String PREFS = "grad_widget";
    static final String KEY = "snapshot";

    boolean has = false;
    String school = "";
    String major = "";
    String gradDate = "";
    String scale = "4.5";
    double gpa = 0;
    double majorGpa = -1;      // -1 = 전공 과목 없음
    int earned = 0;
    int reqTotal = 0;
    int remaining = 0;
    int semsLeft = -1;         // -1 = 졸업일 미설정
    int needSems = 0;
    int courseCount = 0;
    double pct = 0;
    final List<Cat> cats = new ArrayList<Cat>();

    static final class Cat {
        String name = "";
        int got = 0;
        int need = 0;
        int left = 0;
        double pct = 0;
    }

    static GradSnapshot empty() {
        return new GradSnapshot();
    }

    static GradSnapshot load(Context context) {
        if (context == null) return empty();
        try {
            SharedPreferences p = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
            return parse(p.getString(KEY, null));
        } catch (Throwable t) {
            return empty();
        }
    }

    static void save(Context context, String json) {
        if (context == null) return;
        try {
            SharedPreferences p = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
            p.edit().putString(KEY, json == null ? "" : json).apply();
        } catch (Throwable ignored) {
        }
    }

    static GradSnapshot parse(String json) {
        GradSnapshot s = new GradSnapshot();
        if (json == null || json.trim().length() == 0) return s;
        try {
            JSONObject o = new JSONObject(json);
            s.school = o.optString("school", "");
            s.major = o.optString("major", "");
            s.gradDate = o.optString("gradDate", "");
            s.scale = o.optString("scale", "4.5");
            s.gpa = o.optDouble("gpa", 0);
            s.majorGpa = o.has("majorGpa") && !o.isNull("majorGpa") ? o.optDouble("majorGpa", -1) : -1;
            s.earned = o.optInt("earned", 0);
            s.reqTotal = o.optInt("reqTotal", 0);
            s.remaining = o.optInt("remaining", 0);
            s.semsLeft = o.has("semsLeft") && !o.isNull("semsLeft") ? o.optInt("semsLeft", -1) : -1;
            s.needSems = o.optInt("needSems", 0);
            s.courseCount = o.optInt("courseCount", 0);
            s.pct = o.optDouble("pct", 0);
            JSONArray arr = o.optJSONArray("cats");
            if (arr != null) {
                for (int i = 0; i < arr.length() && s.cats.size() < 3; i++) {
                    JSONObject c = arr.optJSONObject(i);
                    if (c == null) continue;
                    Cat cat = new Cat();
                    cat.name = c.optString("name", "");
                    cat.got = c.optInt("got", 0);
                    cat.need = c.optInt("need", 0);
                    cat.left = c.optInt("left", 0);
                    cat.pct = c.optDouble("pct", 0);
                    if (cat.name.length() > 0) s.cats.add(cat);
                }
            }
            s.has = s.reqTotal > 0 || s.courseCount > 0 || s.cats.size() > 0;
        } catch (Throwable ignored) {
            return empty();
        }
        return s;
    }

    /** 졸업일까지 남은 날. 날짜가 없거나 지난 날짜면 Integer.MIN_VALUE / 음수. */
    static int daysLeft(String gradDate) {
        if (gradDate == null || gradDate.trim().length() == 0) return Integer.MIN_VALUE;
        try {
            SimpleDateFormat f = new SimpleDateFormat("yyyy-MM-dd", Locale.KOREA);
            f.setLenient(false);
            Date d = f.parse(gradDate);
            if (d == null) return Integer.MIN_VALUE;
            Calendar target = Calendar.getInstance();
            target.setTime(d);
            target.set(Calendar.HOUR_OF_DAY, 0);
            target.set(Calendar.MINUTE, 0);
            target.set(Calendar.SECOND, 0);
            target.set(Calendar.MILLISECOND, 0);

            Calendar today = Calendar.getInstance();
            today.set(Calendar.HOUR_OF_DAY, 0);
            today.set(Calendar.MINUTE, 0);
            today.set(Calendar.SECOND, 0);
            today.set(Calendar.MILLISECOND, 0);

            long diff = target.getTimeInMillis() - today.getTimeInMillis();
            return (int) Math.round(diff / 86400000.0d);
        } catch (Throwable t) {
            return Integer.MIN_VALUE;
        }
    }

    static String ddayText(String gradDate) {
        int d = daysLeft(gradDate);
        if (d == Integer.MIN_VALUE) return "D—";
        return d >= 0 ? ("D-" + d) : ("D+" + Math.abs(d));
    }

    static String oneDecimal(double v) {
        String s = String.format(Locale.KOREA, "%.1f", v);
        if (s.endsWith(".0")) s = s.substring(0, s.length() - 2);
        return s;
    }

    static String twoDecimal(double v) {
        return String.format(Locale.KOREA, "%.2f", v);
    }
}
