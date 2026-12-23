package com.parkyunjae.worshipteam;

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
 * 그래서 웹앱이 콘티·리허설·로스터를 저장할 때마다 아래 모양의 JSON 을 WorshipBridge.syncWidget 으로 보내고,
 * 네이티브는 SharedPreferences("worship_team_widget") 에 그대로 저장한다. 위젯은 이 값을 읽어 그린다.
 *
 *   {"v":1,"today":"2026-12-23","dateLabel":"12월 23일 수요",
 *    "hasService":true,"svcKind":"주일 2부","svcTitle":"송년 주일","svcDate":"2026-12-27","svcTime":"11:00","svcDday":"D-4",
 *    "songs":[{"t":"빛으로 비추시네","k":"D","b":72}],
 *    "songCount":4,"totalMinutes":26,
 *    "rehAt":"12/26 (토) 19:30","rehChecked":3,"rehTotal":8,
 *    "rosterCount":5,"rosterLine":"인도 김하늘 · 건반 이은혜"}
 *
 * 다음 예배 D-day 는 위젯을 그릴 때 기기 시계로 다시 계산한다(자정이 지나도 맞게).
 */
final class WorshipSnapshot {

    static final String PREFS = "worship_team_widget";
    static final String KEY = "snapshot";

    boolean has = false;
    String today = "";
    String dateLabel = "";
    boolean hasService = false;
    String svcKind = "";
    String svcTitle = "";
    String svcDate = "";
    String svcTime = "";
    String svcDday = "";
    String rehAt = "";
    String rosterLine = "";
    int songCount = 0;
    int totalMinutes = 0;
    int rehChecked = 0;
    int rehTotal = 8;
    int rosterCount = 0;
    final List<Song> songs = new ArrayList<Song>();

    static final class Song {
        String t = "";
        String k = "";
        int b = 0;
    }

    private static final String[] WD = {"일", "월", "화", "수", "목", "금", "토"};

    static WorshipSnapshot empty() {
        return new WorshipSnapshot();
    }

    static WorshipSnapshot load(Context context) {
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

    static WorshipSnapshot parse(String json) {
        WorshipSnapshot s = new WorshipSnapshot();
        if (json == null || json.trim().length() == 0) return s;
        try {
            JSONObject o = new JSONObject(json);
            s.today = o.optString("today", "");
            s.dateLabel = o.optString("dateLabel", "");
            s.hasService = o.optBoolean("hasService", false);
            s.svcKind = o.optString("svcKind", "");
            s.svcTitle = o.optString("svcTitle", "");
            s.svcDate = o.optString("svcDate", "");
            s.svcTime = o.optString("svcTime", "");
            s.svcDday = o.optString("svcDday", "");
            s.songCount = o.optInt("songCount", 0);
            s.totalMinutes = o.optInt("totalMinutes", 0);
            s.rehAt = o.optString("rehAt", "");
            s.rehChecked = o.optInt("rehChecked", 0);
            s.rehTotal = o.optInt("rehTotal", 8);
            s.rosterCount = o.optInt("rosterCount", 0);
            s.rosterLine = o.optString("rosterLine", "");
            JSONArray arr = o.optJSONArray("songs");
            if (arr != null) {
                for (int i = 0; i < arr.length() && s.songs.size() < 8; i++) {
                    JSONObject t = arr.optJSONObject(i);
                    if (t == null) continue;
                    Song sg = new Song();
                    sg.t = t.optString("t", "");
                    sg.k = t.optString("k", "");
                    sg.b = t.optInt("b", 0);
                    if (sg.t.length() > 0) s.songs.add(sg);
                }
            }
            s.has = s.today.length() > 0 || s.hasService || !s.songs.isEmpty();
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
            if (d == null) return -1;
            java.util.Calendar c = java.util.Calendar.getInstance();
            c.setTime(d);
            return c.get(java.util.Calendar.DAY_OF_WEEK) - 1;
        } catch (Throwable t) {
            return -1;
        }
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

    static String shortDateOf(String dk) {
        try {
            String[] p = dk.split("-");
            int dow = dayOfWeek(dk);
            return Integer.parseInt(p[1]) + "." + Integer.parseInt(p[2])
                    + (dow >= 0 && dow < WD.length ? " (" + WD[dow] + ")" : "");
        } catch (Throwable t) {
            return dk;
        }
    }

    static int daysBetween(String a, String b) {
        try {
            SimpleDateFormat f = new SimpleDateFormat("yyyy-MM-dd", Locale.KOREA);
            f.setLenient(false);
            Date da = f.parse(a);
            Date db = f.parse(b);
            if (da == null || db == null) return 0;
            return (int) Math.round((db.getTime() - da.getTime()) / 86400000.0d);
        } catch (Throwable t) {
            return 0;
        }
    }

    /** 기기 날짜 기준 다음 예배 D-day (오늘 / D-3 / D+2). 날짜가 없으면 저장된 표기를 쓴다. */
    static String ddayText(WorshipSnapshot s, String day) {
        if (s == null || !s.hasService) return "";
        if (s.svcDate.length() == 10 && day != null && day.length() == 10) {
            int n = daysBetween(day, s.svcDate);
            if (n == 0) return "오늘";
            if (n > 0) return "D-" + n;
            return "D+" + (-n);
        }
        return s.svcDday.length() > 0 ? s.svcDday : "";
    }

    /** 다음 예배 이름 — "주일 2부" 또는 "주일 2부 · 송년 주일" */
    static String serviceName(WorshipSnapshot s) {
        if (s == null || !s.hasService) return "예배 콘티 없음";
        if (s.svcTitle.length() > 0) return s.svcKind + " · " + s.svcTitle;
        return s.svcKind;
    }

    /** 한 줄 요약 — "12.27 (주일) 11:00 · 곡 4 · 26분" */
    static String serviceMeta(WorshipSnapshot s) {
        if (s == null || !s.hasService) return "앱을 열어 예배 콘티를 만들어 보세요";
        StringBuilder sb = new StringBuilder();
        if (s.svcDate.length() == 10) sb.append(shortDateOf(s.svcDate));
        if (s.svcTime.length() > 0) {
            if (sb.length() > 0) sb.append(" ");
            sb.append(s.svcTime);
        }
        if (s.songCount > 0) {
            if (sb.length() > 0) sb.append(" · ");
            sb.append("곡 ").append(s.songCount);
        }
        if (s.totalMinutes > 0) {
            if (sb.length() > 0) sb.append(" · ");
            sb.append(s.totalMinutes).append("분");
        }
        return sb.length() > 0 ? sb.toString() : "순서를 채워 보세요";
    }

    static String songMain(WorshipSnapshot s, int index) {
        if (s == null || index < 0 || index >= s.songs.size()) return "";
        return s.songs.get(index).t;
    }

    static String songMeta(WorshipSnapshot s, int index) {
        if (s == null || index < 0 || index >= s.songs.size()) return "";
        Song sg = s.songs.get(index);
        StringBuilder sb = new StringBuilder();
        if (sg.k.length() > 0) sb.append(sg.k);
        if (sg.b > 0) {
            if (sb.length() > 0) sb.append(" · ");
            sb.append(sg.b).append(" BPM");
        }
        return sb.toString();
    }

    static String footOf(WorshipSnapshot s) {
        if (s == null || !s.hasService) return "리허설 0/0";
        return "리허설 " + s.rehChecked + "/" + s.rehTotal;
    }

    static String rosterOf(WorshipSnapshot s) {
        if (s == null) return "";
        if (s.rosterCount <= 0) return "봉사 배정 없음";
        return "봉사 " + s.rosterCount + "명";
    }
}
