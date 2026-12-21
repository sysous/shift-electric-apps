package com.parkyunjae.churchdiary;

import android.content.Context;
import android.content.SharedPreferences;

import org.json.JSONArray;
import org.json.JSONObject;

import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Date;
import java.util.List;
import java.util.Locale;

/**
 * 홈 화면 위젯이 쓰는 값 한 덩어리.
 *
 * 웹앱(localStorage)은 WebView 안에만 있어서 네이티브가 읽을 수 없다.
 * 그래서 웹앱이 기록을 저장할 때마다 아래 모양의 JSON 을 ChurchDiaryBridge.syncWidget 으로 보내고,
 * 네이티브는 SharedPreferences("church_diary_widget") 에 그대로 저장한다. 위젯은 이 값을 읽어 그린다.
 *
 *   {"v":1,"today":"2027-01-10","dateLabel":"1월 10일 주일","event":"예수 수세 주일",
 *    "dday":"2027년 · 10일째 / 365일",
 *    "todos":[{"text":"주일 식당 봉사","cat":"사역·봉사","imp":true,"date":"2027-01-10"}],
 *    "todoOpen":3,"qtDay":"2027-01-10","qtPassage":"마태복음 3:13-17","qtMeditation":"...",
 *    "readPct":4,"readCount":49,"readTotal":1189}
 *
 * 날짜가 바뀌면 오늘 날짜·절기·D-day 는 위젯을 그릴 때 기기 시계로 다시 계산한다.
 * (2027 교회력 절기·공휴일 24+24 는 앱과 같은 데이터를 아래에 내장)
 */
final class DiarySnapshot {

    static final String PREFS = "church_diary_widget";
    static final String KEY = "snapshot";

    boolean has = false;
    String today = "";
    String dateLabel = "";
    String event = "";
    String dday = "";
    String qtDay = "";
    String qtPassage = "";
    String qtMeditation = "";
    int readPct = 0;
    int readCount = 0;
    int readTotal = 1189;
    int todoOpen = 0;
    final List<Todo> todos = new ArrayList<Todo>();

    static final class Todo {
        String text = "";
        String cat = "";
        boolean imp = false;
        String date = "";
    }

    /* 2027년 공휴일 24일 — 앱(index.html)의 HOLIDAYS 와 같은 값 */
    private static final String[][] HOLIDAYS = {
            {"2027-01-01", "신정"},
            {"2027-02-06", "설날 전날"},
            {"2027-02-07", "설날"},
            {"2027-02-08", "설날 연휴"},
            {"2027-02-09", "대체공휴일(설날)"},
            {"2027-03-01", "3·1절"},
            {"2027-05-01", "노동절"},
            {"2027-05-03", "대체공휴일(노동절)"},
            {"2027-05-05", "어린이날"},
            {"2027-05-13", "부처님 오신 날"},
            {"2027-06-06", "현충일"},
            {"2027-07-17", "제헌절"},
            {"2027-07-19", "대체공휴일(제헌절)"},
            {"2027-08-15", "광복절"},
            {"2027-08-16", "대체공휴일(광복절)"},
            {"2027-09-14", "추석 연휴"},
            {"2027-09-15", "추석"},
            {"2027-09-16", "추석 연휴"},
            {"2027-10-03", "개천절"},
            {"2027-10-04", "대체공휴일(개천절)"},
            {"2027-10-09", "한글날"},
            {"2027-10-11", "대체공휴일(한글날)"},
            {"2027-12-25", "기독탄신일(성탄절)"},
            {"2027-12-27", "대체공휴일(기독탄신일)"}
    };

    /* 2027년 주요 교회 절기 24 — 앱(index.html)의 CHURCH_HIGHLIGHTS 와 같은 값 */
    private static final String[][] CHURCH = {
            {"2027-01-03", "신년 주일"},
            {"2027-01-06", "주현일"},
            {"2027-01-10", "예수 수세 주일"},
            {"2027-02-07", "산상변모 주일"},
            {"2027-02-10", "재의 수요일 · 사순절 시작"},
            {"2027-02-14", "사순절 첫째 주일"},
            {"2027-03-21", "종려 주일"},
            {"2027-03-25", "성목요일"},
            {"2027-03-26", "성금요일"},
            {"2027-03-28", "부활 주일"},
            {"2027-05-02", "어린이 주일"},
            {"2027-05-06", "주님 승천일"},
            {"2027-05-09", "어버이 주일"},
            {"2027-05-16", "성령강림 주일"},
            {"2027-05-23", "삼위일체 주일"},
            {"2027-06-06", "환경 주일"},
            {"2027-07-04", "맥추감사 주일"},
            {"2027-08-15", "광복절 기념 주일"},
            {"2027-10-03", "세계성찬 주일"},
            {"2027-10-31", "종교개혁 주일"},
            {"2027-11-21", "왕이신 그리스도 주일 · 추수감사 주일"},
            {"2027-11-28", "대림절 첫째 주일"},
            {"2027-12-25", "성탄절"},
            {"2027-12-26", "송년 주일"}
    };

    private static final String[] WD = {"일", "월", "화", "수", "목", "금", "토"};

    static DiarySnapshot empty() {
        return new DiarySnapshot();
    }

    static DiarySnapshot load(Context context) {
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

    static DiarySnapshot parse(String json) {
        DiarySnapshot s = new DiarySnapshot();
        if (json == null || json.trim().length() == 0) return s;
        try {
            JSONObject o = new JSONObject(json);
            s.today = o.optString("today", "");
            s.dateLabel = o.optString("dateLabel", "");
            s.event = o.optString("event", "");
            s.dday = o.optString("dday", "");
            s.qtDay = o.optString("qtDay", "");
            s.qtPassage = o.optString("qtPassage", "");
            s.qtMeditation = o.optString("qtMeditation", "");
            s.readPct = o.optInt("readPct", 0);
            s.readCount = o.optInt("readCount", 0);
            s.readTotal = o.optInt("readTotal", 1189);
            s.todoOpen = o.optInt("todoOpen", 0);
            JSONArray arr = o.optJSONArray("todos");
            if (arr != null) {
                for (int i = 0; i < arr.length() && s.todos.size() < 60; i++) {
                    JSONObject t = arr.optJSONObject(i);
                    if (t == null) continue;
                    Todo td = new Todo();
                    td.text = t.optString("text", "");
                    td.cat = t.optString("cat", "");
                    td.imp = t.optBoolean("imp", false);
                    td.date = t.optString("date", "");
                    if (td.text.length() > 0) s.todos.add(td);
                }
            }
            s.has = s.today.length() > 0 || !s.todos.isEmpty() || s.qtPassage.length() > 0 || s.readCount > 0;
        } catch (Throwable ignored) {
            return empty();
        }
        return s;
    }

    /* ---------- 기기 날짜 기준 계산 ---------- */

    static String todayKey() {
        try {
            return new SimpleDateFormat("yyyy-MM-dd", Locale.KOREA).format(new Date());
        } catch (Throwable t) {
            return "";
        }
    }

    static int dayOfWeek(String dk) {
        try {
            SimpleDateFormat f = new SimpleDateFormat("yyyy-MM-dd", Locale.KOREA);
            f.setLenient(false);
            Date d = f.parse(dk);
            return d == null ? -1 : parseCal(d);
        } catch (Throwable t) {
            return -1;
        }
    }

    private static int parseCal(Date d) {
        java.util.Calendar c = java.util.Calendar.getInstance();
        c.setTime(d);
        return c.get(java.util.Calendar.DAY_OF_WEEK) - 1; // 0=일
    }

    static String dateLabelOf(String dk) {
        try {
            String[] p = dk.split("-");
            int dow = dayOfWeek(dk);
            return Integer.parseInt(p[1]) + "월 " + Integer.parseInt(p[2]) + "일"
                    + (dow >= 0 && dow < WD.length ? " " + WD[dow] : "");
        } catch (Throwable t) {
            return dk;
        }
    }

    static String eventOf(String dk) {
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < HOLIDAYS.length; i++) {
            if (HOLIDAYS[i][0].equals(dk)) {
                if (sb.length() > 0) sb.append(" · ");
                sb.append(HOLIDAYS[i][1]);
            }
        }
        for (int i = 0; i < CHURCH.length; i++) {
            if (CHURCH[i][0].equals(dk)) {
                if (sb.length() > 0) sb.append(" · ");
                sb.append(CHURCH[i][1]);
            }
        }
        return sb.toString();
    }

    static int daysBetween(String a, String b) {
        try {
            SimpleDateFormat f = new SimpleDateFormat("yyyy-MM-dd", Locale.KOREA);
            f.setLenient(false);
            Date da = f.parse(a), db = f.parse(b);
            if (da == null || db == null) return 0;
            return (int) Math.round((db.getTime() - da.getTime()) / 86400000.0d);
        } catch (Throwable t) {
            return 0;
        }
    }

    static String ddayOf(String dk) {
        if (dk == null || dk.length() == 0) return "";
        if (dk.compareTo("2027-01-01") < 0) return "2027 D-" + daysBetween(dk, "2027-01-01");
        if (dk.compareTo("2027-12-31") <= 0) return "2027 · " + (daysBetween("2027-01-01", dk) + 1) + "일째";
        return "2027 교회 다이어리";
    }

    /** 기기 오늘 날짜에 해당하는(날짜 지정 오늘 + 상시) 미완료 할 일 — 중요한 것 먼저 */
    List<Todo> todosFor(String day) {
        List<Todo> out = new ArrayList<Todo>();
        for (int i = 0; i < todos.size(); i++) {
            Todo t = todos.get(i);
            if (t.date.length() == 0 || t.date.equals(day)) {
                if (t.imp) out.add(0, t); else out.add(t);
            }
        }
        return out;
    }
}
