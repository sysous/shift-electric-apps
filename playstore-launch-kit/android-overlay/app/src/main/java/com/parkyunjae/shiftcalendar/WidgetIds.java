package com.parkyunjae.shiftcalendar;

/**
 * 위젯 레이아웃의 뷰 id 표. tools/gen-widget-layouts.py 가 생성한다(직접 고치지 말 것).
 * RemoteViews 는 코드로 뷰를 만들 수 없어서, 칸마다 미리 만든 뷰를 id 로 채운다.
 *
 * v1.3.0 — 머리줄(⚙ · 제목 · ↻), 공휴일 이름, 메모 점 id 가 붙었다(모양은 v1.3.1 에서 확대).
 *  HEAD_* 배열 순서: { 설정, 새로고침, (‹), 제목, (›) } — 코드에서 같은 순서로 쓴다.
 */
final class WidgetIds {

    private WidgetIds() {
    }

    /** 한달 달력: 6주 × 7일 */
    static final int[] MONTH_CELL = {
        R.id.wm_c0, R.id.wm_c1, R.id.wm_c2, R.id.wm_c3, R.id.wm_c4, R.id.wm_c5, R.id.wm_c6,
        R.id.wm_c7, R.id.wm_c8, R.id.wm_c9, R.id.wm_c10, R.id.wm_c11, R.id.wm_c12, R.id.wm_c13,
        R.id.wm_c14, R.id.wm_c15, R.id.wm_c16, R.id.wm_c17, R.id.wm_c18, R.id.wm_c19,
        R.id.wm_c20, R.id.wm_c21, R.id.wm_c22, R.id.wm_c23, R.id.wm_c24, R.id.wm_c25,
        R.id.wm_c26, R.id.wm_c27, R.id.wm_c28, R.id.wm_c29, R.id.wm_c30, R.id.wm_c31,
        R.id.wm_c32, R.id.wm_c33, R.id.wm_c34, R.id.wm_c35, R.id.wm_c36, R.id.wm_c37,
        R.id.wm_c38, R.id.wm_c39, R.id.wm_c40, R.id.wm_c41,
    };
    static final int[] MONTH_DATE = {
        R.id.wm_d0, R.id.wm_d1, R.id.wm_d2, R.id.wm_d3, R.id.wm_d4, R.id.wm_d5, R.id.wm_d6,
        R.id.wm_d7, R.id.wm_d8, R.id.wm_d9, R.id.wm_d10, R.id.wm_d11, R.id.wm_d12, R.id.wm_d13,
        R.id.wm_d14, R.id.wm_d15, R.id.wm_d16, R.id.wm_d17, R.id.wm_d18, R.id.wm_d19,
        R.id.wm_d20, R.id.wm_d21, R.id.wm_d22, R.id.wm_d23, R.id.wm_d24, R.id.wm_d25,
        R.id.wm_d26, R.id.wm_d27, R.id.wm_d28, R.id.wm_d29, R.id.wm_d30, R.id.wm_d31,
        R.id.wm_d32, R.id.wm_d33, R.id.wm_d34, R.id.wm_d35, R.id.wm_d36, R.id.wm_d37,
        R.id.wm_d38, R.id.wm_d39, R.id.wm_d40, R.id.wm_d41,
    };
    static final int[] MONTH_HOL = {
        R.id.wm_h0, R.id.wm_h1, R.id.wm_h2, R.id.wm_h3, R.id.wm_h4, R.id.wm_h5, R.id.wm_h6,
        R.id.wm_h7, R.id.wm_h8, R.id.wm_h9, R.id.wm_h10, R.id.wm_h11, R.id.wm_h12, R.id.wm_h13,
        R.id.wm_h14, R.id.wm_h15, R.id.wm_h16, R.id.wm_h17, R.id.wm_h18, R.id.wm_h19,
        R.id.wm_h20, R.id.wm_h21, R.id.wm_h22, R.id.wm_h23, R.id.wm_h24, R.id.wm_h25,
        R.id.wm_h26, R.id.wm_h27, R.id.wm_h28, R.id.wm_h29, R.id.wm_h30, R.id.wm_h31,
        R.id.wm_h32, R.id.wm_h33, R.id.wm_h34, R.id.wm_h35, R.id.wm_h36, R.id.wm_h37,
        R.id.wm_h38, R.id.wm_h39, R.id.wm_h40, R.id.wm_h41,
    };
    static final int[] MONTH_BADGE = {
        R.id.wm_b0, R.id.wm_b1, R.id.wm_b2, R.id.wm_b3, R.id.wm_b4, R.id.wm_b5, R.id.wm_b6,
        R.id.wm_b7, R.id.wm_b8, R.id.wm_b9, R.id.wm_b10, R.id.wm_b11, R.id.wm_b12, R.id.wm_b13,
        R.id.wm_b14, R.id.wm_b15, R.id.wm_b16, R.id.wm_b17, R.id.wm_b18, R.id.wm_b19,
        R.id.wm_b20, R.id.wm_b21, R.id.wm_b22, R.id.wm_b23, R.id.wm_b24, R.id.wm_b25,
        R.id.wm_b26, R.id.wm_b27, R.id.wm_b28, R.id.wm_b29, R.id.wm_b30, R.id.wm_b31,
        R.id.wm_b32, R.id.wm_b33, R.id.wm_b34, R.id.wm_b35, R.id.wm_b36, R.id.wm_b37,
        R.id.wm_b38, R.id.wm_b39, R.id.wm_b40, R.id.wm_b41,
    };
    static final int[] MONTH_DISC = {
        R.id.wm_b0c, R.id.wm_b1c, R.id.wm_b2c, R.id.wm_b3c, R.id.wm_b4c, R.id.wm_b5c,
        R.id.wm_b6c, R.id.wm_b7c, R.id.wm_b8c, R.id.wm_b9c, R.id.wm_b10c, R.id.wm_b11c,
        R.id.wm_b12c, R.id.wm_b13c, R.id.wm_b14c, R.id.wm_b15c, R.id.wm_b16c, R.id.wm_b17c,
        R.id.wm_b18c, R.id.wm_b19c, R.id.wm_b20c, R.id.wm_b21c, R.id.wm_b22c, R.id.wm_b23c,
        R.id.wm_b24c, R.id.wm_b25c, R.id.wm_b26c, R.id.wm_b27c, R.id.wm_b28c, R.id.wm_b29c,
        R.id.wm_b30c, R.id.wm_b31c, R.id.wm_b32c, R.id.wm_b33c, R.id.wm_b34c, R.id.wm_b35c,
        R.id.wm_b36c, R.id.wm_b37c, R.id.wm_b38c, R.id.wm_b39c, R.id.wm_b40c, R.id.wm_b41c,
    };
    static final int[] MONTH_DOT = {
        R.id.wm_n0, R.id.wm_n1, R.id.wm_n2, R.id.wm_n3, R.id.wm_n4, R.id.wm_n5, R.id.wm_n6,
        R.id.wm_n7, R.id.wm_n8, R.id.wm_n9, R.id.wm_n10, R.id.wm_n11, R.id.wm_n12, R.id.wm_n13,
        R.id.wm_n14, R.id.wm_n15, R.id.wm_n16, R.id.wm_n17, R.id.wm_n18, R.id.wm_n19,
        R.id.wm_n20, R.id.wm_n21, R.id.wm_n22, R.id.wm_n23, R.id.wm_n24, R.id.wm_n25,
        R.id.wm_n26, R.id.wm_n27, R.id.wm_n28, R.id.wm_n29, R.id.wm_n30, R.id.wm_n31,
        R.id.wm_n32, R.id.wm_n33, R.id.wm_n34, R.id.wm_n35, R.id.wm_n36, R.id.wm_n37,
        R.id.wm_n38, R.id.wm_n39, R.id.wm_n40, R.id.wm_n41,
    };
    static final int[] MONTH_ROW = {
        R.id.wm_row0, R.id.wm_row1, R.id.wm_row2, R.id.wm_row3, R.id.wm_row4, R.id.wm_row5,
    };
    static final int[] MONTH_DOW = {
        R.id.wm_dow0, R.id.wm_dow1, R.id.wm_dow2, R.id.wm_dow3, R.id.wm_dow4, R.id.wm_dow5,
        R.id.wm_dow6,
    };
    static final int[] MONTH_HEAD = {
        R.id.wm_cfg, R.id.wm_refresh, R.id.wm_prev, R.id.wm_title, R.id.wm_next,
    };

    /** 작은 한달 달력: 6주 × 7일 */
    static final int[] SMALL_CELL = {
        R.id.sm_c0, R.id.sm_c1, R.id.sm_c2, R.id.sm_c3, R.id.sm_c4, R.id.sm_c5, R.id.sm_c6,
        R.id.sm_c7, R.id.sm_c8, R.id.sm_c9, R.id.sm_c10, R.id.sm_c11, R.id.sm_c12, R.id.sm_c13,
        R.id.sm_c14, R.id.sm_c15, R.id.sm_c16, R.id.sm_c17, R.id.sm_c18, R.id.sm_c19,
        R.id.sm_c20, R.id.sm_c21, R.id.sm_c22, R.id.sm_c23, R.id.sm_c24, R.id.sm_c25,
        R.id.sm_c26, R.id.sm_c27, R.id.sm_c28, R.id.sm_c29, R.id.sm_c30, R.id.sm_c31,
        R.id.sm_c32, R.id.sm_c33, R.id.sm_c34, R.id.sm_c35, R.id.sm_c36, R.id.sm_c37,
        R.id.sm_c38, R.id.sm_c39, R.id.sm_c40, R.id.sm_c41,
    };
    static final int[] SMALL_DATE = {
        R.id.sm_d0, R.id.sm_d1, R.id.sm_d2, R.id.sm_d3, R.id.sm_d4, R.id.sm_d5, R.id.sm_d6,
        R.id.sm_d7, R.id.sm_d8, R.id.sm_d9, R.id.sm_d10, R.id.sm_d11, R.id.sm_d12, R.id.sm_d13,
        R.id.sm_d14, R.id.sm_d15, R.id.sm_d16, R.id.sm_d17, R.id.sm_d18, R.id.sm_d19,
        R.id.sm_d20, R.id.sm_d21, R.id.sm_d22, R.id.sm_d23, R.id.sm_d24, R.id.sm_d25,
        R.id.sm_d26, R.id.sm_d27, R.id.sm_d28, R.id.sm_d29, R.id.sm_d30, R.id.sm_d31,
        R.id.sm_d32, R.id.sm_d33, R.id.sm_d34, R.id.sm_d35, R.id.sm_d36, R.id.sm_d37,
        R.id.sm_d38, R.id.sm_d39, R.id.sm_d40, R.id.sm_d41,
    };
    static final int[] SMALL_HOL = {
        R.id.sm_h0, R.id.sm_h1, R.id.sm_h2, R.id.sm_h3, R.id.sm_h4, R.id.sm_h5, R.id.sm_h6,
        R.id.sm_h7, R.id.sm_h8, R.id.sm_h9, R.id.sm_h10, R.id.sm_h11, R.id.sm_h12, R.id.sm_h13,
        R.id.sm_h14, R.id.sm_h15, R.id.sm_h16, R.id.sm_h17, R.id.sm_h18, R.id.sm_h19,
        R.id.sm_h20, R.id.sm_h21, R.id.sm_h22, R.id.sm_h23, R.id.sm_h24, R.id.sm_h25,
        R.id.sm_h26, R.id.sm_h27, R.id.sm_h28, R.id.sm_h29, R.id.sm_h30, R.id.sm_h31,
        R.id.sm_h32, R.id.sm_h33, R.id.sm_h34, R.id.sm_h35, R.id.sm_h36, R.id.sm_h37,
        R.id.sm_h38, R.id.sm_h39, R.id.sm_h40, R.id.sm_h41,
    };
    static final int[] SMALL_BADGE = {
        R.id.sm_b0, R.id.sm_b1, R.id.sm_b2, R.id.sm_b3, R.id.sm_b4, R.id.sm_b5, R.id.sm_b6,
        R.id.sm_b7, R.id.sm_b8, R.id.sm_b9, R.id.sm_b10, R.id.sm_b11, R.id.sm_b12, R.id.sm_b13,
        R.id.sm_b14, R.id.sm_b15, R.id.sm_b16, R.id.sm_b17, R.id.sm_b18, R.id.sm_b19,
        R.id.sm_b20, R.id.sm_b21, R.id.sm_b22, R.id.sm_b23, R.id.sm_b24, R.id.sm_b25,
        R.id.sm_b26, R.id.sm_b27, R.id.sm_b28, R.id.sm_b29, R.id.sm_b30, R.id.sm_b31,
        R.id.sm_b32, R.id.sm_b33, R.id.sm_b34, R.id.sm_b35, R.id.sm_b36, R.id.sm_b37,
        R.id.sm_b38, R.id.sm_b39, R.id.sm_b40, R.id.sm_b41,
    };
    static final int[] SMALL_DISC = {
        R.id.sm_b0c, R.id.sm_b1c, R.id.sm_b2c, R.id.sm_b3c, R.id.sm_b4c, R.id.sm_b5c,
        R.id.sm_b6c, R.id.sm_b7c, R.id.sm_b8c, R.id.sm_b9c, R.id.sm_b10c, R.id.sm_b11c,
        R.id.sm_b12c, R.id.sm_b13c, R.id.sm_b14c, R.id.sm_b15c, R.id.sm_b16c, R.id.sm_b17c,
        R.id.sm_b18c, R.id.sm_b19c, R.id.sm_b20c, R.id.sm_b21c, R.id.sm_b22c, R.id.sm_b23c,
        R.id.sm_b24c, R.id.sm_b25c, R.id.sm_b26c, R.id.sm_b27c, R.id.sm_b28c, R.id.sm_b29c,
        R.id.sm_b30c, R.id.sm_b31c, R.id.sm_b32c, R.id.sm_b33c, R.id.sm_b34c, R.id.sm_b35c,
        R.id.sm_b36c, R.id.sm_b37c, R.id.sm_b38c, R.id.sm_b39c, R.id.sm_b40c, R.id.sm_b41c,
    };
    static final int[] SMALL_ROW = {
        R.id.sm_row0, R.id.sm_row1, R.id.sm_row2, R.id.sm_row3, R.id.sm_row4, R.id.sm_row5,
    };
    static final int[] SMALL_DOW = {
        R.id.sm_dow0, R.id.sm_dow1, R.id.sm_dow2, R.id.sm_dow3, R.id.sm_dow4, R.id.sm_dow5,
        R.id.sm_dow6,
    };
    static final int[] SMALL_HEAD = {
        R.id.sm_cfg, R.id.sm_refresh, R.id.sm_prev, R.id.sm_title, R.id.sm_next,
    };

    /** 일주일 (4×1) */
    static final int[] WEEK_CELL = {
        R.id.w7_c0, R.id.w7_c1, R.id.w7_c2, R.id.w7_c3, R.id.w7_c4, R.id.w7_c5, R.id.w7_c6,
    };
    static final int[] WEEK_DATE = {
        R.id.w7_d0, R.id.w7_d1, R.id.w7_d2, R.id.w7_d3, R.id.w7_d4, R.id.w7_d5, R.id.w7_d6,
    };
    static final int[] WEEK_DOW = {
        R.id.w7_w0, R.id.w7_w1, R.id.w7_w2, R.id.w7_w3, R.id.w7_w4, R.id.w7_w5, R.id.w7_w6,
    };
    static final int[] WEEK_BADGE = {
        R.id.w7_b0, R.id.w7_b1, R.id.w7_b2, R.id.w7_b3, R.id.w7_b4, R.id.w7_b5, R.id.w7_b6,
    };
    static final int[] WEEK_DISC = {
        R.id.w7_b0c, R.id.w7_b1c, R.id.w7_b2c, R.id.w7_b3c, R.id.w7_b4c, R.id.w7_b5c,
        R.id.w7_b6c,
    };
    static final int[] WEEK_HEAD = {
        R.id.w7_cfg, R.id.w7_refresh, R.id.w7_title,
    };

    /** 4일 (2×2) */
    static final int[] FOUR_CELL = {
        R.id.fd_c0, R.id.fd_c1, R.id.fd_c2, R.id.fd_c3,
    };
    static final int[] FOUR_DATE = {
        R.id.fd_d0, R.id.fd_d1, R.id.fd_d2, R.id.fd_d3,
    };
    static final int[] FOUR_DOW = {
        R.id.fd_w0, R.id.fd_w1, R.id.fd_w2, R.id.fd_w3,
    };
    static final int[] FOUR_BADGE = {
        R.id.fd_b0, R.id.fd_b1, R.id.fd_b2, R.id.fd_b3,
    };
    static final int[] FOUR_DISC = {
        R.id.fd_b0c, R.id.fd_b1c, R.id.fd_b2c, R.id.fd_b3c,
    };
    static final int[] FOUR_HEAD = {
        R.id.fd_cfg, R.id.fd_refresh, R.id.fd_title,
    };

    /** 3일 + 메모 (3×2) */
    static final int[] THREE_DATE = {
        R.id.td_d0, R.id.td_d1, R.id.td_d2,
    };
    static final int[] THREE_BADGE = {
        R.id.td_b0, R.id.td_b1, R.id.td_b2,
    };
    static final int[] THREE_DISC = {
        R.id.td_b0c, R.id.td_b1c, R.id.td_b2c,
    };
    static final int[] THREE_MEMO = {
        R.id.td_m0, R.id.td_m1, R.id.td_m2,
    };
    static final int[] THREE_HEAD = {
        R.id.td_cfg, R.id.td_refresh, R.id.td_title,
    };

    /** 2일 (2×1) */
    static final int[] TWO_CELL = {
        R.id.t2_c0, R.id.t2_c1,
    };
    static final int[] TWO_DATE = {
        R.id.t2_d0, R.id.t2_d1,
    };
    static final int[] TWO_DOW = {
        R.id.t2_w0, R.id.t2_w1,
    };
    static final int[] TWO_BADGE = {
        R.id.t2_b0, R.id.t2_b1,
    };
    static final int[] TWO_DISC = {
        R.id.t2_b0c, R.id.t2_b1c,
    };
    static final int[] TWO_HEAD = {
        R.id.t2_cfg, R.id.t2_refresh,
    };

    /** 하루 (1×1) */
    static final int[] ONE_HEAD = {
        R.id.od_cfg, R.id.od_refresh,
    };

    /** 동료 7일 (4×2): 4조 × 7일 */
    static final int[] TEAM_WEEK_DATE = {
        R.id.tw_d0, R.id.tw_d1, R.id.tw_d2, R.id.tw_d3, R.id.tw_d4, R.id.tw_d5, R.id.tw_d6,
    };
    static final int[] TEAM_WEEK_LETTER = {
        R.id.tw_l0, R.id.tw_l1, R.id.tw_l2, R.id.tw_l3,
    };
    static final int[] TEAM_WEEK_BADGE = {
        R.id.tw_b0_0, R.id.tw_b0_1, R.id.tw_b0_2, R.id.tw_b0_3, R.id.tw_b0_4, R.id.tw_b0_5,
        R.id.tw_b0_6, R.id.tw_b1_0, R.id.tw_b1_1, R.id.tw_b1_2, R.id.tw_b1_3, R.id.tw_b1_4,
        R.id.tw_b1_5, R.id.tw_b1_6, R.id.tw_b2_0, R.id.tw_b2_1, R.id.tw_b2_2, R.id.tw_b2_3,
        R.id.tw_b2_4, R.id.tw_b2_5, R.id.tw_b2_6, R.id.tw_b3_0, R.id.tw_b3_1, R.id.tw_b3_2,
        R.id.tw_b3_3, R.id.tw_b3_4, R.id.tw_b3_5, R.id.tw_b3_6,
    };
    static final int[] TEAM_WEEK_DISC = {
        R.id.tw_b0_0c, R.id.tw_b0_1c, R.id.tw_b0_2c, R.id.tw_b0_3c, R.id.tw_b0_4c,
        R.id.tw_b0_5c, R.id.tw_b0_6c, R.id.tw_b1_0c, R.id.tw_b1_1c, R.id.tw_b1_2c,
        R.id.tw_b1_3c, R.id.tw_b1_4c, R.id.tw_b1_5c, R.id.tw_b1_6c, R.id.tw_b2_0c,
        R.id.tw_b2_1c, R.id.tw_b2_2c, R.id.tw_b2_3c, R.id.tw_b2_4c, R.id.tw_b2_5c,
        R.id.tw_b2_6c, R.id.tw_b3_0c, R.id.tw_b3_1c, R.id.tw_b3_2c, R.id.tw_b3_3c,
        R.id.tw_b3_4c, R.id.tw_b3_5c, R.id.tw_b3_6c,
    };
    static final int[] TEAM_WEEK_HEAD = {
        R.id.tw_cfg, R.id.tw_refresh, R.id.tw_title,
    };

    /** 동료 한달 (4×4): 4주 블록 × 4조 × 7일 */
    static final int[] TEAM_MONTH_BLOCK = {
        R.id.tm_blk0, R.id.tm_blk1, R.id.tm_blk2, R.id.tm_blk3,
    };
    static final int[] TEAM_MONTH_DATE = {
        R.id.tm_d0_0, R.id.tm_d0_1, R.id.tm_d0_2, R.id.tm_d0_3, R.id.tm_d0_4, R.id.tm_d0_5,
        R.id.tm_d0_6, R.id.tm_d1_0, R.id.tm_d1_1, R.id.tm_d1_2, R.id.tm_d1_3, R.id.tm_d1_4,
        R.id.tm_d1_5, R.id.tm_d1_6, R.id.tm_d2_0, R.id.tm_d2_1, R.id.tm_d2_2, R.id.tm_d2_3,
        R.id.tm_d2_4, R.id.tm_d2_5, R.id.tm_d2_6, R.id.tm_d3_0, R.id.tm_d3_1, R.id.tm_d3_2,
        R.id.tm_d3_3, R.id.tm_d3_4, R.id.tm_d3_5, R.id.tm_d3_6,
    };
    static final int[] TEAM_MONTH_LETTER = {
        R.id.tm_l0_0, R.id.tm_l0_1, R.id.tm_l0_2, R.id.tm_l0_3, R.id.tm_l1_0, R.id.tm_l1_1,
        R.id.tm_l1_2, R.id.tm_l1_3, R.id.tm_l2_0, R.id.tm_l2_1, R.id.tm_l2_2, R.id.tm_l2_3,
        R.id.tm_l3_0, R.id.tm_l3_1, R.id.tm_l3_2, R.id.tm_l3_3,
    };
    static final int[] TEAM_MONTH_BADGE = {
        R.id.tm_b0_0_0, R.id.tm_b0_0_1, R.id.tm_b0_0_2, R.id.tm_b0_0_3, R.id.tm_b0_0_4,
        R.id.tm_b0_0_5, R.id.tm_b0_0_6, R.id.tm_b0_1_0, R.id.tm_b0_1_1, R.id.tm_b0_1_2,
        R.id.tm_b0_1_3, R.id.tm_b0_1_4, R.id.tm_b0_1_5, R.id.tm_b0_1_6, R.id.tm_b0_2_0,
        R.id.tm_b0_2_1, R.id.tm_b0_2_2, R.id.tm_b0_2_3, R.id.tm_b0_2_4, R.id.tm_b0_2_5,
        R.id.tm_b0_2_6, R.id.tm_b0_3_0, R.id.tm_b0_3_1, R.id.tm_b0_3_2, R.id.tm_b0_3_3,
        R.id.tm_b0_3_4, R.id.tm_b0_3_5, R.id.tm_b0_3_6, R.id.tm_b1_0_0, R.id.tm_b1_0_1,
        R.id.tm_b1_0_2, R.id.tm_b1_0_3, R.id.tm_b1_0_4, R.id.tm_b1_0_5, R.id.tm_b1_0_6,
        R.id.tm_b1_1_0, R.id.tm_b1_1_1, R.id.tm_b1_1_2, R.id.tm_b1_1_3, R.id.tm_b1_1_4,
        R.id.tm_b1_1_5, R.id.tm_b1_1_6, R.id.tm_b1_2_0, R.id.tm_b1_2_1, R.id.tm_b1_2_2,
        R.id.tm_b1_2_3, R.id.tm_b1_2_4, R.id.tm_b1_2_5, R.id.tm_b1_2_6, R.id.tm_b1_3_0,
        R.id.tm_b1_3_1, R.id.tm_b1_3_2, R.id.tm_b1_3_3, R.id.tm_b1_3_4, R.id.tm_b1_3_5,
        R.id.tm_b1_3_6, R.id.tm_b2_0_0, R.id.tm_b2_0_1, R.id.tm_b2_0_2, R.id.tm_b2_0_3,
        R.id.tm_b2_0_4, R.id.tm_b2_0_5, R.id.tm_b2_0_6, R.id.tm_b2_1_0, R.id.tm_b2_1_1,
        R.id.tm_b2_1_2, R.id.tm_b2_1_3, R.id.tm_b2_1_4, R.id.tm_b2_1_5, R.id.tm_b2_1_6,
        R.id.tm_b2_2_0, R.id.tm_b2_2_1, R.id.tm_b2_2_2, R.id.tm_b2_2_3, R.id.tm_b2_2_4,
        R.id.tm_b2_2_5, R.id.tm_b2_2_6, R.id.tm_b2_3_0, R.id.tm_b2_3_1, R.id.tm_b2_3_2,
        R.id.tm_b2_3_3, R.id.tm_b2_3_4, R.id.tm_b2_3_5, R.id.tm_b2_3_6, R.id.tm_b3_0_0,
        R.id.tm_b3_0_1, R.id.tm_b3_0_2, R.id.tm_b3_0_3, R.id.tm_b3_0_4, R.id.tm_b3_0_5,
        R.id.tm_b3_0_6, R.id.tm_b3_1_0, R.id.tm_b3_1_1, R.id.tm_b3_1_2, R.id.tm_b3_1_3,
        R.id.tm_b3_1_4, R.id.tm_b3_1_5, R.id.tm_b3_1_6, R.id.tm_b3_2_0, R.id.tm_b3_2_1,
        R.id.tm_b3_2_2, R.id.tm_b3_2_3, R.id.tm_b3_2_4, R.id.tm_b3_2_5, R.id.tm_b3_2_6,
        R.id.tm_b3_3_0, R.id.tm_b3_3_1, R.id.tm_b3_3_2, R.id.tm_b3_3_3, R.id.tm_b3_3_4,
        R.id.tm_b3_3_5, R.id.tm_b3_3_6,
    };
    static final int[] TEAM_MONTH_DISC = {
        R.id.tm_b0_0_0c, R.id.tm_b0_0_1c, R.id.tm_b0_0_2c, R.id.tm_b0_0_3c, R.id.tm_b0_0_4c,
        R.id.tm_b0_0_5c, R.id.tm_b0_0_6c, R.id.tm_b0_1_0c, R.id.tm_b0_1_1c, R.id.tm_b0_1_2c,
        R.id.tm_b0_1_3c, R.id.tm_b0_1_4c, R.id.tm_b0_1_5c, R.id.tm_b0_1_6c, R.id.tm_b0_2_0c,
        R.id.tm_b0_2_1c, R.id.tm_b0_2_2c, R.id.tm_b0_2_3c, R.id.tm_b0_2_4c, R.id.tm_b0_2_5c,
        R.id.tm_b0_2_6c, R.id.tm_b0_3_0c, R.id.tm_b0_3_1c, R.id.tm_b0_3_2c, R.id.tm_b0_3_3c,
        R.id.tm_b0_3_4c, R.id.tm_b0_3_5c, R.id.tm_b0_3_6c, R.id.tm_b1_0_0c, R.id.tm_b1_0_1c,
        R.id.tm_b1_0_2c, R.id.tm_b1_0_3c, R.id.tm_b1_0_4c, R.id.tm_b1_0_5c, R.id.tm_b1_0_6c,
        R.id.tm_b1_1_0c, R.id.tm_b1_1_1c, R.id.tm_b1_1_2c, R.id.tm_b1_1_3c, R.id.tm_b1_1_4c,
        R.id.tm_b1_1_5c, R.id.tm_b1_1_6c, R.id.tm_b1_2_0c, R.id.tm_b1_2_1c, R.id.tm_b1_2_2c,
        R.id.tm_b1_2_3c, R.id.tm_b1_2_4c, R.id.tm_b1_2_5c, R.id.tm_b1_2_6c, R.id.tm_b1_3_0c,
        R.id.tm_b1_3_1c, R.id.tm_b1_3_2c, R.id.tm_b1_3_3c, R.id.tm_b1_3_4c, R.id.tm_b1_3_5c,
        R.id.tm_b1_3_6c, R.id.tm_b2_0_0c, R.id.tm_b2_0_1c, R.id.tm_b2_0_2c, R.id.tm_b2_0_3c,
        R.id.tm_b2_0_4c, R.id.tm_b2_0_5c, R.id.tm_b2_0_6c, R.id.tm_b2_1_0c, R.id.tm_b2_1_1c,
        R.id.tm_b2_1_2c, R.id.tm_b2_1_3c, R.id.tm_b2_1_4c, R.id.tm_b2_1_5c, R.id.tm_b2_1_6c,
        R.id.tm_b2_2_0c, R.id.tm_b2_2_1c, R.id.tm_b2_2_2c, R.id.tm_b2_2_3c, R.id.tm_b2_2_4c,
        R.id.tm_b2_2_5c, R.id.tm_b2_2_6c, R.id.tm_b2_3_0c, R.id.tm_b2_3_1c, R.id.tm_b2_3_2c,
        R.id.tm_b2_3_3c, R.id.tm_b2_3_4c, R.id.tm_b2_3_5c, R.id.tm_b2_3_6c, R.id.tm_b3_0_0c,
        R.id.tm_b3_0_1c, R.id.tm_b3_0_2c, R.id.tm_b3_0_3c, R.id.tm_b3_0_4c, R.id.tm_b3_0_5c,
        R.id.tm_b3_0_6c, R.id.tm_b3_1_0c, R.id.tm_b3_1_1c, R.id.tm_b3_1_2c, R.id.tm_b3_1_3c,
        R.id.tm_b3_1_4c, R.id.tm_b3_1_5c, R.id.tm_b3_1_6c, R.id.tm_b3_2_0c, R.id.tm_b3_2_1c,
        R.id.tm_b3_2_2c, R.id.tm_b3_2_3c, R.id.tm_b3_2_4c, R.id.tm_b3_2_5c, R.id.tm_b3_2_6c,
        R.id.tm_b3_3_0c, R.id.tm_b3_3_1c, R.id.tm_b3_3_2c, R.id.tm_b3_3_3c, R.id.tm_b3_3_4c,
        R.id.tm_b3_3_5c, R.id.tm_b3_3_6c,
    };
    static final int[] TEAM_MONTH_HEAD = {
        R.id.tm_cfg, R.id.tm_refresh, R.id.tm_prev, R.id.tm_title, R.id.tm_next,
    };

    /** 동료 4일 (2×2): 4조 × 4일 */
    static final int[] TEAM_FOUR_DATE = {
        R.id.tf_d0, R.id.tf_d1, R.id.tf_d2, R.id.tf_d3,
    };
    static final int[] TEAM_FOUR_LETTER = {
        R.id.tf_l0, R.id.tf_l1, R.id.tf_l2, R.id.tf_l3,
    };
    static final int[] TEAM_FOUR_BADGE = {
        R.id.tf_b0_0, R.id.tf_b0_1, R.id.tf_b0_2, R.id.tf_b0_3, R.id.tf_b1_0, R.id.tf_b1_1,
        R.id.tf_b1_2, R.id.tf_b1_3, R.id.tf_b2_0, R.id.tf_b2_1, R.id.tf_b2_2, R.id.tf_b2_3,
        R.id.tf_b3_0, R.id.tf_b3_1, R.id.tf_b3_2, R.id.tf_b3_3,
    };
    static final int[] TEAM_FOUR_DISC = {
        R.id.tf_b0_0c, R.id.tf_b0_1c, R.id.tf_b0_2c, R.id.tf_b0_3c, R.id.tf_b1_0c,
        R.id.tf_b1_1c, R.id.tf_b1_2c, R.id.tf_b1_3c, R.id.tf_b2_0c, R.id.tf_b2_1c,
        R.id.tf_b2_2c, R.id.tf_b2_3c, R.id.tf_b3_0c, R.id.tf_b3_1c, R.id.tf_b3_2c,
        R.id.tf_b3_3c,
    };
    static final int[] TEAM_FOUR_HEAD = {
        R.id.tf_cfg, R.id.tf_refresh, R.id.tf_title,
    };
}
