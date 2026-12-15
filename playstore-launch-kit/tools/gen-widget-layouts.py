#!/usr/bin/env python3
"""v1.2.0 · 위젯 10종 레이아웃 + id 표(WidgetIds.java) 생성기.

왜 생성기인가
  한달 위젯은 6주 × 7일 = 42칸, 동료 한달 위젯은 4주 블록 × 4조 × 7일 = 112칸이다.
  RemoteViews 는 코드로 뷰를 추가할 수 없어서(런처가 XML 만 inflate 한다) 칸마다
  뷰를 XML 에 미리 만들어 두고 id 로 값을 채워야 한다. 손으로 쓰면 3천 줄이라
  실수가 나므로 여기서 규칙적으로 찍어 낸다.

  생성 결과는 저장소에 커밋한다(빌드가 이 스크립트에 의존하지 않게).

  python3 tools/gen-widget-layouts.py            # 생성
  python3 tools/gen-widget-layouts.py --check    # 결과가 현재 파일과 같은지 확인

주의: RemoteViews 는 @RemoteView 가 붙은 클래스만 inflate 한다.
      LinearLayout / FrameLayout / TextView 만 쓴다(<View>, <Space> 금지).
      구분선은 1dp TextView 로 만든다.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
MAIN = os.path.join(KIT, "android-overlay", "app", "src", "main")
LAYOUT = os.path.join(MAIN, "res", "layout")
JAVA = os.path.join(MAIN, "java", "com", "parkyunjae", "shiftcalendar")

HEAD = ('<?xml version="1.0" encoding="utf-8"?>\n'
        '<!-- 자동 생성: tools/gen-widget-layouts.py (직접 고치지 말고 생성기를 고친다) -->\n')

AND = 'xmlns:android="http://schemas.android.com/apk/res/android"'


# ---------- 뱃지(주·야 원)를 색칠할 수 있게 바꾸는 후처리 ----------
#
# RemoteViews 는 코드로 뷰를 만들 수 없고, shape drawable 의 fillColor 도 런타임에 못 바꾸다.
# 그래서 "흰 원 ImageView + 글자 TextView" 를 FrameLayout 에 겹쳐 두고
#   views.setInt(circleId, "setColorFilter", color)   ← ImageView.setColorFilter(int) 는 @RemotableViewMethod
#   views.setTextColor(textId, inkColor)
# 로 사용자가 고른 색을 칠한다(색은 앱 → ShiftWidget.sync 로 넘어온다).
#
# 생성기 템플릿은 뱃지를 TextView 하나로 적어 두고, 마지막에 이 함수가 감싸 준다.
BADGE_TEXT_RE = re.compile(
    r'(?P<indent>[ \t]*)<TextView\n'
    r'(?P<body>(?:[ \t]*android:[^\n]*\n)+)', re.M)


def _attrs(body):
    out = {}
    for line in body.strip().splitlines():
        line = line.strip()
        m = re.match(r'android:([A-Za-z0-9_]+)="([^"]*)"', line)
        if m:
            out[m.group(1)] = m.group(2)
    return out


def wrap_badges(xml):
    """배경이 w_badge_none 인 TextView(뱃지)를 FrameLayout(ImageView + TextView)로 감싼다.

    ImageView id 는 기존 뱃지 id 뒤에 'c'(circle)를 붙인다(예: wm_b0 → wm_b0c).
    TextView 는 id·글자크기·색을 그대로 유지하므로 자바 쪽 글자/색 코드는 그대로 쓴다.
    """

    def repl(m):
        a = _attrs(m.group('body'))
        if not m.group('body').rstrip().endswith('/>'):
            return m.group(0)
        if a.get('background') != '@drawable/w_badge_none':
            return m.group(0)
        tid = (a.get('id') or '').replace('@+id/', '')
        if not tid:
            return m.group(0)
        i0 = m.group('indent')
        i1 = i0 + '    '
        i2 = i0 + '        '
        box = a.get('layout_width', '18dp')
        height = a.get('layout_height', box)
        frame = [i0 + '<FrameLayout\n',
                 i1 + 'android:layout_width="%s"\n' % box,
                 i1 + 'android:layout_height="%s"\n' % height]
        if a.get('layout_marginTop'):
            frame.append(i1 + 'android:layout_marginTop="%s"\n' % a['layout_marginTop'])
        if a.get('layout_gravity'):
            frame.append(i1 + 'android:layout_gravity="%s"\n' % a['layout_gravity'])
        if a.get('layout_margin'):
            frame.append(i1 + 'android:layout_margin="%s"\n' % a['layout_margin'])
        frame[-1] = frame[-1].rstrip('\n') + '>' + '\n'
        frame.append('\n')
        # 1) 원 — 흰 원을 칠해서 쓴다(색은 setColorFilter 로)
        frame.append(i1 + '<ImageView\n')
        frame.append(i2 + 'android:id="@+id/%sc"\n' % tid)
        frame.append(i2 + 'android:layout_width="match_parent"\n')
        frame.append(i2 + 'android:layout_height="match_parent"\n')
        frame.append(i2 + 'android:scaleType="fitXY"\n')
        frame.append(i2 + 'android:src="@drawable/w_badge_white" />\n')
        frame.append('\n')
        # 2) 글자 — 기존 id 그대로
        frame.append(i1 + '<TextView\n')
        frame.append(i2 + 'android:id="@+id/%s"\n' % tid)
        frame.append(i2 + 'android:layout_width="match_parent"\n')
        frame.append(i2 + 'android:layout_height="match_parent"\n')
        frame.append(i2 + 'android:gravity="center"\n')
        frame.append(i2 + 'android:includeFontPadding="false"\n')
        frame.append(i2 + 'android:maxLines="1"\n')
        if a.get('text') is not None:
            frame.append(i2 + 'android:text="%s"\n' % a['text'])
        frame.append(i2 + 'android:textColor="%s"\n' % a.get('textColor', '@color/widget_text'))
        if a.get('textSize'):
            frame.append(i2 + 'android:textSize="%s"\n' % a['textSize'])
        if a.get('textStyle'):
            frame.append(i2 + 'android:textStyle="%s"\n' % a['textStyle'])
        if a.get('fontFamily'):
            frame.append(i2 + 'android:fontFamily="%s"\n' % a['fontFamily'])
        frame[-1] = frame[-1].rstrip('\n') + ' />' + '\n'
        frame.append(i0 + '</FrameLayout>\n')
        return ''.join(frame)

    return BADGE_TEXT_RE.sub(repl, xml)



def tv(eid=None, w="wrap_content", h="wrap_content", text=None, size=None, color=None,
       bold=False, gravity=None, extra="", pad="0dp", tail=" />"):
    a = []
    if eid:
        a.append('android:id="@+id/%s"' % eid)
    a.append('android:layout_width="%s"' % w)
    a.append('android:layout_height="%s"' % h)
    if text is not None:
        a.append('android:text="%s"' % text)
    if size:
        a.append('android:textSize="%s"' % size)
    if color:
        a.append('android:textColor="%s"' % color)
    if bold:
        a.append('android:textStyle="bold"')
    if gravity:
        a.append('android:gravity="%s"' % gravity)
    a.append('android:includeFontPadding="false"')
    if pad != "0dp":
        a.append('android:padding="%s"' % pad)
    return "    <TextView\n        " + "\n        ".join(a) + ("\n        " + extra if extra else "") + tail + "\n"


def cell_month(pfx, idx, date_size, badge_box, badge_text, badge_txt):
    """한달 달력 한 칸: 회색/오늘 배경 FrameLayout + 날짜 + 원형 뱃지"""
    return (
        '        <FrameLayout\n'
        '            android:id="@+id/%s_c%d"\n'
        '            android:layout_width="0dp"\n'
        '            android:layout_height="match_parent"\n'
        '            android:layout_margin="1dp"\n'
        '            android:layout_weight="1"\n'
        '            android:background="@drawable/w_cell_none">\n'
        '\n'
        '            <LinearLayout\n'
        '                android:layout_width="match_parent"\n'
        '                android:layout_height="match_parent"\n'
        '                android:gravity="center"\n'
        '                android:orientation="vertical">\n'
        '\n'
        '                <TextView\n'
        '                    android:id="@+id/%s_d%d"\n'
        '                    android:layout_width="wrap_content"\n'
        '                    android:layout_height="wrap_content"\n'
        '                    android:includeFontPadding="false"\n'
        '                    android:maxLines="1"\n'
        '                    android:text="1"\n'
        '                    android:textColor="@color/widget_text"\n'
        '                    android:textSize="%s" />\n'
        '\n'
        '                <TextView\n'
        '                    android:id="@+id/%s_b%d"\n'
        '                    android:layout_width="%s"\n'
        '                    android:layout_height="%s"\n'
        '                    android:layout_marginTop="1dp"\n'
        '                    android:background="@drawable/w_badge_none"\n'
        '                    android:gravity="center"\n'
        '                    android:includeFontPadding="false"\n'
        '                    android:maxLines="1"\n'
        '                    android:text="%s"\n'
        '                    android:textColor="@color/widget_text"\n'
        '                    android:textSize="%s"\n'
        '                    android:textStyle="bold" />\n'
        '            </LinearLayout>\n'
        '        </FrameLayout>\n'
    ) % (pfx, idx, pfx, idx, date_size, pfx, idx, badge_box, badge_box, badge_txt, badge_text)


def month_layout(pfx, date_size, badge_box, badge_text, badge_txt, pad, title_size, title_h,
                 dow_size, arrow_size, margin_top="0dp"):
    out = [HEAD,
           '<!-- 한달 달력 (6주 고정 · 남는 줄은 코드에서 GONE) -->\n'
           '<LinearLayout %s\n'
           '    android:id="@+id/widget_root"\n'
           '    android:layout_width="match_parent"\n'
           '    android:layout_height="match_parent"\n'
           '    android:background="@drawable/w_card"\n'
           '    android:orientation="vertical"\n'
           '    android:padding="%s">\n' % (AND, pad)]
    # 제목 줄
    out.append('\n    <LinearLayout\n'
               '        android:layout_width="match_parent"\n'
               '        android:layout_height="wrap_content"\n'
               '        android:gravity="center_vertical"\n'
               '        android:orientation="horizontal">\n'
               '\n'
               '        <TextView\n'
               '            android:id="@+id/%s_prev"\n'
               '            android:layout_width="26dp"\n'
               '            android:layout_height="%s"\n'
               '            android:background="@drawable/w_tap"\n'
               '            android:gravity="center"\n'
               '            android:includeFontPadding="false"\n'
               '            android:text="\\u2039"\n'
               '            android:textColor="@color/widget_dim"\n'
               '            android:textSize="%s" />\n'
               '\n'
               '        <TextView\n'
               '            android:id="@+id/%s_title"\n'
               '            android:layout_width="0dp"\n'
               '            android:layout_height="wrap_content"\n'
               '            android:layout_weight="1"\n'
               '            android:gravity="center"\n'
               '            android:includeFontPadding="false"\n'
               '            android:maxLines="1"\n'
               '            android:text="2026.12"\n'
               '            android:textColor="@color/widget_text"\n'
               '            android:textSize="%s"\n'
               '            android:textStyle="bold" />\n'
               '\n'
               '        <TextView\n'
               '            android:id="@+id/%s_next"\n'
               '            android:layout_width="26dp"\n'
               '            android:layout_height="%s"\n'
               '            android:background="@drawable/w_tap"\n'
               '            android:gravity="center"\n'
               '            android:includeFontPadding="false"\n'
               '            android:text="\\u203a"\n'
               '            android:textColor="@color/widget_dim"\n'
               '            android:textSize="%s" />\n'
               '    </LinearLayout>\n' % (pfx, title_h, arrow_size, pfx, title_size, pfx, title_h, arrow_size))
    # 요일 줄
    out.append('\n    <LinearLayout\n'
               '        android:layout_width="match_parent"\n'
               '        android:layout_height="wrap_content"\n'
               '        android:layout_marginTop="%s"\n'
               '        android:orientation="horizontal">\n' % margin_top)
    names = ["일", "월", "화", "수", "목", "금", "토"]
    colors = ["@color/w_sun", "@color/widget_dim", "@color/widget_dim", "@color/widget_dim",
              "@color/widget_dim", "@color/widget_dim", "@color/w_sat"]
    for i, (nm, col) in enumerate(zip(names, colors)):
        out.append('\n        <TextView\n'
                   '            android:id="@+id/%s_dow%d"\n'
                   '            android:layout_width="0dp"\n'
                   '            android:layout_height="wrap_content"\n'
                   '            android:layout_weight="1"\n'
                   '            android:gravity="center"\n'
                   '            android:includeFontPadding="false"\n'
                   '            android:maxLines="1"\n'
                   '            android:text="%s"\n'
                   '            android:textColor="%s"\n'
                   '            android:textSize="%s"\n'
                   '            android:textStyle="bold" />\n' % (pfx, i, nm, col, dow_size))
    out.append('    </LinearLayout>\n')
    # 6주
    for r in range(6):
        out.append('\n    <LinearLayout\n'
                   '        android:id="@+id/%s_row%d"\n'
                   '        android:layout_width="match_parent"\n'
                   '        android:layout_height="0dp"\n'
                   '        android:layout_weight="1"\n'
                   '        android:orientation="horizontal">\n' % (pfx, r))
        for c in range(7):
            out.append(cell_month(pfx, r * 7 + c, date_size, badge_box, badge_text, badge_txt))
        out.append('    </LinearLayout>\n')
    out.append('\n</LinearLayout>\n')
    return "".join(out)


# ---------- 3. 일주일 (4×1) ----------
def week7_layout():
    out = [HEAD,
           '<!-- 3. 일주일 위젯 (4×1) — 오늘부터 7일 -->\n'
           '<LinearLayout %s\n'
           '    android:id="@+id/widget_root"\n'
           '    android:layout_width="match_parent"\n'
           '    android:layout_height="match_parent"\n'
           '    android:background="@drawable/w_card"\n'
           '    android:orientation="horizontal"\n'
           '    android:paddingStart="6dp"\n'
           '    android:paddingLeft="6dp"\n'
           '    android:paddingEnd="6dp"\n'
           '    android:paddingRight="6dp"\n'
           '    android:paddingTop="7dp"\n'
           '    android:paddingBottom="7dp">\n' % AND]
    for i in range(7):
        out.append('\n    <FrameLayout\n'
                   '        android:id="@+id/w7_c%d"\n'
                   '        android:layout_width="0dp"\n'
                   '        android:layout_height="match_parent"\n'
                   '        android:layout_weight="1"\n'
                   '        android:background="@drawable/w_cell_none">\n'
                   '\n'
                   '        <LinearLayout\n'
                   '            android:layout_width="match_parent"\n'
                   '            android:layout_height="match_parent"\n'
                   '            android:gravity="center"\n'
                   '            android:orientation="vertical">\n'
                   '\n'
                   '            <TextView\n'
                   '                android:id="@+id/w7_d%d"\n'
                   '                android:layout_width="wrap_content"\n'
                   '                android:layout_height="wrap_content"\n'
                   '                android:includeFontPadding="false"\n'
                   '                android:maxLines="1"\n'
                   '                android:text="12.15"\n'
                   '                android:textColor="@color/widget_text"\n'
                   '                android:textSize="10sp"\n'
                   '                android:textStyle="bold" />\n'
                   '\n'
                   '            <TextView\n'
                   '                android:id="@+id/w7_w%d"\n'
                   '                android:layout_width="wrap_content"\n'
                   '                android:layout_height="wrap_content"\n'
                   '                android:includeFontPadding="false"\n'
                   '                android:maxLines="1"\n'
                   '                android:text="화"\n'
                   '                android:textColor="@color/widget_dim"\n'
                   '                android:textSize="8sp" />\n'
                   '\n'
                   '            <TextView\n'
                   '                android:id="@+id/w7_b%d"\n'
                   '                android:layout_width="21dp"\n'
                   '                android:layout_height="21dp"\n'
                   '                android:layout_marginTop="2dp"\n'
                   '                android:background="@drawable/w_badge_none"\n'
                   '                android:gravity="center"\n'
                   '                android:includeFontPadding="false"\n'
                   '                android:maxLines="1"\n'
                   '                android:text="주"\n'
                   '                android:textColor="@color/widget_text"\n'
                   '                android:textSize="10sp"\n'
                   '                android:textStyle="bold" />\n'
                   '        </LinearLayout>\n'
                   '    </FrameLayout>\n' % (i, i, i, i))
    out.append('\n</LinearLayout>\n')
    return "".join(out)


# ---------- 4. 4일 (2×2) / 6. 2일 (2×1) / 7. 하루 (1×1) ----------
def day_cell(pfx, idx, date_size, dow_size, badge_size, badge_size_txt, pad_v):
    """날짜 + 요일 + 뱃지 세로 스택 한 칸 (FrameLayout weight 1)"""
    return (
        '    <FrameLayout\n'
        '        android:id="@+id/%s_c%d"\n'
        '        android:layout_width="0dp"\n'
        '        android:layout_height="match_parent"\n'
        '        android:layout_weight="1"\n'
        '        android:background="@drawable/w_cell_none"\n'
        '        android:paddingTop="%s"\n'
        '        android:paddingBottom="%s">\n'
        '\n'
        '        <LinearLayout\n'
        '            android:layout_width="match_parent"\n'
        '            android:layout_height="match_parent"\n'
        '            android:gravity="center"\n'
        '            android:orientation="vertical">\n'
        '\n'
        '            <TextView\n'
        '                android:id="@+id/%s_d%d"\n'
        '                android:layout_width="wrap_content"\n'
        '                android:layout_height="wrap_content"\n'
        '                android:includeFontPadding="false"\n'
        '                android:maxLines="1"\n'
        '                android:text="12.15"\n'
        '                android:textColor="@color/widget_text"\n'
        '                android:textSize="%s"\n'
        '                android:textStyle="bold" />\n'
        '\n'
        '            <TextView\n'
        '                android:id="@+id/%s_w%d"\n'
        '                android:layout_width="wrap_content"\n'
        '                android:layout_height="wrap_content"\n'
        '                android:includeFontPadding="false"\n'
        '                android:maxLines="1"\n'
        '                android:text="화"\n'
        '                android:textColor="@color/widget_dim"\n'
        '                android:textSize="%s" />\n'
        '\n'
        '            <TextView\n'
        '                android:id="@+id/%s_b%d"\n'
        '                android:layout_width="%s"\n'
        '                android:layout_height="%s"\n'
        '                android:layout_marginTop="3dp"\n'
        '                android:background="@drawable/w_badge_none"\n'
        '                android:gravity="center"\n'
        '                android:includeFontPadding="false"\n'
        '                android:maxLines="1"\n'
        '                android:text="주"\n'
        '                android:textColor="@color/widget_text"\n'
        '                android:textSize="%s"\n'
        '                android:textStyle="bold" />\n'
        '        </LinearLayout>\n'
        '    </FrameLayout>\n'
    ) % (pfx, idx, pad_v, pad_v, pfx, idx, date_size, pfx, idx, dow_size,
         pfx, idx, badge_size, badge_size, badge_size_txt)


def four_day_layout():
    out = [HEAD,
           '<!-- 4. 4일 위젯 (2×2) — 오늘 + 3일, 오늘 칸은 파스텔 배경 -->\n'
           '<LinearLayout %s\n'
           '    android:id="@+id/widget_root"\n'
           '    android:layout_width="match_parent"\n'
           '    android:layout_height="match_parent"\n'
           '    android:background="@drawable/w_card"\n'
           '    android:orientation="vertical"\n'
           '    android:padding="5dp">\n' % AND]
    for r in range(2):
        out.append('\n    <LinearLayout\n'
                   '        android:layout_width="match_parent"\n'
                   '        android:layout_height="0dp"\n'
                   '        android:layout_weight="1"\n'
                   '        android:orientation="horizontal">\n')
        for c in range(2):
            out.append(day_cell("fd", r * 2 + c, "11sp", "9sp", "26dp", "12sp", "2dp"))
        out.append('    </LinearLayout>\n')
    out.append('\n</LinearLayout>\n')
    return "".join(out)


def two_day_layout():
    out = [HEAD,
           '<!-- 6. 2일 위젯 (2×1) — 오늘 + 내일 -->\n'
           '<LinearLayout %s\n'
           '    android:id="@+id/widget_root"\n'
           '    android:layout_width="match_parent"\n'
           '    android:layout_height="match_parent"\n'
           '    android:background="@drawable/w_card"\n'
           '    android:orientation="horizontal"\n'
           '    android:padding="4dp">\n' % AND]
    for c in range(2):
        out.append("\n" + day_cell("t2", c, "10sp", "8sp", "20dp", "9sp", "0dp"))
    out.append('\n</LinearLayout>\n')
    return "".join(out)


def one_day_layout():
    return HEAD + (
        '<!-- 7. 하루 위젯 (1×1) — 오늘 하루만 -->\n'
        '<LinearLayout %s\n'
        '    android:id="@+id/widget_root"\n'
        '    android:layout_width="match_parent"\n'
        '    android:layout_height="match_parent"\n'
        '    android:background="@drawable/w_card"\n'
        '    android:gravity="center"\n'
        '    android:orientation="vertical"\n'
        '    android:padding="4dp">\n'
        '\n'
        '    <TextView\n'
        '        android:id="@+id/od_d"\n'
        '        android:layout_width="wrap_content"\n'
        '        android:layout_height="wrap_content"\n'
        '        android:includeFontPadding="false"\n'
        '        android:maxLines="1"\n'
        '        android:text="12.15"\n'
        '        android:textColor="@color/widget_text"\n'
        '        android:textSize="11sp"\n'
        '        android:textStyle="bold" />\n'
        '\n'
        '    <TextView\n'
        '        android:id="@+id/od_w"\n'
        '        android:layout_width="wrap_content"\n'
        '        android:layout_height="wrap_content"\n'
        '        android:includeFontPadding="false"\n'
        '        android:maxLines="1"\n'
        '        android:text="화"\n'
        '        android:textColor="@color/widget_dim"\n'
        '        android:textSize="8sp" />\n'
        '\n'
        '    <TextView\n'
        '        android:id="@+id/od_b"\n'
        '        android:layout_width="22dp"\n'
        '        android:layout_height="22dp"\n'
        '        android:layout_marginTop="2dp"\n'
        '        android:background="@drawable/w_badge_none"\n'
        '        android:gravity="center"\n'
        '        android:includeFontPadding="false"\n'
        '        android:maxLines="1"\n'
        '        android:text="주"\n'
        '        android:textColor="@color/widget_text"\n'
        '        android:textSize="10sp"\n'
        '        android:textStyle="bold" />\n'
        '\n'
        '</LinearLayout>\n' % AND)


# ---------- 5. 3일 + 메모 (3×2) ----------
def three_day_layout():
    out = [HEAD,
           '<!-- 5. 3일 위젯 (3×2) — 날짜·뱃지 + 앱에서 적은 메모 -->\n'
           '<LinearLayout %s\n'
           '    android:id="@+id/widget_root"\n'
           '    android:layout_width="match_parent"\n'
           '    android:layout_height="match_parent"\n'
           '    android:background="@drawable/w_card"\n'
           '    android:orientation="vertical"\n'
           '    android:paddingStart="12dp"\n'
           '    android:paddingLeft="12dp"\n'
           '    android:paddingEnd="12dp"\n'
           '    android:paddingRight="12dp"\n'
           '    android:paddingTop="8dp"\n'
           '    android:paddingBottom="8dp">\n' % AND]
    for i in range(3):
        out.append('\n    <LinearLayout\n'
                   '        android:layout_width="match_parent"\n'
                   '        android:layout_height="0dp"\n'
                   '        android:layout_weight="1"\n'
                   '        android:gravity="center_vertical"\n'
                   '        android:orientation="horizontal">\n'
                   '\n'
                   '        <LinearLayout\n'
                   '            android:layout_width="0dp"\n'
                   '            android:layout_height="wrap_content"\n'
                   '            android:layout_weight="0.46"\n'
                   '            android:orientation="vertical">\n'
                   '\n'
                   '            <TextView\n'
                   '                android:id="@+id/td_d%d"\n'
                   '                android:layout_width="wrap_content"\n'
                   '                android:layout_height="wrap_content"\n'
                   '                android:includeFontPadding="false"\n'
                   '                android:maxLines="1"\n'
                   '                android:text="12.15 (화)"\n'
                   '                android:textColor="@color/widget_text"\n'
                   '                android:textSize="11sp"\n'
                   '                android:textStyle="bold" />\n'
                   '\n'
                   '            <TextView\n'
                   '                android:id="@+id/td_b%d"\n'
                   '                android:layout_width="24dp"\n'
                   '                android:layout_height="24dp"\n'
                   '                android:layout_marginTop="2dp"\n'
                   '                android:background="@drawable/w_badge_none"\n'
                   '                android:gravity="center"\n'
                   '                android:includeFontPadding="false"\n'
                   '                android:maxLines="1"\n'
                   '                android:text="주"\n'
                   '                android:textColor="@color/widget_text"\n'
                   '                android:textSize="11sp"\n'
                   '                android:textStyle="bold" />\n'
                   '        </LinearLayout>\n'
                   '\n'
                   '        <TextView\n'
                   '            android:id="@+id/td_m%d"\n'
                   '            android:layout_width="0dp"\n'
                   '            android:layout_height="wrap_content"\n'
                   '            android:layout_weight="1"\n'
                   '            android:ellipsize="end"\n'
                   '            android:includeFontPadding="false"\n'
                   '            android:maxLines="2"\n'
                   '            android:text="메모 없음"\n'
                   '            android:textColor="@color/widget_none"\n'
                   '            android:textSize="10sp" />\n'
                   '    </LinearLayout>\n' % (i, i, i))
        if i < 2:
            out.append('\n    <TextView\n'
                       '        android:id="@+id/td_sep%d"\n'
                       '        android:layout_width="match_parent"\n'
                       '        android:layout_height="1dp"\n'
                       '        android:background="@color/w_line" />\n' % i)
    out.append('\n</LinearLayout>\n')
    return "".join(out)


# ---------- 8. 동료 7일 (4×1) ----------
def team_week_layout():
    out = [HEAD,
           '<!-- 8. 동료 7일 위젯 (4×1) — A·B·C·D조 × 오늘부터 7일 -->\n'
           '<LinearLayout %s\n'
           '    android:id="@+id/widget_root"\n'
           '    android:layout_width="match_parent"\n'
           '    android:layout_height="match_parent"\n'
           '    android:background="@drawable/w_card"\n'
           '    android:orientation="vertical"\n'
           '    android:paddingStart="6dp"\n'
           '    android:paddingLeft="6dp"\n'
           '    android:paddingEnd="6dp"\n'
           '    android:paddingRight="6dp"\n'
           '    android:paddingTop="5dp"\n'
           '    android:paddingBottom="5dp">\n' % AND]
    out.append('\n    <LinearLayout\n'
               '        android:layout_width="match_parent"\n'
               '        android:layout_height="wrap_content"\n'
               '        android:orientation="horizontal">\n'
               '\n'
               '        <TextView\n'
               '            android:layout_width="14dp"\n'
               '            android:layout_height="wrap_content"\n'
               '            android:includeFontPadding="false"\n'
               '            android:text=""\n'
               '            android:textSize="7sp" />\n')
    for i in range(7):
        out.append('\n        <TextView\n'
                   '            android:id="@+id/tw_d%d"\n'
                   '            android:layout_width="0dp"\n'
                   '            android:layout_height="wrap_content"\n'
                   '            android:layout_weight="1"\n'
                   '            android:gravity="center"\n'
                   '            android:includeFontPadding="false"\n'
                   '            android:maxLines="1"\n'
                   '            android:text="12.15"\n'
                   '            android:textColor="@color/widget_dim"\n'
                   '            android:textSize="7sp" />\n' % i)
    out.append('    </LinearLayout>\n')
    for t in range(4):
        out.append('\n    <LinearLayout\n'
                   '        android:layout_width="match_parent"\n'
                   '        android:layout_height="0dp"\n'
                   '        android:layout_weight="1"\n'
                   '        android:orientation="horizontal">\n'
                   '\n'
                   '        <TextView\n'
                   '            android:id="@+id/tw_l%d"\n'
                   '            android:layout_width="14dp"\n'
                   '            android:layout_height="match_parent"\n'
                   '            android:background="@drawable/w_cell_none"\n'
                   '            android:gravity="center"\n'
                   '            android:includeFontPadding="false"\n'
                   '            android:text="A"\n'
                   '            android:textColor="@color/widget_dim"\n'
                   '            android:textSize="8sp"\n'
                   '            android:textStyle="bold" />\n' % t)
        for c in range(7):
            out.append('\n        <FrameLayout\n'
                       '            android:layout_width="0dp"\n'
                       '            android:layout_height="match_parent"\n'
                       '            android:layout_weight="1">\n'
                       '\n'
                       '            <TextView\n'
                       '                android:id="@+id/tw_b%d_%d"\n'
                       '                android:layout_width="18dp"\n'
                       '                android:layout_height="18dp"\n'
                       '                android:layout_gravity="center"\n'
                       '                android:background="@drawable/w_badge_none"\n'
                       '                android:gravity="center"\n'
                       '                android:includeFontPadding="false"\n'
                       '                android:maxLines="1"\n'
                       '                android:text="주"\n'
                       '                android:textColor="@color/widget_text"\n'
                       '                android:textSize="9sp"\n'
                       '                android:textStyle="bold" />\n'
                       '        </FrameLayout>\n' % (t, c))
        out.append('    </LinearLayout>\n')
    out.append('\n</LinearLayout>\n')
    return "".join(out)


# ---------- 9. 동료 한달 (4×4) ----------
def team_month_layout(blocks=4):
    out = [HEAD,
           '<!-- 9. 동료 한달 위젯 (4×4) — A·B·C·D조 × 주 단위 달력 -->\n'
           '<LinearLayout %s\n'
           '    android:id="@+id/widget_root"\n'
           '    android:layout_width="match_parent"\n'
           '    android:layout_height="match_parent"\n'
           '    android:background="@drawable/w_card"\n'
           '    android:orientation="vertical"\n'
           '    android:paddingStart="7dp"\n'
           '    android:paddingLeft="7dp"\n'
           '    android:paddingEnd="7dp"\n'
           '    android:paddingRight="7dp"\n'
           '    android:paddingTop="6dp"\n'
           '    android:paddingBottom="6dp">\n' % AND]
    out.append('\n    <LinearLayout\n'
               '        android:layout_width="match_parent"\n'
               '        android:layout_height="wrap_content"\n'
               '        android:gravity="center_vertical"\n'
               '        android:orientation="horizontal">\n'
               '\n'
               '        <TextView\n'
               '            android:id="@+id/tm_prev"\n'
               '            android:layout_width="22dp"\n'
               '            android:layout_height="18dp"\n'
               '            android:gravity="center"\n'
               '            android:includeFontPadding="false"\n'
               '            android:text="\\u2039"\n'
               '            android:textColor="@color/widget_dim"\n'
               '            android:textSize="11sp" />\n'
               '\n'
               '        <TextView\n'
               '            android:id="@+id/tm_title"\n'
               '            android:layout_width="0dp"\n'
               '            android:layout_height="wrap_content"\n'
               '            android:layout_weight="1"\n'
               '            android:gravity="center"\n'
               '            android:includeFontPadding="false"\n'
               '            android:maxLines="1"\n'
               '            android:text="2026.12"\n'
               '            android:textColor="@color/widget_text"\n'
               '            android:textSize="13sp"\n'
               '            android:textStyle="bold" />\n'
               '\n'
               '        <TextView\n'
               '            android:id="@+id/tm_next"\n'
               '            android:layout_width="22dp"\n'
               '            android:layout_height="18dp"\n'
               '            android:gravity="center"\n'
               '            android:includeFontPadding="false"\n'
               '            android:text="\\u203a"\n'
               '            android:textColor="@color/widget_dim"\n'
               '            android:textSize="11sp" />\n'
               '    </LinearLayout>\n')
    for b in range(blocks):
        mt = "0dp" if b == 0 else "4dp"
        out.append('\n    <LinearLayout\n'
                   '        android:id="@+id/tm_blk%d"\n'
                   '        android:layout_width="match_parent"\n'
                   '        android:layout_height="0dp"\n'
                   '        android:layout_marginTop="%s"\n'
                   '        android:layout_weight="1"\n'
                   '        android:orientation="vertical">\n'
                   '\n'
                   '        <LinearLayout\n'
                   '            android:layout_width="match_parent"\n'
                   '            android:layout_height="wrap_content"\n'
                   '            android:orientation="horizontal">\n'
                   '\n'
                   '            <TextView\n'
                   '                android:layout_width="14dp"\n'
                   '                android:layout_height="wrap_content"\n'
                   '                android:includeFontPadding="false"\n'
                   '                android:text=""\n'
                   '                android:textSize="7sp" />\n' % (b, mt))
        for c in range(7):
            out.append('\n            <TextView\n'
                       '                android:id="@+id/tm_d%d_%d"\n'
                       '                android:layout_width="0dp"\n'
                       '                android:layout_height="wrap_content"\n'
                       '                android:layout_weight="1"\n'
                       '                android:gravity="center"\n'
                       '                android:includeFontPadding="false"\n'
                       '                android:maxLines="1"\n'
                       '                android:text="1"\n'
                       '                android:textColor="@color/widget_dim"\n'
                       '                android:textSize="7sp" />\n' % (b, c))
        out.append('        </LinearLayout>\n')
        for t in range(4):
            out.append('\n        <LinearLayout\n'
                       '            android:layout_width="match_parent"\n'
                       '            android:layout_height="0dp"\n'
                       '            android:layout_weight="1"\n'
                       '            android:orientation="horizontal">\n'
                       '\n'
                       '            <TextView\n'
                       '                android:id="@+id/tm_l%d_%d"\n'
                       '                android:layout_width="14dp"\n'
                       '                android:layout_height="match_parent"\n'
                       '                android:background="@drawable/w_cell_none"\n'
                       '                android:gravity="center"\n'
                       '                android:includeFontPadding="false"\n'
                       '                android:text="A"\n'
                       '                android:textColor="@color/widget_dim"\n'
                       '                android:textSize="8sp"\n'
                       '                android:textStyle="bold" />\n' % (b, t))
            for c in range(7):
                out.append('\n            <FrameLayout\n'
                           '                android:layout_width="0dp"\n'
                           '                android:layout_height="match_parent"\n'
                           '                android:layout_weight="1">\n'
                           '\n'
                           '                <TextView\n'
                           '                    android:id="@+id/tm_b%d_%d_%d"\n'
                           '                    android:layout_width="18dp"\n'
                           '                    android:layout_height="18dp"\n'
                           '                    android:layout_gravity="center"\n'
                           '                    android:background="@drawable/w_badge_none"\n'
                           '                    android:gravity="center"\n'
                           '                    android:includeFontPadding="false"\n'
                           '                    android:maxLines="1"\n'
                           '                    android:text="주"\n'
                           '                    android:textColor="@color/widget_text"\n'
                           '                    android:textSize="9sp"\n'
                           '                    android:textStyle="bold" />\n'
                           '            </FrameLayout>\n' % (b, t, c))
            out.append('        </LinearLayout>\n')
        out.append('    </LinearLayout>\n')
    out.append('\n</LinearLayout>\n')
    return "".join(out)


# ---------- 10. 동료 4일 (2×1) ----------
def team_four_layout():
    out = [HEAD,
           '<!-- 10. 동료 4일 위젯 (2×1) — A·B·C·D조 × 오늘부터 4일 -->\n'
           '<LinearLayout %s\n'
           '    android:id="@+id/widget_root"\n'
           '    android:layout_width="match_parent"\n'
           '    android:layout_height="match_parent"\n'
           '    android:background="@drawable/w_card"\n'
           '    android:orientation="vertical"\n'
           '    android:paddingStart="5dp"\n'
           '    android:paddingLeft="5dp"\n'
           '    android:paddingEnd="5dp"\n'
           '    android:paddingRight="5dp"\n'
           '    android:paddingTop="4dp"\n'
           '    android:paddingBottom="4dp">\n' % AND]
    out.append('\n    <LinearLayout\n'
               '        android:layout_width="match_parent"\n'
               '        android:layout_height="wrap_content"\n'
               '        android:orientation="horizontal">\n'
               '\n'
               '        <TextView\n'
               '            android:layout_width="12dp"\n'
               '            android:layout_height="wrap_content"\n'
               '            android:includeFontPadding="false"\n'
               '            android:text=""\n'
               '            android:textSize="7sp" />\n')
    for c in range(4):
        out.append('\n        <TextView\n'
                   '            android:id="@+id/tf_d%d"\n'
                   '            android:layout_width="0dp"\n'
                   '            android:layout_height="wrap_content"\n'
                   '            android:layout_weight="1"\n'
                   '            android:gravity="center"\n'
                   '            android:includeFontPadding="false"\n'
                   '            android:maxLines="1"\n'
                   '            android:text="12.15"\n'
                   '            android:textColor="@color/widget_dim"\n'
                   '            android:textSize="7sp" />\n' % c)
    out.append('    </LinearLayout>\n')
    for t in range(4):
        out.append('\n    <LinearLayout\n'
                   '        android:layout_width="match_parent"\n'
                   '        android:layout_height="0dp"\n'
                   '        android:layout_weight="1"\n'
                   '        android:orientation="horizontal">\n'
                   '\n'
                   '        <TextView\n'
                   '            android:id="@+id/tf_l%d"\n'
                   '            android:layout_width="12dp"\n'
                   '            android:layout_height="match_parent"\n'
                   '            android:background="@drawable/w_cell_none"\n'
                   '            android:gravity="center"\n'
                   '            android:includeFontPadding="false"\n'
                   '            android:text="A"\n'
                   '            android:textColor="@color/widget_dim"\n'
                   '            android:textSize="7sp"\n'
                   '            android:textStyle="bold" />\n' % t)
        for c in range(4):
            out.append('\n        <FrameLayout\n'
                       '            android:layout_width="0dp"\n'
                       '            android:layout_height="match_parent"\n'
                       '            android:layout_weight="1">\n'
                       '\n'
                       '            <TextView\n'
                       '                android:id="@+id/tf_b%d_%d"\n'
                       '                android:layout_width="16dp"\n'
                       '                android:layout_height="16dp"\n'
                       '                android:layout_gravity="center"\n'
                       '                android:background="@drawable/w_badge_none"\n'
                       '                android:gravity="center"\n'
                       '                android:includeFontPadding="false"\n'
                       '                android:maxLines="1"\n'
                       '                android:text="주"\n'
                       '                android:textColor="@color/widget_text"\n'
                       '                android:textSize="8sp"\n'
                       '                android:textStyle="bold" />\n'
                       '        </FrameLayout>\n' % (t, c))
        out.append('    </LinearLayout>\n')
    out.append('\n</LinearLayout>\n')
    return "".join(out)


# ---------- id 표 ----------
def ids_java():
    MONTH_B = 6

    def arr(name, items, per=10):
        out = ["    static final int[] %s = {" % name]
        line = "        "
        for i, it in enumerate(items):
            piece = "R.id.%s, " % it
            if len(line) + len(piece) > 96:
                out.append(line.rstrip())
                line = "        "
            line += piece
        if line.strip():
            out.append(line.rstrip())
        out.append("    };")
        return "\n".join(out)

    def matrix(name, rows, cols, fmt):
        items = [fmt % (r, c) if cols == 1 else fmt % (r, c) for r in range(rows) for c in range(cols)]
        return arr(name, items)

    parts = ["package com.parkyunjae.shiftcalendar;",
             "",
             "/**",
             " * 위젯 레이아웃의 뷰 id 표. tools/gen-widget-layouts.py 가 생성한다(직접 고치지 말 것).",
             " * RemoteViews 는 코드로 뷰를 만들 수 없어서, 칸마다 미리 만든 뷰를 id 로 채운다.",
             " */",
             "final class WidgetIds {",
             "",
             "    private WidgetIds() {",
             "    }",
             ""]
    parts.append("    /** 한달 달력: 6주 × 7일 */")
    parts.append(arr("MONTH_CELL", ["wm_c%d" % i for i in range(42)]))
    parts.append(arr("MONTH_DATE", ["wm_d%d" % i for i in range(42)]))
    parts.append(arr("MONTH_BADGE", ["wm_b%d" % i for i in range(42)]))
    parts.append(arr("MONTH_DISC", ["wm_b%dc" % i for i in range(42)]))
    parts.append(arr("MONTH_ROW", ["wm_row%d" % i for i in range(6)]))
    parts.append("")
    parts.append("    /** 작은 한달 달력: 6주 × 7일 */")
    parts.append(arr("SMALL_CELL", ["sm_c%d" % i for i in range(42)]))
    parts.append(arr("SMALL_DATE", ["sm_d%d" % i for i in range(42)]))
    parts.append(arr("SMALL_BADGE", ["sm_b%d" % i for i in range(42)]))
    parts.append(arr("SMALL_DISC", ["sm_b%dc" % i for i in range(42)]))
    parts.append(arr("SMALL_ROW", ["sm_row%d" % i for i in range(6)]))
    parts.append("")
    parts.append("    /** 일주일 (4×1) */")
    parts.append(arr("WEEK_CELL", ["w7_c%d" % i for i in range(7)]))
    parts.append(arr("WEEK_DATE", ["w7_d%d" % i for i in range(7)]))
    parts.append(arr("WEEK_DOW", ["w7_w%d" % i for i in range(7)]))
    parts.append(arr("WEEK_BADGE", ["w7_b%d" % i for i in range(7)]))
    parts.append(arr("WEEK_DISC", ["w7_b%dc" % i for i in range(7)]))
    parts.append("")
    parts.append("    /** 4일 (2×2) */")
    parts.append(arr("FOUR_CELL", ["fd_c%d" % i for i in range(4)]))
    parts.append(arr("FOUR_DATE", ["fd_d%d" % i for i in range(4)]))
    parts.append(arr("FOUR_DOW", ["fd_w%d" % i for i in range(4)]))
    parts.append(arr("FOUR_BADGE", ["fd_b%d" % i for i in range(4)]))
    parts.append(arr("FOUR_DISC", ["fd_b%dc" % i for i in range(4)]))
    parts.append("")
    parts.append("    /** 3일 + 메모 (3×2) */")
    parts.append(arr("THREE_DATE", ["td_d%d" % i for i in range(3)]))
    parts.append(arr("THREE_BADGE", ["td_b%d" % i for i in range(3)]))
    parts.append(arr("THREE_DISC", ["td_b%dc" % i for i in range(3)]))
    parts.append(arr("THREE_MEMO", ["td_m%d" % i for i in range(3)]))
    parts.append("")
    parts.append("    /** 2일 (2×1) */")
    parts.append(arr("TWO_CELL", ["t2_c%d" % i for i in range(2)]))
    parts.append(arr("TWO_DATE", ["t2_d%d" % i for i in range(2)]))
    parts.append(arr("TWO_DOW", ["t2_w%d" % i for i in range(2)]))
    parts.append(arr("TWO_BADGE", ["t2_b%d" % i for i in range(2)]))
    parts.append(arr("TWO_DISC", ["t2_b%dc" % i for i in range(2)]))
    parts.append("")
    parts.append("    /** 동료 7일 (4×1): 4조 × 7일 */")
    parts.append(arr("TEAM_WEEK_DATE", ["tw_d%d" % i for i in range(7)]))
    parts.append(arr("TEAM_WEEK_LETTER", ["tw_l%d" % i for i in range(4)]))
    parts.append(arr("TEAM_WEEK_BADGE", ["tw_b%d_%d" % (t, c) for t in range(4) for c in range(7)]))
    parts.append(arr("TEAM_WEEK_DISC", ["tw_b%d_%dc" % (t, c) for t in range(4) for c in range(7)]))
    parts.append("")
    parts.append("    /** 동료 한달 (4×4): 4주 블록 × 4조 × 7일 */")
    parts.append(arr("TEAM_MONTH_BLOCK", ["tm_blk%d" % i for i in range(4)]))
    parts.append(arr("TEAM_MONTH_DATE", ["tm_d%d_%d" % (b, c) for b in range(4) for c in range(7)]))
    parts.append(arr("TEAM_MONTH_LETTER", ["tm_l%d_%d" % (b, t) for b in range(4) for t in range(4)]))
    parts.append(arr("TEAM_MONTH_BADGE",
                     ["tm_b%d_%d_%d" % (b, t, c) for b in range(4) for t in range(4) for c in range(7)]))
    parts.append(arr("TEAM_MONTH_DISC",
                     ["tm_b%d_%d_%dc" % (b, t, c) for b in range(4) for t in range(4) for c in range(7)]))
    parts.append("")
    parts.append("    /** 동료 4일 (2×1): 4조 × 4일 */")
    parts.append(arr("TEAM_FOUR_DATE", ["tf_d%d" % i for i in range(4)]))
    parts.append(arr("TEAM_FOUR_LETTER", ["tf_l%d" % i for i in range(4)]))
    parts.append(arr("TEAM_FOUR_BADGE", ["tf_b%d_%d" % (t, c) for t in range(4) for c in range(4)]))
    parts.append(arr("TEAM_FOUR_DISC", ["tf_b%d_%dc" % (t, c) for t in range(4) for c in range(4)]))
    parts.append("}")
    parts.append("")
    return "\n".join(parts)


FILES = {
    os.path.join(LAYOUT, "widget_month.xml"):
        month_layout("wm", "9sp", "15dp", "7.5sp", "주", "10dp", "15sp", "22dp", "9sp", "15sp", "2dp"),
    os.path.join(LAYOUT, "widget_month_small.xml"):
        month_layout("sm", "6.5sp", "9dp", "5.5sp", "주", "5dp", "12sp", "18dp", "6.5sp", "11sp", "1dp"),
    os.path.join(LAYOUT, "widget_week7.xml"): week7_layout(),
    os.path.join(LAYOUT, "widget_four_day.xml"): four_day_layout(),
    os.path.join(LAYOUT, "widget_three_day.xml"): three_day_layout(),
    os.path.join(LAYOUT, "widget_two_day.xml"): two_day_layout(),
    os.path.join(LAYOUT, "widget_one_day.xml"): one_day_layout(),
    os.path.join(LAYOUT, "widget_team_week.xml"): team_week_layout(),
    os.path.join(LAYOUT, "widget_team_month.xml"): team_month_layout(4),
    os.path.join(LAYOUT, "widget_team_four_day.xml"): team_four_layout(),
    os.path.join(JAVA, "WidgetIds.java"): ids_java(),
}


def main():
    check = "--check" in sys.argv
    changed = []
    for path, body in FILES.items():
        if path.endswith('.xml'):
            body = wrap_badges(body)
        old = None
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                old = f.read()
        if old != body:
            changed.append(os.path.relpath(path, KIT))
            if not check:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(body)
    if check:
        if changed:
            print("생성 결과와 다름 %d개:" % len(changed))
            for c in changed:
                print("  - " + c)
            return 1
        print("생성 결과 최신 — %d개 파일" % len(FILES))
        return 0
    print("생성 완료 — 갱신 %d개 / 전체 %d개" % (len(changed), len(FILES)))
    for c in changed:
        print("  * " + c)
    return 0


if __name__ == "__main__":
    sys.exit(main())
