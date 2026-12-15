package com.parkyunjae.shiftcalendar;

import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.os.Bundle;

/**
 * 두 위젯(2×2 · 이번 주)이 함께 쓰는 뼈대.
 * 위젯이 갱신되는 모든 경우(설치·크기 변경·자정 알람·앱에서 값이 바뀜)에
 * 두 위젯을 한 번에 다시 그린다.
 *
 * 어떤 예외가 나도 AppWidgetManager.updateAppWidget 은 반드시 한 번 불리게 한다.
 * (그러지 않으면 런처가 위젯을 못 채워 "위젯을 로드할 수 없습니다" 로 보일 수 있다)
 */
abstract class BaseShiftWidgetProvider extends AppWidgetProvider {

    @Override
    public void onUpdate(Context context, AppWidgetManager appWidgetManager, int[] appWidgetIds) {
        boolean drawn = false;
        try {
            ShiftWidgetUi.updateAll(context);
            drawn = true;
        } catch (Throwable t) {
            drawn = false;
        }
        if (!drawn) {
            try {
                ShiftWidgetUi.updateFallback(context, appWidgetManager, appWidgetIds);
            } catch (Throwable ignored) {
            }
        }
        try {
            ShiftWidgetUi.scheduleNextMidnight(context);
        } catch (Throwable ignored) {
        }
    }

    @Override
    public void onAppWidgetOptionsChanged(Context context, AppWidgetManager appWidgetManager,
                                          int appWidgetId, Bundle newOptions) {
        try {
            ShiftWidgetUi.updateAll(context);
        } catch (Throwable t) {
            try {
                ShiftWidgetUi.updateFallback(context, appWidgetManager, new int[]{appWidgetId});
            } catch (Throwable ignored) {
            }
        }
    }

    @Override
    public void onReceive(Context context, Intent intent) {
        try {
            super.onReceive(context, intent);
        } catch (Throwable t) {
            // 슈퍼가 던져도 아래 갱신은 시도한다
        }
        if (intent == null || !ShiftWidgetUi.ACTION_REFRESH.equals(intent.getAction())) return;
        try {
            ShiftWidgetUi.updateAll(context);
        } catch (Throwable t) {
            try {
                AppWidgetManager manager = AppWidgetManager.getInstance(context);
                int[] a = manager.getAppWidgetIds(new ComponentName(context, ShiftTodayWidgetProvider.class));
                int[] b = manager.getAppWidgetIds(new ComponentName(context, ShiftWeekWidgetProvider.class));
                ShiftWidgetUi.updateFallback(context, manager, a);
                ShiftWidgetUi.updateFallback(context, manager, b);
            } catch (Throwable ignored) {
            }
        }
        try {
            ShiftWidgetUi.scheduleNextMidnight(context);
        } catch (Throwable ignored) {
        }
    }

    @Override
    public void onEnabled(Context context) {
        try {
            ShiftWidgetUi.scheduleNextMidnight(context);
        } catch (Throwable ignored) {
        }
    }

    @Override
    public void onDisabled(Context context) {
        try {
            AppWidgetManager manager = AppWidgetManager.getInstance(context);
            int[] a = manager.getAppWidgetIds(new ComponentName(context, ShiftTodayWidgetProvider.class));
            int[] b = manager.getAppWidgetIds(new ComponentName(context, ShiftWeekWidgetProvider.class));
            boolean any = (a != null && a.length > 0) || (b != null && b.length > 0);
            if (!any) ShiftWidgetUi.cancelMidnight(context);
        } catch (Throwable ignored) {
        }
    }
}
