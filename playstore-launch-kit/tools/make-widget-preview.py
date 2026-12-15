#!/usr/bin/env python3
"""위젯 10종 미리보기 이미지 — 안드로이드 레이아웃(res/layout/widget_*.xml)과 같은
설정값으로 그려서, 폰에 설치하기 전에 디자인을 눈으로 확인하는 용도.

실제 위젯이 아니라 설계 미리보기다(폰에서는 런처가 같은 값을 dp 로 그린다).
색·글자 크기·간격은 res/values/widget_colors.xml 과 레이아웃 값을 그대로 옮겼다.

v1.3.0 반영
  · 머리줄: ⚙ 설정 · ‹ 2026. 12 › · ↻ 새로고침
  · 공휴일(빨간 글씨 + 이름), 월 첫날 12.01, 오늘 칸 파스텔 파랑 + #2563EB 테두리
  · 칸 내용 위쪽 정렬 → 주 사이가 시원하게

  python3 tools/make-widget-preview.py [출력경로.png]
"""
import os
import re
import sys
import datetime as dt
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
HOLIDAYS_JAVA = os.path.join(KIT, "android-overlay", "app", "src", "main", "java",
                             "com", "parkyunjae", "shiftcalendar", "Holidays.java")

FONT_R = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"
FONT_B = "/workspace/work/kmong-build/fonts/NotoSansCJKkr-Bold.otf"

# widget_colors.xml 과 같은 값
C = {
    "card": (255, 255, 255),
    "edge": (232, 235, 240),
    "text": (29, 33, 38),
    "dim": (124, 133, 144),
    "none": (174, 180, 189),
    "badge_day": (255, 214, 0),
    "badge_night": (51, 53, 58),
    "badge_day_text": (23, 24, 26),
    "badge_out": (207, 212, 219),
    "off": (221, 90, 36),
    "rest": (194, 65, 43),
    "out_text": (195, 200, 208),
    "out_off": (201, 206, 214),
    "sun": (226, 72, 46),
    "sat": (43, 108, 212),
    "cell_out": (242, 243, 245),
    "cell_today": (234, 242, 254),
    "today_edge": (37, 99, 235),
    "holiday": (217, 58, 43),
    "dot": (245, 158, 11),
    "icon": (75, 85, 99),
    "line": (237, 239, 243),
    "letter_me": (255, 243, 191),
    "bg": (238, 238, 238),
}

DOW = ["일", "월", "화", "수", "목", "금", "토"]
SCALE = 2.6          # dp → px
TODAY = dt.date(2026, 12, 15)
CYCLE = "주주야비"    # 앱 기본 프리셋(3교대 주·주·야·비)
START = dt.date(2026, 12, 1)
OFFSET = 0
TEAM = 0             # 내 조 = A
MEMOS = {"2026-12-15": "야간 인수인계", "2026-12-17": "3층 배전반 점검"}


def dp(v):
    return int(round(v * SCALE))


def font(size_dp, bold=False):
    return ImageFont.truetype(FONT_B if bold else FONT_R, max(6, int(round(size_dp * SCALE))))


def shift_of(day):
    diff = (day - START).days
    if diff < 0:
        return ""
    return CYCLE[(OFFSET + diff) % len(CYCLE)]


def team_shift_of(day, team):
    diff = (day - START).days
    if diff < 0:
        return ""
    step = max(1, len(CYCLE) // 4)
    return CYCLE[((OFFSET + diff - team * step) % len(CYCLE) + len(CYCLE)) % len(CYCLE)]


# ---------- 공휴일 (Holidays.java 표를 그대로 읽는다) ----------
def load_holidays():
    table = {}
    try:
        txt = open(HOLIDAYS_JAVA, encoding="utf-8").read()
        for d, name in re.findall(r'"(\d{4}-\d{2}-\d{2})\|([^"]+)"', txt):
            table[d] = name
    except OSError:
        pass
    return table


HOLIDAYS = load_holidays()


def holiday_of(day):
    return HOLIDAYS.get(day.isoformat())


def holiday_color(day):
    return C["holiday"] if holiday_of(day) else None


# ---------- 근무 색 (1.2.1) — 앱에서 고른 색을 그대로 넣어 미리보기를 그린다 ----------
def _rgb(hexstr):
    h = hexstr.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def _lum(rgb):
    def ch(v):
        c = v / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * ch(rgb[0]) + 0.7152 * ch(rgb[1]) + 0.0722 * ch(rgb[2])


def _ratio(a, b):
    la, lb = _lum(a), _lum(b)
    if la < lb:
        la, lb = lb, la
    return (la + 0.05) / (lb + 0.05)


def _contrast_text(rgb):
    white, ink = (255, 255, 255), (17, 24, 39)
    best = ink if _ratio(rgb, ink) >= _ratio(rgb, white) else white
    if _ratio(rgb, best) >= 4.5:
        return best
    return (0, 0, 0) if _ratio(rgb, (0, 0, 0)) > _ratio(rgb, best) else best


def _ink_on_light(rgb):
    if _ratio(rgb, (255, 255, 255)) >= 3.2:
        return rgb
    out = rgb
    for _ in range(24):
        out = tuple(int(c * 0.86) for c in out)
        if _ratio(out, (255, 255, 255)) >= 3.2:
            break
    return out


SHIFT = {
    # code: (원 배경 or None, 글자색)
    "주": (_rgb("#FFD600"), _contrast_text(_rgb("#FFD600"))),
    "야": (_rgb("#33353A"), _contrast_text(_rgb("#33353A"))),
    "비": (None, _ink_on_light(_rgb("#EA580C"))),
    "휴": (None, _ink_on_light(_rgb("#64748B"))),
}


def set_colors(spec):
    """--set D=#22C55E,N=#4C1D95,O=#E11D48,H=#14B8A6 처럼 지정한다."""
    key = {"D": "주", "N": "야", "O": "비", "H": "휴"}
    for part in spec.split(","):
        if "=" not in part:
            continue
        k, v = part.split("=", 1)
        k = k.strip().upper()
        if k not in key:
            continue
        rgb = _rgb(v.strip())
        if k in ("O", "H"):
            SHIFT[key[k]] = (None, _ink_on_light(rgb))
        else:
            SHIFT[key[k]] = (rgb, _contrast_text(rgb))


def badge(draw, cx, cy, box, text, code, muted=False):
    """주·야 = 고른 색 원 + 대비 글자 / 비·휴 = 고른 색 글씨 (box 는 dp)"""
    if not code:
        return
    px = dp(box)
    r = px / 2.0
    disc, ink = SHIFT.get(code, (None, C["badge_day_text"]))
    if disc is not None:
        if muted:
            fill = tuple(int(c * 0.42 + 255 * 0.58) for c in disc)
            col = _contrast_text(fill)
        else:
            fill, col = disc, ink
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=fill)
    else:
        col = C["out_off"] if muted else ink
    f = font(box * 0.46, bold=True)
    draw.text((cx, cy), text, font=f, fill=col, anchor="mm")


def card(draw, box, radius=20):
    x0, y0, x1, y1 = box
    draw.rounded_rectangle([x0, y0, x1, y1], radius=dp(radius), fill=C["card"],
                           outline=C["edge"], width=max(1, dp(0.6)))


def text(draw, xy, s, size, color, bold=False, anchor="mm"):
    draw.text(xy, s, font=font(size, bold), fill=color, anchor=anchor)


# ---------- 헤더 아이콘 (리소스 PNG 대신 같은 모양을 직접 그린다) ----------
def gear_icon(draw, cx, cy, size, color=C["icon"]):
    import math
    r_out = size * 0.47
    r_in = size * 0.34
    step = 2 * math.pi / 8
    pts = []
    for i in range(8):
        a = i * step - math.pi / 2
        for ang, r in ((a - step * 0.20, r_out), (a + step * 0.20, r_out), (a + step * 0.30, r_in)):
            pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    draw.polygon(pts, fill=color)
    hole = size * 0.155
    draw.ellipse([cx - hole, cy - hole, cx + hole, cy + hole], fill=C["card"])


def refresh_icon(draw, cx, cy, size, color=C["icon"]):
    import math
    r = size * 0.36
    w = max(1, int(round(size * 0.115)))
    start = math.radians(-40)
    sweep = math.radians(312)
    pts = [(cx + r * math.cos(start + sweep * k / 40.0),
            cy + r * math.sin(start + sweep * k / 40.0)) for k in range(41)]
    draw.line(pts, fill=color, width=w, joint="curve")
    a_end = start + sweep
    ex, ey = cx + r * math.cos(a_end), cy + r * math.sin(a_end)
    tang = (-math.sin(a_end), math.cos(a_end))
    norm = (math.cos(a_end), math.sin(a_end))
    head = size * 0.17
    half = size * 0.115
    draw.polygon([
        (ex + tang[0] * head * 0.75, ey + tang[1] * head * 0.75),
        (ex - tang[0] * head * 0.15 + norm[0] * half, ey - tang[1] * head * 0.15 + norm[1] * half),
        (ex - tang[0] * head * 0.15 - norm[0] * half, ey - tang[1] * head * 0.15 - norm[1] * half),
    ], fill=color)


def header_hero(draw, box, title, title_size=17, icon=30, chev=15):
    """⚙ · ‹ 2026. 12 › · ↻"""
    x0, y0, x1, y1 = box
    cy = (y0 + y1) / 2.0
    gear_icon(draw, x0 + dp(icon) / 2.0, cy, dp(icon) - dp(8))
    refresh_icon(draw, x1 - dp(icon) / 2.0, cy, dp(icon) - dp(8))
    cx = (x0 + x1) / 2.0
    tw = draw.textlength(title, font=font(title_size, True))
    text(draw, (cx, cy), title, title_size, C["text"], bold=True)
    text(draw, (cx - tw / 2 - dp(11), cy), "‹", chev, C["dim"])
    text(draw, (cx + tw / 2 + dp(11), cy), "›", chev, C["dim"])


def header_mid(draw, box, title, title_size=10, icon=22, color=None):
    """⚙ · 제목 · ↻ (달 이동 없음)"""
    x0, y0, x1, y1 = box
    cy = (y0 + y1) / 2.0
    gear_icon(draw, x0 + dp(icon) / 2.0, cy, dp(icon) - dp(6))
    refresh_icon(draw, x1 - dp(icon) / 2.0, cy, dp(icon) - dp(6))
    text(draw, ((x0 + x1) / 2.0, cy), title, title_size,
         color or C["dim"], bold=True)


def header_mini(draw, box, icon=18):
    x0, y0, x1, y1 = box
    cy = (y0 + y1) / 2.0
    gear_icon(draw, x0 + dp(icon) / 2.0, cy, dp(icon) - dp(4))
    refresh_icon(draw, x1 - dp(icon) / 2.0, cy, dp(icon) - dp(4))


# ---------- 위젯 ----------
def month_cell(draw, cx, top, col_w, row_h, day, in_month, is_today,
               date_size, hol_size, badge_box, dot=False, pad_top=2, horizontal=False,
               show_name=True):
    """한 칸 — 날짜(+공휴일 이름) · 뱃지 · 메모 점.

    세로형은 위쪽 정렬(참고 디자인), 가로형(작은 한달)은 날짜와 뱃지를 한 줄에.
    """
    w = col_w - dp(2)
    h = row_h - dp(2)
    box = [cx - w / 2, top + dp(1), cx + w / 2, top + dp(1) + h]
    if not in_month:
        draw.rounded_rectangle(box, radius=dp(6), fill=C["cell_out"])
    elif is_today:
        draw.rounded_rectangle(box, radius=dp(10), fill=C["cell_today"],
                               outline=C["today_edge"], width=max(2, dp(1.5)))

    holiday = holiday_of(day)
    if day.day == 1 and not holiday:
        label = "%02d.%02d" % (day.month, day.day)
    else:
        label = str(day.day)
    if not in_month:
        col = C["out_text"]
    elif holiday:
        col = C["holiday"] if in_month else tuple(int(c * 0.55 + 255 * 0.45) for c in C["holiday"])
    elif is_today:
        col = C["text"]
    else:
        wd = (day.weekday() + 1) % 7
        col = C["sun"] if wd == 0 else (C["sat"] if wd == 6 else C["text"])

    f_date = font(date_size)
    f_hol = font(hol_size, True)
    hol = holiday if (holiday and show_name) else None
    label_w = draw.textlength(label, font=f_date)
    hol_w = draw.textlength(hol, font=f_hol) if hol else 0

    if horizontal:
        total = label_w + (dp(1.5) + hol_w if hol else 0) + dp(1.5) + dp(badge_box)
        x = cx - total / 2
        cy = box[1] + h / 2
        draw.text((x, cy), label, font=f_date, fill=col, anchor="lm")
        x += label_w + dp(1.5)
        if hol:
            hcol = C["holiday"] if in_month else tuple(int(c * 0.55 + 255 * 0.45) for c in C["holiday"])
            draw.text((x, cy), hol, font=f_hol, fill=hcol, anchor="lm")
            x += hol_w + dp(1.5)
        badge(draw, x + dp(badge_box) / 2, cy, badge_box, shift_of(day), shift_of(day),
              muted=not in_month)
        return

    y = box[1] + dp(pad_top) + dp(date_size * 0.62)
    start = cx - (label_w + (dp(1.5) + hol_w if hol else 0)) / 2
    draw.text((start, y), label, font=f_date, fill=col, anchor="lm")
    if hol:
        hcol = C["holiday"] if in_month else tuple(int(c * 0.55 + 255 * 0.45) for c in C["holiday"])
        draw.text((start + label_w + dp(1.5), y), hol, font=f_hol, fill=hcol, anchor="lm")
    y += dp(date_size * 0.62) + dp(2) + dp(badge_box) / 2.0
    badge(draw, cx, y, badge_box, shift_of(day), shift_of(day), muted=not in_month)
    if dot and MEMOS.get(day.isoformat()):
        draw.text((cx, y + dp(badge_box) / 2.0 + dp(4)), "•",
                  font=font(7), fill=C["dot"], anchor="mm")


def month_widget(draw, box, compact=False):
    x0, y0, x1, y1 = box
    card(draw, box)
    pad = dp(3 if compact else 8)
    title_size = 11 if compact else 17
    head_h = dp(18 if compact else 28)
    f_dow = 6 if compact else 9
    f_date = 6 if compact else 9.5
    f_hol = 4.5 if compact else 6
    badge_box = 7 if compact else 15
    icon = 18 if compact else 26
    chev = 10 if compact else 15

    header_hero(draw, (x0 + pad, y0 + pad, x1 - pad, y0 + pad + head_h),
                "2026. 12", title_size, icon, chev)

    first = dt.date(2026, 12, 1)
    grid_x0 = x0 + pad
    grid_x1 = x1 - pad
    col_w = (grid_x1 - grid_x0) / 7.0
    hy = y0 + pad + head_h + dp(6 if compact else 9)
    for i, name in enumerate(DOW):
        col = C["sun"] if i == 0 else (C["sat"] if i == 6 else C["dim"])
        text(draw, (grid_x0 + col_w * (i + 0.5), hy), name, f_dow, col, bold=True)

    first_dow = (first.weekday() + 1) % 7
    dim_days = (dt.date(2027, 1, 1) - first).days
    rows = (first_dow + dim_days + 6) // 7
    grid_top = hy + dp(5 if compact else 9)
    row_h = (y1 - pad - grid_top) / rows
    for r in range(rows):
        for c in range(7):
            idx = r * 7 + c
            dnum = idx - first_dow + 1
            day = first + dt.timedelta(days=dnum - 1)
            in_month = 1 <= dnum <= dim_days
            cx = grid_x0 + col_w * (c + 0.5)
            month_cell(draw, cx, grid_top + row_h * r, col_w, row_h, day, in_month,
                       day == TODAY and in_month, f_date, f_hol, badge_box,
                       dot=not compact, pad_top=1 if compact else 2,
                       horizontal=compact, show_name=not compact)


def week7_widget(draw, box):
    x0, y0, x1, y1 = box
    card(draw, box)
    pad = dp(5)
    head_h = dp(20)
    header_mid(draw, (x0 + pad, y0 + pad, x1 - pad, y0 + pad + head_h), "2026. 12", 10, 20)
    top = y0 + pad + head_h
    col_w = (x1 - x0 - 2 * pad) / 7.0
    for i in range(7):
        day = TODAY + dt.timedelta(days=i)
        cx = x0 + pad + col_w * (i + 0.5)
        cell = [cx - col_w / 2 + dp(1), top, cx + col_w / 2 - dp(1), y1 - pad]
        if i == 0:
            draw.rounded_rectangle(cell, radius=dp(10), fill=C["cell_today"],
                                   outline=C["today_edge"], width=max(2, dp(1.5)))
        wd = (day.weekday() + 1) % 7
        hol = holiday_of(day)
        dcol = C["text"] if i == 0 else (C["holiday"] if hol else
                                         (C["sun"] if wd == 0 else C["sat"] if wd == 6 else C["dim"]))
        text(draw, (cx, top + dp(9)), "%d.%d" % (day.month, day.day), 9, dcol, bold=True)
        text(draw, (cx, top + dp(19)), DOW[wd], 8, C["text"] if i == 0 else C["dim"])
        badge(draw, cx, top + dp(32), 20, shift_of(day), shift_of(day))


def day_stack_widget(draw, box, count, cols):
    x0, y0, x1, y1 = box
    card(draw, box)
    pad = dp(5)
    head_h = dp(20)
    header_mid(draw, (x0 + pad, y0 + pad, x1 - pad, y0 + pad + head_h), "2026. 12", 10, 20)
    top = y0 + pad + head_h
    rows = (count + cols - 1) // cols
    big = count <= 4
    f_date = 10 if big else 9
    f_dow = 7 if big else 7
    badge_box = 22 if big else 18
    cw = (x1 - x0 - 2 * pad) / cols
    chh = (y1 - pad - top) / rows
    for i in range(count):
        day = TODAY + dt.timedelta(days=i)
        r, c = i // cols, i % cols
        cx = x0 + pad + cw * (c + 0.5)
        cell_top = top + chh * r
        cell = [cx - cw / 2 + dp(1), cell_top + dp(1),
                cx + cw / 2 - dp(1), cell_top + chh - dp(1)]
        if i == 0:
            draw.rounded_rectangle(cell, radius=dp(9), fill=C["cell_today"],
                                   outline=C["today_edge"], width=max(2, dp(1.5)))
        wd = (day.weekday() + 1) % 7
        hol = holiday_of(day)
        dcol = C["text"] if i == 0 else (C["holiday"] if hol else
                                         (C["sun"] if wd == 0 else C["sat"] if wd == 6 else C["text"]))
        y = cell_top + dp(2) + dp(f_date * 0.62)
        text(draw, (cx, y), "%d.%d" % (day.month, day.day), f_date, dcol, bold=True)
        y += dp(f_date * 0.62) + dp(f_dow * 0.62)
        text(draw, (cx, y), DOW[wd], f_dow, C["text"] if i == 0 else C["dim"])
        y += dp(f_dow * 0.62) + dp(1) + dp(badge_box) / 2.0
        badge(draw, cx, y, badge_box, shift_of(day), shift_of(day))


def one_day_widget(draw, box):
    x0, y0, x1, y1 = box
    card(draw, box)
    pad = dp(3)
    head_h = dp(16)
    header_mini(draw, (x0 + pad, y0 + pad, x1 - pad, y0 + pad + head_h), 16)
    top = y0 + pad + head_h
    cx = (x0 + x1) / 2.0
    h = (y1 - pad - top)
    badge_box = 20
    block = dp(11 * 0.62) * 2 + dp(8 * 0.62) + dp(1) + dp(badge_box)
    y = top + max(0.0, (h - block) / 2.0) + dp(11 * 0.62)
    text(draw, (cx, y), "12.15", 11, C["text"], bold=True)
    y += dp(11 * 0.62) + dp(8 * 0.62)
    text(draw, (cx, y), "화", 8, C["dim"])
    y += dp(8 * 0.62) + dp(1) + dp(badge_box) / 2.0
    badge(draw, cx, y, badge_box, shift_of(TODAY), shift_of(TODAY))


def three_day_widget(draw, box):
    x0, y0, x1, y1 = box
    card(draw, box)
    pad = dp(10)
    head_h = dp(20)
    header_mid(draw, (x0 + pad, y0 + dp(6), x1 - pad, y0 + dp(6) + head_h), "2026. 12", 10, 20)
    top = y0 + dp(6) + head_h + dp(2)
    rows = 3
    h = (y1 - dp(6) - top) / rows
    for i in range(3):
        day = TODAY + dt.timedelta(days=i)
        line_top = top + h * i
        text(draw, (x0 + pad, line_top + h * 0.34), "%d.%d (%s)" % (
            day.month, day.day, DOW[(day.weekday() + 1) % 7]), 11, C["text"], bold=True, anchor="lm")
        badge(draw, x0 + pad + dp(10), line_top + h * 0.70, 18, shift_of(day), shift_of(day))
        note = MEMOS.get(day.isoformat(), "")
        text(draw, (x0 + pad + (x1 - x0) * 0.44, line_top + h / 2),
             note if note else "메모 없음", 10, C["text"] if note else C["none"], anchor="lm")
        if i < 2:
            ly = line_top + h
            draw.line([x0 + pad, ly, x1 - pad, ly], fill=C["line"], width=max(1, dp(1)))


def team_grid(draw, box, days, cols, letter_w, badge_box, head_size, pad_dp=5):
    x0, y0, x1, y1 = box
    pad = dp(pad_dp)
    col_w = (x1 - x0 - 2 * pad - dp(letter_w)) / cols
    head_h = dp(head_size * 1.6)
    for c, day in enumerate(days):
        cx = x0 + pad + dp(letter_w) + col_w * (c + 0.5)
        wd = (day.weekday() + 1) % 7
        col = C["sun"] if wd == 0 else (C["sat"] if wd == 6 else C["dim"])
        if holiday_of(day):
            col = C["holiday"]
        if day == TODAY:
            col = C["text"]
        text(draw, (cx, y0 + pad + head_h / 2), "%d" % day.day, head_size, col)
    row_h = (y1 - y0 - 2 * pad - head_h) / 4.0
    for t in range(4):
        ry = y0 + pad + head_h + row_h * (t + 0.5)
        lx = x0 + pad + dp(letter_w) / 2
        if t == TEAM:
            draw.rounded_rectangle([lx - dp(letter_w) / 2 + dp(1), ry - row_h / 2 + dp(1),
                                    lx + dp(letter_w) / 2 - dp(1), ry + row_h / 2 - dp(1)],
                                   radius=dp(4), fill=C["letter_me"])
        text(draw, (lx, ry), "ABCD"[t], head_size, C["text"] if t == TEAM else C["dim"], bold=True)
        for c, day in enumerate(days):
            cx = x0 + pad + dp(letter_w) + col_w * (c + 0.5)
            code = team_shift_of(day, t)
            badge(draw, cx, ry, badge_box, code, code)


def team_week_widget(draw, box):
    x0, y0, x1, y1 = box
    card(draw, box)
    pad = dp(6)
    head_h = dp(20)
    header_mid(draw, (x0 + pad, y0 + dp(4), x1 - pad, y0 + dp(4) + head_h), "2026. 12", 10, 20)
    top = y0 + dp(4) + head_h
    team_grid(draw, (x0, top, x1, y1), [TODAY + dt.timedelta(days=i) for i in range(7)],
              7, 14, 17, 7, pad_dp=6)


def team_four_widget(draw, box):
    x0, y0, x1, y1 = box
    card(draw, box)
    pad = dp(5)
    head_h = dp(18)
    header_mid(draw, (x0 + pad, y0 + dp(3), x1 - pad, y0 + dp(3) + head_h), "2026. 12", 9, 18)
    top = y0 + dp(3) + head_h
    team_grid(draw, (x0, top, x1, y1), [TODAY + dt.timedelta(days=i) for i in range(4)],
              4, 12, 14, 7, pad_dp=5)


def team_month_widget(draw, box):
    x0, y0, x1, y1 = box
    card(draw, box)
    pad = dp(7)
    head_h = dp(26)
    header_hero(draw, (x0 + pad, y0 + dp(4), x1 - pad, y0 + dp(4) + head_h),
                "2026. 12", 14, 26, 12)
    first = dt.date(2026, 12, 1)
    first_dow = (first.weekday() + 1) % 7
    dim_days = (dt.date(2027, 1, 1) - first).days
    weeks = (first_dow + dim_days + 6) // 7
    blocks = min(weeks, 2)
    top = y0 + dp(4) + head_h + dp(2)
    bh = (y1 - dp(6) - top - dp(5) * (blocks - 1)) / blocks
    for b in range(blocks):
        bx0, bx1 = x0 + pad, x1 - pad
        by0 = top + (bh + dp(5)) * b
        days = [first - dt.timedelta(days=first_dow) + dt.timedelta(days=b * 7 + c) for c in range(7)]
        team_grid(draw, (bx0, by0, bx1, by0 + bh), days, 7, 14, 16, 7, pad_dp=0)


# 위젯 이름, (열, 행), 그리기 함수
WIDGETS = [
    ("1. 한달 위젯", 4, 4, lambda d, b: month_widget(d, b)),
    ("2. 작은 한달 위젯", 3, 2, lambda d, b: month_widget(d, b, compact=True)),
    ("3. 일주일 위젯", 4, 1, lambda d, b: week7_widget(d, b)),
    ("4. 4일 위젯", 2, 2, lambda d, b: day_stack_widget(d, b, 4, 2)),
    ("5. 3일 위젯", 3, 2, lambda d, b: three_day_widget(d, b)),
    ("6. 2일 위젯", 2, 1, lambda d, b: day_stack_widget(d, b, 2, 2)),
    ("7. 하루 위젯", 1, 1, lambda d, b: one_day_widget(d, b)),
    ("8. 동료 7일 위젯", 4, 2, lambda d, b: team_week_widget(d, b)),
    ("9. 동료 한달 위젯", 4, 4, lambda d, b: team_month_widget(d, b)),
    ("10. 동료 4일 위젯", 2, 2, lambda d, b: team_four_widget(d, b)),
]

CELL_W, CELL_H = 76, 76
GAP = 26


def main():
    args = [a for a in sys.argv[1:]]
    title = "교대근무표 홈 화면 위젯 10종 (v1.3.0 · 2026년 12월 기준)"
    out = os.path.join("/workspace/downloads", "교대근무표-v1.3.0-위젯미리보기.png")
    rest = []
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--set" and i + 1 < len(args):
            set_colors(args[i + 1])
            i += 2
            continue
        if a == "--title" and i + 1 < len(args):
            title = args[i + 1]
            i += 2
            continue
        rest.append(a)
        i += 1
    if rest:
        out = rest[0]
    cols = 4
    W = dp(CELL_W * cols) + dp(GAP) * (cols + 1)
    rows_layout = [
        [0],
        [1, 2],
        [3, 4],
        [5, 6],
        [7],
        [8],
        [9],
    ]
    y = dp(24)
    placed = []
    for row in rows_layout:
        hmax = max(dp(CELL_H) * WIDGETS[i][2] - dp(8) for i in row)
        x = dp(GAP)
        for i in row:
            name, cw, ch, fn = WIDGETS[i]
            w = dp(CELL_W) * cw - dp(8)
            h = dp(CELL_H) * ch - dp(8)
            placed.append((i, (x, y, x + w, y + h)))
            x += w + dp(GAP)
        y += hmax + dp(44)
    H = y + dp(30)

    img = Image.new("RGB", (W, H), C["bg"])
    draw = ImageDraw.Draw(img)
    text(draw, (W / 2, dp(14)), title, 11, (90, 96, 104))
    for i, box in placed:
        name, cw, ch, fn = WIDGETS[i]
        fn(draw, box)
        label = "%s  %d×%d" % (name, cw, ch)
        text(draw, ((box[0] + box[2]) / 2, box[3] + dp(18)), label, 11, (70, 76, 84), bold=True)
    img.save(out)
    print("저장:", out, img.size)


if __name__ == "__main__":
    main()
