#!/usr/bin/env python3
"""v1.3.2 · 위젯 12종 레이아웃 + id 표(WidgetIds.java) + 글자 크기 표(WidgetTextSizes.java) 생성기.

왜 생성기인가
  한달 위젯은 6주 × 7일 = 42칸, 동료 한달 위젯은 4주 블록 × 4조 × 7일 = 112칸이다.
  RemoteViews 는 코드로 뷰를 추가할 수 없어서(런처가 XML 만 inflate 한다) 칸마다
  뷰를 XML 에 미리 만들어 두고 id 로 값을 채워야 한다. 손으로 쓰면 4천 줄이라 실수가
  나므로 여기서 규칙적으로 찍어 낸다.

  생성 결과는 저장소에 커밋한다(빌드가 이 스크립트에 의존하지 않게).

  python3 tools/gen-widget-layouts.py            # 생성
  python3 tools/gen-widget-layouts.py --check    # 결과가 현재 파일과 같은지 확인

생성 파일: res/layout/widget_*.xml 10개 · java/.../WidgetIds.java · java/.../WidgetTextSizes.java

v1.3.0 에서 달라진 것
  · 모든 위젯 위쪽에 머리줄: ⚙ 설정 · (‹ 2026. 12 ›) · ↻ 새로고침
  · 한달 칸에 공휴일 이름 자리(wm_h…)와 메모 점(wm_n…)을 추가
  · 칸 내용을 위쪽 정렬 → 주(week) 사이가 시원하게 벌어짐 (행은 layout_weight=1)
  · 오늘 칸은 파스텔 파랑 + 파란 테두리(w_cell_today)

v1.3.1 에서 달라진 것 — 글자·뱃지 한 단계 확대
  · 12종 모두 날짜·요일·조 이름·메모·뱃지 글자를 +1~2sp, 뱃지 원을 +1~3dp 키웠다.
  · 키운 만큼 자리를 만들려고 패딩·여백을 조금 줄였고(위젯마다 1~3dp),
    한달 위젯의 메모 점은 뱃지 아래 줄 → 뱃지와 같은 줄 끝으로 옮겼다(6주 높이 확보).
  · 공휴일 이름은 칸 폭이 좁아 소폭(+1sp)만 키웠다 — 더 키우면 옆 칸 날짜를 침범한다.

v1.3.2 에서 달라진 것 — 한 단계 더 확대 + 글자 크기 3단계(기본/크게/더 크게)
  · 12종의 날짜·요일·제목·조 이름·메모·뱃지 글자를 v1.3.1 대비 +1~1.5sp 더 키웠다(위젯마다 다름).
    키운 만큼 머리줄·패딩·칸 여백을 1~2dp 줄여, 6주짜리 달에서도 아래가 잘리지 않게 맞췄다.
  · 위젯 설정(⚙)의 「글자 크기」가 쓸 **기준값 표(WidgetTextSizes.java)** 를 여기서 같이 만든다.
    표는 아래에서 만든 레이아웃 XML 의 android:textSize 를 그대로 읽어 만들므로,
    XML 과 자바 값이 어긋날 수 없다(설정 배율은 이 기준값에 곱한다).
    뱃지 원 안 글자(_b0 처럼 이름이 _b 또는 _b<숫자> 인 TextView)는 원 크기가 고정이라
    표에서 inBox=true 로 표시하고, 배율을 조금 덜 준다(ShiftWidgetUi.applyTextScale).

주의: RemoteViews 는 @RemoteView 가 붙은 클래스만 inflate 한다.
      LinearLayout / FrameLayout / TextView / ImageView 만 쓴다(<View>, <Space> 금지).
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
# RemoteViews 는 코드로 뷰를 만들 수 없고, shape drawable 의 fillColor 도 런타임에 못 바꾼다.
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


# ---------- 공통 조각 ----------

def icon(eid, box, size_dp, indent='    ', src='ic_w_gear'):
    return ('%s<ImageView\n'
            '%s    android:id="@+id/%s"\n'
            '%s    android:layout_width="%s"\n'
            '%s    android:layout_height="%s"\n'
            '%s    android:background="@drawable/w_tap"\n'
            '%s    android:padding="%s"\n'
            '%s    android:scaleType="fitCenter"\n'
            '%s    android:src="@drawable/%s" />\n'
            % (indent, indent, eid, indent, box, indent, box,
               indent, indent, size_dp, indent, indent, src))


def chevron(pfx, side, size, width, height, indent):
    """‹ / › — 달 이동 버튼 (v1.5.0). 폭·높이를 크게(기본 44dp) 잡아 손가락으로 쉽게 누르게 한다."""
    glyph = '\\u2039' if side == 'prev' else '\\u203a'
    return ('%s<TextView\n'
            '%s    android:id="@+id/%s_%s"\n'
            '%s    android:layout_width="%s"\n'
            '%s    android:layout_height="%s"\n'
            '%s    android:background="@drawable/w_tap"\n'
            '%s    android:gravity="center"\n'
            '%s    android:includeFontPadding="false"\n'
            '%s    android:maxLines="1"\n'
            '%s    android:text="%s"\n'
            '%s    android:textColor="@color/widget_dim"\n'
            '%s    android:textSize="%s"\n'
            '%s    android:textStyle="bold" />\n'
            % (indent, indent, pfx, side, indent, width, indent, height, indent, indent,
               indent, indent, indent, glyph, indent, indent, size, indent))


def header_hero(pfx, title_size, icon_box, icon_pad, chev_size, height, chev_w='44dp', indent='    '):
    """⚙ · ‹ 제목 › · ↻ — 한달 달력 계열의 머리줄(넓은 위젯). v1.5.0: 연·월·‹› 크게 + 터치 칸 44dp."""
    i1 = indent + '    '
    i2 = indent + '        '
    out = ['%s<LinearLayout\n'
           '%s    android:layout_width="match_parent"\n'
           '%s    android:layout_height="%s"\n'
           '%s    android:gravity="center_vertical"\n'
           '%s    android:orientation="horizontal">\n'
           % (indent, i1, i1, height, i1, i1),
           icon('%s_cfg' % pfx, icon_box, icon_pad, i1),
           '%s<LinearLayout\n'
           '%s    android:layout_width="0dp"\n'
           '%s    android:layout_height="wrap_content"\n'
           '%s    android:layout_weight="1"\n'
           '%s    android:gravity="center"\n'
           '%s    android:orientation="horizontal">\n'
           % (i1, i2, i2, i2, i2, i2),
           chevron(pfx, 'prev', chev_size, chev_w, height, i2),
           '%s<TextView\n'
           '%s    android:id="@+id/%s_title"\n'
           '%s    android:layout_width="0dp"\n'
           '%s    android:layout_height="wrap_content"\n'
           '%s    android:layout_weight="1"\n'
           '%s    android:ellipsize="end"\n'
           '%s    android:gravity="center"\n'
           '%s    android:includeFontPadding="false"\n'
           '%s    android:maxLines="1"\n'
           '%s    android:text="2026. 12"\n'
           '%s    android:textColor="@color/widget_text"\n'
           '%s    android:textSize="%s"\n'
           '%s    android:textStyle="bold" />\n'
           % (i2, i2, pfx, i2, i2, i2, i2, i2, i2, i2, i2, i2, i2, title_size, i2),
           chevron(pfx, 'next', chev_size, chev_w, height, i2),
           '%s</LinearLayout>\n' % i1,
           icon('%s_refresh' % pfx, icon_box, icon_pad, i1, 'ic_w_refresh'),
           '%s</LinearLayout>\n' % indent]
    return ''.join(out)


def header_mid(pfx, title_size, icon_box, icon_pad, height, indent='    '):
    """⚙ · 제목 · ↻ — 달 이동이 없는 위젯(일주일·4일·3일·동료 7일 …)."""
    i1 = indent + '    '
    out = ['%s<LinearLayout\n'
           '%s    android:layout_width="match_parent"\n'
           '%s    android:layout_height="%s"\n'
           '%s    android:gravity="center_vertical"\n'
           '%s    android:orientation="horizontal">\n'
           % (indent, i1, i1, height, i1, i1),
           icon('%s_cfg' % pfx, icon_box, icon_pad, i1),
           '%s<TextView\n'
           '%s    android:id="@+id/%s_title"\n'
           '%s    android:layout_width="0dp"\n'
           '%s    android:layout_height="wrap_content"\n'
           '%s    android:layout_weight="1"\n'
           '%s    android:gravity="center"\n'
           '%s    android:includeFontPadding="false"\n'
           '%s    android:maxLines="1"\n'
           '%s    android:text="2026. 12"\n'
           '%s    android:textColor="@color/widget_dim"\n'
           '%s    android:textSize="%s"\n'
           '%s    android:textStyle="bold" />\n'
           % (i1, i1, pfx, i1, i1, i1, i1, i1, i1, i1, i1, i1, title_size, i1),
           icon('%s_refresh' % pfx, icon_box, icon_pad, i1, 'ic_w_refresh'),
           '%s</LinearLayout>\n' % indent]
    return ''.join(out)


def header_mini(pfx, icon_box, icon_pad, height, indent='    '):
    """⚙ … ↻ — 아주 작은 위젯(2×1·1×1). 제목 없이 아이콘만."""
    i1 = indent + '    '
    out = ['%s<LinearLayout\n'
           '%s    android:layout_width="match_parent"\n'
           '%s    android:layout_height="%s"\n'
           '%s    android:gravity="center_vertical"\n'
           '%s    android:orientation="horizontal">\n'
           % (indent, i1, i1, height, i1, i1),
           icon('%s_cfg' % pfx, icon_box, icon_pad, i1),
           '%s<TextView\n'
           '%s    android:layout_width="0dp"\n'
           '%s    android:layout_height="1dp"\n'
           '%s    android:layout_weight="1" />\n' % (i1, i1, i1, i1),
           icon('%s_refresh' % pfx, icon_box, icon_pad, i1, 'ic_w_refresh'),
           '%s</LinearLayout>\n' % indent]
    return ''.join(out)


def root(pfx, extra_pad=''):
    return ('<LinearLayout %s\n'
            '    android:id="@+id/widget_root"\n'
            '    android:layout_width="match_parent"\n'
            '    android:layout_height="match_parent"\n'
            '    android:background="@drawable/w_card"\n'
            '    android:orientation="vertical"%s>\n' % (AND, extra_pad))


# ---------- 1·2. 한달 달력 ----------

def cell_month(pfx, idx, date_size, badge_box, badge_text, badge_txt, hol_size,
               dot_size=None, pad_top="2dp", horizontal=False, cell_margin="1dp"):
    """한달 달력 한 칸.

    세로형(기본): 날짜(+공휴일 이름) 아래 뱃지, 메모 점은 뱃지 **옆**(오른쪽 끝) — 참고 디자인처럼 위쪽 정렬.
      v1.3.1: 글자를 키우자 6주가 들어가는 세로 높이가 빠듯해져, 메모 점을 뱃지 아래 줄에서
      뱃지와 같은 줄 끝으로 옮겼다. 한 줄을 아끼고 그만큼 뱃지·날짜를 키울 자리가 생긴다.      (점이 있어도 뱃지는 칸 가운데 그대로 — FrameLayout 에 겹쳐 둔다)
    가로형(작은 한달): 날짜와 뱃지를 한 줄에 둔다 — 3×2 안에 6주가 들어가야 해서 세로를 아낀다.
    """
    date_line = (
        '                <LinearLayout\n'
        '                    android:layout_width="wrap_content"\n'
        '                    android:layout_height="wrap_content"\n'
        '                    android:clipChildren="false"\n'
        '                    android:gravity="center_vertical"\n'
        '                    android:orientation="horizontal">\n'
        '\n'
        '                    <TextView\n'
        '                        android:id="@+id/%s_d%d"\n'
        '                        android:layout_width="wrap_content"\n'
        '                        android:layout_height="wrap_content"\n'
        '                        android:includeFontPadding="false"\n'
        '                        android:maxLines="1"\n'
        '                        android:text="1"\n'
        '                        android:textColor="@color/widget_text"\n'
        '                        android:textSize="%s" />\n'
        '\n'
        '                    <TextView\n'
        '                        android:id="@+id/%s_h%d"\n'
        '                        android:layout_width="wrap_content"\n'
        '                        android:layout_height="wrap_content"\n'
        '                        android:layout_marginStart="1.5dp"\n'
        '                        android:layout_marginLeft="1.5dp"\n'
        '                        android:includeFontPadding="false"\n'
        '                        android:maxLines="1"\n'
        '                        android:text=""\n'
        '                        android:textColor="@color/w_holiday"\n'
        '                        android:textSize="%s" />\n'
        '                </LinearLayout>\n'
        % (pfx, idx, date_size, pfx, idx, hol_size))

    def badge_tv(indent, gravity=None):
        head = ('%s<TextView\n'
                '%s    android:id="@+id/%s_b%d"\n'
                '%s    android:layout_width="%s"\n'
                '%s    android:layout_height="%s"\n'
                % (indent, indent, pfx, idx, indent, badge_box, indent, badge_box))
        if gravity:
            head += '%s    android:layout_gravity="%s"\n' % (indent, gravity)
        tail = ('%s    android:background="@drawable/w_badge_none"\n'
                '%s    android:gravity="center"\n'
                '%s    android:includeFontPadding="false"\n'
                '%s    android:maxLines="1"\n'
                '%s    android:text="%s"\n'
                '%s    android:textColor="@color/widget_text"\n'
                '%s    android:textSize="%s"\n'
                '%s    android:textStyle="bold" />\n'
                % (indent, indent, indent, indent, indent, badge_txt, indent, indent,
                   badge_text, indent))
        return head + tail

    def dot_tv(indent):
        return ('%s<TextView\n'
                '%s    android:id="@+id/%s_n%d"\n'
                '%s    android:layout_width="wrap_content"\n'
                '%s    android:layout_height="wrap_content"\n'
                '%s    android:layout_gravity="center_vertical|end"\n'
                '%s    android:includeFontPadding="false"\n'
                '%s    android:maxLines="1"\n'
                '%s    android:text="\\u2022"\n'
                '%s    android:textColor="@color/w_dot"\n'
                '%s    android:textSize="%s"\n'
                '%s    android:visibility="invisible" />\n'
                % (indent, indent, pfx, idx, indent, indent, indent, indent, indent, indent,
                   indent, indent, dot_size, indent))

    if horizontal:
        inner = ('            <LinearLayout\n'
                 '                android:layout_width="match_parent"\n'
                 '                android:layout_height="match_parent"\n'
                 '                android:clipChildren="false"\n'
                 '                android:clipToPadding="false"\n'
                 '                android:gravity="center"\n'
                 '                android:orientation="horizontal">\n'
                 '\n'
                 + date_line + '\n' + badge_tv('                ')
                 + '            </LinearLayout>\n')
    else:
        # 뱃지 줄 — 뱃지는 칸 가운데, 메모 점은 오른쪽 끝(점이 있어도 뱃지가 밀리지 않는다)
        row = ['                <FrameLayout\n'
               '                    android:layout_width="match_parent"\n'
               '                    android:layout_height="%s"\n'
               '                    android:clipChildren="false"\n'
               '                    android:clipToPadding="false">\n'
               '\n' % badge_box,
               badge_tv('                    ', 'center')]
        if dot_size:
            row.append('\n' + dot_tv('                    '))
        row.append('                </FrameLayout>\n')
        inner = ('            <LinearLayout\n'
                 '                android:layout_width="match_parent"\n'
                 '                android:layout_height="wrap_content"\n'
                 '                android:clipChildren="false"\n'
                 '                android:clipToPadding="false"\n'
                 '                android:gravity="center_horizontal"\n'
                 '                android:orientation="vertical"\n'
                 '                android:paddingTop="%s">\n'
                 '\n' % pad_top
                 + date_line + '\n' + ''.join(row)
                 + '            </LinearLayout>\n')

    return (
        '        <FrameLayout\n'
        '            android:id="@+id/%s_c%d"\n'
        '            android:layout_width="0dp"\n'
        '            android:layout_height="match_parent"\n'
        '            android:layout_margin="%s"\n'
        '            android:layout_weight="1"\n'
        '            android:background="@drawable/w_cell_none"\n'
        '            android:clipChildren="false"\n'
        '            android:clipToPadding="false">\n'
        '\n'
        '%s'
        '        </FrameLayout>\n'
    ) % (pfx, idx, cell_margin, inner)


def month_layout(pfx, date_size, badge_box, badge_text, badge_txt, pad, title_size, icon_box,
                 icon_pad, dow_size, chev_size, hol_size, dot_size=None, head_h="26dp",
                 pad_top="2dp", horizontal=False, cell_margin="1dp", chev_w='44dp'):
    out = [HEAD,
           '<!-- 한달 달력 (6주 고정 · 남는 줄은 코드에서 GONE) · v1.5.0 연월·‹› 크게 -->\n',
           root(pfx, '\n    android:padding="%s"' % pad)]
    out.append('\n' + header_hero(pfx, title_size, icon_box, icon_pad, chev_size, head_h, chev_w))
    # 요일 줄
    out.append('\n    <LinearLayout\n'
               '        android:layout_width="match_parent"\n'
               '        android:layout_height="wrap_content"\n'
               '        android:layout_marginTop="1dp"\n'
               '        android:orientation="horizontal">\n')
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
    # 6주 — 행마다 layout_weight=1 로 위젯 높이를 나눠 가진다(주 사이가 시원하게 벌어짐)
    for r in range(6):
        out.append('\n    <LinearLayout\n'
                   '        android:id="@+id/%s_row%d"\n'
                   '        android:layout_width="match_parent"\n'
                   '        android:layout_height="0dp"\n'
                   '        android:layout_weight="1"\n'
                   '        android:baselineAligned="false"\n'
                   '        android:orientation="horizontal">\n' % (pfx, r))
        for c in range(7):
            out.append(cell_month(pfx, r * 7 + c, date_size, badge_box, badge_text, badge_txt,
                                  hol_size, dot_size, pad_top, horizontal, cell_margin))
        out.append('    </LinearLayout>\n')
    out.append('\n</LinearLayout>\n')
    return "".join(out)


# ---------- 3. 일주일 (4×1) ----------
def week7_layout():
    out = [HEAD,
           '<!-- 3. 일주일 위젯 (4×1) — 오늘부터 7일 · v1.3.2 글자 확대 -->\n',
           root(None, '\n    android:padding="3dp"')]
    out.append('\n' + header_mid('w7', '12sp', '20dp', '2dp', '20dp'))
    out.append('\n    <LinearLayout\n'
               '        android:layout_width="match_parent"\n'
               '        android:layout_height="0dp"\n'
               '        android:layout_weight="1"\n'
               '        android:baselineAligned="false"\n'
               '        android:orientation="horizontal">\n')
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
                   '            android:layout_height="wrap_content"\n'
                   '            android:gravity="center_horizontal"\n'
                   '            android:orientation="vertical"\n'
                   '            android:paddingTop="0dp">\n'
                   '\n'
                   '            <TextView\n'
                   '                android:id="@+id/w7_d%d"\n'
                   '                android:layout_width="wrap_content"\n'
                   '                android:layout_height="wrap_content"\n'
                   '                android:includeFontPadding="false"\n'
                   '                android:maxLines="1"\n'
                   '                android:text="12.15"\n'
                   '                android:textColor="@color/widget_text"\n'
                   '                android:textSize="12sp"\n'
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
                   '                android:textSize="10sp" />\n'
                   '\n'
                   '            <TextView\n'
                   '                android:id="@+id/w7_b%d"\n'
                   '                android:layout_width="22dp"\n'
                   '                android:layout_height="22dp"\n'
                   '                android:layout_marginTop="0.5dp"\n'
                   '                android:background="@drawable/w_badge_none"\n'
                   '                android:gravity="center"\n'
                   '                android:includeFontPadding="false"\n'
                   '                android:maxLines="1"\n'
                   '                android:text="주"\n'
                   '                android:textColor="@color/widget_text"\n'
                   '                android:textSize="11.5sp"\n'
                   '                android:textStyle="bold" />\n'
                   '        </LinearLayout>\n'
                   '    </FrameLayout>\n' % (i, i, i, i))
    out.append('    </LinearLayout>\n')
    out.append('\n</LinearLayout>\n')
    return "".join(out)


# ---------- 4. 4일 (2×2) / 6. 2일 (2×1) / 7. 하루 (1×1) ----------
def day_cell(pfx, idx, date_size, dow_size, badge_size, badge_size_txt, pad_v):
    """날짜 + 요일 + 뱃지 세로 스택 한 칸 (FrameLayout weight 1)"""
    return (
        '        <FrameLayout\n'
        '            android:id="@+id/%s_c%d"\n'
        '            android:layout_width="0dp"\n'
        '            android:layout_height="match_parent"\n'
        '            android:layout_weight="1"\n'
        '            android:background="@drawable/w_cell_none"\n'
        '            android:paddingTop="%s"\n'
        '            android:paddingBottom="%s">\n'
        '\n'
        '            <LinearLayout\n'
        '                android:layout_width="match_parent"\n'
        '                android:layout_height="wrap_content"\n'
        '                android:gravity="center_horizontal"\n'
        '                android:orientation="vertical">\n'
        '\n'
        '                <TextView\n'
        '                    android:id="@+id/%s_d%d"\n'
        '                    android:layout_width="wrap_content"\n'
        '                    android:layout_height="wrap_content"\n'
        '                    android:includeFontPadding="false"\n'
        '                    android:maxLines="1"\n'
        '                    android:text="12.15"\n'
        '                    android:textColor="@color/widget_text"\n'
        '                    android:textSize="%s"\n'
        '                    android:textStyle="bold" />\n'
        '\n'
        '                <TextView\n'
        '                    android:id="@+id/%s_w%d"\n'
        '                    android:layout_width="wrap_content"\n'
        '                    android:layout_height="wrap_content"\n'
        '                    android:includeFontPadding="false"\n'
        '                    android:maxLines="1"\n'
        '                    android:text="화"\n'
        '                    android:textColor="@color/widget_dim"\n'
        '                    android:textSize="%s" />\n'
        '\n'
        '                <TextView\n'
        '                    android:id="@+id/%s_b%d"\n'
        '                    android:layout_width="%s"\n'
        '                    android:layout_height="%s"\n'
        '                    android:layout_marginTop="2dp"\n'
        '                    android:background="@drawable/w_badge_none"\n'
        '                    android:gravity="center"\n'
        '                    android:includeFontPadding="false"\n'
        '                    android:maxLines="1"\n'
        '                    android:text="주"\n'
        '                    android:textColor="@color/widget_text"\n'
        '                    android:textSize="%s"\n'
        '                    android:textStyle="bold" />\n'
        '            </LinearLayout>\n'
        '        </FrameLayout>\n'
    ) % (pfx, idx, pad_v, pad_v, pfx, idx, date_size, pfx, idx, dow_size,
         pfx, idx, badge_size, badge_size, badge_size_txt)


def four_day_layout():
    out = [HEAD,
           '<!-- 4. 4일 위젯 (2×2) — 오늘 + 3일 · v1.3.2 글자 확대 -->\n',
           root(None, '\n    android:padding="3dp"')]
    out.append('\n' + header_mid('fd', '12sp', '20dp', '2dp', '20dp'))
    for r in range(2):
        out.append('\n    <LinearLayout\n'
                   '        android:layout_width="match_parent"\n'
                   '        android:layout_height="0dp"\n'
                   '        android:layout_weight="1"\n'
                   '        android:baselineAligned="false"\n'
                   '        android:orientation="horizontal">\n')
        for c in range(2):
            out.append(day_cell("fd", r * 2 + c, "13.5sp", "10sp", "25dp", "13sp", "0dp"))
        out.append('    </LinearLayout>\n')
    out.append('\n</LinearLayout>\n')
    return "".join(out)


def two_day_layout():
    out = [HEAD,
           '<!-- 6. 2일 위젯 (2×1) — 오늘 + 내일 · v1.3.2 글자 확대 -->\n',
           root(None, '\n    android:padding="2dp"')]
    out.append('\n' + header_mini('t2', '18dp', '2dp', '18dp'))
    out.append('\n    <LinearLayout\n'
               '        android:layout_width="match_parent"\n'
               '        android:layout_height="0dp"\n'
               '        android:layout_weight="1"\n'
               '        android:baselineAligned="false"\n'
               '        android:orientation="horizontal">\n')
    for c in range(2):
        out.append(day_cell("t2", c, "12sp", "9.5sp", "21dp", "11sp", "0dp"))
    out.append('    </LinearLayout>\n')
    out.append('\n</LinearLayout>\n')
    return "".join(out)


def one_day_layout():
    out = [HEAD,
           '<!-- 7. 하루 위젯 (1×1) — 오늘 하루만 · v1.3.2 글자 확대 -->\n',
           root(None, '\n    android:padding="2dp"')]
    out.append('\n' + header_mini('od', '16dp', '1dp', '16dp'))
    out.append('\n    <LinearLayout\n'
               '        android:layout_width="match_parent"\n'
               '        android:layout_height="0dp"\n'
               '        android:layout_weight="1"\n'
               '        android:gravity="center"\n'
               '        android:orientation="vertical">\n'
               '\n'
               '        <TextView\n'
               '            android:id="@+id/od_d"\n'
               '            android:layout_width="wrap_content"\n'
               '            android:layout_height="wrap_content"\n'
               '            android:includeFontPadding="false"\n'
               '            android:maxLines="1"\n'
               '            android:text="12.15"\n'
               '            android:textColor="@color/widget_text"\n'
               '            android:textSize="14.5sp"\n'
               '            android:textStyle="bold" />\n'
               '\n'
               '        <TextView\n'
               '            android:id="@+id/od_w"\n'
               '            android:layout_width="wrap_content"\n'
               '            android:layout_height="wrap_content"\n'
               '            android:includeFontPadding="false"\n'
               '            android:maxLines="1"\n'
               '            android:text="화"\n'
               '            android:textColor="@color/widget_dim"\n'
               '            android:textSize="10.5sp" />\n'
               '\n'
               '        <TextView\n'
               '            android:id="@+id/od_b"\n'
               '            android:layout_width="22dp"\n'
               '            android:layout_height="22dp"\n'
               '            android:layout_marginTop="1dp"\n'
               '            android:background="@drawable/w_badge_none"\n'
               '            android:gravity="center"\n'
               '            android:includeFontPadding="false"\n'
               '            android:maxLines="1"\n'
               '            android:text="주"\n'
               '            android:textColor="@color/widget_text"\n'
               '            android:textSize="12sp"\n'
               '            android:textStyle="bold" />\n'
               '    </LinearLayout>\n')
    out.append('\n</LinearLayout>\n')
    return "".join(out)


# ---------- 5. 3일 + 메모 (3×2) ----------
def three_day_layout():
    out = [HEAD,
           '<!-- 5. 3일 위젯 (3×2) — 날짜·뱃지 + 앱에서 적은 메모 · v1.3.2 글자 확대 -->\n',
           root(None, '\n    android:paddingStart="8dp"'
                      '\n    android:paddingLeft="8dp"'
                      '\n    android:paddingEnd="8dp"'
                      '\n    android:paddingRight="8dp"'
                      '\n    android:paddingTop="4dp"'
                      '\n    android:paddingBottom="4dp"')]
    out.append('\n' + header_mid('td', '12sp', '20dp', '2dp', '20dp'))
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
                   '                android:textSize="13.5sp"\n'
                   '                android:textStyle="bold" />\n'
                   '\n'
                   '            <TextView\n'
                   '                android:id="@+id/td_b%d"\n'
                   '                android:layout_width="20dp"\n'
                   '                android:layout_height="20dp"\n'
                   '                android:layout_marginTop="1dp"\n'
                   '                android:background="@drawable/w_badge_none"\n'
                   '                android:gravity="center"\n'
                   '                android:includeFontPadding="false"\n'
                   '                android:maxLines="1"\n'
                   '                android:text="주"\n'
                   '                android:textColor="@color/widget_text"\n'
                   '                android:textSize="11.5sp"\n'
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
                   '            android:textSize="12.5sp" />\n'
                   '    </LinearLayout>\n' % (i, i, i))
        if i < 2:
            out.append('\n    <TextView\n'
                       '        android:layout_width="match_parent"\n'
                       '        android:layout_height="1dp"\n'
                       '        android:background="@color/w_line" />\n')
    out.append('\n</LinearLayout>\n')
    return "".join(out)


# ---------- 8. 동료 7일 (4×2) ----------
def team_week_layout():
    out = [HEAD,
           '<!-- 8. 동료 7일 위젯 (4×2) — A·B·C·D조 × 오늘부터 7일 · v1.3.2 글자 확대 -->\n',
           root(None, '\n    android:paddingStart="6dp"'
                      '\n    android:paddingLeft="6dp"'
                      '\n    android:paddingEnd="6dp"'
                      '\n    android:paddingRight="6dp"'
                      '\n    android:paddingTop="2dp"'
                      '\n    android:paddingBottom="3dp"')]
    out.append('\n' + header_mid('tw', '12sp', '20dp', '2dp', '20dp'))
    out.append('\n    <LinearLayout\n'
               '        android:layout_width="match_parent"\n'
               '        android:layout_height="wrap_content"\n'
               '        android:orientation="horizontal">\n'
               '\n'
               '        <TextView\n'
               '            android:layout_width="16dp"\n'
               '            android:layout_height="wrap_content"\n'
               '            android:includeFontPadding="false"\n'
               '            android:text=""\n'
               '            android:textSize="10sp" />\n')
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
                   '            android:textSize="10sp" />\n' % i)
    out.append('    </LinearLayout>\n')
    for t in range(4):
        out.append('\n    <LinearLayout\n'
                   '        android:layout_width="match_parent"\n'
                   '        android:layout_height="0dp"\n'
                   '        android:layout_weight="1"\n'
                   '        android:baselineAligned="false"\n'
                   '        android:orientation="horizontal">\n'
                   '\n'
                   '        <TextView\n'
                   '            android:id="@+id/tw_l%d"\n'
                   '            android:layout_width="16dp"\n'
                   '            android:layout_height="match_parent"\n'
                   '            android:background="@drawable/w_cell_none"\n'
                   '            android:gravity="center"\n'
                   '            android:includeFontPadding="false"\n'
                   '            android:text="A"\n'
                   '            android:textColor="@color/widget_dim"\n'
                   '            android:textSize="11sp"\n'
                   '            android:textStyle="bold" />\n' % t)
        for c in range(7):
            out.append('\n        <FrameLayout\n'
                       '            android:layout_width="0dp"\n'
                       '            android:layout_height="match_parent"\n'
                       '            android:layout_weight="1">\n'
                       '\n'
                       '            <TextView\n'
                       '                android:id="@+id/tw_b%d_%d"\n'
                       '                android:layout_width="19dp"\n'
                       '                android:layout_height="19dp"\n'
                       '                android:layout_gravity="center"\n'
                       '                android:background="@drawable/w_badge_none"\n'
                       '                android:gravity="center"\n'
                       '                android:includeFontPadding="false"\n'
                       '                android:maxLines="1"\n'
                       '                android:text="주"\n'
                       '                android:textColor="@color/widget_text"\n'
                       '                android:textSize="11.5sp"\n'
                       '                android:textStyle="bold" />\n'
                       '        </FrameLayout>\n' % (t, c))
        out.append('    </LinearLayout>\n')
    out.append('\n</LinearLayout>\n')
    return "".join(out)


# ---------- 9. 동료 한달 (4×4) ----------
def team_month_layout(blocks=4):
    out = [HEAD,
           '<!-- 9. 동료 한달 위젯 (4×4) — A·B·C·D조 × 주 단위 달력 · v1.3.2 글자 확대 -->\n',
           root(None, '\n    android:paddingStart="7dp"'
                      '\n    android:paddingLeft="7dp"'
                      '\n    android:paddingEnd="7dp"'
                      '\n    android:paddingRight="7dp"'
                      '\n    android:paddingTop="4dp"'
                      '\n    android:paddingBottom="6dp"')]
    out.append('\n' + header_hero('tm', '22sp', '28dp', '5dp', '28sp', '44dp', '44dp'))
    for b in range(blocks):
        mt = "2dp" if b == 0 else "5dp"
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
                   '                android:layout_width="16dp"\n'
                   '                android:layout_height="wrap_content"\n'
                   '                android:includeFontPadding="false"\n'
                   '                android:text=""\n'
                   '                android:textSize="10sp" />\n' % (b, mt))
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
                       '                android:textSize="10sp" />\n' % (b, c))
        out.append('        </LinearLayout>\n')
        for t in range(4):
            out.append('\n        <LinearLayout\n'
                       '            android:layout_width="match_parent"\n'
                       '            android:layout_height="0dp"\n'
                       '            android:layout_weight="1"\n'
                       '            android:baselineAligned="false"\n'
                       '            android:orientation="horizontal">\n'
                       '\n'
                       '            <TextView\n'
                       '                android:id="@+id/tm_l%d_%d"\n'
                       '                android:layout_width="16dp"\n'
                       '                android:layout_height="match_parent"\n'
                       '                android:background="@drawable/w_cell_none"\n'
                       '                android:gravity="center"\n'
                       '                android:includeFontPadding="false"\n'
                       '                android:text="A"\n'
                       '                android:textColor="@color/widget_dim"\n'
                       '                android:textSize="11sp"\n'
                       '                android:textStyle="bold" />\n' % (b, t))
            for c in range(7):
                out.append('\n            <FrameLayout\n'
                           '                android:layout_width="0dp"\n'
                           '                android:layout_height="match_parent"\n'
                           '                android:layout_weight="1">\n'
                           '\n'
                           '                <TextView\n'
                           '                    android:id="@+id/tm_b%d_%d_%d"\n'
                           '                    android:layout_width="19dp"\n'
                           '                    android:layout_height="19dp"\n'
                           '                    android:layout_gravity="center"\n'
                           '                    android:background="@drawable/w_badge_none"\n'
                           '                    android:gravity="center"\n'
                           '                    android:includeFontPadding="false"\n'
                           '                    android:maxLines="1"\n'
                           '                    android:text="주"\n'
                           '                    android:textColor="@color/widget_text"\n'
                           '                    android:textSize="10.5sp"\n'
                           '                    android:textStyle="bold" />\n'
                           '            </FrameLayout>\n' % (b, t, c))
            out.append('        </LinearLayout>\n')
        out.append('    </LinearLayout>\n')
    out.append('\n</LinearLayout>\n')
    return "".join(out)


# ---------- 10. 동료 4일 (2×2) ----------
def team_four_layout():
    out = [HEAD,
           '<!-- 10. 동료 4일 위젯 (2×2) — A·B·C·D조 × 오늘부터 4일 · v1.3.2 글자 확대 -->\n',
           root(None, '\n    android:paddingStart="5dp"'
                      '\n    android:paddingLeft="5dp"'
                      '\n    android:paddingEnd="5dp"'
                      '\n    android:paddingRight="5dp"'
                      '\n    android:paddingTop="2dp"'
                      '\n    android:paddingBottom="4dp"')]
    out.append('\n' + header_mid('tf', '11sp', '18dp', '2dp', '18dp'))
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
               '            android:textSize="9.5sp" />\n')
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
                   '            android:textSize="9.5sp" />\n' % c)
    out.append('    </LinearLayout>\n')
    for t in range(4):
        out.append('\n    <LinearLayout\n'
                   '        android:layout_width="match_parent"\n'
                   '        android:layout_height="0dp"\n'
                   '        android:layout_weight="1"\n'
                   '        android:baselineAligned="false"\n'
                   '        android:orientation="horizontal">\n'
                   '\n'
                   '        <TextView\n'
                   '            android:id="@+id/tf_l%d"\n'
                   '            android:layout_width="14dp"\n'
                   '            android:layout_height="match_parent"\n'
                   '            android:background="@drawable/w_cell_none"\n'
                   '            android:gravity="center"\n'
                   '            android:includeFontPadding="false"\n'
                   '            android:text="A"\n'
                   '            android:textColor="@color/widget_dim"\n'
                   '            android:textSize="10sp"\n'
                   '            android:textStyle="bold" />\n' % t)
        for c in range(4):
            out.append('\n        <FrameLayout\n'
                       '            android:layout_width="0dp"\n'
                       '            android:layout_height="match_parent"\n'
                       '            android:layout_weight="1">\n'
                       '\n'
                       '            <TextView\n'
                       '                android:id="@+id/tf_b%d_%d"\n'
                       '                android:layout_width="19dp"\n'
                       '                android:layout_height="19dp"\n'
                       '                android:layout_gravity="center"\n'
                       '                android:background="@drawable/w_badge_none"\n'
                       '                android:gravity="center"\n'
                       '                android:includeFontPadding="false"\n'
                       '                android:maxLines="1"\n'
                       '                android:text="주"\n'
                       '                android:textColor="@color/widget_text"\n'
                       '                android:textSize="11sp"\n'
                       '                android:textStyle="bold" />\n'
                       '        </FrameLayout>\n' % (t, c))
        out.append('    </LinearLayout>\n')
    out.append('\n</LinearLayout>\n')
    return "".join(out)


# ---------- 글자 크기 기준값 표 (v1.3.2) ----------
#
# 위젯 설정(⚙)의 「글자 크기」는 RemoteViews.setTextViewTextSize(viewId, COMPLEX_UNIT_SP, sp×배율)
# 로 글자를 키운다. 그 기준 sp 는 바로 레이아웃 XML 의 android:textSize 이다.
# 손으로 자바 상수를 또 적으면 XML 과 반드시 어긋나므로, 여기서 XML 을 읽어 표를 만든다.
#
# 뱃지(주·야·비·휴 원) 안 글자는 원 크기가 dp 로 고정되어 있어 배율을 그대로 주면 원을 넘는다.
# 그래서 이름으로 알아보아(_b0 · od_b · tw_b0_0 …) inBox=true 로 표시하고 배율을 덜 준다.
#
#   python3 tools/gen-widget-layouts.py   → java/.../WidgetTextSizes.java

TEXT_VIEW_RE = re.compile(r'<TextView\b(?P<body>.*?)/>', re.S)
TEXT_ID_RE = re.compile(r'android:id="@\+id/([A-Za-z0-9_]+)"')
TEXT_SIZE_RE = re.compile(r'android:textSize="([0-9.]+)sp"')
BADGE_ID_RE = re.compile(r'_b(\d|$)')


def text_size_groups(xml):
    """레이아웃 XML 의 TextView 글자 크기를 (sp, 원 안 여부) 로 묶는다.

    같은 크기의 TextView 는 id 목록 하나로 묶는다(한 위젯에 수십 칸이 있어도 줄이 짧다).
    순서는 XML 에 처음 나온 순서를 지킨다(생성 결과가 늘 같게).
    """
    groups = {}
    order = []
    for m in TEXT_VIEW_RE.finditer(xml):
        body = m.group('body')
        idm = TEXT_ID_RE.search(body)
        szm = TEXT_SIZE_RE.search(body)
        if not idm or not szm:
            continue                      # 장식용 빈 TextView(구분선·간격)는 크기가 없다
        eid = idm.group(1)
        sp = float(szm.group(1))
        key = (sp, bool(BADGE_ID_RE.search(eid)))
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append(eid)
    return [(sp, in_box, groups[(sp, in_box)]) for (sp, in_box) in order]


def _id_lines(items, indent='                    ', width=96):
    """R.id.a, R.id.b, … 를 한 줄이 너무 길지 않게 나눠 쓴다."""
    out = []
    line = indent
    for it in items:
        piece = 'R.id.%s, ' % it
        if len(line) + len(piece) > width and line.strip():
            out.append(line.rstrip())
            line = indent
        line += piece
    if line.strip():
        out.append(line.rstrip())
    return out


def text_sizes_java(layouts):
    """layouts: [(레이아웃 이름, xml 본문)] → WidgetTextSizes.java 본문."""
    names = []
    body = []
    for name, xml in layouts:
        const = name.upper()
        groups = text_size_groups(xml)
        if not groups:
            continue
        names.append((name, const))
        body.append('')
        body.append('    /** res/layout/%s.xml — 기준 sp (설정 배율을 곱한다) */' % name)
        body.append('    static final Entry[] %s = {' % const)
        for sp, in_box, ids in groups:
            body.append('            new Entry(new int[] {')
            body.extend(_id_lines(ids))
            body.append('            }, %.1ff, %s),' % (sp, 'true' if in_box else 'false'))
        body.append('    };')
    switch_ = ['', '    /** 레이아웃 리소스 → 글자 크기 기준값 표 (모르는 레이아웃은 null) */',
               '    static Entry[] of(int layoutRes) {']
    for name, const in names:
        switch_.append('        if (layoutRes == R.layout.%s) return %s;' % (name, const))
    switch_ += ['        return null;', '    }', '', '}', '']
    head = [
        'package com.parkyunjae.shiftcalendar;',
        '',
        '/**',
        ' * 위젯 글자 크기의 **기준값**(sp) 표. tools/gen-widget-layouts.py 가 생성한다(직접 고치지 말 것).',
        ' *',
        ' *  왜 필요한가 — 위젯 설정(⚙)의 「글자 크기」(기본/크게/더 크게)는 RemoteViews 라서',
        ' *  레이아웃을 다시 만들 수 없다. 대신 RemoteViews.setTextViewTextSize(id, SP, sp×배율) 로',
        ' *  이미 만든 뷰의 글자 크기만 바꿀 수 있고(@RemoteViews 에서는 TextViewSizeAction 이',
        ' *  TextView.setTextSize(unit, size) 를 직접 호출 — 리플렉션 아님), 그 때 곱하는 기준값이',
        ' *  이 표다. 배율이 1.0(기본)이면 아예 호출하지 않아 XML 그대로 그린다.',
        ' *',
        ' *  inBox=true 는 뱃지(원) 안 글자 — 원 지름이 dp 로 고정이라 배율을 덜 준다.',
        ' */',
        'final class WidgetTextSizes {',
        '',
        '    /** 같은 글자 크기를 쓰는 뷰 묶음 */',
        '    static final class Entry {',
        '        final int[] ids;',
        '        final float sp;',
        '        final boolean inBox;',
        '',
        '        Entry(int[] ids, float sp, boolean inBox) {',
        '            this.ids = ids;',
        '            this.sp = sp;',
        '            this.inBox = inBox;',
        '        }',
        '    }',
        '',
        '    private WidgetTextSizes() {',
        '    }',
    ]
    return '\n'.join(head + body + switch_)


# ---------- id 표 ----------
def ids_java():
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

    parts = ["package com.parkyunjae.shiftcalendar;",
             "",
             "/**",
             " * 위젯 레이아웃의 뷰 id 표. tools/gen-widget-layouts.py 가 생성한다(직접 고치지 말 것).",
             " * RemoteViews 는 코드로 뷰를 만들 수 없어서, 칸마다 미리 만든 뷰를 id 로 채운다.",
             " *",
             " * v1.3.0 — 머리줄(⚙ · 제목 · ↻), 공휴일 이름, 메모 점 id 가 붙었다(모양은 v1.3.1 에서 확대).",
             " *  HEAD_* 배열 순서: { 설정, 새로고침, (‹), 제목, (›) } — 코드에서 같은 순서로 쓴다.",
             " */",
             "final class WidgetIds {",
             "",
             "    private WidgetIds() {",
             "    }",
             ""]
    parts.append("    /** 한달 달력: 6주 × 7일 */")
    parts.append(arr("MONTH_CELL", ["wm_c%d" % i for i in range(42)]))
    parts.append(arr("MONTH_DATE", ["wm_d%d" % i for i in range(42)]))
    parts.append(arr("MONTH_HOL", ["wm_h%d" % i for i in range(42)]))
    parts.append(arr("MONTH_BADGE", ["wm_b%d" % i for i in range(42)]))
    parts.append(arr("MONTH_DISC", ["wm_b%dc" % i for i in range(42)]))
    parts.append(arr("MONTH_DOT", ["wm_n%d" % i for i in range(42)]))
    parts.append(arr("MONTH_ROW", ["wm_row%d" % i for i in range(6)]))
    parts.append(arr("MONTH_DOW", ["wm_dow%d" % i for i in range(7)]))
    parts.append(arr("MONTH_HEAD", ["wm_cfg", "wm_refresh", "wm_prev", "wm_title", "wm_next"]))
    parts.append("")
    parts.append("    /** 작은 한달 달력: 6주 × 7일 */")
    parts.append(arr("SMALL_CELL", ["sm_c%d" % i for i in range(42)]))
    parts.append(arr("SMALL_DATE", ["sm_d%d" % i for i in range(42)]))
    parts.append(arr("SMALL_HOL", ["sm_h%d" % i for i in range(42)]))
    parts.append(arr("SMALL_BADGE", ["sm_b%d" % i for i in range(42)]))
    parts.append(arr("SMALL_DISC", ["sm_b%dc" % i for i in range(42)]))
    parts.append(arr("SMALL_ROW", ["sm_row%d" % i for i in range(6)]))
    parts.append(arr("SMALL_DOW", ["sm_dow%d" % i for i in range(7)]))
    parts.append(arr("SMALL_HEAD", ["sm_cfg", "sm_refresh", "sm_prev", "sm_title", "sm_next"]))
    parts.append("")
    parts.append("    /** 일주일 (4×1) */")
    parts.append(arr("WEEK_CELL", ["w7_c%d" % i for i in range(7)]))
    parts.append(arr("WEEK_DATE", ["w7_d%d" % i for i in range(7)]))
    parts.append(arr("WEEK_DOW", ["w7_w%d" % i for i in range(7)]))
    parts.append(arr("WEEK_BADGE", ["w7_b%d" % i for i in range(7)]))
    parts.append(arr("WEEK_DISC", ["w7_b%dc" % i for i in range(7)]))
    parts.append(arr("WEEK_HEAD", ["w7_cfg", "w7_refresh", "w7_title"]))
    parts.append("")
    parts.append("    /** 4일 (2×2) */")
    parts.append(arr("FOUR_CELL", ["fd_c%d" % i for i in range(4)]))
    parts.append(arr("FOUR_DATE", ["fd_d%d" % i for i in range(4)]))
    parts.append(arr("FOUR_DOW", ["fd_w%d" % i for i in range(4)]))
    parts.append(arr("FOUR_BADGE", ["fd_b%d" % i for i in range(4)]))
    parts.append(arr("FOUR_DISC", ["fd_b%dc" % i for i in range(4)]))
    parts.append(arr("FOUR_HEAD", ["fd_cfg", "fd_refresh", "fd_title"]))
    parts.append("")
    parts.append("    /** 3일 + 메모 (3×2) */")
    parts.append(arr("THREE_DATE", ["td_d%d" % i for i in range(3)]))
    parts.append(arr("THREE_BADGE", ["td_b%d" % i for i in range(3)]))
    parts.append(arr("THREE_DISC", ["td_b%dc" % i for i in range(3)]))
    parts.append(arr("THREE_MEMO", ["td_m%d" % i for i in range(3)]))
    parts.append(arr("THREE_HEAD", ["td_cfg", "td_refresh", "td_title"]))
    parts.append("")
    parts.append("    /** 2일 (2×1) */")
    parts.append(arr("TWO_CELL", ["t2_c%d" % i for i in range(2)]))
    parts.append(arr("TWO_DATE", ["t2_d%d" % i for i in range(2)]))
    parts.append(arr("TWO_DOW", ["t2_w%d" % i for i in range(2)]))
    parts.append(arr("TWO_BADGE", ["t2_b%d" % i for i in range(2)]))
    parts.append(arr("TWO_DISC", ["t2_b%dc" % i for i in range(2)]))
    parts.append(arr("TWO_HEAD", ["t2_cfg", "t2_refresh"]))
    parts.append("")
    parts.append("    /** 하루 (1×1) */")
    parts.append(arr("ONE_HEAD", ["od_cfg", "od_refresh"]))
    parts.append("")
    parts.append("    /** 동료 7일 (4×2): 4조 × 7일 */")
    parts.append(arr("TEAM_WEEK_DATE", ["tw_d%d" % i for i in range(7)]))
    parts.append(arr("TEAM_WEEK_LETTER", ["tw_l%d" % i for i in range(4)]))
    parts.append(arr("TEAM_WEEK_BADGE", ["tw_b%d_%d" % (t, c) for t in range(4) for c in range(7)]))
    parts.append(arr("TEAM_WEEK_DISC", ["tw_b%d_%dc" % (t, c) for t in range(4) for c in range(7)]))
    parts.append(arr("TEAM_WEEK_HEAD", ["tw_cfg", "tw_refresh", "tw_title"]))
    parts.append("")
    parts.append("    /** 동료 한달 (4×4): 4주 블록 × 4조 × 7일 */")
    parts.append(arr("TEAM_MONTH_BLOCK", ["tm_blk%d" % i for i in range(4)]))
    parts.append(arr("TEAM_MONTH_DATE", ["tm_d%d_%d" % (b, c) for b in range(4) for c in range(7)]))
    parts.append(arr("TEAM_MONTH_LETTER", ["tm_l%d_%d" % (b, t) for b in range(4) for t in range(4)]))
    parts.append(arr("TEAM_MONTH_BADGE",
                     ["tm_b%d_%d_%d" % (b, t, c) for b in range(4) for t in range(4) for c in range(7)]))
    parts.append(arr("TEAM_MONTH_DISC",
                     ["tm_b%d_%d_%dc" % (b, t, c) for b in range(4) for t in range(4) for c in range(7)]))
    parts.append(arr("TEAM_MONTH_HEAD", ["tm_cfg", "tm_refresh", "tm_prev", "tm_title", "tm_next"]))
    parts.append("")
    parts.append("    /** 동료 4일 (2×2): 4조 × 4일 */")
    parts.append(arr("TEAM_FOUR_DATE", ["tf_d%d" % i for i in range(4)]))
    parts.append(arr("TEAM_FOUR_LETTER", ["tf_l%d" % i for i in range(4)]))
    parts.append(arr("TEAM_FOUR_BADGE", ["tf_b%d_%d" % (t, c) for t in range(4) for c in range(4)]))
    parts.append(arr("TEAM_FOUR_DISC", ["tf_b%d_%dc" % (t, c) for t in range(4) for c in range(4)]))
    parts.append(arr("TEAM_FOUR_HEAD", ["tf_cfg", "tf_refresh", "tf_title"]))
    parts.append("}")
    parts.append("")
    return "\n".join(parts)


FILES = {
    os.path.join(LAYOUT, "widget_month.xml"):
        month_layout("wm", "13sp", "22dp", "12sp", "주", "6dp", "26sp", "28dp", "4dp",
                     "11.5sp", "30sp", "7.5sp", dot_size="9sp", head_h="44dp", pad_top="0dp",
                     cell_margin="0.5dp", chev_w="44dp"),
    os.path.join(LAYOUT, "widget_month_small.xml"):
        month_layout("sm", "9sp", "10dp", "7.5sp", "주", "2dp", "14sp", "20dp", "2dp",
                     "8sp", "15sp", "6.5sp", dot_size=None, head_h="22dp", pad_top="1dp",
                     horizontal=True, cell_margin="0.5dp", chev_w="24dp"),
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

# 생성기는 레이아웃 XML 을 먼저 쓰고, 그 XML 을 읽어 글자 크기 표를 만든다(값이 어길 수 없다).
# 손으로 쓴 예전 위젯 레이아웃도 같은 표에 넣는다 — 글자 크기 설정이 그 위젯에도 적용되어야 한다.
HAND_WRITTEN_LAYOUTS = ["widget_shift_today", "widget_shift_week", "widget_shift_week_tall"]


def main():
    check = "--check" in sys.argv
    changed = []

    # 1) 레이아웃 본문을 먼저 만든다(뱃지 감싸기까지 반영된 최종 XML)
    bodies = {}
    for path, body in FILES.items():
        bodies[path] = wrap_badges(body) if path.endswith('.xml') else body

    # 2) 그 XML 을 읽어 글자 크기 표(WidgetTextSizes.java)를 만든다
    layouts = []
    for path in sorted(bodies):
        if path.endswith('.xml'):
            layouts.append((os.path.splitext(os.path.basename(path))[0], bodies[path]))
    for name in HAND_WRITTEN_LAYOUTS:
        p = os.path.join(LAYOUT, name + ".xml")
        try:
            with open(p, encoding="utf-8") as f:
                layouts.append((name, f.read()))
        except OSError:
            print("경고: 손으로 쓴 레이아웃이 없다 — %s" % name)
    bodies[os.path.join(JAVA, "WidgetTextSizes.java")] = text_sizes_java(layouts)

    # 3) 쓰기 / 비교
    for path, body in bodies.items():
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
        print("생성 결과 최신 — %d개 파일" % len(bodies))
        return 0
    print("생성 완료 — 갱신 %d개 / 전체 %d개" % (len(changed), len(bodies)))
    for c in changed:
        print("  * " + c)
    return 0


if __name__ == "__main__":
    sys.exit(main())
