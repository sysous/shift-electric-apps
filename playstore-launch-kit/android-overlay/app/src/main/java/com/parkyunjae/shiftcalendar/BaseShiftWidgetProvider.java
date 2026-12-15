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
 */
abstract class BaseShiftWidgetProvider extends AppWidgetProvider {

    @Override
    public void onUpdate(Context context, AppWidgetManager appWidgetManager, int[] appWidgetIds) {
        ShiftWidgetUi.updateAll(context);
        ShiftWidgetUi.scheduleNextMidnight(context);
    }

    @Override
    public void onAppWidgetOptionsChanged(Context context, AppWidgetManager appWidgetManager,
                                          int appWidgetId, Bundle newOptions) {
        ShiftWidgetUi.updateAll(context);
    }

    @Override
    public void onReceive(Context context, Intent intent) {
        super.onReceive(context, intent);
        if (intent != null && ShiftWidgetUi.ACTION_REFRESH.equals(intent.getAction())) {
            ShiftWidgetUi.updateAll(context);
            ShiftWidgetUi.scheduleNextMidnight(context);
        }
    }

    @Override
    public void onEnabled(Context context) {
        ShiftWidgetUi.scheduleNextMidnight(context);
    }

    @Override
    public void onDisabled(Context context) {
        AppWidgetManager manager = AppWidgetManager.getInstance(context);
        int[] a = manager.getAppWidgetIds(new ComponentName(context, ShiftTodayWidgetProvider.class));
        int[] b = manager.getAppWidgetIds(new ComponentName(context, ShiftWeekWidgetProvider.class));
        boolean any = (a != null && a.length > 0) || (b != null && b.length > 0);
        if (!any) ShiftWidgetUi.cancelMidnight(context);
    }
}
