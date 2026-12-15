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
import android.view.View;
import android.widget.RemoteViews;

import java.util.Calendar;

/**
 * 위젯 10종(+이전 버전 2종)의 화면을 만들고(RemoteViews) 갱신 시각을 예약한다.
 *
 * 원칙: 어떤 경우에도 "런처가 그릴 수 있는 RemoteViews" 를 넘긴다.
 *  - RemoteViews 는 @RemoteView 가 붙은 클래스(LinearLayout·FrameLayout·RelativeLayout·TextView·
 *    ImageView·Button·ProgressBar·GridLayout·StackView·ViewFlipper 등)만 inflate 한다.
 *    android.view.View / android.widget.Space 는 목록에 없어서 <View> 를 쓰면
 *    런처에서 InflateException → "위젯을 로드할 수 없습니다" 가 된다(1.1.0 의 실제 버그).
 *  - 한 위젯을 그리다 터져도 다른 위젯은 그려지게 위젯마다 try-catch 로 격리한다.
 *  - 그래도 비면 safeViews() 로 떨어져 위젯 자체는 뜨게 한다.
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
        if (provider == MonthWidgetProvider.class) return month(context, plan, today, p, widgetId, false);
        if (provider == MonthSmallWidgetProvider.class) return month(context, plan, today, p, widgetId, true);
        if (provider == WeekWidgetProvider.class) return week7(context, plan, today, p);
        if (provider == FourDayWidgetProvider.class) return fourDay(context, plan, today, p);
        if (provider == ThreeDayWidgetProvider.class) return threeDay(context, plan, today, p);
        if (provider == TwoDayWidgetProvider.class) return twoDay(context, plan, today, p);
        if (provider == OneDayWidgetProvider.class) return oneDay(context, plan, today, p);
        if (provider == TeamWeekWidgetProvider.class) return teamWeek(context, plan, today, p);
        if (provider == TeamMonthWidgetProvider.class) return teamMonth(context, manager, plan, today, p, widgetId);
        if (provider == TeamFourDayWidgetProvider.class) return teamFourDay(context, plan, today, p);
        if (provider == ShiftTodayWidgetProvider.class) return legacyToday(context, plan, today, p);
        if (provider == ShiftWeekWidgetProvider.class) return legacyWeek(context, manager, widgetId, plan, today, p);
        return safeViews(context, FALLBACK);
    }

    /* ---------- 1·2. 한달 달력 (4×4 / 3×2) ---------- */

    private static RemoteViews month(Context context, ShiftPlan plan, Calendar today, P p,
                                     int widgetId, boolean compact) {
        Calendar first = ShiftPlan.firstOfMonth(today, monthOffset(context, widgetId));
        RemoteViews v = new RemoteViews(context.getPackageName(),
                compact ? R.layout.widget_month_small : R.layout.widget_month);
        bindTap(context, v);
        v.setTextViewText(compact ? R.id.sm_title : R.id.wm_title, monthTitle(first));
        if (compact) {
            bindArrows(context, v, MonthSmallWidgetProvider.class, widgetId,
                    R.id.sm_prev, R.id.sm_next, 3, 4);
        } else {
            bindArrows(context, v, MonthWidgetProvider.class, widgetId,
                    R.id.wm_prev, R.id.wm_next, 1, 2);
        }

        int[] cellIds = compact ? WidgetIds.SMALL_CELL : WidgetIds.MONTH_CELL;
        int[] dateIds = compact ? WidgetIds.SMALL_DATE : WidgetIds.MONTH_DATE;
        int[] badgeIds = compact ? WidgetIds.SMALL_BADGE : WidgetIds.MONTH_BADGE;
        int[] discIds = compact ? WidgetIds.SMALL_DISC : WidgetIds.MONTH_DISC;
        int[] rowIds = compact ? WidgetIds.SMALL_ROW : WidgetIds.MONTH_ROW;

        int firstDow = first.get(Calendar.DAY_OF_WEEK) - Calendar.SUNDAY;   // 0=일
        int days = first.getActualMaximum(Calendar.DAY_OF_MONTH);
        int rows = (firstDow + days + 6) / 7;

        for (int i = 0; i < 42; i++) {
            int dayNum = i - firstDow + 1;
            Calendar day = ShiftPlan.addDays(first, dayNum - 1);
            boolean inMonth = dayNum >= 1 && dayNum <= days;
            paintMonthCell(context, v, p, cellIds[i], dateIds[i], badgeIds[i], discIds[i],
                    day, plan.codeAt(day), inMonth, ShiftPlan.sameDay(day, today));
        }
        for (int r = 0; r < 6; r++) {
            v.setViewVisibility(rowIds[r], r < rows ? View.VISIBLE : View.GONE);
        }
        return v;
    }

    private static void paintMonthCell(Context context, RemoteViews v, P p, int cellId, int dateId,
                                       int badgeId, int discId, Calendar day, String code, boolean inMonth,
                                       boolean isToday) {
        int bg;
        if (!inMonth) bg = R.drawable.w_cell_out;
        else if (isToday) bg = R.drawable.w_cell_today;
        else bg = R.drawable.w_cell_none;
        v.setInt(cellId, "setBackgroundResource", bg);

        int dateColor;
        if (!inMonth) dateColor = p.outText;
        else dateColor = dowColor(p, day);
        if (isToday && inMonth) dateColor = p.text;
        v.setTextColor(dateId, dateColor);

        paintBadge(v, p, badgeId, discId, code, inMonth);
    }

    /* ---------- 3. 일주일 (4×1) ---------- */

    private static RemoteViews week7(Context context, ShiftPlan plan, Calendar today, P p) {
        RemoteViews v = new RemoteViews(context.getPackageName(), R.layout.widget_week7);
        bindTap(context, v);
        for (int i = 0; i < 7; i++) {
            Calendar day = ShiftPlan.addDays(today, i);
            boolean isToday = i == 0;
            paintDayStack(v, p, WidgetIds.WEEK_CELL[i], WidgetIds.WEEK_DATE[i],
                    WidgetIds.WEEK_DOW[i], WidgetIds.WEEK_BADGE[i], WidgetIds.WEEK_DISC[i],
                    day, plan.codeAt(day), isToday);
        }
        return v;
    }

    /* ---------- 4. 4일 (2×2) ---------- */

    private static RemoteViews fourDay(Context context, ShiftPlan plan, Calendar today, P p) {
        RemoteViews v = new RemoteViews(context.getPackageName(), R.layout.widget_four_day);
        bindTap(context, v);
        for (int i = 0; i < 4; i++) {
            Calendar day = ShiftPlan.addDays(today, i);
            paintDayStack(v, p, WidgetIds.FOUR_CELL[i], WidgetIds.FOUR_DATE[i],
                    WidgetIds.FOUR_DOW[i], WidgetIds.FOUR_BADGE[i], WidgetIds.FOUR_DISC[i],
                    day, plan.codeAt(day), i == 0);
        }
        return v;
    }

    /* ---------- 6. 2일 (2×1) ---------- */

    private static RemoteViews twoDay(Context context, ShiftPlan plan, Calendar today, P p) {
        RemoteViews v = new RemoteViews(context.getPackageName(), R.layout.widget_two_day);
        bindTap(context, v);
        for (int i = 0; i < 2; i++) {
            Calendar day = ShiftPlan.addDays(today, i);
            paintDayStack(v, p, WidgetIds.TWO_CELL[i], WidgetIds.TWO_DATE[i],
                    WidgetIds.TWO_DOW[i], WidgetIds.TWO_BADGE[i], WidgetIds.TWO_DISC[i],
                    day, plan.codeAt(day), i == 0);
        }
        return v;
    }

    /* ---------- 7. 하루 (1×1) ---------- */

    private static RemoteViews oneDay(Context context, ShiftPlan plan, Calendar today, P p) {
        RemoteViews v = new RemoteViews(context.getPackageName(), R.layout.widget_one_day);
        bindTap(context, v);
        String code = plan.codeAt(today);
        v.setTextViewText(R.id.od_d, monthDay(today));
        v.setTextColor(R.id.od_d, p.text);
        v.setTextViewText(R.id.od_w, ShiftPlan.DOW[today.get(Calendar.DAY_OF_WEEK) - 1]);
        v.setTextColor(R.id.od_w, p.dim);
        paintBadge(v, p, R.id.od_b, R.id.od_bc, code, true);
        return v;
    }

    /* ---------- 5. 3일 + 메모 (3×2) ---------- */

    private static RemoteViews threeDay(Context context, ShiftPlan plan, Calendar today, P p) {
        RemoteViews v = new RemoteViews(context.getPackageName(), R.layout.widget_three_day);
        bindTap(context, v);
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

    /* ---------- 8. 동료 7일 (4×1) ---------- */

    private static RemoteViews teamWeek(Context context, ShiftPlan plan, Calendar today, P p) {
        RemoteViews v = new RemoteViews(context.getPackageName(), R.layout.widget_team_week);
        bindTap(context, v);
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

    /* ---------- 10. 동료 4일 (2×1) ---------- */

    private static RemoteViews teamFourDay(Context context, ShiftPlan plan, Calendar today, P p) {
        RemoteViews v = new RemoteViews(context.getPackageName(), R.layout.widget_team_four_day);
        bindTap(context, v);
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
        RemoteViews v = new RemoteViews(context.getPackageName(), R.layout.widget_team_month);
        bindTap(context, v);
        Calendar first = ShiftPlan.firstOfMonth(today, monthOffset(context, widgetId));
        v.setTextViewText(R.id.tm_title, monthTitle(first));
        bindArrows(context, v, TeamMonthWidgetProvider.class, widgetId,
                R.id.tm_prev, R.id.tm_next, 5, 6);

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
        if (h >= 330) return 4;
        if (h >= 250) return 3;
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
                                      int discId, Calendar day, String code, boolean isToday) {
        v.setInt(cellId, "setBackgroundResource",
                isToday ? R.drawable.w_cell_today : R.drawable.w_cell_none);
        v.setTextViewText(dateId, monthDay(day));
        v.setTextColor(dateId, isToday ? p.text : dowColor(p, day));
        v.setTextViewText(dowId, ShiftPlan.DOW[day.get(Calendar.DAY_OF_WEEK) - 1]);
        v.setTextColor(dowId, isToday ? p.text : p.dim);
        paintBadge(v, p, badgeId, discId, code, true);
    }

    /**
     * 근무 뱃지.
     *  - 주·야: 흰 원(ImageView)을 사용자가 고른 색으로 칠하고, 원 안 글자는 대비색으로.
     *  - 비·휴: 원 없이 고른 색 글씨만(흰 카드에서 잘 보이게 보정된 색).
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
            int bg = inMonth ? disc : ShiftColors.mix(disc, 0xFFFFFFFF, 0.58f);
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

    private static String monthTitle(Calendar first) {
        return first.get(Calendar.YEAR) + "." + (first.get(Calendar.MONTH) + 1);
    }

    /* ---------- 색 ---------- */

    private static final class P {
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
        ShiftColors sc;
    }

    private static P palette(Context context) {
        P p = new P();
        p.text = color(context, R.color.widget_text);
        p.dim = color(context, R.color.widget_dim);
        p.none = color(context, R.color.widget_none);
        p.sun = color(context, R.color.w_sun);
        p.sat = color(context, R.color.w_sat);
        p.off = color(context, R.color.w_off_text);
        p.rest = color(context, R.color.w_rest_text);
        p.onDay = color(context, R.color.w_badge_day_text);
        p.outText = color(context, R.color.w_out_text);
        p.outOff = color(context, R.color.w_out_off);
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

    /* ---------- 달 이동 (‹ ›) ---------- */

    /**
     * ‹ › 로 달을 넘긴다. 레이아웃에 없는 id 에 setOnClickPendingIntent 를 걸면
     * 런처가 RemoteViews 를 적용할 때 NullPointerException 이 나므로,
     * 그 레이아웃에 실제로 있는 id 만 넘긴다.
     */
    private static void bindArrows(Context context, RemoteViews v, Class<?> provider, int widgetId,
                                   int prevId, int nextId, int prevSlot, int nextSlot) {
        v.setOnClickPendingIntent(prevId, monthIntent(context, provider, widgetId,
                ACTION_MONTH_PREV, widgetId * 4 + prevSlot));
        v.setOnClickPendingIntent(nextId, monthIntent(context, provider, widgetId,
                ACTION_MONTH_NEXT, widgetId * 4 + nextSlot));
    }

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

    private static RemoteViews legacyToday(Context context, ShiftPlan plan, Calendar today, P p) {
        RemoteViews v = new RemoteViews(context.getPackageName(), R.layout.widget_shift_today);
        bindTap(context, v);
        String code = plan.codeAt(today);
        v.setTextViewText(R.id.w_code, labelOf(context, code));
        v.setTextColor(R.id.w_code, legacyInk(context, p, code));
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

    private static final int[] LEGACY_DOW_VIEWS = {
            R.id.w_d0, R.id.w_d1, R.id.w_d2, R.id.w_d3, R.id.w_d4, R.id.w_d5, R.id.w_d6
    };
    private static final int[] LEGACY_CODE_VIEWS = {
            R.id.w_c0, R.id.w_c1, R.id.w_c2, R.id.w_c3, R.id.w_c4, R.id.w_c5, R.id.w_c6
    };

    private static RemoteViews legacyWeek(Context context, AppWidgetManager manager, int widgetId,
                                          ShiftPlan plan, Calendar today, P p) {
        boolean tall = isTall(manager, widgetId);
        RemoteViews v = new RemoteViews(context.getPackageName(),
                tall ? R.layout.widget_shift_week_tall : R.layout.widget_shift_week);
        bindTap(context, v);
        Calendar sunday = ShiftPlan.startOfWeek(today);
        String todayKey = ShiftPlan.keyOf(today);
        for (int i = 0; i < 7; i++) {
            Calendar day = ShiftPlan.addDays(sunday, i);
            String code = plan.codeAt(day);
            boolean isToday = todayKey.equals(ShiftPlan.keyOf(day));
            v.setTextViewText(LEGACY_DOW_VIEWS[i], ShiftPlan.DOW[i]);
            v.setTextColor(LEGACY_DOW_VIEWS[i],
                    color(context, isToday ? R.color.widget_text : R.color.widget_dim));
            v.setTextViewText(LEGACY_CODE_VIEWS[i], code.length() == 0 ? "·" : code);
            /* 1.2.1 — 사용자가 고른 색을 그대로 쓴다(흰 카드에서 읽히게 보정한 글자색).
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
            v.setTextViewText(R.id.w_h_nextdate, nextOffDate(plan, today));
        }
        return v;
    }

    /** 이전 버전 위젯(오늘·이번 주)의 근무 글자색 — 사용자가 고른 색을 흰 카드 위에서 읽히게. */
    private static int legacyInk(Context context, P p, String code) {
        if (code == null || code.length() == 0) return color(context, R.color.widget_none);
        int ink = p != null && p.sc != null ? p.sc.inkOnCard(code) : 0;
        return ink != 0 ? ink : color(context, R.color.widget_none);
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

    static int codeColor(Context context, String code) {
        int id;
        if (ShiftPlan.DAY.equals(code)) id = R.color.widget_day;
        else if (ShiftPlan.NIGHT.equals(code)) id = R.color.widget_night;
        else if (ShiftPlan.OFF.equals(code)) id = R.color.widget_off;
        else if (ShiftPlan.REST.equals(code)) id = R.color.widget_rest;
        else id = R.color.widget_none;
        return color(context, id);
    }

    /** 이전 알약 drawable — 지금은 쓰지 않지만(1.2.1 부터 색은 사용자가 고름) 남겨 둔다. */
    static int tintedChip(String code) {
        if (ShiftPlan.DAY.equals(code)) return R.drawable.widget_chip_day;
        if (ShiftPlan.NIGHT.equals(code)) return R.drawable.widget_chip_night;
        if (ShiftPlan.OFF.equals(code)) return R.drawable.widget_chip_off;
        if (ShiftPlan.REST.equals(code)) return R.drawable.widget_chip_rest;
        return R.drawable.widget_chip_none;
    }

    static int filledChip(String code) {
        if (ShiftPlan.DAY.equals(code)) return R.drawable.widget_fill_day;
        if (ShiftPlan.NIGHT.equals(code)) return R.drawable.widget_fill_night;
        if (ShiftPlan.OFF.equals(code)) return R.drawable.widget_fill_off;
        if (ShiftPlan.REST.equals(code)) return R.drawable.widget_fill_rest;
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
            am.set(AlarmManager.RTC, next.getTimeInMillis(), refreshIntent(context));
        } catch (Throwable ignored) {
        }
    }

    static void cancelMidnight(Context context) {
        if (context == null) return;
        try {
            AlarmManager am = (AlarmManager) context.getSystemService(Context.ALARM_SERVICE);
            if (am == null) return;
            am.cancel(refreshIntent(context));
        } catch (Throwable ignored) {
        }
    }

    private static PendingIntent refreshIntent(Context context) {
        Intent i = new Intent(context, MonthWidgetProvider.class);
        i.setAction(ACTION_REFRESH);
        int flags = PendingIntent.FLAG_UPDATE_CURRENT;
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) flags |= PendingIntent.FLAG_IMMUTABLE;
        return PendingIntent.getBroadcast(context, 1, i, flags);
    }
}
