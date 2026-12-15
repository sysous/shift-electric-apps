#!/usr/bin/env python3
"""위젯 10종 미리보기 이미지 — 안드로이드 레이아웃(res/layout/widget_*.xml)과 같은
설정값으로 그려서, 폰에 설치하기 전에 디자인을 눈으로 확인하는 용도.

실제 위젯이 아니라 설계 미리보기다(폰에서는 런처가 같은 값을 dp 로 그린다).
색·글자 크기·간격은 res/values/widget_colors.xml 과 레이아웃 값을 그대로 옮겼다.

v1.3.2 반영
  · v1.3.1 보다 한 단계 더 키운 글자·뱃지 (SPEC 표 = res/layout/*.xml 값)
  · 위젯 설정의 「글자 크기」 단계도 그려 볼 수 있다 — --scale 1.1 / 1.2
  · 6주짜리 달(예: 2026-08)에서도 칸이 넘치지 않는지 --month 로 확인한다

  python3 tools/make-widget-preview.py [출력경로.png] [--month 2026-08] [--scale 1.2]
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
MONTH_FIRST = dt.date(2026, 12, 1)   # 한달/동료 한달 위젯이 보여 주는 달 (--month 로 바꿈)
TEXT_SCALE = 1.0                     # 위젯 설정의 「글자 크기」 배율 (--scale)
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


def badge(draw, cx, cy, box, text, code, muted=False, fsize=None):
    """주·야 = 고른 색 원 + 대비 글자 / 비·휴 = 고른 색 글씨 (box 는 dp, fsize 는 sp)"""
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
    f = font(fsize if fsize else box * 0.46, bold=True)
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


def header_hero(draw, box, title, title_size=18.5, icon=28, chev=16):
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


def header_mid(draw, box, title, title_size=11, icon=20, color=None):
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
# v1.3.2 — 값은 res/layout/widget_*.xml 과 같다(글자 sp · 뱃지 dp · 패딩 dp).
SPEC = {
    "month": dict(pad=6, head=28, title=20, icon=28, chev=16,
                   dow=11.5, date=13, hol=7.5, badge=22, badge_txt=12, dot=9),
    "month_small": dict(pad=2, head=18, title=13, icon=18, chev=11,
                        dow=8, date=9, hol=6.5, badge=10, badge_txt=7.5, dot=None),
    "week7": dict(pad=3, head=20, title=12, icon=20,
                  date=12, dow=10, badge=22, badge_txt=11.5),
    "four": dict(pad=3, head=20, title=12, icon=20,
                 date=13.5, dow=10, badge=25, badge_txt=13),
    "three": dict(pad_side=8, pad_v=4, head=20, title=12, icon=20,
                  date=13.5, badge=20, badge_txt=11.5, memo=12.5),
    "two": dict(pad=2, head=18, icon=18,
                date=12, dow=9.5, badge=21, badge_txt=11),
    "one": dict(pad=2, head=16, icon=16,
                date=14.5, dow=10.5, badge=22, badge_txt=12),
    "team_week": dict(pad=6, pad_top=2, pad_bottom=3, head=20, title=12, icon=20,
                      date=10, letter=11, letter_w=16, badge=19, badge_txt=11.5),
    "team_month": dict(pad=7, pad_top=4, pad_bottom=6, head=26, title=17, icon=26, chev=13,
                       date=10, letter=11, letter_w=16, badge=19, badge_txt=10.5),
    "team_four": dict(pad=5, pad_top=2, pad_bottom=4, head=18, title=11, icon=18,
                      date=9.5, letter=10, letter_w=14, badge=19, badge_txt=11),
}

SP_KEYS = ("title", "date", "dow", "letter", "memo", "hol", "dot")


def apply_text_scale(k):
    """위젯 설정의 「글자 크기」 배율을 SPEC 에 입힌다(앱의 규칙과 같다).

    배지 원 안 글자(badge_txt)는 원 지름이 dp 로 고정이라 배율을 65%만 준다.
    """
    if abs(k - 1.0) < 0.001:
        return
    for sp in SPEC.values():
        for key in SP_KEYS:
            if sp.get(key):
                sp[key] = sp[key] * k
        if sp.get("badge_txt"):
            sp["badge_txt"] = sp["badge_txt"] * (1.0 + (k - 1.0) * 0.65)

LINE = 1.18          # includeFontPadding=false 한 줄 높이 ≈ 글자크기 × 1.18


def ghost(rgb, k=0.45):
    """이번 달이 아닌 날의 흐린 색."""
    return tuple(int(c * (1 - k) + 255 * k) for c in rgb)


def dow_color(day, in_month=True):
    if not in_month:
        return C["out_text"]
    if holiday_of(day):
        return C["holiday"] if in_month else ghost(C["holiday"])
    wd = (day.weekday() + 1) % 7
    return C["sun"] if wd == 0 else (C["sat"] if wd == 6 else C["text"])


def month_cell(draw, cx, top, col_w, row_h, day, in_month, is_today, sp,
               horizontal=False, show_name=True):
    """한 칸 — 날짜(+공휴일 이름) · 뱃지 · 메모 점(뱃지 오른쪽 끝)."""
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
    col = dow_color(day, in_month)

    f_date = font(sp["date"])
    f_hol = font(sp["hol"], True)
    hol = holiday if (holiday and show_name) else None
    lw = draw.textlength(label, font=f_date)
    hw = draw.textlength(hol, font=f_hol) if hol else 0

    if horizontal:
        total = lw + (dp(1.5) + hw if hol else 0) + dp(1.5) + dp(sp["badge"])
        x = cx - total / 2.0
        cy = (box[1] + box[3]) / 2.0
        draw.text((x, cy), label, font=f_date, fill=col, anchor="lm")
        x += lw + dp(1.5)
        if hol:
            draw.text((x, cy), hol, font=f_hol,
                      fill=C["holiday"] if in_month else ghost(C["holiday"]), anchor="lm")
            x += hw + dp(1.5)
        badge(draw, x + dp(sp["badge"]) / 2.0, cy, sp["badge"], shift_of(day), shift_of(day),
              muted=not in_month, fsize=sp["badge_txt"])
        return

    line_h = dp(sp["date"] * LINE)
    y = box[1] + dp(1) + line_h / 2.0
    sx = cx - (lw + (dp(1.5) + hw if hol else 0)) / 2.0
    draw.text((sx, y), label, font=f_date, fill=col, anchor="lm")
    if hol:
        draw.text((sx + lw + dp(1.5), y), hol, font=f_hol,
                  fill=C["holiday"] if in_month else ghost(C["holiday"]), anchor="lm")
    by = box[1] + dp(1) + line_h + dp(sp["badge"]) / 2.0
    badge(draw, cx, by, sp["badge"], shift_of(day), shift_of(day),
          muted=not in_month, fsize=sp["badge_txt"])
    if sp.get("dot") and MEMOS.get(day.isoformat()):
        draw.text((cx + dp(sp["badge"]) / 2.0 + dp(1.5), by), "•",
                  font=font(sp["dot"]), fill=C["dot"], anchor="lm")


def month_label():
    return "%d. %d" % (MONTH_FIRST.year, MONTH_FIRST.month)


def next_month_first(d):
    if d.month == 12:
        return dt.date(d.year + 1, 1, 1)
    return dt.date(d.year, d.month + 1, 1)


def month_widget(draw, box, compact=False):
    sp = SPEC["month_small" if compact else "month"]
    x0, y0, x1, y1 = box
    card(draw, box)
    pad = dp(sp["pad"])
    head_h = dp(sp["head"])
    header_hero(draw, (x0 + pad, y0 + pad, x1 - pad, y0 + pad + head_h),
                month_label(), sp["title"], sp["icon"], sp["chev"])

    first = MONTH_FIRST
    grid_x0 = x0 + pad
    grid_x1 = x1 - pad
    col_w = (grid_x1 - grid_x0) / 7.0
    dow_h = dp(sp["dow"] * LINE)
    hy = y0 + pad + head_h + dp(1)
    for i, name in enumerate(DOW):
        col = C["sun"] if i == 0 else (C["sat"] if i == 6 else C["dim"])
        draw.text((grid_x0 + col_w * (i + 0.5), hy + dow_h / 2.0), name,
                  font=font(sp["dow"], True), fill=col, anchor="mm")

    first_dow = (first.weekday() + 1) % 7
    dim_days = (next_month_first(first) - first).days
    rows = (first_dow + dim_days + 6) // 7
    grid_top = hy + dow_h
    row_h = (y1 - pad - grid_top) / rows
    for r in range(rows):
        for c in range(7):
            idx = r * 7 + c
            dnum = idx - first_dow + 1
            day = first + dt.timedelta(days=dnum - 1)
            in_month = 1 <= dnum <= dim_days
            month_cell(draw, grid_x0 + col_w * (c + 0.5), grid_top + row_h * r, col_w, row_h,
                       day, in_month, day == TODAY and in_month, sp,
                       horizontal=compact, show_name=not compact)


def week7_widget(draw, box):
    sp = SPEC["week7"]
    x0, y0, x1, y1 = box
    card(draw, box)
    pad = dp(sp["pad"])
    head_h = dp(sp["head"])
    header_mid(draw, (x0 + pad, y0 + pad, x1 - pad, y0 + pad + head_h),
               "2026. 12", sp["title"], sp["icon"])
    top = y0 + pad + head_h
    col_w = (x1 - x0 - 2 * pad) / 7.0
    line_h = dp(sp["date"] * LINE)
    dow_h = dp(sp["dow"] * LINE)
    for i in range(7):
        day = TODAY + dt.timedelta(days=i)
        cx = x0 + pad + col_w * (i + 0.5)
        cell = [cx - col_w / 2 + dp(1), top, cx + col_w / 2 - dp(1), y1 - pad]
        if i == 0:
            draw.rounded_rectangle(cell, radius=dp(10), fill=C["cell_today"],
                                   outline=C["today_edge"], width=max(2, dp(1.5)))
        col = C["text"] if i == 0 else dow_color(day)
        y = top + line_h / 2.0
        draw.text((cx, y), "%d.%d" % (day.month, day.day), font=font(sp["date"], True),
                  fill=col, anchor="mm")
        y += line_h / 2.0 + dow_h / 2.0
        draw.text((cx, y), DOW[(day.weekday() + 1) % 7], font=font(sp["dow"]),
                  fill=C["text"] if i == 0 else C["dim"], anchor="mm")
        y += dow_h / 2.0 + dp(0.5) + dp(sp["badge"]) / 2.0
        badge(draw, cx, y, sp["badge"], shift_of(day), shift_of(day), fsize=sp["badge_txt"])


def day_stack_widget(draw, box, key, count, cols):
    """4일(2×2) · 2일(2×1) — 날짜·요일·뱃지 세로 스택."""
    sp = SPEC[key]
    x0, y0, x1, y1 = box
    card(draw, box)
    pad = dp(sp["pad"])
    head_h = dp(sp["head"])
    if sp.get("title"):
        header_mid(draw, (x0 + pad, y0 + pad, x1 - pad, y0 + pad + head_h),
                   "2026. 12", sp["title"], sp["icon"])
    else:
        header_mini(draw, (x0 + pad, y0 + pad, x1 - pad, y0 + pad + head_h), sp["icon"])
    top = y0 + pad + head_h
    rows = (count + cols - 1) // cols
    cw = (x1 - x0 - 2 * pad) / cols
    chh = (y1 - pad - top) / rows
    line_h = dp(sp["date"] * LINE)
    dow_h = dp(sp["dow"] * LINE)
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
        col = C["text"] if i == 0 else dow_color(day)
        y = cell_top + dp(1) + line_h / 2.0
        draw.text((cx, y), "%d.%d" % (day.month, day.day), font=font(sp["date"], True),
                  fill=col, anchor="mm")
        y += line_h / 2.0 + dow_h / 2.0
        draw.text((cx, y), DOW[(day.weekday() + 1) % 7], font=font(sp["dow"]),
                  fill=C["text"] if i == 0 else C["dim"], anchor="mm")
        y += dow_h / 2.0 + dp(2) + dp(sp["badge"]) / 2.0
        badge(draw, cx, y, sp["badge"], shift_of(day), shift_of(day), fsize=sp["badge_txt"])


def one_day_widget(draw, box):
    sp = SPEC["one"]
    x0, y0, x1, y1 = box
    card(draw, box)
    pad = dp(sp["pad"])
    head_h = dp(sp["head"])
    header_mini(draw, (x0 + pad, y0 + pad, x1 - pad, y0 + pad + head_h), sp["icon"])
    top = y0 + pad + head_h
    cx = (x0 + x1) / 2.0
    line_h = dp(sp["date"] * LINE)
    dow_h = dp(sp["dow"] * LINE)
    block = line_h + dow_h + dp(1) + dp(sp["badge"])
    y = top + max(0.0, (y1 - pad - top - block) / 2.0) + line_h / 2.0
    draw.text((cx, y), "12.15", font=font(sp["date"], True), fill=C["text"], anchor="mm")
    y += line_h / 2.0 + dow_h / 2.0
    draw.text((cx, y), "화", font=font(sp["dow"]), fill=C["dim"], anchor="mm")
    y += dow_h / 2.0 + dp(1) + dp(sp["badge"]) / 2.0
    badge(draw, cx, y, sp["badge"], shift_of(TODAY), shift_of(TODAY), fsize=sp["badge_txt"])


def three_day_widget(draw, box):
    sp = SPEC["three"]
    x0, y0, x1, y1 = box
    card(draw, box)
    pad = dp(sp["pad_side"])
    pv = dp(sp["pad_v"])
    head_h = dp(sp["head"])
    header_mid(draw, (x0 + pad, y0 + pv, x1 - pad, y0 + pv + head_h),
               "2026. 12", sp["title"], sp["icon"])
    top = y0 + pv + head_h
    rows = 3
    h = (y1 - pv - top) / rows
    for i in range(3):
        day = TODAY + dt.timedelta(days=i)
        line_top = top + h * i
        draw.text((x0 + pad, line_top + h * 0.30), "%d.%d (%s)" % (
            day.month, day.day, DOW[(day.weekday() + 1) % 7]),
            font=font(sp["date"], True), fill=C["text"], anchor="lm")
        badge(draw, x0 + pad + dp(10), line_top + h * 0.70, sp["badge"], shift_of(day),
              shift_of(day), fsize=sp["badge_txt"])
        note = MEMOS.get(day.isoformat(), "")
        draw.text((x0 + pad + (x1 - x0) * 0.46, line_top + h / 2.0),
                  note if note else "메모 없음", font=font(sp["memo"]),
                  fill=C["text"] if note else C["none"], anchor="lm")
        if i < 2:
            ly = line_top + h
            draw.line([x0 + pad, ly, x1 - pad, ly], fill=C["line"], width=max(1, dp(1)))


def team_grid(draw, box, sp, days, pad_dp):
    x0, y0, x1, y1 = box
    pad = dp(pad_dp)
    letter_w = sp["letter_w"]
    col_w = (x1 - x0 - 2 * pad - dp(letter_w)) / len(days)
    head_h = dp(sp["date"] * LINE)
    for c, day in enumerate(days):
        cx = x0 + pad + dp(letter_w) + col_w * (c + 0.5)
        col = C["text"] if day == TODAY else dow_color(day)
        draw.text((cx, y0 + pad + head_h / 2.0), "%d" % day.day,
                  font=font(sp["date"]), fill=col, anchor="mm")
    row_h = (y1 - y0 - 2 * pad - head_h) / 4.0
    for t in range(4):
        ry = y0 + pad + head_h + row_h * (t + 0.5)
        lx = x0 + pad + dp(letter_w) / 2.0
        if t == TEAM:
            draw.rounded_rectangle([lx - dp(letter_w) / 2.0 + dp(1), ry - row_h / 2.0 + dp(1),
                                    lx + dp(letter_w) / 2.0 - dp(1), ry + row_h / 2.0 - dp(1)],
                                   radius=dp(4), fill=C["letter_me"])
        draw.text((lx, ry), "ABCD"[t], font=font(sp["letter"], t == TEAM),
                  fill=C["text"] if t == TEAM else C["dim"], anchor="mm")
        for c, day in enumerate(days):
            cx = x0 + pad + dp(letter_w) + col_w * (c + 0.5)
            badge(draw, cx, ry, sp["badge"], team_shift_of(day, t), team_shift_of(day, t),
                  fsize=sp["badge_txt"])


def team_week_widget(draw, box):
    sp = SPEC["team_week"]
    x0, y0, x1, y1 = box
    card(draw, box)
    pad = dp(sp["pad"])
    head_h = dp(sp["head"])
    header_mid(draw, (x0 + pad, y0 + dp(sp["pad_top"]), x1 - pad,
                      y0 + dp(sp["pad_top"]) + head_h), "2026. 12", sp["title"], sp["icon"])
    top = y0 + dp(sp["pad_top"]) + head_h
    team_grid(draw, (x0, top, x1, y1 - dp(sp["pad"] - sp["pad_bottom"])), sp,
              [TODAY + dt.timedelta(days=i) for i in range(7)], 0)


def team_four_widget(draw, box):
    sp = SPEC["team_four"]
    x0, y0, x1, y1 = box
    card(draw, box)
    pad = dp(sp["pad"])
    head_h = dp(sp["head"])
    header_mid(draw, (x0 + pad, y0 + dp(sp["pad_top"]), x1 - pad,
                      y0 + dp(sp["pad_top"]) + head_h), "2026. 12", sp["title"], sp["icon"])
    top = y0 + dp(sp["pad_top"]) + head_h
    team_grid(draw, (x0, top, x1, y1 - dp(sp["pad"] - sp["pad_bottom"])), sp,
              [TODAY + dt.timedelta(days=i) for i in range(4)], 0)


def team_month_widget(draw, box):
    sp = SPEC["team_month"]
    x0, y0, x1, y1 = box
    card(draw, box)
    pad = dp(sp["pad"])
    head_h = dp(sp["head"])
    header_hero(draw, (x0 + pad, y0 + dp(sp["pad_top"]), x1 - pad,
                       y0 + dp(sp["pad_top"]) + head_h), month_label(),
                sp["title"], sp["icon"], sp["chev"])
    first = MONTH_FIRST
    first_dow = (first.weekday() + 1) % 7
    top = y0 + dp(sp["pad_top"]) + head_h + dp(2)
    blocks = 2                     # 기본(4×4)에는 2주 — 앱이 높이를 보고 2~4주를 고른다
    bh = (y1 - dp(sp["pad_bottom"]) - top - dp(5) * (blocks - 1)) / blocks
    for b in range(blocks):
        by0 = top + (bh + dp(5)) * b
        days = [first - dt.timedelta(days=first_dow) + dt.timedelta(days=b * 7 + c)
                for c in range(7)]
        team_grid(draw, (x0 + pad, by0, x1 - pad, by0 + bh), sp, days, 0)


# 위젯 이름, (열, 행), 그리기 함수
WIDGETS = [
    ("1. 한달 위젯", 4, 4, lambda d, b: month_widget(d, b)),
    ("2. 작은 한달 위젯", 3, 2, lambda d, b: month_widget(d, b, compact=True)),
    ("3. 일주일 위젯", 4, 1, lambda d, b: week7_widget(d, b)),
    ("4. 4일 위젯", 2, 2, lambda d, b: day_stack_widget(d, b, "four", 4, 2)),
    ("5. 3일 위젯", 3, 2, lambda d, b: three_day_widget(d, b)),
    ("6. 2일 위젯", 2, 1, lambda d, b: day_stack_widget(d, b, "two", 2, 2)),
    ("7. 하루 위젯", 1, 1, lambda d, b: one_day_widget(d, b)),
    ("8. 동료 7일 위젯", 4, 2, lambda d, b: team_week_widget(d, b)),
    ("9. 동료 한달 위젯", 4, 4, lambda d, b: team_month_widget(d, b)),
    ("10. 동료 4일 위젯", 2, 2, lambda d, b: team_four_widget(d, b)),
]

CELL_W, CELL_H = 76, 76
GAP = 26


def main():
    global TODAY, MONTH_FIRST, TEXT_SCALE
    args = [a for a in sys.argv[1:]]
    title = None
    out = os.path.join("/workspace/downloads", "교대근무표-v1.3.2-위젯미리보기.png")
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
        if a == "--month" and i + 1 < len(args):
            y, m = args[i + 1].split("-")[:2]
            MONTH_FIRST = dt.date(int(y), int(m), 1)
            TODAY = dt.date(int(y), int(m), min(15, (next_month_first(MONTH_FIRST)
                                                     - dt.timedelta(days=1)).day))
            i += 2
            continue
        if a == "--scale" and i + 1 < len(args):
            TEXT_SCALE = float(args[i + 1])
            i += 2
            continue
        rest.append(a)
        i += 1
    apply_text_scale(TEXT_SCALE)
    if title is None:
        extra = "" if abs(TEXT_SCALE - 1.0) < 0.001 else " · 글자 %d%%" % round(TEXT_SCALE * 100)
        title = ("교대근무표 홈 화면 위젯 10종 (v1.3.2 · 글자 확대%s · %d년 %d월 기준)"
                 % (extra, MONTH_FIRST.year, MONTH_FIRST.month))
    if rest:
        out = rest[0]
    cols = 4
    W = dp(CELL_W * cols) + dp(GAP) * (cols + 1)
    rows_layout = [
        [0],          # 한달 4×4
        [1],          # 작은 한달 3×2
        [2],          # 일주일 4×1
        [3, 5],       # 4일 2×2 · 2일 2×1
        [4, 6],       # 3일 3×2 · 하루 1×1
        [7],          # 동료 7일 4×2
        [8],          # 동료 한달 4×4
        [9],          # 동료 4일 2×2
    ]
    y = dp(24)
    placed = []
    labels = []
    for row in rows_layout:
        hmax = max(dp(CELL_H) * WIDGETS[i][2] - dp(8) for i in row)
        x = dp(GAP)
        for i in row:
            name, cw, ch, fn = WIDGETS[i]
            w = dp(CELL_W) * cw - dp(8)
            h = dp(CELL_H) * ch - dp(8)
            placed.append((i, (x, y, x + w, y + h)))
            labels.append((i, (x + w / 2.0, y + hmax + dp(18))))
            x += w + dp(GAP)
        y += hmax + dp(44)
    H = y + dp(30)

    img = Image.new("RGB", (W, H), C["bg"])
    draw = ImageDraw.Draw(img)
    text(draw, (W / 2, dp(14)), title, 11, (90, 96, 104))
    for i, box in placed:
        name, cw, ch, fn = WIDGETS[i]
        fn(draw, box)
    for i, xy in labels:
        name, cw, ch, fn = WIDGETS[i]
        text(draw, xy, "%s  %d×%d" % (name, cw, ch), 11, (70, 76, 84), bold=True)
    img.save(out)
    print("저장:", out, img.size)


if __name__ == "__main__":
    main()
