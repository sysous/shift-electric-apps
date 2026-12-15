package com.parkyunjae.shiftcalendar;

import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.os.Bundle;
import android.widget.Toast;

/**
 * 위젯 12종이 함께 쓰는 뼈대.
 *
 * 위젯이 갱신되는 모든 경우(설치·크기 변경·자정 알람·앱에서 값이 바뀜·달 넘기기)에
 * 모든 위젯을 한 번에 다시 그린다. 위젯 수가 많아도 각 위젯은 가벼운 RemoteViews 한 장이라
 * 한 번에 그려도 부담이 없고, "한 위젯만 값이 낡는" 문제가 생기지 않는다.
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
        if (intent == null) return;
        String action = intent.getAction();
        boolean month = false;
        if (ShiftWidgetUi.ACTION_MONTH_PREV.equals(action) || ShiftWidgetUi.ACTION_MONTH_NEXT.equals(action)) {
            int widgetId = intent.getIntExtra(ShiftWidgetUi.EXTRA_WIDGET_ID,
                    AppWidgetManager.INVALID_APPWIDGET_ID);
            if (widgetId != AppWidgetManager.INVALID_APPWIDGET_ID) {
                try {
                    ShiftWidgetUi.shiftMonth(context, widgetId,
                            ShiftWidgetUi.ACTION_MONTH_PREV.equals(action) ? -1 : 1);
                } catch (Throwable ignored) {
                }
                month = true;
            }
        }
        if (!month && !ShiftWidgetUi.ACTION_REFRESH.equals(action)) return;
        if (!month) {
            /* ↻ — 눌렀다는 것이 보이게 짧게 알려 준다(바로 다시 그리는 것은 아래에서). */
            try {
                Toast.makeText(context, context.getString(R.string.cfg_refreshed), Toast.LENGTH_SHORT).show();
            } catch (Throwable ignored) {
            }
        }
        try {
            ShiftWidgetUi.updateAll(context);
        } catch (Throwable t) {
            try {
                AppWidgetManager manager = AppWidgetManager.getInstance(context);
                for (int k = 0; k < ShiftWidgetUi.PROVIDERS.length; k++) {
                    int[] a = manager.getAppWidgetIds(new ComponentName(context, ShiftWidgetUi.PROVIDERS[k]));
                    ShiftWidgetUi.updateFallback(context, manager, a);
                }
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
            boolean any = false;
            for (int k = 0; k < ShiftWidgetUi.PROVIDERS.length && !any; k++) {
                int[] a = manager.getAppWidgetIds(new ComponentName(context, ShiftWidgetUi.PROVIDERS[k]));
                any = a != null && a.length > 0;
            }
            if (!any) ShiftWidgetUi.cancelMidnight(context);
        } catch (Throwable ignored) {
        }
    }
}
