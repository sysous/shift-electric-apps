package com.parkyunjae.worshipteam;

import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.os.Build;
import android.view.View;
import android.widget.RemoteViews;

/**
 * 위젯 2종(오늘의 예배 4×2 / 예배 요약 4×1)을 그린다.
 *
 * 절대 규칙 (패밀리 앱 홈 위젯에서 얻은 교훈):
 *  - RemoteViews 가 inflate 할 수 있는 것만 쓴다. 레이아웃 XML 에 <View>·<Space> 를 쓰면
 *    런처에서 InflateException → "위젯을 로드할 수 없습니다" 가 된다.
 *    LinearLayout · TextView · ImageView 만 쓰고, 구분선은 1dp TextView 로 만든다.
 *  - initialLayout 은 무조건 inflate 되는 안전 레이아웃(widget_worship_safe)이고,
 *    실제 화면은 첫 onUpdate 에서 RemoteViews 로 채운다.
 *  - 위젯 하나를 그리다 예외가 나도 나머지 위젯과 앱은 살아 있게 위젯마다 try-catch 로 격리한다.
 *
 * 다음 예배 D-day 는 그릴 때마다 기기 시계로 다시 계산한다(자정이 지나도 갱신).
 * 콘티 곡·리허설·봉사 값은 앱이 보낸 스냅샷(WorshipSnapshot) 그대로 — 앱 화면과 숫자가 어긋나지 않는다.
 */
final class WorshipWidgetUi {

    private WorshipWidgetUi() {
    }

    static final Class<?>[] PROVIDERS = {
            WorshipTodayWidgetProvider.class,
            WorshipSummaryWidgetProvider.class
    };

    private static final int REQ_TODAY_ROOT = 8401;
    private static final int REQ_TODAY_SONG = 8402;
    private static final int REQ_TODAY_REH = 8403;
    private static final int REQ_TODAY_ROSTER = 8404;
    private static final int REQ_TODAY_DATE = 8405;
    private static final int REQ_SUM_ROOT = 8411;
    private static final int REQ_SUM_DDAY = 8414;
    private static final int REQ_SUM_TITLE = 8412;
    private static final int REQ_SUM_ROSTER = 8413;

    /* ---------- 전체 갱신 ---------- */

    static void updateAll(Context context) {
        if (context == null) return;
        AppWidgetManager manager;
        try {
            manager = AppWidgetManager.getInstance(context);
        } catch (Throwable t) {
            return;
        }
        if (manager == null) return;

        WorshipSnapshot snap;
        try {
            snap = WorshipSnapshot.load(context);
        } catch (Throwable t) {
            snap = WorshipSnapshot.empty();
        }

        for (int k = 0; k < PROVIDERS.length; k++) {
            Class<?> provider = PROVIDERS[k];
            int[] ids = idsOf(manager, context, provider);
            for (int i = 0; i < ids.length; i++) {
                RemoteViews views = null;
                try {
                    views = render(context, provider, snap);
                } catch (Throwable t) {
                    views = null;
                }
                if (views == null) views = safeViews(context);
                if (views != null) {
                    try {
                        manager.updateAppWidget(ids[i], views);
                    } catch (Throwable ignored) {
                    }
                }
            }
        }
    }

    static void updateFallback(Context context, AppWidgetManager manager, int[] ids) {
        if (context == null || manager == null || ids == null) return;
        RemoteViews views = safeViews(context);
        if (views == null) return;
        for (int i = 0; i < ids.length; i++) {
            try {
                manager.updateAppWidget(ids[i], views);
            } catch (Throwable ignored) {
            }
        }
    }

    private static int[] idsOf(AppWidgetManager manager, Context context, Class<?> provider) {
        try {
            int[] ids = manager.getAppWidgetIds(new ComponentName(context, provider));
            return ids == null ? new int[0] : ids;
        } catch (Throwable t) {
            return new int[0];
        }
    }

    private static RemoteViews render(Context context, Class<?> provider, WorshipSnapshot s) {
        if (provider == WorshipTodayWidgetProvider.class) return today(context, s);
        if (provider == WorshipSummaryWidgetProvider.class) return summary(context, s);
        return null;
    }

    private static String todayOf(WorshipSnapshot s) {
        String day = WorshipSnapshot.todayKey();
        if (day.length() == 0) day = s.today;
        return day;
    }

    private static String dateLabelOf(WorshipSnapshot s, String day) {
        if (day.length() > 0 && day.equals(s.today) && s.dateLabel.length() > 0) return s.dateLabel;
        return WorshipSnapshot.dateLabelOf(day);
    }

    /* ---------- ① 4×2 오늘의 예배 ---------- */

    private static RemoteViews today(Context context, WorshipSnapshot s) {
        RemoteViews v = new RemoteViews(context.getPackageName(), R.layout.widget_worship_today);
        String day = todayOf(s);

        tap(context, v, R.id.w_today_root, "conti", REQ_TODAY_ROOT);
        tap(context, v, R.id.w_today_date, "today", REQ_TODAY_DATE);
        tap(context, v, R.id.w_today_song_block, "conti", REQ_TODAY_SONG);
        tap(context, v, R.id.w_today_foot, "rehearsal", REQ_TODAY_REH);
        tap(context, v, R.id.w_today_roster, "roster", REQ_TODAY_ROSTER);

        v.setTextViewText(R.id.w_today_date, dateLabelOf(s, day));
        String dd = WorshipSnapshot.ddayText(s, day);
        v.setTextViewText(R.id.w_today_dday, dd.length() > 0 ? dd : "예배 준비");
        v.setTextViewText(R.id.w_today_service, WorshipSnapshot.serviceName(s));
        v.setTextViewText(R.id.w_today_count, s.songCount + "곡 · " + s.totalMinutes + "분");

        int n = s.songs.size();
        if (n == 0) {
            v.setViewVisibility(R.id.w_today_row1, View.VISIBLE);
            v.setTextViewText(R.id.w_today_text1, s.hasService ? "아직 찬양 순서가 없어요" : "다음 예배 콘티가 없어요");
            v.setTextViewText(R.id.w_today_meta1, "");
            v.setViewVisibility(R.id.w_today_row2, View.GONE);
            v.setViewVisibility(R.id.w_today_row3, View.GONE);
            v.setViewVisibility(R.id.w_today_more, View.GONE);
        } else {
            v.setViewVisibility(R.id.w_today_row1, View.VISIBLE);
            v.setTextViewText(R.id.w_today_text1, "♪ " + WorshipSnapshot.songMain(s, 0));
            v.setTextViewText(R.id.w_today_meta1, WorshipSnapshot.songMeta(s, 0));
            if (n >= 2) {
                v.setViewVisibility(R.id.w_today_row2, View.VISIBLE);
                v.setTextViewText(R.id.w_today_text2, "♪ " + WorshipSnapshot.songMain(s, 1));
                v.setTextViewText(R.id.w_today_meta2, WorshipSnapshot.songMeta(s, 1));
            } else {
                v.setViewVisibility(R.id.w_today_row2, View.GONE);
            }
            if (n >= 3) {
                v.setViewVisibility(R.id.w_today_row3, View.VISIBLE);
                v.setTextViewText(R.id.w_today_text3, "♪ " + WorshipSnapshot.songMain(s, 2));
                v.setTextViewText(R.id.w_today_meta3, WorshipSnapshot.songMeta(s, 2));
            } else {
                v.setViewVisibility(R.id.w_today_row3, View.GONE);
            }
            if (n > 3) {
                v.setViewVisibility(R.id.w_today_more, View.VISIBLE);
                v.setTextViewText(R.id.w_today_more_text, "외 " + (n - 3) + "곡 더 있어요 · 콘티 보기");
            } else {
                v.setViewVisibility(R.id.w_today_more, View.GONE);
            }
        }

        v.setTextViewText(R.id.w_today_foot, WorshipSnapshot.footOf(s));
        v.setTextViewText(R.id.w_today_roster, WorshipSnapshot.rosterOf(s));
        return v;
    }

    /* ---------- ② 4×1 예배 요약 ---------- */

    private static RemoteViews summary(Context context, WorshipSnapshot s) {
        RemoteViews v = new RemoteViews(context.getPackageName(), R.layout.widget_worship_summary);
        String day = todayOf(s);

        tap(context, v, R.id.w_summary_root, "conti", REQ_SUM_ROOT);
        tap(context, v, R.id.w_summary_dday, "today", REQ_SUM_DDAY);
        tap(context, v, R.id.w_summary_title, "conti", REQ_SUM_TITLE);
        tap(context, v, R.id.w_summary_roster, "roster", REQ_SUM_ROSTER);

        String dd = WorshipSnapshot.ddayText(s, day);
        v.setTextViewText(R.id.w_summary_dday, dd.length() > 0 ? dd : "예배 준비");
        v.setTextViewText(R.id.w_summary_title, WorshipSnapshot.serviceName(s));
        v.setTextViewText(R.id.w_summary_meta, WorshipSnapshot.serviceMeta(s));
        String roster = s.rosterLine.length() > 0 ? s.rosterLine : WorshipSnapshot.rosterOf(s);
        v.setTextViewText(R.id.w_summary_roster, roster);
        v.setTextViewText(R.id.w_summary_foot, dateLabelOf(s, day) + " · 리허설 " + s.rehChecked + "/" + s.rehTotal);
        return v;
    }

    /* ---------- 공통 ---------- */

    private static void tap(Context context, RemoteViews v, int viewId, String screen, int requestCode) {
        try {
            Intent i = new Intent(context, MainActivity.class);
            i.setAction(Intent.ACTION_MAIN);
            i.addCategory(Intent.CATEGORY_LAUNCHER);
            i.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP | Intent.FLAG_ACTIVITY_SINGLE_TOP);
            if (screen != null) i.putExtra(MainActivity.EXTRA_SCREEN, screen);
            int flags = PendingIntent.FLAG_UPDATE_CURRENT;
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) flags |= PendingIntent.FLAG_IMMUTABLE;
            PendingIntent pi = PendingIntent.getActivity(context, requestCode, i, flags);
            v.setOnClickPendingIntent(viewId, pi);
        } catch (Throwable ignored) {
        }
    }

    static RemoteViews safeViews(Context context) {
        if (context == null) return null;
        RemoteViews v;
        try {
            v = new RemoteViews(context.getPackageName(), R.layout.widget_worship_safe);
        } catch (Throwable t) {
            return null;
        }
        try {
            v.setTextViewText(R.id.w_safe_title, context.getString(R.string.widget_worship_brand));
            v.setTextViewText(R.id.w_safe_body, context.getString(R.string.widget_worship_empty_body));
        } catch (Throwable ignored) {
        }
        tap(context, v, R.id.w_safe_root, "conti", REQ_TODAY_ROOT);
        return v;
    }
}
