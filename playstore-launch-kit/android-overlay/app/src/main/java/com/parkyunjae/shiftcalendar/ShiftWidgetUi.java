package com.parkyunjae.shiftcalendar;

import android.app.AlarmManager;
import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.os.Build;
import android.os.Bundle;
import android.util.TypedValue;
import android.view.View;
import android.widget.RemoteViews;

import java.util.Calendar;

/**
 * 위젯 12종(+이전 버전 2종)의 화면을 만들고(RemoteViews) 갱신 시각을 예약한다.
 *
 * 원칙: 어떤 경우에도 "런처가 그릴 수 있는 RemoteViews" 를 넘긴다.
 *  - RemoteViews 는 @RemoteView 가 붙은 클래스(LinearLayout·FrameLayout·RelativeLayout·TextView·
 *    ImageView·Button·ProgressBar·GridLayout·StackView·ViewFlipper 등)만 inflate 한다.
 *    android.view.View / android.widget.Space 는 목록에 없어서 <View> 를 쓰면
 *    런처에서 InflateException → "위젯을 로드할 수 없습니다" 가 된다(1.1.0 의 실제 버그).
 *  - 한 위젯을 그리다 터져도 다른 위젯은 그려지게 위젯마다 try-catch 로 격리한다.
 *  - 그래도 비면 safeViews() 로 떨어져 위젯 자체는 뜨게 한다.
 *
 * v1.3.0
 *  · 머리줄: ⚙ 설정 · ‹ 2026. 12 › · ↻ 새로고침 (모든 위젯)
 *  · 공휴일 이름(빨간 글씨) · 오늘 칸 파란 테두리 · 위쪽 정렬로 주 사이를 시원하게
 *  · 위젯 설정(배경 투명도·라이트/다크·공휴일 이름·메모 점)을 WidgetPrefs 에서 읽어 그린다
 *
 * v1.3.2
 *  · ⚙ 설정의 「글자 크기」(기본/크게/더 크게)를 위젯 12종에 그대로 적용한다 —
 *    RemoteViews.setTextViewTextSize(id, SP, 기준sp×배율). 기준sp 는 WidgetTextSizes 가 갖고 있고,
 *    배율이 1.0(기본)이면 아예 호출하지 않는다(XML 그대로).
 *
 * 레이아웃은 tools/gen-widget-layouts.py 가 만든다(칸마다 뷰를 미리 만들어 두고 id 로 채운다).
 */
final class ShiftWidgetUi {

    static final String ACTION_REFRESH = "com.parkyunjae.shiftcalendar.action.WIDGET_REFRESH";
    static final String ACTION_MONTH_PREV = "com.parkyunjae.shiftcalendar.action.WIDGET_MONTH_PREV";
    static final String ACTION_MONTH_NEXT = "com.parkyunjae.shiftcalendar.action.WIDGET_MONTH_NEXT";
    static final String EXTRA_WIDGET_ID = "com.parkyunjae.shiftcalendar.extra.WIDGET_ID";

    private static final String MONTH_KEY = "month_";      // + widgetId
    private static final int MONTH_LIMIT = 24;             // 앞뒤 24개월까지만 이동

    /** 갱신 대상이 되는 모든 위젯 프로바이더 */
    static final Class<?>[] PROVIDERS = {
            MonthWidgetProvider.class,
            MonthSmallWidgetProvider.class,
            WeekWidgetProvider.class,
            FourDayWidgetProvider.class,
            ThreeDayWidgetProvider.class,
            TwoDayWidgetProvider.class,
            OneDayWidgetProvider.class,
            TeamWeekWidgetProvider.class,
            TeamMonthWidgetProvider.class,
            TeamFourDayWidgetProvider.class,
            ShiftTodayWidgetProvider.class,
            ShiftWeekWidgetProvider.class
    };

    private static final String FALLBACK = "앱을 열어 근무표를 확인하세요";

    private ShiftWidgetUi() {
    }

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

        ShiftPlan plan;
        try {
            plan = ShiftPlan.load(context);
        } catch (Throwable t) {
            plan = ShiftPlan.empty();
        }
        Calendar today = Calendar.getInstance();
        P palette;
        try {
            palette = palette(context);
        } catch (Throwable t) {
            palette = null;
        }

        for (int k = 0; k < PROVIDERS.length; k++) {
            Class<?> provider = PROVIDERS[k];
            int[] ids = idsOf(manager, context, provider);
            for (int i = 0; i < ids.length; i++) {
                RemoteViews views = null;
                try {
                    views = render(context, manager, provider, plan, today, palette, ids[i]);
                } catch (Throwable t) {
                    views = null;
                }
                if (views == null) views = safeViews(context, FALLBACK);
                if (views != null) {
                    try {
                        manager.updateAppWidget(ids[i], views);
                    } catch (Throwable ignored) {
                    }
                }
            }
        }
    }

    /** onUpdate 자체가 실패했을 때 — 최소한 안전 레이아웃이라도 그려 둔다. */
    static void updateFallback(Context context, AppWidgetManager manager, int[] appWidgetIds) {
        if (context == null || manager == null || appWidgetIds == null) return;
        RemoteViews views = safeViews(context, FALLBACK);
        if (views == null) return;
        for (int i = 0; i < appWidgetIds.length; i++) {
            try {
                manager.updateAppWidget(appWidgetIds[i], views);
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

    /** 무조건 inflate 되는 안전 레이아웃 (initialLayout 과 같은 파일). */
    static RemoteViews safeViews(Context context, String message) {
        if (context == null) return null;
        RemoteViews v;
        try {
            v = new RemoteViews(context.getPackageName(), R.layout.widget_shift_safe);
        } catch (Throwable t) {
            return null;
        }
        try {
            v.setTextViewText(R.id.w_safe_title, context.getString(R.string.widget_label_today_short));
        } catch (Throwable ignored) {
        }
        try {
            v.setTextViewText(R.id.w_safe_body, message == null ? "" : message);
        } catch (Throwable ignored) {
        }
        try {
            bindTap(context, v);
        } catch (Throwable ignored) {
        }
        return v;
    }

    /* ---------- 위젯별 그리기 ---------- */

    private static RemoteViews render(Context context, AppWidgetManager manager, Class<?> provider,
                                      ShiftPlan plan, Calendar today, P p, int widgetId) {
        if (p == null) p = palette(context);
        if (provider == MonthWidgetProvider.class) return month(context, plan, today, p, widgetId, false);
        if (provider == MonthSmallWidgetProvider.class) return month(context, plan, today, p, widgetId, true);
        if (provider == WeekWidgetProvider.class) return week7(context, plan, today, p, widgetId);
        if (provider == FourDayWidgetProvider.class) return fourDay(context, plan, today, p, widgetId);
        if (provider == ThreeDayWidgetProvider.class) return threeDay(context, plan, today, p, widgetId);
        if (provider == TwoDayWidgetProvider.class) return twoDay(context, plan, today, p, widgetId, false);
        if (provider == OneDayWidgetProvider.class) return oneDay(context, plan, today, p, widgetId, true);
        if (provider == TeamWeekWidgetProvider.class) return teamWeek(context, plan, today, p, widgetId);
        if (provider == TeamMonthWidgetProvider.class) return teamMonth(context, manager, plan, today, p, widgetId);
        if (provider == TeamFourDayWidgetProvider.class) return teamFourDay(context, plan, today, p, widgetId);
        if (provider == ShiftTodayWidgetProvider.class) return legacyToday(context, plan, today, p, widgetId);
        if (provider == ShiftWeekWidgetProvider.class) return legacyWeek(context, manager, widgetId, plan, today, p);
        return safeViews(context, FALLBACK);
    }

    /* ---------- 1·2. 한달 달력 (4×4 / 3×2) ---------- */

    private static RemoteViews month(Context context, ShiftPlan plan, Calendar today, P p,
                                     int widgetId, boolean compact) {
        Calendar first = ShiftPlan.firstOfMonth(today, monthOffset(context, widgetId));
        int layoutRes = compact ? R.layout.widget_month_small : R.layout.widget_month;
        RemoteViews v = inflate(context, layoutRes, p);
        bindCard(v, p);
        bindTap(context, v);

        int[] head = compact ? WidgetIds.SMALL_HEAD : WidgetIds.MONTH_HEAD;
        paintHeader(context, v,
                compact ? MonthSmallWidgetProvider.class : MonthWidgetProvider.class,
                widgetId, head, monthTitle(first), p,
                compact ? 3 : 1, compact ? 4 : 2);

        int[] cellIds = compact ? WidgetIds.SMALL_CELL : WidgetIds.MONTH_CELL;
        int[] dateIds = compact ? WidgetIds.SMALL_DATE : WidgetIds.MONTH_DATE;
        int[] holIds = compact ? WidgetIds.SMALL_HOL : WidgetIds.MONTH_HOL;
        int[] badgeIds = compact ? WidgetIds.SMALL_BADGE : WidgetIds.MONTH_BADGE;
        int[] discIds = compact ? WidgetIds.SMALL_DISC : WidgetIds.MONTH_DISC;
        int[] rowIds = compact ? WidgetIds.SMALL_ROW : WidgetIds.MONTH_ROW;
        int[] dowIds = compact ? WidgetIds.SMALL_DOW : WidgetIds.MONTH_DOW;
        int[] dotIds = compact ? null : WidgetIds.MONTH_DOT;

        paintDowLabels(v, dowIds, p);

        int firstDow = first.get(Calendar.DAY_OF_WEEK) - Calendar.SUNDAY;   // 0=일
        int days = first.getActualMaximum(Calendar.DAY_OF_MONTH);
        int rows = (firstDow + days + 6) / 7;
        boolean showHoliday = WidgetPrefs.showHoliday(context);
        boolean showMemo = WidgetPrefs.showMemo(context);

        for (int i = 0; i < 42; i++) {
            int dayNum = i - firstDow + 1;
            Calendar day = ShiftPlan.addDays(first, dayNum - 1);
            boolean inMonth = dayNum >= 1 && dayNum <= days;
            paintMonthCell(context, v, p, plan, cellIds[i], dateIds[i], holIds[i],
                    badgeIds[i], discIds[i], dotIds == null ? 0 : dotIds[i],
                    day, plan.codeAt(day), inMonth, ShiftPlan.sameDay(day, today),
                    showHoliday && !compact, showMemo);
        }
        for (int r = 0; r < 6; r++) {
            v.setViewVisibility(rowIds[r], r < rows ? View.VISIBLE : View.GONE);
        }
        applyTextScale(v, layoutRes, p);
        return v;
    }

    private static void paintMonthCell(Context context, RemoteViews v, P p, ShiftPlan plan,
                                       int cellId, int dateId, int holId, int badgeId, int discId,
                                       int dotId, Calendar day, String code, boolean inMonth,
                                       boolean isToday, boolean showHolidayName, boolean showMemo) {
        int bg;
        if (!inMonth) bg = p.cellOut;
        else if (isToday) bg = p.cellToday;
        else bg = R.drawable.w_cell_none;
        v.setInt(cellId, "setBackgroundResource", bg);

        int month = day.get(Calendar.MONTH) + 1;
        int dayOfMonth = day.get(Calendar.DAY_OF_MONTH);
        /* 색은 '공휴일 이름 표시' 설정과 상관없이 늘 빨갛게 — 이름만 설정으로 끈다(칸이 좁은 위젯 포함). */
        String holiday = Holidays.hasYear(day.get(Calendar.YEAR)) ? Holidays.nameOf(day) : null;

        /* 날짜 글자 — 1일은 "12.01" 처럼 달을 붙여 달 경계를 보여 준다(참고 디자인).
           다만 그 날이 공휴일이면 이름이 함께 들어가야 해서 숫자만 쓴다("1 삼일절"). */
        String text = dayOfMonth == 1 && holiday == null
                ? pad2(month) + "." + pad2(dayOfMonth)
                : String.valueOf(dayOfMonth);
        v.setTextViewText(dateId, text);

        int dateColor;
        if (holiday != null) {
            dateColor = inMonth ? p.holiday : withAlpha(p.holiday, 165);
        } else if (!inMonth) {
            dateColor = p.outText;
        } else if (isToday) {
            dateColor = p.text;
        } else {
            dateColor = dowColor(p, day);
        }
        v.setTextColor(dateId, dateColor);

        if (holId != 0) {
            v.setTextViewText(holId, (showHolidayName && holiday != null) ? holiday : "");
            v.setTextColor(holId, inMonth ? p.holiday : withAlpha(p.holiday, 165));
        }

        paintBadge(v, p, badgeId, discId, code, inMonth);

        if (dotId != 0) {
            String memo = plan == null ? "" : plan.memoAt(day);
            boolean has = showMemo && memo != null && memo.trim().length() > 0;
            v.setTextColor(dotId, p.dot);
            v.setViewVisibility(dotId, has ? View.VISIBLE : View.INVISIBLE);
        }
    }

    /** 요일 줄 색 — 일요일 빨강, 토요일 파랑, 나머지 회색(참고 디자인). */
    private static void paintDowLabels(RemoteViews v, int[] ids, P p) {
        if (ids == null) return;
        for (int i = 0; i < ids.length && i < 7; i++) {
            int color = p.dim;
            if (i == 0) color = p.sun;
            else if (i == 6) color = p.sat;
            v.setTextColor(ids[i], color);
        }
    }

    /* ---------- 3. 일주일 (4×1) ---------- */

    private static RemoteViews week7(Context context, ShiftPlan plan, Calendar today, P p, int widgetId) {
        RemoteViews v = inflate(context, R.layout.widget_week7, p);
        bindCard(v, p);
        bindTap(context, v);
        paintHeader(context, v, WeekWidgetProvider.class, widgetId, WidgetIds.WEEK_HEAD,
                monthTitle(today), p, 0, 0);

        boolean showHoliday = WidgetPrefs.showHoliday(context);
        for (int i = 0; i < 7; i++) {
            Calendar day = ShiftPlan.addDays(today, i);
            boolean isToday = i == 0;
            String holiday = showHoliday && Holidays.hasYear(day.get(Calendar.YEAR))
                    ? Holidays.nameOf(day) : null;
            paintDayStack(v, p, WidgetIds.WEEK_CELL[i], WidgetIds.WEEK_DATE[i],
                    WidgetIds.WEEK_DOW[i], WidgetIds.WEEK_BADGE[i], WidgetIds.WEEK_DISC[i],
                    day, plan.codeAt(day), isToday, holiday);
        }
        return v;
    }

    /* ---------- 4. 4일 (2×2) ---------- */

    private static RemoteViews fourDay(Context context, ShiftPlan plan, Calendar today, P p, int widgetId) {
        RemoteViews v = inflate(context, R.layout.widget_four_day, p);
        bindCard(v, p);
        bindTap(context, v);
        paintHeader(context, v, FourDayWidgetProvider.class, widgetId, WidgetIds.FOUR_HEAD,
                monthTitle(today), p, 0, 0);

        boolean showHoliday = WidgetPrefs.showHoliday(context);
        for (int i = 0; i < 4; i++) {
            Calendar day = ShiftPlan.addDays(today, i);
            String holiday = showHoliday && Holidays.hasYear(day.get(Calendar.YEAR))
                    ? Holidays.nameOf(day) : null;
            paintDayStack(v, p, WidgetIds.FOUR_CELL[i], WidgetIds.FOUR_DATE[i],
                    WidgetIds.FOUR_DOW[i], WidgetIds.FOUR_BADGE[i], WidgetIds.FOUR_DISC[i],
                    day, plan.codeAt(day), i == 0, holiday);
        }
        return v;
    }

    /* ---------- 6. 2일 (2×1) ---------- */

    private static RemoteViews twoDay(Context context, ShiftPlan plan, Calendar today, P p,
                                      int widgetId, boolean compact) {
        RemoteViews v = inflate(context, R.layout.widget_two_day, p);
        bindCard(v, p);
        bindTap(context, v);
        paintHeader(context, v, TwoDayWidgetProvider.class, widgetId, WidgetIds.TWO_HEAD,
                monthTitle(today), p, 0, 0);

        boolean showHoliday = WidgetPrefs.showHoliday(context);
        for (int i = 0; i < 2; i++) {
            Calendar day = ShiftPlan.addDays(today, i);
            String holiday = showHoliday && Holidays.hasYear(day.get(Calendar.YEAR))
                    ? Holidays.nameOf(day) : null;
            paintDayStack(v, p, WidgetIds.TWO_CELL[i], WidgetIds.TWO_DATE[i],
                    WidgetIds.TWO_DOW[i], WidgetIds.TWO_BADGE[i], WidgetIds.TWO_DISC[i],
                    day, plan.codeAt(day), i == 0, holiday);
        }
        return v;
    }

    /* ---------- 7. 하루 (1×1) ---------- */

    private static RemoteViews oneDay(Context context, ShiftPlan plan, Calendar today, P p,
                                      int widgetId, boolean compact) {
        RemoteViews v = inflate(context, R.layout.widget_one_day, p);
        bindCard(v, p);
        bindTap(context, v);
        paintHeader(context, v, OneDayWidgetProvider.class, widgetId, WidgetIds.ONE_HEAD,
                monthTitle(today), p, 0, 0);

        String code = plan.codeAt(today);
        v.setTextViewText(R.id.od_d, monthDay(today));
        v.setTextColor(R.id.od_d, p.text);
        v.setTextViewText(R.id.od_w, ShiftPlan.DOW[today.get(Calendar.DAY_OF_WEEK) - 1]);
        v.setTextColor(R.id.od_w, p.dim);
        paintBadge(v, p, R.id.od_b, R.id.od_bc, code, true);
        return v;
    }

    /* ---------- 5. 3일 + 메모 (3×2) ---------- */

    private static RemoteViews threeDay(Context context, ShiftPlan plan, Calendar today, P p, int widgetId) {
        RemoteViews v = inflate(context, R.layout.widget_three_day, p);
        bindCard(v, p);
        bindTap(context, v);
        paintHeader(context, v, ThreeDayWidgetProvider.class, widgetId, WidgetIds.THREE_HEAD,
                monthTitle(today), p, 0, 0);

        String none = context.getString(R.string.widget_memo_none);
        for (int i = 0; i < 3; i++) {
            Calendar day = ShiftPlan.addDays(today, i);
            String code = plan.codeAt(day);
            v.setTextViewText(WidgetIds.THREE_DATE[i],
                    monthDay(day) + " (" + ShiftPlan.DOW[day.get(Calendar.DAY_OF_WEEK) - 1] + ")");
            v.setTextColor(WidgetIds.THREE_DATE[i], i == 0 ? p.text : dowColor(p, day));
            paintBadge(v, p, WidgetIds.THREE_BADGE[i], WidgetIds.THREE_DISC[i], code, true);

            String memo = plan.memoAt(day);
            boolean has = memo != null && memo.trim().length() > 0;
            v.setTextViewText(WidgetIds.THREE_MEMO[i], has ? memo : none);
            v.setTextColor(WidgetIds.THREE_MEMO[i], has ? p.text : p.none);
        }
        return v;
    }

    /* ---------- 8. 동료 7일 (4×2) ---------- */

    private static RemoteViews teamWeek(Context context, ShiftPlan plan, Calendar today, P p, int widgetId) {
        RemoteViews v = inflate(context, R.layout.widget_team_week, p);
        bindCard(v, p);
        bindTap(context, v);
        paintHeader(context, v, TeamWeekWidgetProvider.class, widgetId, WidgetIds.TEAM_WEEK_HEAD,
                monthTitle(today), p, 0, 0);
        for (int i = 0; i < 7; i++) {
            Calendar day = ShiftPlan.addDays(today, i);
            boolean isToday = i == 0;
            v.setTextViewText(WidgetIds.TEAM_WEEK_DATE[i], String.valueOf(day.get(Calendar.DAY_OF_MONTH)));
            v.setTextColor(WidgetIds.TEAM_WEEK_DATE[i], isToday ? p.text : dowColor(p, day));
            for (int t = 0; t < 4; t++) {
                paintBadge(v, p, WidgetIds.TEAM_WEEK_BADGE[t * 7 + i], WidgetIds.TEAM_WEEK_DISC[t * 7 + i],
                        plan.teamCodeAt(day, t), true);
            }
        }
        paintTeamLetters(v, p, plan, WidgetIds.TEAM_WEEK_LETTER, 0);
        return v;
    }

    /* ---------- 10. 동료 4일 (2×2) ---------- */

    private static RemoteViews teamFourDay(Context context, ShiftPlan plan, Calendar today, P p, int widgetId) {
        RemoteViews v = inflate(context, R.layout.widget_team_four_day, p);
        bindCard(v, p);
        bindTap(context, v);
        paintHeader(context, v, TeamFourDayWidgetProvider.class, widgetId, WidgetIds.TEAM_FOUR_HEAD,
                monthTitle(today), p, 0, 0);
        for (int i = 0; i < 4; i++) {
            Calendar day = ShiftPlan.addDays(today, i);
            boolean isToday = i == 0;
            v.setTextViewText(WidgetIds.TEAM_FOUR_DATE[i], String.valueOf(day.get(Calendar.DAY_OF_MONTH)));
            v.setTextColor(WidgetIds.TEAM_FOUR_DATE[i], isToday ? p.text : dowColor(p, day));
            for (int t = 0; t < 4; t++) {
                paintBadge(v, p, WidgetIds.TEAM_FOUR_BADGE[t * 4 + i], WidgetIds.TEAM_FOUR_DISC[t * 4 + i],
                        plan.teamCodeAt(day, t), true);
            }
        }
        paintTeamLetters(v, p, plan, WidgetIds.TEAM_FOUR_LETTER, 0);
        return v;
    }

    /* ---------- 9. 동료 한달 (4×4) ---------- */

    private static RemoteViews teamMonth(Context context, AppWidgetManager manager, ShiftPlan plan,
                                         Calendar today, P p, int widgetId) {
        RemoteViews v = inflate(context, R.layout.widget_team_month, p);
        bindCard(v, p);
        bindTap(context, v);
        Calendar first = ShiftPlan.firstOfMonth(today, monthOffset(context, widgetId));
        paintHeader(context, v, TeamMonthWidgetProvider.class, widgetId, WidgetIds.TEAM_MONTH_HEAD,
                monthTitle(first), p, 5, 6);

        int firstDow = first.get(Calendar.DAY_OF_WEEK) - Calendar.SUNDAY;
        int days = first.getActualMaximum(Calendar.DAY_OF_MONTH);
        int weeks = (firstDow + days + 6) / 7;
        int blocks = Math.min(weeks, maxBlocks(manager, widgetId));
        if (blocks < 1) blocks = 1;

        for (int b = 0; b < 4; b++) {
            if (b >= blocks) {
                v.setViewVisibility(WidgetIds.TEAM_MONTH_BLOCK[b], View.GONE);
                continue;
            }
            v.setViewVisibility(WidgetIds.TEAM_MONTH_BLOCK[b], View.VISIBLE);
            Calendar weekStart = ShiftPlan.addDays(first, -firstDow + b * 7);
            for (int c = 0; c < 7; c++) {
                Calendar day = ShiftPlan.addDays(weekStart, c);
                int id = WidgetIds.TEAM_MONTH_DATE[b * 7 + c];
                boolean isToday = ShiftPlan.sameDay(day, today);
                v.setTextViewText(id, String.valueOf(day.get(Calendar.DAY_OF_MONTH)));
                v.setTextColor(id, isToday ? p.text : dowColor(p, day));
                for (int t = 0; t < 4; t++) {
                    paintBadge(v, p, WidgetIds.TEAM_MONTH_BADGE[(b * 4 + t) * 7 + c],
                            WidgetIds.TEAM_MONTH_DISC[(b * 4 + t) * 7 + c],
                            plan.teamCodeAt(day, t), true);
                }
            }
            paintTeamLetters(v, p, plan, WidgetIds.TEAM_MONTH_LETTER, b * 4);
        }
        return v;
    }

    /** 4×4 위젯 높이에 맞춰 보여 줄 주(블록) 수. 기본 2주, 키우면 최대 4주. */
    private static int maxBlocks(AppWidgetManager manager, int widgetId) {
        int h = 0;
        try {
            Bundle o = manager.getAppWidgetOptions(widgetId);
            if (o != null) {
                int max = o.getInt(AppWidgetManager.OPTION_APPWIDGET_MAX_HEIGHT, 0);
                int min = o.getInt(AppWidgetManager.OPTION_APPWIDGET_MIN_HEIGHT, 0);
                h = Math.max(max, min);
            }
        } catch (Throwable ignored) {
        }
        /* 한 블록(1주)에 날짜줄 + 4조 줄이 들어가야 한다.
           v1.3.2 에서 뱃지를 17.5 → 19dp, 날짜를 8.5 → 10sp 로 키워 블록 하나에 약 88dp 가 필요하고,
           블록 사이 여백 5dp 를 더하면 한 주에 93dp 다. 2주 219 · 3주 312 · 4주 405dp 이므로
           주 수를 고르는 기준을 312/405 로 올렸다(예전 285/365 로 두면 3~4주에서 뱃지 아래가 잘린다). */
        if (h >= 405) return 4;
        if (h >= 312) return 3;
        return 2;
    }

    /** 조 이름(A·B·C·D) — 내 조는 노란 알약으로 표시. offset 은 id 배열 시작 위치. */
    private static void paintTeamLetters(RemoteViews v, P p, ShiftPlan plan, int[] ids, int offset) {
        int mine = plan.teamIndex();
        for (int t = 0; t < 4; t++) {
            int idx = offset + t;
            if (idx < 0 || idx >= ids.length) continue;
            boolean isMine = t == mine;
            v.setTextViewText(ids[idx], ShiftPlan.TEAM_NAMES[t]);
            v.setTextColor(ids[idx], isMine ? p.text : p.dim);
            v.setInt(ids[idx], "setBackgroundResource",
                    isMine ? R.drawable.w_letter_me : R.drawable.w_cell_none);
        }
    }

    /* ---------- 공통 칸 그리기 ---------- */

    /** 날짜 + 요일 + 뱃지가 세로로 쌓인 칸 (일주일·4일·2일 위젯). */
    private static void paintDayStack(RemoteViews v, P p, int cellId, int dateId, int dowId, int badgeId,
                                      int discId, Calendar day, String code, boolean isToday,
                                      String holiday) {
        v.setInt(cellId, "setBackgroundResource",
                isToday ? p.cellToday : R.drawable.w_cell_none);
        v.setTextViewText(dateId, monthDay(day));
        if (holiday != null && !isToday) {
            v.setTextColor(dateId, p.holiday);
        } else {
            v.setTextColor(dateId, isToday ? p.text : dowColor(p, day));
        }
        v.setTextViewText(dowId, ShiftPlan.DOW[day.get(Calendar.DAY_OF_WEEK) - 1]);
        v.setTextColor(dowId, isToday ? p.text : p.dim);
        paintBadge(v, p, badgeId, discId, code, true);
    }

    /**
     * 근무 뱃지.
     *  - 주·야: 흰 원(ImageView)을 사용자가 고른 색으로 칠하고, 원 안 글자는 대비색으로.
     *  - 비·휴: 원 없이 고른 색 글씨만(카드에서 잘 보이게 보정된 색).
     *  - 미지정: 글자를 지우고 원을 투명하게.
     *
     * 색칠은 ImageView.setColorFilter(int) — @RemotableViewMethod 라서 RemoteViews 가
     * 그대로 호출할 수 있다(뷰를 직접 만들 수 없는 위젯에서 색을 바꾸는 방법).
     */
    private static void paintBadge(RemoteViews v, P p, int textId, int discId, String code, boolean inMonth) {
        if (code == null || code.length() == 0) {
            v.setTextViewText(textId, "");
            if (discId != 0) {
                try {
                    v.setInt(discId, "setImageAlpha", 0);
                } catch (Throwable ignored) {
                }
            }
            return;
        }
        v.setTextViewText(textId, code);
        ShiftColors c = p.sc;
        int disc = c.discOf(code);
        if (disc != 0) {
            int bg = inMonth ? disc : ShiftColors.mix(disc, p.cardTone, 0.58f);
            int ink = inMonth ? c.inkOnDisc(code) : ShiftColors.contrastInk(bg);
            if (discId != 0) {
                try {
                    v.setInt(discId, "setColorFilter", bg);
                    v.setInt(discId, "setImageAlpha", inMonth ? 255 : 190);
                } catch (Throwable ignored) {
                }
            }
            v.setTextColor(textId, inMonth ? ink : ShiftColors.withAlpha(ink, 210));
        } else {
            if (discId != 0) {
                try {
                    v.setInt(discId, "setImageAlpha", 0);
                } catch (Throwable ignored) {
                }
            }
            v.setTextColor(textId, inMonth ? c.inkOnCard(code) : p.outOff);
        }
    }

    private static int dowColor(P p, Calendar day) {
        int dow = day.get(Calendar.DAY_OF_WEEK);
        if (dow == Calendar.SUNDAY) return p.sun;
        if (dow == Calendar.SATURDAY) return p.sat;
        return p.text;
    }

    private static String monthDay(Calendar day) {
        return (day.get(Calendar.MONTH) + 1) + "." + day.get(Calendar.DAY_OF_MONTH);
    }

    /** "2026. 12" — 참고 디자인처럼 마침표 뒤에 한 칸 띄운다. */
    private static String monthTitle(Calendar first) {
        return first.get(Calendar.YEAR) + ". " + (first.get(Calendar.MONTH) + 1);
    }

    private static String pad2(int v) {
        return (v < 10 ? "0" : "") + v;
    }

    private static int withAlpha(int color, int alpha) {
        return ShiftColors.withAlpha(color, alpha);
    }

    /* ---------- 색 ---------- */

    private static final class P {
        boolean dark;
        int text;
        int dim;
        int none;
        int sun;
        int sat;
        int off;
        int rest;
        int onDay;
        int outText;
        int outOff;
        int holiday;
        int dot;
        int icon;
        /** ⚙ 설정의 「글자 크기」 배율 (1.0 = 기본) */
        float textScale = 1f;
        /** 이전/다음 달 뱃지를 흐리게 섞을 때 쓰는 바탕색 */
        int cardTone;
        int card;
        int cellOut;
        int cellToday;
        ShiftColors sc;
    }

    private static P palette(Context context) {
        P p = new P();
        p.dark = WidgetPrefs.dark(context);
        try {
            p.textScale = WidgetPrefs.textScale(context);
        } catch (Throwable ignored) {
        }
        if (p.dark) {
            p.text = 0xFFF3F5F7;
            p.dim = 0xFF9BA4AF;
            p.none = 0xFF6B7280;
            p.sun = 0xFFFF7A6B;
            p.sat = 0xFF7FA9F5;
            p.holiday = 0xFFFF8A75;
            p.dot = 0xFFFBBF24;
            p.icon = 0xFFC9D0D8;
            p.outText = ShiftColors.withAlpha(0xFFF3F5F7, 90);
            p.outOff = ShiftColors.withAlpha(0xFFF3F5F7, 80);
            p.cardTone = 0xFF1C1F24;
        } else {
            p.text = color(context, R.color.widget_text);
            p.dim = color(context, R.color.widget_dim);
            p.none = color(context, R.color.widget_none);
            p.sun = color(context, R.color.w_sun);
            p.sat = color(context, R.color.w_sat);
            p.holiday = color(context, R.color.w_holiday);
            p.dot = color(context, R.color.w_dot);
            p.icon = color(context, R.color.w_light_icon);
            p.outText = color(context, R.color.w_out_text);
            p.outOff = color(context, R.color.w_out_off);
            p.cardTone = 0xFFFFFFFF;
        }
        p.off = color(context, R.color.w_off_text);
        p.rest = color(context, R.color.w_rest_text);
        p.onDay = color(context, R.color.w_badge_day_text);
        try {
            p.card = WidgetPrefs.cardDrawable(context);
            p.cellOut = WidgetPrefs.cellOutDrawable(context);
            p.cellToday = WidgetPrefs.cellTodayDrawable(context);
        } catch (Throwable t) {
            p.card = R.drawable.w_card;
            p.cellOut = R.drawable.w_cell_out;
            p.cellToday = R.drawable.w_cell_today;
        }
        /* 사용자가 고른 근무 색(앱 → payload → SharedPreferences) */
        try {
            p.sc = ShiftColors.load(context);
        } catch (Throwable t) {
            p.sc = ShiftColors.defaults();
        }
        return p;
    }

    /** getColor(int) 는 deprecated 지만 모든 API 에서 동작한다. 실패하면 검정. */
    private static int color(Context context, int id) {
        try {
            return context.getResources().getColor(id);
        } catch (Throwable t) {
            return Color.BLACK;
        }
    }

    /** 카드 배경(투명도·테마)을 입힌다. */
    private static void bindCard(RemoteViews v, P p) {
        try {
            v.setInt(R.id.widget_root, "setBackgroundResource", p.card);
        } catch (Throwable ignored) {
        }
    }

    /* ---------- 글자 크기 (v1.3.2 · ⚙ 설정의 기본/크게/더 크게) ---------- */

    /** RemoteViews 를 만들고, 설정된 글자 배율을 바로 입힌다. */
    private static RemoteViews inflate(Context context, int layoutRes, P p) {
        RemoteViews v = new RemoteViews(context.getPackageName(), layoutRes);
        applyTextScale(v, layoutRes, p);
        return v;
    }

    /**
     * 글자 크기 배율 적용 — RemoteViews 는 레이아웃을 다시 만들 수 없어서,
     * 이미 만든 TextView 의 글자 크기만 바꿔 준다.
     *
     *   RemoteViews.setTextViewTextSize(viewId, COMPLEX_UNIT_SP, 기준sp × 배율)
     *
     * 이 API 는 리플렉션이 아니라 **전용 액션**(AOSP RemoteViews.TextViewSizeAction)이
     * TextView.setTextSize(unit, size) 를 직접 호출한다. 그래서 setTextSize(int, float) 에
     * @RemotableViewMethod 가 없어도 어느 API 에서나 동작한다 (setFloat 리플렉션 경로를 쓰지 않음).
     * 기준sp 는 레이아웃 XML 의 android:textSize 이고, WidgetTextSizes 가 그 값을 그대로 갖고 있다.
     *
     *  · 배율 1.0(기본)이면 아예 호출하지 않는다 — XML 이 그린 그대로라 위험 요소가 없다.
     *  · 뱃지 원 안 글자는 원 지름이 dp 로 고정이라 배율을 65%만 준다(넘치지 않게).
     */
    private static void applyTextScale(RemoteViews v, int layoutRes, P p) {
        if (v == null || p == null) return;
        float k = p.textScale;
        if (k < 0.5f || Math.abs(k - 1f) < 0.01f) return;
        WidgetTextSizes.Entry[] refs = WidgetTextSizes.of(layoutRes);
        if (refs == null) return;
        for (int i = 0; i < refs.length; i++) {
            WidgetTextSizes.Entry e = refs[i];
            if (e == null || e.ids == null) continue;
            float f = e.inBox ? 1f + (k - 1f) * 0.65f : k;
            float sp = e.sp * f;
            for (int j = 0; j < e.ids.length; j++) {
                try {
                    v.setTextViewTextSize(e.ids[j], TypedValue.COMPLEX_UNIT_SP, sp);
                } catch (Throwable ignored) {
                    /* 한 뷰가 실패해도 나머지는 그린다 */
                }
            }
        }
    }

    /* ---------- 머리줄 (⚙ · 제목 · ↻) ---------- */

    /**
     * head 배열 순서(생성기 WidgetIds 참고)
     *   hero 4종: { 설정, 새로고침, ‹, 제목, › }
     *   mid  6종: { 설정, 새로고침, 제목 }
     *   mini 2종: { 설정, 새로고침 }
     */
    private static void paintHeader(Context context, RemoteViews v, Class<?> provider, int widgetId,
                                    int[] head, String title, P p, int prevSlot, int nextSlot) {
        if (head == null || head.length < 2) return;
        try {
            v.setInt(head[0], "setColorFilter", p.icon);
            v.setInt(head[1], "setColorFilter", p.icon);
        } catch (Throwable ignored) {
        }
        try {
            v.setOnClickPendingIntent(head[0], configIntent(context, widgetId));
        } catch (Throwable ignored) {
        }
        try {
            v.setOnClickPendingIntent(head[1], refreshIntent(context, provider, widgetId));
        } catch (Throwable ignored) {
        }
        if (head.length >= 5) {
            try {
                v.setTextViewText(head[3], title == null ? "" : title);
                v.setTextColor(head[3], p.text);
                v.setTextColor(head[2], p.dim);
                v.setTextColor(head[4], p.dim);
                v.setOnClickPendingIntent(head[2], monthIntent(context, provider, widgetId,
                        ACTION_MONTH_PREV, widgetId * 4 + prevSlot));
                v.setOnClickPendingIntent(head[4], monthIntent(context, provider, widgetId,
                        ACTION_MONTH_NEXT, widgetId * 4 + nextSlot));
            } catch (Throwable ignored) {
            }
        } else if (head.length == 3) {
            try {
                v.setTextViewText(head[2], title == null ? "" : title);
                v.setTextColor(head[2], p.dim);
            } catch (Throwable ignored) {
            }
        }
    }

    /** ⚙ → 위젯 설정 화면 */
    private static PendingIntent configIntent(Context context, int widgetId) {
        Intent i = new Intent(context, WidgetConfigActivity.class);
        i.putExtra(EXTRA_WIDGET_ID, widgetId);
        i.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP);
        int flags = PendingIntent.FLAG_UPDATE_CURRENT;
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) flags |= PendingIntent.FLAG_IMMUTABLE;
        return PendingIntent.getActivity(context, 100000 + widgetId, i, flags);
    }

    /** ↻ → 지금 바로 다시 그리기 */
    private static PendingIntent refreshIntent(Context context, Class<?> provider, int widgetId) {
        Intent i = new Intent(context, provider);
        i.setAction(ACTION_REFRESH);
        i.putExtra(EXTRA_WIDGET_ID, widgetId);
        int flags = PendingIntent.FLAG_UPDATE_CURRENT;
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) flags |= PendingIntent.FLAG_IMMUTABLE;
        return PendingIntent.getBroadcast(context, 200000 + widgetId, i, flags);
    }

    /* ---------- 달 이동 (‹ ›) ---------- */

    private static PendingIntent monthIntent(Context context, Class<?> provider, int widgetId,
                                             String action, int requestCode) {
        Intent i = new Intent(context, provider);
        i.setAction(action);
        i.putExtra(EXTRA_WIDGET_ID, widgetId);
        int flags = PendingIntent.FLAG_UPDATE_CURRENT;
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) flags |= PendingIntent.FLAG_IMMUTABLE;
        return PendingIntent.getBroadcast(context, requestCode, i, flags);
    }

    /** 위젯이 보여 주는 달 (0 = 이번 달). 위젯마다 따로 기억한다. */
    static int monthOffset(Context context, int widgetId) {
        try {
            SharedPreferences p = context.getSharedPreferences(ShiftPlan.PREFS, Context.MODE_PRIVATE);
            return p.getInt(MONTH_KEY + widgetId, 0);
        } catch (Throwable t) {
            return 0;
        }
    }

    static void shiftMonth(Context context, int widgetId, int delta) {
        int next = monthOffset(context, widgetId) + delta;
        if (next > MONTH_LIMIT) next = MONTH_LIMIT;
        if (next < -MONTH_LIMIT) next = -MONTH_LIMIT;
        try {
            SharedPreferences p = context.getSharedPreferences(ShiftPlan.PREFS, Context.MODE_PRIVATE);
            p.edit().putInt(MONTH_KEY + widgetId, next).apply();
        } catch (Throwable ignored) {
        }
    }

    /* ---------- 이전 버전 위젯 (2×2 · 이번 주) ---------- */

    private static RemoteViews legacyToday(Context context, ShiftPlan plan, Calendar today, P p, int widgetId) {
        RemoteViews v = inflate(context, R.layout.widget_shift_today, p);
        bindCard(v, p);
        bindTap(context, v);
        paintLegacyHeader(context, v, ShiftTodayWidgetProvider.class, widgetId, p,
                R.id.ls_cfg, R.id.ls_refresh);
        String code = plan.codeAt(today);
        v.setTextViewText(R.id.w_code, labelOf(context, code));
        v.setTextColor(R.id.w_code, legacyInk(context, p, code));
        v.setTextViewText(R.id.w_date, dateLabel(today));
        v.setTextColor(R.id.w_date, p.dim);
        v.setTextViewText(R.id.w_next, nextOffLine(plan, today));
        v.setTextColor(R.id.w_next, p.text);

        String memo = plan.memoAt(today);
        if (memo != null && memo.length() > 0) {
            v.setTextViewText(R.id.w_memo, memo);
            v.setTextColor(R.id.w_memo, p.none);
            v.setViewVisibility(R.id.w_memo, View.VISIBLE);
        } else {
            v.setViewVisibility(R.id.w_memo, View.GONE);
        }
        v.setTextViewText(R.id.w_head, context.getString(R.string.widget_head_today));
        v.setTextColor(R.id.w_head, p.dim);
        if (!plan.configured() && code.length() == 0) {
            v.setTextViewText(R.id.w_next, context.getString(R.string.widget_no_plan));
        }
        return v;
    }

    private static final int[] LEGACY_DOW_VIEWS = {
            R.id.w_d0, R.id.w_d1, R.id.w_d2, R.id.w_d3, R.id.w_d4, R.id.w_d5, R.id.w_d6
    };
    private static final int[] LEGACY_CODE_VIEWS = {
            R.id.w_c0, R.id.w_c1, R.id.w_c2, R.id.w_c3, R.id.w_c4, R.id.w_c5, R.id.w_c6
    };

    private static RemoteViews legacyWeek(Context context, AppWidgetManager manager, int widgetId,
                                          ShiftPlan plan, Calendar today, P p) {
        boolean tall = isTall(manager, widgetId);
        int layoutRes = tall ? R.layout.widget_shift_week_tall : R.layout.widget_shift_week;
        RemoteViews v = inflate(context, layoutRes, p);
        bindCard(v, p);
        bindTap(context, v);
        paintLegacyHeader(context, v, ShiftWeekWidgetProvider.class, widgetId, p,
                R.id.lw_cfg, R.id.lw_refresh);
        try {
            v.setTextColor(R.id.lw_title, p.dim);
        } catch (Throwable ignored) {
        }
        Calendar sunday = ShiftPlan.startOfWeek(today);
        String todayKey = ShiftPlan.keyOf(today);
        for (int i = 0; i < 7; i++) {
            Calendar day = ShiftPlan.addDays(sunday, i);
            String code = plan.codeAt(day);
            boolean isToday = todayKey.equals(ShiftPlan.keyOf(day));
            v.setTextViewText(LEGACY_DOW_VIEWS[i], ShiftPlan.DOW[i]);
            v.setTextColor(LEGACY_DOW_VIEWS[i], isToday ? p.text : p.dim);
            v.setTextViewText(LEGACY_CODE_VIEWS[i], code.length() == 0 ? "·" : code);
            /* 1.2.1 — 사용자가 고른 색을 그대로 쓴다(카드 위에서 읽히게 보정한 글자색).
               알약 배경은 중립색으로 둔다: 색은 글씨에만 칠해서 어떤 색을 골라도 읽힌다. */
            v.setInt(LEGACY_CODE_VIEWS[i], "setBackgroundResource",
                    isToday ? R.drawable.widget_chip_today : R.drawable.widget_chip_none);
            v.setTextColor(LEGACY_CODE_VIEWS[i], legacyInk(context, p, code));
        }
        if (tall) {
            String code = plan.codeAt(today);
            v.setTextViewText(R.id.w_h_code, labelOf(context, code));
            v.setTextColor(R.id.w_h_code, legacyInk(context, p, code));
            v.setTextViewText(R.id.w_h_next, nextOffHeadline(plan, today));
            v.setTextColor(R.id.w_h_next, p.dim);
            v.setTextViewText(R.id.w_h_nextdate, nextOffDate(plan, today));
            v.setTextColor(R.id.w_h_nextdate, p.text);
        }
        return v;
    }

    /** 이전 버전 위젯(오늘·이번 주)의 머리줄 — ⚙ · 제목 · ↻ */
    private static void paintLegacyHeader(Context context, RemoteViews v, Class<?> provider, int widgetId,
                                          P p, int cfgId, int refreshId) {
        try {
            v.setInt(cfgId, "setColorFilter", p.icon);
            v.setInt(refreshId, "setColorFilter", p.icon);
        } catch (Throwable ignored) {
        }
        try {
            v.setOnClickPendingIntent(cfgId, configIntent(context, widgetId));
        } catch (Throwable ignored) {
        }
        try {
            v.setOnClickPendingIntent(refreshId, refreshIntent(context, provider, widgetId));
        } catch (Throwable ignored) {
        }
    }

    /** 이전 버전 위젯(오늘·이번 주)의 근무 글자색 — 사용자가 고른 색을 카드 위에서 읽히게. */
    private static int legacyInk(Context context, P p, String code) {
        if (code == null || code.length() == 0) return p == null ? color(context, R.color.widget_none) : p.none;
        int ink = p != null && p.sc != null ? p.sc.inkOnCard(code) : 0;
        return ink != 0 ? ink : (p == null ? color(context, R.color.widget_none) : p.none);
    }

    private static boolean isTall(AppWidgetManager manager, int widgetId) {
        if (manager == null) return false;
        try {
            Bundle options = manager.getAppWidgetOptions(widgetId);
            if (options != null) {
                int h = options.getInt(AppWidgetManager.OPTION_APPWIDGET_MIN_HEIGHT, 0);
                if (h > 0) return h >= 110;
            }
        } catch (Throwable ignored) {
        }
        return false;
    }

    /* ---------- 글자 ---------- */

    static String labelOf(Context context, String code) {
        if (code == null || code.length() == 0) return context.getString(R.string.widget_no_shift);
        if (ShiftPlan.DAY.equals(code)) return "주간";
        if (ShiftPlan.NIGHT.equals(code)) return "야간";
        if (ShiftPlan.OFF.equals(code)) return "비번";
        if (ShiftPlan.REST.equals(code)) return "휴무";
        return code;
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
        return nextOffHeadline(plan, today) + " · " + nextOffDate(plan, today);
    }

    /* ---------- 탭 → 앱 열기 ---------- */

    static void bindTap(Context context, RemoteViews v) {
        Intent i = new Intent(context, MainActivity.class);
        i.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP);
        int flags = PendingIntent.FLAG_UPDATE_CURRENT;
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) flags |= PendingIntent.FLAG_IMMUTABLE;
        PendingIntent pi = PendingIntent.getActivity(context, 0, i, flags);
        try {
            v.setOnClickPendingIntent(R.id.widget_root, pi);
        } catch (Throwable ignored) {
        }
    }

    /* ---------- 날짜가 바뀌면 다시 그리기 ---------- */

    /**
     * 자정 00:05 알람. setExact 는 SCHEDULE_EXACT_ALARM 권한이 없으면
     * SecurityException 이 나므로 쓰지 않고, 일반 set() 으로 느슨하게 건다.
     */
    static void scheduleNextMidnight(Context context) {
        if (context == null) return;
        try {
            AlarmManager am = (AlarmManager) context.getSystemService(Context.ALARM_SERVICE);
            if (am == null) return;
            Calendar next = Calendar.getInstance();
            next.add(Calendar.DAY_OF_MONTH, 1);
            next.set(Calendar.HOUR_OF_DAY, 0);
            next.set(Calendar.MINUTE, 5);
            next.set(Calendar.SECOND, 0);
            next.set(Calendar.MILLISECOND, 0);
            am.set(AlarmManager.RTC, next.getTimeInMillis(), refreshIntent2(context));
        } catch (Throwable ignored) {
        }
    }

    static void cancelMidnight(Context context) {
        if (context == null) return;
        try {
            AlarmManager am = (AlarmManager) context.getSystemService(Context.ALARM_SERVICE);
            if (am == null) return;
            am.cancel(refreshIntent2(context));
        } catch (Throwable ignored) {
        }
    }

    private static PendingIntent refreshIntent2(Context context) {
        Intent i = new Intent(context, MonthWidgetProvider.class);
        i.setAction(ACTION_REFRESH);
        int flags = PendingIntent.FLAG_UPDATE_CURRENT;
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) flags |= PendingIntent.FLAG_IMMUTABLE;
        return PendingIntent.getBroadcast(context, 1, i, flags);
    }
}
