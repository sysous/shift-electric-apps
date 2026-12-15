package com.parkyunjae.shiftcalendar;

import android.app.AlarmManager;
import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.os.Bundle;
import android.view.View;
import android.widget.RemoteViews;

import java.util.Calendar;

/** 위젯 화면을 만들고(RemoteViews) 갱신 시각을 예약한다. */
final class ShiftWidgetUi {

    static final String ACTION_REFRESH = "com.parkyunjae.shiftcalendar.action.WIDGET_REFRESH";

    static final int[] DOW_VIEWS = {
            R.id.w_d0, R.id.w_d1, R.id.w_d2, R.id.w_d3, R.id.w_d4, R.id.w_d5, R.id.w_d6
    };
    static final int[] CODE_VIEWS = {
            R.id.w_c0, R.id.w_c1, R.id.w_c2, R.id.w_c3, R.id.w_c4, R.id.w_c5, R.id.w_c6
    };

    private ShiftWidgetUi() {
    }

    /* ---------- 전체 갱신 ---------- */

    static void updateAll(Context context) {
        if (context == null) return;
        AppWidgetManager manager = AppWidgetManager.getInstance(context);
        if (manager == null) return;
        ShiftPlan plan = ShiftPlan.load(context);
        Calendar today = Calendar.getInstance();

        int[] todayIds = manager.getAppWidgetIds(new ComponentName(context, ShiftTodayWidgetProvider.class));
        for (int i = 0; todayIds != null && i < todayIds.length; i++) {
            manager.updateAppWidget(todayIds[i], todayViews(context, plan, today));
        }

        int[] weekIds = manager.getAppWidgetIds(new ComponentName(context, ShiftWeekWidgetProvider.class));
        for (int i = 0; weekIds != null && i < weekIds.length; i++) {
            manager.updateAppWidget(weekIds[i], weekViews(context, manager, weekIds[i], plan, today));
        }
    }

    /* ---------- 2×2 : 오늘 + 다음 비번 ---------- */

    static RemoteViews todayViews(Context context, ShiftPlan plan, Calendar today) {
        RemoteViews v = new RemoteViews(context.getPackageName(), R.layout.widget_shift_today);
        bindTap(context, v);

        String code = plan.codeAt(today);
        v.setTextViewText(R.id.w_code, labelOf(context, code));
        v.setTextColor(R.id.w_code, color(context, code));
        v.setTextViewText(R.id.w_date, dateLabel(today));
        v.setTextViewText(R.id.w_next, nextOffLine(plan, today));

        String memo = plan.memoAt(today);
        if (memo != null && memo.length() > 0) {
            v.setTextViewText(R.id.w_memo, memo);
            v.setViewVisibility(R.id.w_memo, View.VISIBLE);
        } else {
            v.setViewVisibility(R.id.w_memo, View.GONE);
        }

        v.setTextViewText(R.id.w_head, context.getString(R.string.widget_head_today));
        if (!plan.configured() && code.length() == 0) {
            v.setTextViewText(R.id.w_next, context.getString(R.string.widget_no_plan));
        }
        return v;
    }

    /* ---------- 4×1 / 4×2 : 이번 주 ---------- */

    static RemoteViews weekViews(Context context, AppWidgetManager manager, int widgetId,
                                 ShiftPlan plan, Calendar today) {
        boolean tall = isTall(manager, widgetId);
        RemoteViews v = new RemoteViews(context.getPackageName(),
                tall ? R.layout.widget_shift_week_tall : R.layout.widget_shift_week);
        bindTap(context, v);
        fillWeek(context, v, plan, today);

        if (tall) {
            String code = plan.codeAt(today);
            v.setTextViewText(R.id.w_h_code, labelOf(context, code));
            v.setTextColor(R.id.w_h_code, color(context, code));
            v.setTextViewText(R.id.w_h_next, nextOffHeadline(plan, today));
            v.setTextViewText(R.id.w_h_nextdate, nextOffDate(plan, today));
        }
        return v;
    }

    private static boolean isTall(AppWidgetManager manager, int widgetId) {
        if (manager == null) return false;
        try {
            Bundle options = manager.getAppWidgetOptions(widgetId);
            if (options != null) {
                int h = options.getInt(AppWidgetManager.OPTION_APPWIDGET_MIN_HEIGHT, 0);
                if (h > 0) return h >= 110;
            }
        } catch (Exception ignored) {
        }
        return false;
    }

    private static void fillWeek(Context context, RemoteViews v, ShiftPlan plan, Calendar today) {
        Calendar sunday = ShiftPlan.startOfWeek(today);
        String todayKey = ShiftPlan.keyOf(today);
        for (int i = 0; i < 7; i++) {
            Calendar day = ShiftPlan.addDays(sunday, i);
            String code = plan.codeAt(day);
            boolean isToday = todayKey.equals(ShiftPlan.keyOf(day));
            v.setTextViewText(DOW_VIEWS[i], ShiftPlan.DOW[i]);
            v.setTextColor(DOW_VIEWS[i], context.getResources().getColor(
                    isToday ? R.color.widget_text : R.color.widget_dim));
            v.setTextViewText(CODE_VIEWS[i], code.length() == 0 ? "·" : code);
            v.setInt(CODE_VIEWS[i], "setBackgroundResource",
                    isToday ? filledChip(code) : tintedChip(code));
            v.setTextColor(CODE_VIEWS[i], isToday
                    ? context.getResources().getColor(R.color.widget_on_accent)
                    : color(context, code));
        }
    }

    /* ---------- 글자·색 ---------- */

    static String labelOf(Context context, String code) {
        if (code == null || code.length() == 0) return context.getString(R.string.widget_no_shift);
        if ("주".equals(code)) return "주간";
        if ("야".equals(code)) return "야간";
        if ("비".equals(code)) return "비번";
        if ("휴".equals(code)) return "휴무";
        return code;
    }

    static int color(Context context, String code) {
        int id;
        if ("주".equals(code)) id = R.color.widget_day;
        else if ("야".equals(code)) id = R.color.widget_night;
        else if ("비".equals(code)) id = R.color.widget_off;
        else if ("휴".equals(code)) id = R.color.widget_rest;
        else id = R.color.widget_none;
        return context.getResources().getColor(id);
    }

    static int tintedChip(String code) {
        if ("주".equals(code)) return R.drawable.widget_chip_day;
        if ("야".equals(code)) return R.drawable.widget_chip_night;
        if ("비".equals(code)) return R.drawable.widget_chip_off;
        if ("휴".equals(code)) return R.drawable.widget_chip_rest;
        return R.drawable.widget_chip_none;
    }

    static int filledChip(String code) {
        if ("주".equals(code)) return R.drawable.widget_fill_day;
        if ("야".equals(code)) return R.drawable.widget_fill_night;
        if ("비".equals(code)) return R.drawable.widget_fill_off;
        if ("휴".equals(code)) return R.drawable.widget_fill_rest;
        return R.drawable.widget_chip_today;
    }

    static String dateLabel(Calendar c) {
        int m = c.get(Calendar.MONTH) + 1;
        int d = c.get(Calendar.DAY_OF_MONTH);
        return m + "월 " + d + "일 " + ShiftPlan.DOW[c.get(Calendar.DAY_OF_WEEK) - 1];
    }

    static String nextOffHeadline(ShiftPlan plan, Calendar today) {
        int d = plan.daysToNextOff(today, 400);
        if (d < 0) return "다음 비번 —";
        if (d == 0) return "오늘 비번";
        if (d == 1) return "내일 비번";
        return "다음 비번 D-" + d;
    }

    static String nextOffDate(ShiftPlan plan, Calendar today) {
        int d = plan.daysToNextOff(today, 400);
        if (d < 0) return "";
        Calendar n = ShiftPlan.addDays(today, d);
        return (n.get(Calendar.MONTH) + 1) + "/" + n.get(Calendar.DAY_OF_MONTH)
                + " " + ShiftPlan.DOW[n.get(Calendar.DAY_OF_WEEK) - 1];
    }

    static String nextOffLine(ShiftPlan plan, Calendar today) {
        int d = plan.daysToNextOff(today, 400);
        if (d < 0) return "다음 비번 —";
        String head = nextOffHeadline(plan, today);
        return head + " · " + nextOffDate(plan, today);
    }

    /* ---------- 탭 → 앱 열기 ---------- */

    static void bindTap(Context context, RemoteViews v) {
        Intent i = new Intent(context, MainActivity.class);
        i.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP);
        PendingIntent pi = PendingIntent.getActivity(context, 0, i,
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        v.setOnClickPendingIntent(R.id.widget_root, pi);
    }

    /* ---------- 날짜가 바뀌면 다시 그리기 ---------- */

    static void scheduleNextMidnight(Context context) {
        AlarmManager am = (AlarmManager) context.getSystemService(Context.ALARM_SERVICE);
        if (am == null) return;
        Calendar next = Calendar.getInstance();
        next.add(Calendar.DAY_OF_MONTH, 1);
        next.set(Calendar.HOUR_OF_DAY, 0);
        next.set(Calendar.MINUTE, 5);
        next.set(Calendar.SECOND, 0);
        next.set(Calendar.MILLISECOND, 0);
        try {
            am.set(AlarmManager.RTC, next.getTimeInMillis(), refreshIntent(context));
        } catch (Exception ignored) {
        }
    }

    static void cancelMidnight(Context context) {
        AlarmManager am = (AlarmManager) context.getSystemService(Context.ALARM_SERVICE);
        if (am == null) return;
        try {
            am.cancel(refreshIntent(context));
        } catch (Exception ignored) {
        }
    }

    private static PendingIntent refreshIntent(Context context) {
        Intent i = new Intent(context, ShiftTodayWidgetProvider.class);
        i.setAction(ACTION_REFRESH);
        return PendingIntent.getBroadcast(context, 1, i,
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
    }
}
