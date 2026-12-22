package com.parkyunjae.shiftcalendar;

/**
 * 위젯 글자 크기의 **기준값**(sp) 표. tools/gen-widget-layouts.py 가 생성한다(직접 고치지 말 것).
 *
 *  왜 필요한가 — 위젯 설정(⚙)의 「글자 크기」(기본/크게/더 크게)는 RemoteViews 라서
 *  레이아웃을 다시 만들 수 없다. 대신 RemoteViews.setTextViewTextSize(id, SP, sp×배율) 로
 *  이미 만든 뷰의 글자 크기만 바꿀 수 있고(@RemoteViews 에서는 TextViewSizeAction 이
 *  TextView.setTextSize(unit, size) 를 직접 호출 — 리플렉션 아님), 그 때 곱하는 기준값이
 *  이 표다. 배율이 1.0(기본)이면 아예 호출하지 않아 XML 그대로 그린다.
 *
 *  inBox=true 는 뱃지(원) 안 글자 — 원 지름이 dp 로 고정이라 배율을 덜 준다.
 */
final class WidgetTextSizes {

    /** 같은 글자 크기를 쓰는 뷰 묶음 */
    static final class Entry {
        final int[] ids;
        final float sp;
        final boolean inBox;

        Entry(int[] ids, float sp, boolean inBox) {
            this.ids = ids;
            this.sp = sp;
            this.inBox = inBox;
        }
    }

    private WidgetTextSizes() {
    }

    /** res/layout/widget_four_day.xml — 기준 sp (설정 배율을 곱한다) */
    static final Entry[] WIDGET_FOUR_DAY = {
            new Entry(new int[] {
                    R.id.fd_title,
            }, 12.0f, false),
            new Entry(new int[] {
                    R.id.fd_d0, R.id.fd_d1, R.id.fd_d2, R.id.fd_d3,
            }, 13.5f, false),
            new Entry(new int[] {
                    R.id.fd_w0, R.id.fd_w1, R.id.fd_w2, R.id.fd_w3,
            }, 10.0f, false),
            new Entry(new int[] {
                    R.id.fd_b0, R.id.fd_b1, R.id.fd_b2, R.id.fd_b3,
            }, 13.0f, true),
    };

    /** res/layout/widget_month.xml — 기준 sp (설정 배율을 곱한다) */
    static final Entry[] WIDGET_MONTH = {
            new Entry(new int[] {
                    R.id.wm_prev, R.id.wm_next,
            }, 30.0f, false),
            new Entry(new int[] {
                    R.id.wm_title,
            }, 26.0f, false),
            new Entry(new int[] {
                    R.id.wm_dow0, R.id.wm_dow1, R.id.wm_dow2, R.id.wm_dow3, R.id.wm_dow4,
                    R.id.wm_dow5, R.id.wm_dow6,
            }, 11.5f, false),
            new Entry(new int[] {
                    R.id.wm_d0, R.id.wm_d1, R.id.wm_d2, R.id.wm_d3, R.id.wm_d4, R.id.wm_d5,
                    R.id.wm_d6, R.id.wm_d7, R.id.wm_d8, R.id.wm_d9, R.id.wm_d10, R.id.wm_d11,
                    R.id.wm_d12, R.id.wm_d13, R.id.wm_d14, R.id.wm_d15, R.id.wm_d16,
                    R.id.wm_d17, R.id.wm_d18, R.id.wm_d19, R.id.wm_d20, R.id.wm_d21,
                    R.id.wm_d22, R.id.wm_d23, R.id.wm_d24, R.id.wm_d25, R.id.wm_d26,
                    R.id.wm_d27, R.id.wm_d28, R.id.wm_d29, R.id.wm_d30, R.id.wm_d31,
                    R.id.wm_d32, R.id.wm_d33, R.id.wm_d34, R.id.wm_d35, R.id.wm_d36,
                    R.id.wm_d37, R.id.wm_d38, R.id.wm_d39, R.id.wm_d40, R.id.wm_d41,
            }, 13.0f, false),
            new Entry(new int[] {
                    R.id.wm_h0, R.id.wm_h1, R.id.wm_h2, R.id.wm_h3, R.id.wm_h4, R.id.wm_h5,
                    R.id.wm_h6, R.id.wm_h7, R.id.wm_h8, R.id.wm_h9, R.id.wm_h10, R.id.wm_h11,
                    R.id.wm_h12, R.id.wm_h13, R.id.wm_h14, R.id.wm_h15, R.id.wm_h16,
                    R.id.wm_h17, R.id.wm_h18, R.id.wm_h19, R.id.wm_h20, R.id.wm_h21,
                    R.id.wm_h22, R.id.wm_h23, R.id.wm_h24, R.id.wm_h25, R.id.wm_h26,
                    R.id.wm_h27, R.id.wm_h28, R.id.wm_h29, R.id.wm_h30, R.id.wm_h31,
                    R.id.wm_h32, R.id.wm_h33, R.id.wm_h34, R.id.wm_h35, R.id.wm_h36,
                    R.id.wm_h37, R.id.wm_h38, R.id.wm_h39, R.id.wm_h40, R.id.wm_h41,
            }, 7.5f, false),
            new Entry(new int[] {
                    R.id.wm_b0, R.id.wm_b1, R.id.wm_b2, R.id.wm_b3, R.id.wm_b4, R.id.wm_b5,
                    R.id.wm_b6, R.id.wm_b7, R.id.wm_b8, R.id.wm_b9, R.id.wm_b10, R.id.wm_b11,
                    R.id.wm_b12, R.id.wm_b13, R.id.wm_b14, R.id.wm_b15, R.id.wm_b16,
                    R.id.wm_b17, R.id.wm_b18, R.id.wm_b19, R.id.wm_b20, R.id.wm_b21,
                    R.id.wm_b22, R.id.wm_b23, R.id.wm_b24, R.id.wm_b25, R.id.wm_b26,
                    R.id.wm_b27, R.id.wm_b28, R.id.wm_b29, R.id.wm_b30, R.id.wm_b31,
                    R.id.wm_b32, R.id.wm_b33, R.id.wm_b34, R.id.wm_b35, R.id.wm_b36,
                    R.id.wm_b37, R.id.wm_b38, R.id.wm_b39, R.id.wm_b40, R.id.wm_b41,
            }, 12.0f, true),
            new Entry(new int[] {
                    R.id.wm_n0, R.id.wm_n1, R.id.wm_n2, R.id.wm_n3, R.id.wm_n4, R.id.wm_n5,
                    R.id.wm_n6, R.id.wm_n7, R.id.wm_n8, R.id.wm_n9, R.id.wm_n10, R.id.wm_n11,
                    R.id.wm_n12, R.id.wm_n13, R.id.wm_n14, R.id.wm_n15, R.id.wm_n16,
                    R.id.wm_n17, R.id.wm_n18, R.id.wm_n19, R.id.wm_n20, R.id.wm_n21,
                    R.id.wm_n22, R.id.wm_n23, R.id.wm_n24, R.id.wm_n25, R.id.wm_n26,
                    R.id.wm_n27, R.id.wm_n28, R.id.wm_n29, R.id.wm_n30, R.id.wm_n31,
                    R.id.wm_n32, R.id.wm_n33, R.id.wm_n34, R.id.wm_n35, R.id.wm_n36,
                    R.id.wm_n37, R.id.wm_n38, R.id.wm_n39, R.id.wm_n40, R.id.wm_n41,
            }, 9.0f, false),
    };

    /** res/layout/widget_month_small.xml — 기준 sp (설정 배율을 곱한다) */
    static final Entry[] WIDGET_MONTH_SMALL = {
            new Entry(new int[] {
                    R.id.sm_prev, R.id.sm_next,
            }, 15.0f, false),
            new Entry(new int[] {
                    R.id.sm_title,
            }, 14.0f, false),
            new Entry(new int[] {
                    R.id.sm_dow0, R.id.sm_dow1, R.id.sm_dow2, R.id.sm_dow3, R.id.sm_dow4,
                    R.id.sm_dow5, R.id.sm_dow6,
            }, 8.0f, false),
            new Entry(new int[] {
                    R.id.sm_d0, R.id.sm_d1, R.id.sm_d2, R.id.sm_d3, R.id.sm_d4, R.id.sm_d5,
                    R.id.sm_d6, R.id.sm_d7, R.id.sm_d8, R.id.sm_d9, R.id.sm_d10, R.id.sm_d11,
                    R.id.sm_d12, R.id.sm_d13, R.id.sm_d14, R.id.sm_d15, R.id.sm_d16,
                    R.id.sm_d17, R.id.sm_d18, R.id.sm_d19, R.id.sm_d20, R.id.sm_d21,
                    R.id.sm_d22, R.id.sm_d23, R.id.sm_d24, R.id.sm_d25, R.id.sm_d26,
                    R.id.sm_d27, R.id.sm_d28, R.id.sm_d29, R.id.sm_d30, R.id.sm_d31,
                    R.id.sm_d32, R.id.sm_d33, R.id.sm_d34, R.id.sm_d35, R.id.sm_d36,
                    R.id.sm_d37, R.id.sm_d38, R.id.sm_d39, R.id.sm_d40, R.id.sm_d41,
            }, 9.0f, false),
            new Entry(new int[] {
                    R.id.sm_h0, R.id.sm_h1, R.id.sm_h2, R.id.sm_h3, R.id.sm_h4, R.id.sm_h5,
                    R.id.sm_h6, R.id.sm_h7, R.id.sm_h8, R.id.sm_h9, R.id.sm_h10, R.id.sm_h11,
                    R.id.sm_h12, R.id.sm_h13, R.id.sm_h14, R.id.sm_h15, R.id.sm_h16,
                    R.id.sm_h17, R.id.sm_h18, R.id.sm_h19, R.id.sm_h20, R.id.sm_h21,
                    R.id.sm_h22, R.id.sm_h23, R.id.sm_h24, R.id.sm_h25, R.id.sm_h26,
                    R.id.sm_h27, R.id.sm_h28, R.id.sm_h29, R.id.sm_h30, R.id.sm_h31,
                    R.id.sm_h32, R.id.sm_h33, R.id.sm_h34, R.id.sm_h35, R.id.sm_h36,
                    R.id.sm_h37, R.id.sm_h38, R.id.sm_h39, R.id.sm_h40, R.id.sm_h41,
            }, 6.5f, false),
            new Entry(new int[] {
                    R.id.sm_b0, R.id.sm_b1, R.id.sm_b2, R.id.sm_b3, R.id.sm_b4, R.id.sm_b5,
                    R.id.sm_b6, R.id.sm_b7, R.id.sm_b8, R.id.sm_b9, R.id.sm_b10, R.id.sm_b11,
                    R.id.sm_b12, R.id.sm_b13, R.id.sm_b14, R.id.sm_b15, R.id.sm_b16,
                    R.id.sm_b17, R.id.sm_b18, R.id.sm_b19, R.id.sm_b20, R.id.sm_b21,
                    R.id.sm_b22, R.id.sm_b23, R.id.sm_b24, R.id.sm_b25, R.id.sm_b26,
                    R.id.sm_b27, R.id.sm_b28, R.id.sm_b29, R.id.sm_b30, R.id.sm_b31,
                    R.id.sm_b32, R.id.sm_b33, R.id.sm_b34, R.id.sm_b35, R.id.sm_b36,
                    R.id.sm_b37, R.id.sm_b38, R.id.sm_b39, R.id.sm_b40, R.id.sm_b41,
            }, 7.5f, true),
    };

    /** res/layout/widget_one_day.xml — 기준 sp (설정 배율을 곱한다) */
    static final Entry[] WIDGET_ONE_DAY = {
            new Entry(new int[] {
                    R.id.od_d,
            }, 14.5f, false),
            new Entry(new int[] {
                    R.id.od_w,
            }, 10.5f, false),
            new Entry(new int[] {
                    R.id.od_b,
            }, 12.0f, true),
    };

    /** res/layout/widget_team_four_day.xml — 기준 sp (설정 배율을 곱한다) */
    static final Entry[] WIDGET_TEAM_FOUR_DAY = {
            new Entry(new int[] {
                    R.id.tf_title,
            }, 11.0f, false),
            new Entry(new int[] {
                    R.id.tf_d0, R.id.tf_d1, R.id.tf_d2, R.id.tf_d3,
            }, 9.5f, false),
            new Entry(new int[] {
                    R.id.tf_l0, R.id.tf_l1, R.id.tf_l2, R.id.tf_l3,
            }, 10.0f, false),
            new Entry(new int[] {
                    R.id.tf_b0_0, R.id.tf_b0_1, R.id.tf_b0_2, R.id.tf_b0_3, R.id.tf_b1_0,
                    R.id.tf_b1_1, R.id.tf_b1_2, R.id.tf_b1_3, R.id.tf_b2_0, R.id.tf_b2_1,
                    R.id.tf_b2_2, R.id.tf_b2_3, R.id.tf_b3_0, R.id.tf_b3_1, R.id.tf_b3_2,
                    R.id.tf_b3_3,
            }, 11.0f, true),
    };

    /** res/layout/widget_team_month.xml — 기준 sp (설정 배율을 곱한다) */
    static final Entry[] WIDGET_TEAM_MONTH = {
            new Entry(new int[] {
                    R.id.tm_prev, R.id.tm_next,
            }, 28.0f, false),
            new Entry(new int[] {
                    R.id.tm_title,
            }, 22.0f, false),
            new Entry(new int[] {
                    R.id.tm_d0_0, R.id.tm_d0_1, R.id.tm_d0_2, R.id.tm_d0_3, R.id.tm_d0_4,
                    R.id.tm_d0_5, R.id.tm_d0_6, R.id.tm_d1_0, R.id.tm_d1_1, R.id.tm_d1_2,
                    R.id.tm_d1_3, R.id.tm_d1_4, R.id.tm_d1_5, R.id.tm_d1_6, R.id.tm_d2_0,
                    R.id.tm_d2_1, R.id.tm_d2_2, R.id.tm_d2_3, R.id.tm_d2_4, R.id.tm_d2_5,
                    R.id.tm_d2_6, R.id.tm_d3_0, R.id.tm_d3_1, R.id.tm_d3_2, R.id.tm_d3_3,
                    R.id.tm_d3_4, R.id.tm_d3_5, R.id.tm_d3_6,
            }, 10.0f, false),
            new Entry(new int[] {
                    R.id.tm_l0_0, R.id.tm_l0_1, R.id.tm_l0_2, R.id.tm_l0_3, R.id.tm_l1_0,
                    R.id.tm_l1_1, R.id.tm_l1_2, R.id.tm_l1_3, R.id.tm_l2_0, R.id.tm_l2_1,
                    R.id.tm_l2_2, R.id.tm_l2_3, R.id.tm_l3_0, R.id.tm_l3_1, R.id.tm_l3_2,
                    R.id.tm_l3_3,
            }, 11.0f, false),
            new Entry(new int[] {
                    R.id.tm_b0_0_0, R.id.tm_b0_0_1, R.id.tm_b0_0_2, R.id.tm_b0_0_3,
                    R.id.tm_b0_0_4, R.id.tm_b0_0_5, R.id.tm_b0_0_6, R.id.tm_b0_1_0,
                    R.id.tm_b0_1_1, R.id.tm_b0_1_2, R.id.tm_b0_1_3, R.id.tm_b0_1_4,
                    R.id.tm_b0_1_5, R.id.tm_b0_1_6, R.id.tm_b0_2_0, R.id.tm_b0_2_1,
                    R.id.tm_b0_2_2, R.id.tm_b0_2_3, R.id.tm_b0_2_4, R.id.tm_b0_2_5,
                    R.id.tm_b0_2_6, R.id.tm_b0_3_0, R.id.tm_b0_3_1, R.id.tm_b0_3_2,
                    R.id.tm_b0_3_3, R.id.tm_b0_3_4, R.id.tm_b0_3_5, R.id.tm_b0_3_6,
                    R.id.tm_b1_0_0, R.id.tm_b1_0_1, R.id.tm_b1_0_2, R.id.tm_b1_0_3,
                    R.id.tm_b1_0_4, R.id.tm_b1_0_5, R.id.tm_b1_0_6, R.id.tm_b1_1_0,
                    R.id.tm_b1_1_1, R.id.tm_b1_1_2, R.id.tm_b1_1_3, R.id.tm_b1_1_4,
                    R.id.tm_b1_1_5, R.id.tm_b1_1_6, R.id.tm_b1_2_0, R.id.tm_b1_2_1,
                    R.id.tm_b1_2_2, R.id.tm_b1_2_3, R.id.tm_b1_2_4, R.id.tm_b1_2_5,
                    R.id.tm_b1_2_6, R.id.tm_b1_3_0, R.id.tm_b1_3_1, R.id.tm_b1_3_2,
                    R.id.tm_b1_3_3, R.id.tm_b1_3_4, R.id.tm_b1_3_5, R.id.tm_b1_3_6,
                    R.id.tm_b2_0_0, R.id.tm_b2_0_1, R.id.tm_b2_0_2, R.id.tm_b2_0_3,
                    R.id.tm_b2_0_4, R.id.tm_b2_0_5, R.id.tm_b2_0_6, R.id.tm_b2_1_0,
                    R.id.tm_b2_1_1, R.id.tm_b2_1_2, R.id.tm_b2_1_3, R.id.tm_b2_1_4,
                    R.id.tm_b2_1_5, R.id.tm_b2_1_6, R.id.tm_b2_2_0, R.id.tm_b2_2_1,
                    R.id.tm_b2_2_2, R.id.tm_b2_2_3, R.id.tm_b2_2_4, R.id.tm_b2_2_5,
                    R.id.tm_b2_2_6, R.id.tm_b2_3_0, R.id.tm_b2_3_1, R.id.tm_b2_3_2,
                    R.id.tm_b2_3_3, R.id.tm_b2_3_4, R.id.tm_b2_3_5, R.id.tm_b2_3_6,
                    R.id.tm_b3_0_0, R.id.tm_b3_0_1, R.id.tm_b3_0_2, R.id.tm_b3_0_3,
                    R.id.tm_b3_0_4, R.id.tm_b3_0_5, R.id.tm_b3_0_6, R.id.tm_b3_1_0,
                    R.id.tm_b3_1_1, R.id.tm_b3_1_2, R.id.tm_b3_1_3, R.id.tm_b3_1_4,
                    R.id.tm_b3_1_5, R.id.tm_b3_1_6, R.id.tm_b3_2_0, R.id.tm_b3_2_1,
                    R.id.tm_b3_2_2, R.id.tm_b3_2_3, R.id.tm_b3_2_4, R.id.tm_b3_2_5,
                    R.id.tm_b3_2_6, R.id.tm_b3_3_0, R.id.tm_b3_3_1, R.id.tm_b3_3_2,
                    R.id.tm_b3_3_3, R.id.tm_b3_3_4, R.id.tm_b3_3_5, R.id.tm_b3_3_6,
            }, 10.5f, true),
    };

    /** res/layout/widget_team_week.xml — 기준 sp (설정 배율을 곱한다) */
    static final Entry[] WIDGET_TEAM_WEEK = {
            new Entry(new int[] {
                    R.id.tw_title,
            }, 12.0f, false),
            new Entry(new int[] {
                    R.id.tw_d0, R.id.tw_d1, R.id.tw_d2, R.id.tw_d3, R.id.tw_d4, R.id.tw_d5,
                    R.id.tw_d6,
            }, 10.0f, false),
            new Entry(new int[] {
                    R.id.tw_l0, R.id.tw_l1, R.id.tw_l2, R.id.tw_l3,
            }, 11.0f, false),
            new Entry(new int[] {
                    R.id.tw_b0_0, R.id.tw_b0_1, R.id.tw_b0_2, R.id.tw_b0_3, R.id.tw_b0_4,
                    R.id.tw_b0_5, R.id.tw_b0_6, R.id.tw_b1_0, R.id.tw_b1_1, R.id.tw_b1_2,
                    R.id.tw_b1_3, R.id.tw_b1_4, R.id.tw_b1_5, R.id.tw_b1_6, R.id.tw_b2_0,
                    R.id.tw_b2_1, R.id.tw_b2_2, R.id.tw_b2_3, R.id.tw_b2_4, R.id.tw_b2_5,
                    R.id.tw_b2_6, R.id.tw_b3_0, R.id.tw_b3_1, R.id.tw_b3_2, R.id.tw_b3_3,
                    R.id.tw_b3_4, R.id.tw_b3_5, R.id.tw_b3_6,
            }, 11.5f, true),
    };

    /** res/layout/widget_three_day.xml — 기준 sp (설정 배율을 곱한다) */
    static final Entry[] WIDGET_THREE_DAY = {
            new Entry(new int[] {
                    R.id.td_title,
            }, 12.0f, false),
            new Entry(new int[] {
                    R.id.td_d0, R.id.td_d1, R.id.td_d2,
            }, 13.5f, false),
            new Entry(new int[] {
                    R.id.td_b0, R.id.td_b1, R.id.td_b2,
            }, 11.5f, true),
            new Entry(new int[] {
                    R.id.td_m0, R.id.td_m1, R.id.td_m2,
            }, 12.5f, false),
    };

    /** res/layout/widget_two_day.xml — 기준 sp (설정 배율을 곱한다) */
    static final Entry[] WIDGET_TWO_DAY = {
            new Entry(new int[] {
                    R.id.t2_d0, R.id.t2_d1,
            }, 12.0f, false),
            new Entry(new int[] {
                    R.id.t2_w0, R.id.t2_w1,
            }, 9.5f, false),
            new Entry(new int[] {
                    R.id.t2_b0, R.id.t2_b1,
            }, 11.0f, true),
    };

    /** res/layout/widget_week7.xml — 기준 sp (설정 배율을 곱한다) */
    static final Entry[] WIDGET_WEEK7 = {
            new Entry(new int[] {
                    R.id.w7_title, R.id.w7_d0, R.id.w7_d1, R.id.w7_d2, R.id.w7_d3, R.id.w7_d4,
                    R.id.w7_d5, R.id.w7_d6,
            }, 12.0f, false),
            new Entry(new int[] {
                    R.id.w7_w0, R.id.w7_w1, R.id.w7_w2, R.id.w7_w3, R.id.w7_w4, R.id.w7_w5,
                    R.id.w7_w6,
            }, 10.0f, false),
            new Entry(new int[] {
                    R.id.w7_b0, R.id.w7_b1, R.id.w7_b2, R.id.w7_b3, R.id.w7_b4, R.id.w7_b5,
                    R.id.w7_b6,
            }, 11.5f, true),
    };

    /** res/layout/widget_shift_today.xml — 기준 sp (설정 배율을 곱한다) */
    static final Entry[] WIDGET_SHIFT_TODAY = {
            new Entry(new int[] {
                    R.id.w_head, R.id.w_date,
            }, 13.0f, false),
            new Entry(new int[] {
                    R.id.w_code,
            }, 30.0f, false),
            new Entry(new int[] {
                    R.id.w_memo, R.id.w_next,
            }, 12.0f, false),
    };

    /** res/layout/widget_shift_week.xml — 기준 sp (설정 배율을 곱한다) */
    static final Entry[] WIDGET_SHIFT_WEEK = {
            new Entry(new int[] {
                    R.id.lw_title,
            }, 11.0f, false),
            new Entry(new int[] {
                    R.id.w_d0, R.id.w_d1, R.id.w_d2, R.id.w_d3, R.id.w_d4, R.id.w_d5,
                    R.id.w_d6,
            }, 11.5f, false),
            new Entry(new int[] {
                    R.id.w_c0, R.id.w_c1, R.id.w_c2, R.id.w_c3, R.id.w_c4, R.id.w_c5,
                    R.id.w_c6,
            }, 15.5f, false),
    };

    /** res/layout/widget_shift_week_tall.xml — 기준 sp (설정 배율을 곱한다) */
    static final Entry[] WIDGET_SHIFT_WEEK_TALL = {
            new Entry(new int[] {
                    R.id.lw_title,
            }, 11.0f, false),
            new Entry(new int[] {
                    R.id.w_h_head, R.id.w_h_next, R.id.w_h_nextdate,
            }, 12.0f, false),
            new Entry(new int[] {
                    R.id.w_h_code,
            }, 25.0f, false),
            new Entry(new int[] {
                    R.id.w_d0, R.id.w_d1, R.id.w_d2, R.id.w_d3, R.id.w_d4, R.id.w_d5,
                    R.id.w_d6,
            }, 11.5f, false),
            new Entry(new int[] {
                    R.id.w_c0, R.id.w_c1, R.id.w_c2, R.id.w_c3, R.id.w_c4, R.id.w_c5,
                    R.id.w_c6,
            }, 15.5f, false),
    };

    /** 레이아웃 리소스 → 글자 크기 기준값 표 (모르는 레이아웃은 null) */
    static Entry[] of(int layoutRes) {
        if (layoutRes == R.layout.widget_four_day) return WIDGET_FOUR_DAY;
        if (layoutRes == R.layout.widget_month) return WIDGET_MONTH;
        if (layoutRes == R.layout.widget_month_small) return WIDGET_MONTH_SMALL;
        if (layoutRes == R.layout.widget_one_day) return WIDGET_ONE_DAY;
        if (layoutRes == R.layout.widget_team_four_day) return WIDGET_TEAM_FOUR_DAY;
        if (layoutRes == R.layout.widget_team_month) return WIDGET_TEAM_MONTH;
        if (layoutRes == R.layout.widget_team_week) return WIDGET_TEAM_WEEK;
        if (layoutRes == R.layout.widget_three_day) return WIDGET_THREE_DAY;
        if (layoutRes == R.layout.widget_two_day) return WIDGET_TWO_DAY;
        if (layoutRes == R.layout.widget_week7) return WIDGET_WEEK7;
        if (layoutRes == R.layout.widget_shift_today) return WIDGET_SHIFT_TODAY;
        if (layoutRes == R.layout.widget_shift_week) return WIDGET_SHIFT_WEEK;
        if (layoutRes == R.layout.widget_shift_week_tall) return WIDGET_SHIFT_WEEK_TALL;
        return null;
    }

}
