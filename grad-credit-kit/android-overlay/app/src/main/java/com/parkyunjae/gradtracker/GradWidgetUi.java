package com.parkyunjae.gradtracker;

import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.os.Build;
import android.view.View;
import android.widget.RemoteViews;

/**
 * 위젯 3종을 그린다.
 *
 * 절대 규칙 (교대근무표 위젯에서 얻은 교훈):
 *  - RemoteViews 가 inflate 할 수 있는 것만 쓴다. 레이아웃 XML 에 <View>·<Space> 를 쓰면
 *    런처에서 InflateException → "위젯을 로드할 수 없습니다" 가 된다.
 *    여백은 padding/margin, 구분선은 1dp TextView 로 만든다.
 *  - initialLayout 은 무조건 inflate 되는 안전 레이아웃(widget_grad_safe)이고,
 *    실제 화면은 첫 onUpdate 에서 RemoteViews 로 채운다.
 *  - 위젯 하나를 그리다 예외가 나도 나머지 위젯과 앱은 살아 있게 위젯마다 try-catch 로 격리한다.
 *
 * 값은 앱이 보낸 스냅샷(GradSnapshot) 그대로 — 앱 화면과 위젯 숫자가 어긋나지 않는다.
 * D-day 만 그릴 때마다 날짜로 다시 계산한다(자정이 지나도 30분 안에 갱신).
 */
final class GradWidgetUi {

    private GradWidgetUi() {
    }

    static final Class<?>[] PROVIDERS = {
            GradProgressWidgetProvider.class,
            GradSummaryWidgetProvider.class,
            GradReqWidgetProvider.class
    };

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

        GradSnapshot snap;
        try {
            snap = GradSnapshot.load(context);
        } catch (Throwable t) {
            snap = GradSnapshot.empty();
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

    private static RemoteViews render(Context context, Class<?> provider, GradSnapshot s) {
        if (provider == GradProgressWidgetProvider.class) return progress(context, s);
        if (provider == GradSummaryWidgetProvider.class) return summary(context, s);
        if (provider == GradReqWidgetProvider.class) return requirements(context, s);
        return null;
    }

    /* ---------- ① 2×2 진행률 ---------- */

    private static RemoteViews progress(Context context, GradSnapshot s) {
        RemoteViews v = new RemoteViews(context.getPackageName(), R.layout.widget_grad_progress);
        tap(context, v, R.id.w_prog_root);

        boolean hasGradDate = s.gradDate != null && s.gradDate.trim().length() > 0;
        v.setViewVisibility(R.id.w_prog_dday, hasGradDate ? View.VISIBLE : View.GONE);
        v.setTextViewText(R.id.w_prog_dday, hasGradDate ? GradSnapshot.ddayText(s.gradDate) : "");

        if (!s.has) {
            v.setTextViewText(R.id.w_prog_pct, "—");
            v.setTextViewText(R.id.w_prog_credits, context.getString(R.string.widget_grad_empty_body));
            v.setTextViewText(R.id.w_prog_left, "");
            v.setTextViewText(R.id.w_prog_major, "");
            v.setTextViewText(R.id.w_prog_sems, "");
            v.setProgressBar(R.id.w_prog_bar, 100, 0, false);
            return v;
        }

        v.setTextViewText(R.id.w_prog_pct, pctText(s.pct));
        v.setTextViewText(R.id.w_prog_credits, s.earned + " / " + s.reqTotal + "학점");
        v.setTextViewText(R.id.w_prog_left, s.remaining > 0
                ? (s.remaining + "학점 남음")
                : context.getString(R.string.widget_grad_done));
        v.setTextViewText(R.id.w_prog_major, s.majorGpa >= 0
                ? ("전공 " + GradSnapshot.twoDecimal(s.majorGpa))
                : "전공 —");
        v.setTextViewText(R.id.w_prog_sems, s.semsLeft > 0
                ? ("남은 " + s.semsLeft + "학기")
                : "");
        v.setProgressBar(R.id.w_prog_bar, 100, clampPct(s.pct), false);
        return v;
    }

    /* ---------- ② 4×1 평점 요약 ---------- */

    private static RemoteViews summary(Context context, GradSnapshot s) {
        RemoteViews v = new RemoteViews(context.getPackageName(), R.layout.widget_grad_summary);
        tap(context, v, R.id.w_sum_root);

        if (!s.has) {
            v.setTextViewText(R.id.w_sum_pct, "—");
            v.setTextViewText(R.id.w_sum_gpa, "누적 —");
            v.setTextViewText(R.id.w_sum_major, "전공 —");
            v.setTextViewText(R.id.w_sum_left, context.getString(R.string.widget_grad_empty_short));
            v.setProgressBar(R.id.w_sum_bar, 100, 0, false);
            return v;
        }

        v.setTextViewText(R.id.w_sum_pct, pctText(s.pct));
        v.setTextViewText(R.id.w_sum_gpa, "누적 " + GradSnapshot.twoDecimal(s.gpa));
        v.setTextViewText(R.id.w_sum_major, s.majorGpa >= 0
                ? ("전공 " + GradSnapshot.twoDecimal(s.majorGpa))
                : "전공 —");
        v.setTextViewText(R.id.w_sum_left, s.remaining > 0
                ? (s.remaining + "학점 남음")
                : context.getString(R.string.widget_grad_done));
        v.setProgressBar(R.id.w_sum_bar, 100, clampPct(s.pct), false);
        return v;
    }

    /* ---------- ③ 4×2 요건 대시보드 ---------- */

    private static RemoteViews requirements(Context context, GradSnapshot s) {
        RemoteViews v = new RemoteViews(context.getPackageName(), R.layout.widget_grad_req);
        tap(context, v, R.id.w_req_root);
        v.setTextViewText(R.id.w_req_pct, s.has ? pctText(s.pct) : "—");

        int[] row = {R.id.w_req_row1, R.id.w_req_row2, R.id.w_req_row3};
        int[] name = {R.id.w_req_name1, R.id.w_req_name2, R.id.w_req_name3};
        int[] bar = {R.id.w_req_bar1, R.id.w_req_bar2, R.id.w_req_bar3};
        int[] val = {R.id.w_req_val1, R.id.w_req_val2, R.id.w_req_val3};

        if (!s.has || s.cats.isEmpty()) {
            v.setTextViewText(name[0], context.getString(R.string.widget_grad_no_req));
            v.setTextViewText(val[0], "");
            v.setProgressBar(bar[0], 100, 0, false);
            v.setViewVisibility(row[1], View.GONE);
            v.setViewVisibility(row[2], View.GONE);
            return v;
        }

        for (int i = 0; i < row.length; i++) {
            if (i < s.cats.size()) {
                GradSnapshot.Cat c = s.cats.get(i);
                v.setViewVisibility(row[i], View.VISIBLE);
                v.setTextViewText(name[i], c.name);
                v.setTextViewText(val[i], c.got + "/" + c.need);
                v.setProgressBar(bar[i], 100, clampPct(c.pct), false);
            } else {
                v.setViewVisibility(row[i], View.GONE);
            }
        }
        return v;
    }

    /* ---------- 공통 ---------- */

    private static void tap(Context context, RemoteViews v, int rootId) {
        try {
            Intent i = new Intent(context, MainActivity.class);
            i.setAction(Intent.ACTION_MAIN);
            i.addCategory(Intent.CATEGORY_LAUNCHER);
            i.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP);
            int flags = PendingIntent.FLAG_UPDATE_CURRENT;
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) flags |= PendingIntent.FLAG_IMMUTABLE;
            PendingIntent pi = PendingIntent.getActivity(context, 7301, i, flags);
            v.setOnClickPendingIntent(rootId, pi);
        } catch (Throwable ignored) {
        }
    }

    static RemoteViews safeViews(Context context) {
        if (context == null) return null;
        RemoteViews v;
        try {
            v = new RemoteViews(context.getPackageName(), R.layout.widget_grad_safe);
        } catch (Throwable t) {
            return null;
        }
        try {
            v.setTextViewText(R.id.w_safe_title, context.getString(R.string.widget_grad_brand));
            v.setTextViewText(R.id.w_safe_body, context.getString(R.string.widget_grad_empty_body));
        } catch (Throwable ignored) {
        }
        tap(context, v, R.id.w_safe_root);
        return v;
    }

    private static int clampPct(double p) {
        if (p < 0) return 0;
        if (p > 100) return 100;
        return (int) Math.round(p);
    }

    private static String pctText(double p) {
        return GradSnapshot.oneDecimal(Math.max(0, Math.min(100, p))) + "%";
    }
}
