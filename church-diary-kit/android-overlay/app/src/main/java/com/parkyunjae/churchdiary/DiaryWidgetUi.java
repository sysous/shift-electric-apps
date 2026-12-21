package com.parkyunjae.churchdiary;

import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.os.Build;
import android.view.View;
import android.widget.RemoteViews;

import java.util.List;

/**
 * 위젯 2종(오늘·할 일 4×2 / 말씀·일독 요약 4×1)을 그린다.
 *
 * 절대 규칙 (교대근무표·졸업까지 위젯에서 얻은 교훈):
 *  - RemoteViews 가 inflate 할 수 있는 것만 쓴다. 레이아웃 XML 에 <View>·<Space> 를 쓰면
 *    런처에서 InflateException → "위젯을 로드할 수 없습니다" 가 된다.
 *    LinearLayout · TextView · ImageView 만 쓰고, 구분선은 1dp TextView 로 만든다.
 *  - initialLayout 은 무조건 inflate 되는 안전 레이아웃(widget_church_safe)이고,
 *    실제 화면은 첫 onUpdate 에서 RemoteViews 로 채운다.
 *  - 위젯 하나를 그리다 예외가 나도 나머지 위젯과 앱은 살아 있게 위젯마다 try-catch 로 격리한다.
 *
 * 오늘 날짜·절기·D-day 는 그릴 때마다 기기 시계로 다시 계산한다(자정이 지나도 갱신).
 * 할 일·QT·일독 값은 앱이 보낸 스냅샷(DiarySnapshot) 그대로 — 앱 화면과 숫자가 어긋나지 않는다.
 */
final class DiaryWidgetUi {

    private DiaryWidgetUi() {
    }

    static final Class<?>[] PROVIDERS = {
            DiaryTodayWidgetProvider.class,
            DiarySummaryWidgetProvider.class
    };

    private static final int REQ_TODAY_ROOT = 8101;
    private static final int REQ_TODAY_TODO = 8102;
    private static final int REQ_TODAY_QT = 8103;
    private static final int REQ_TODAY_READ = 8104;
    private static final int REQ_SUM_ROOT = 8111;
    private static final int REQ_SUM_QT = 8112;
    private static final int REQ_SUM_TODO = 8113;
    private static final int REQ_SUM_READ = 8114;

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

        DiarySnapshot snap;
        try {
            snap = DiarySnapshot.load(context);
        } catch (Throwable t) {
            snap = DiarySnapshot.empty();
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

    private static RemoteViews render(Context context, Class<?> provider, DiarySnapshot s) {
        if (provider == DiaryTodayWidgetProvider.class) return today(context, s);
        if (provider == DiarySummaryWidgetProvider.class) return summary(context, s);
        return null;
    }

    /* ---------- 공통 값 ---------- */

    private static String todayOf(DiarySnapshot s) {
        String day = DiarySnapshot.todayKey();
        if (day.length() == 0) day = s.today;
        return day;
    }

    private static String dateLabelOf(DiarySnapshot s, String day) {
        if (day.length() > 0 && day.equals(s.today) && s.dateLabel.length() > 0) return s.dateLabel;
        return DiarySnapshot.dateLabelOf(day);
    }

    private static String eventOf(DiarySnapshot s, String day) {
        String ev = DiarySnapshot.eventOf(day);
        if (ev.length() == 0 && day.length() > 0 && day.equals(s.today)) ev = s.event;
        return ev;
    }

    private static String qtLine(DiarySnapshot s, String day) {
        if (day.length() > 0 && day.equals(s.qtDay) && s.qtPassage.length() > 0) {
            return "QT · " + s.qtPassage + (s.qtMeditation.length() > 0 ? " — " + s.qtMeditation : "");
        }
        if (day.length() > 0 && day.equals(s.qtDay) && s.qtMeditation.length() > 0) {
            return "QT · " + s.qtMeditation;
        }
        return "QT · 오늘 QT를 적어 보세요";
    }

    private static String readLine(DiarySnapshot s) {
        int pct = s.readPct;
        if (pct < 0) pct = 0;
        if (pct > 100) pct = 100;
        return "일독 " + pct + "%";
    }

    /* ---------- ① 4×2 오늘 · 할 일 ---------- */

    private static RemoteViews today(Context context, DiarySnapshot s) {
        RemoteViews v = new RemoteViews(context.getPackageName(), R.layout.widget_church_today);
        String day = todayOf(s);

        tap(context, v, R.id.w_today_root, "today", REQ_TODAY_ROOT);
        tap(context, v, R.id.w_today_todo_block, "todo", REQ_TODAY_TODO);
        tap(context, v, R.id.w_today_qt, "qt", REQ_TODAY_QT);
        tap(context, v, R.id.w_today_read, "read", REQ_TODAY_READ);

        v.setTextViewText(R.id.w_today_date, dateLabelOf(s, day));
        String ev = eventOf(s, day);
        v.setTextViewText(R.id.w_today_event, ev.length() > 0 ? ev : "오늘의 교회 다이어리");
        v.setTextViewText(R.id.w_today_dday, DiarySnapshot.ddayOf(day));

        List<DiarySnapshot.Todo> list = (day.length() > 0) ? s.todosFor(day) : s.todos;
        int n = list.size();

        if (n == 0) {
            v.setTextViewText(R.id.w_today_todo_count, "남은 0개");
            v.setViewVisibility(R.id.w_today_row1, View.VISIBLE);
            v.setViewVisibility(R.id.w_today_row2, View.GONE);
            v.setViewVisibility(R.id.w_today_more, View.GONE);
            v.setTextViewText(R.id.w_today_mark1, "✓");
            v.setTextViewText(R.id.w_today_text1, context.getString(R.string.widget_church_no_todo));
            v.setTextViewText(R.id.w_today_cat1, "");
        } else {
            v.setTextViewText(R.id.w_today_todo_count, "남은 " + n + "개");
            DiarySnapshot.Todo t1 = list.get(0);
            v.setViewVisibility(R.id.w_today_row1, View.VISIBLE);
            v.setTextViewText(R.id.w_today_mark1, t1.imp ? "★" : "○");
            v.setTextViewText(R.id.w_today_text1, t1.text);
            v.setTextViewText(R.id.w_today_cat1, t1.cat);
            if (n >= 2) {
                DiarySnapshot.Todo t2 = list.get(1);
                v.setViewVisibility(R.id.w_today_row2, View.VISIBLE);
                v.setTextViewText(R.id.w_today_mark2, t2.imp ? "★" : "○");
                v.setTextViewText(R.id.w_today_text2, t2.text);
                v.setTextViewText(R.id.w_today_cat2, t2.cat);
            } else {
                v.setViewVisibility(R.id.w_today_row2, View.GONE);
            }
            if (n > 2) {
                v.setViewVisibility(R.id.w_today_more, View.VISIBLE);
                v.setTextViewText(R.id.w_today_more_text, "외 " + (n - 2) + "개 더 있어요 · 모두 보기");
            } else {
                v.setViewVisibility(R.id.w_today_more, View.GONE);
            }
        }

        v.setTextViewText(R.id.w_today_qt, qtLine(s, day));
        v.setTextViewText(R.id.w_today_read, readLine(s));
        return v;
    }

    /* ---------- ② 4×1 말씀 · 일독 요약 ---------- */

    private static RemoteViews summary(Context context, DiarySnapshot s) {
        RemoteViews v = new RemoteViews(context.getPackageName(), R.layout.widget_church_summary);
        String day = todayOf(s);

        tap(context, v, R.id.w_summary_root, "today", REQ_SUM_ROOT);
        tap(context, v, R.id.w_summary_qt, "qt", REQ_SUM_QT);
        tap(context, v, R.id.w_summary_todo, "todo", REQ_SUM_TODO);
        tap(context, v, R.id.w_summary_read, "read", REQ_SUM_READ);

        String ev = eventOf(s, day);
        v.setTextViewText(R.id.w_summary_event, ev.length() > 0 ? ev : "오늘의 말씀");
        v.setTextViewText(R.id.w_summary_read, readLine(s));
        v.setTextViewText(R.id.w_summary_qt, qtLine(s, day));

        List<DiarySnapshot.Todo> list = (day.length() > 0) ? s.todosFor(day) : s.todos;
        String dateLbl = dateLabelOf(s, day);
        String todoTxt = list.size() > 0
                ? (dateLbl + " · 할 일 " + list.size() + "개 남음")
                : (dateLbl + " · 오늘 할 일 모두 완료");
        v.setTextViewText(R.id.w_summary_todo, todoTxt);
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
            v = new RemoteViews(context.getPackageName(), R.layout.widget_church_safe);
        } catch (Throwable t) {
            return null;
        }
        try {
            v.setTextViewText(R.id.w_safe_title, context.getString(R.string.widget_church_brand));
            v.setTextViewText(R.id.w_safe_body, context.getString(R.string.widget_church_empty_body));
        } catch (Throwable ignored) {
        }
        tap(context, v, R.id.w_safe_root, "today", REQ_TODAY_ROOT);
        return v;
    }
}
