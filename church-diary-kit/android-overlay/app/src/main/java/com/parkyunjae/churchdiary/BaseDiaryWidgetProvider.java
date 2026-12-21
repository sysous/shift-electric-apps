package com.parkyunjae.churchdiary;

import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.Context;
import android.os.Bundle;

/**
 * 위젯 2종이 함께 쓰는 뼈대.
 *
 * 어떤 경우에도 AppWidgetManager 에 RemoteViews 를 한 번은 넘긴다.
 * (넘기지 않으면 런처가 "위젯을 로드할 수 없습니다" 로 보일 수 있다)
 */
abstract class BaseDiaryWidgetProvider extends AppWidgetProvider {

    @Override
    public void onUpdate(Context context, AppWidgetManager appWidgetManager, int[] appWidgetIds) {
        boolean drawn = false;
        try {
            DiaryWidgetUi.updateAll(context);
            drawn = true;
        } catch (Throwable t) {
            drawn = false;
        }
        if (!drawn) {
            try {
                DiaryWidgetUi.updateFallback(context, appWidgetManager, appWidgetIds);
            } catch (Throwable ignored) {
            }
        }
    }

    @Override
    public void onAppWidgetOptionsChanged(Context context, AppWidgetManager appWidgetManager,
                                          int appWidgetId, Bundle newOptions) {
        try {
            DiaryWidgetUi.updateAll(context);
        } catch (Throwable t) {
            try {
                DiaryWidgetUi.updateFallback(context, appWidgetManager, new int[]{appWidgetId});
            } catch (Throwable ignored) {
            }
        }
    }

    @Override
    public void onEnabled(Context context) {
        try {
            DiaryWidgetUi.updateAll(context);
        } catch (Throwable ignored) {
        }
    }
}
