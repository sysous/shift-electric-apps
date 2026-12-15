#!/usr/bin/env python3
"""위젯 10종 미리보기 이미지 — 안드로이드 레이아웃(res/layout/widget_*.xml)과 같은
설정값으로 그려서, 폰에 설치하기 전에 디자인을 눈으로 확인하는 용도.

실제 위젯이 아니라 설계 미리보기다(폰에서는 런처가 같은 값을 dp 로 그린다).
색·글자 크기·간격은 res/values/widget_colors.xml 과 레이아웃 값을 그대로 옮겼다.

  python3 tools/make-widget-preview.py [출력경로.png]
"""
import os
import sys
import datetime as dt
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))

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
    "cell_today": (236, 244, 255),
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


OFF_CODES = ("비", "휴")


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


def month_widget(draw, box, days=None, compact=False):
    x0, y0, x1, y1 = box
    card(draw, box)
    pad = dp(5 if compact else 10)
    f_title = 12 if compact else 15
    f_dow = 6.5 if compact else 9
    f_date = 6.5 if compact else 9
    badge_box = 9 if compact else 15
    title_h = dp(18 if compact else 22)

    cy = y0 + pad + title_h / 2
    text(draw, (x0 + pad + dp(13), cy), "‹", 11 if compact else 15, C["dim"])
    text(draw, (x1 - pad - dp(13), cy), "›", 11 if compact else 15, C["dim"])
    text(draw, ((x0 + x1) / 2, cy), "2026.12", f_title, C["text"], bold=True)

    first = dt.date(2026, 12, 1)
    grid_x0 = x0 + pad
    grid_x1 = x1 - pad
    col_w = (grid_x1 - grid_x0) / 7.0
    hy = cy + title_h / 2 + dp(3)
    for i, name in enumerate(DOW):
        col = C["sun"] if i == 0 else (C["sat"] if i == 6 else C["dim"])
        text(draw, (grid_x0 + col_w * (i + 0.5), hy), name, f_dow, col, bold=True)

    first_dow = (first.weekday() + 1) % 7
    dim_days = (dt.date(2027, 1, 1) - first).days
    rows = (first_dow + dim_days + 6) // 7
    grid_top = hy + dp(7 if compact else 9)
    row_h = (y1 - pad - grid_top) / rows
    for r in range(rows):
        for c in range(7):
            idx = r * 7 + c
            dnum = idx - first_dow + 1
            day = first + dt.timedelta(days=dnum - 1)
            in_month = 1 <= dnum <= dim_days
            cx = grid_x0 + col_w * (c + 0.5)
            cyy = grid_top + row_h * (r + 0.5)
            cw, chh = col_w - dp(2), row_h - dp(2)
            if not in_month:
                draw.rounded_rectangle([cx - cw / 2, cyy - chh / 2, cx + cw / 2, cyy + chh / 2],
                                       radius=dp(5), fill=C["cell_out"])
            elif day == TODAY:
                draw.rounded_rectangle([cx - cw / 2, cyy - chh / 2, cx + cw / 2, cyy + chh / 2],
                                       radius=dp(9), fill=C["cell_today"])
            date_col = C["out_text"] if not in_month else (
                C["sun"] if c == 0 else (C["sat"] if c == 6 else C["text"]))
            bw = badge_box
            step = (date_f := dp(f_date * 1.05)) + dp(1) + dp(bw)
            text(draw, (cx, cyy - step / 2 + dp(f_date * 0.6)), str(day.day), f_date, date_col)
            badge(draw, cx, cyy + step / 2 - dp(bw) / 2.2, bw, shift_of(day),
                  shift_of(day), muted=not in_month)


def week7_widget(draw, box):
    x0, y0, x1, y1 = box
    card(draw, box)
    pad = dp(6)
    col_w = (x1 - x0 - 2 * pad) / 7.0
    for i in range(7):
        day = TODAY + dt.timedelta(days=i)
        cx = x0 + pad + col_w * (i + 0.5)
        if i == 0:
            draw.rounded_rectangle([cx - col_w / 2 + dp(1), y0 + pad, cx + col_w / 2 - dp(1), y1 - pad],
                                   radius=dp(10), fill=C["cell_today"])
        text(draw, (cx, y0 + dp(17)), "%d.%d" % (day.month, day.day), 10,
             C["text"] if i == 0 else C["dim"], bold=True)
        text(draw, (cx, y0 + dp(27)), DOW[(day.weekday() + 1) % 7], 8,
             C["text"] if i == 0 else C["dim"])
        badge(draw, cx, y0 + dp(41), 21, shift_of(day), shift_of(day))


def day_stack_widget(draw, box, count, cols, cell_h=None):
    x0, y0, x1, y1 = box
    card(draw, box)
    pad = dp(5)
    rows = (count + cols - 1) // cols
    cw = (x1 - x0 - 2 * pad) / cols
    chh = (y1 - y0 - 2 * pad) / rows
    for i in range(count):
        day = TODAY + dt.timedelta(days=i)
        r, c = i // cols, i % cols
        cx = x0 + pad + cw * (c + 0.5)
        cy = y0 + pad + chh * (r + 0.5)
        if i == 0:
            draw.rounded_rectangle([cx - cw / 2 + dp(1), cy - chh / 2 + dp(1),
                                    cx + cw / 2 - dp(1), cy + chh / 2 - dp(1)],
                                   radius=dp(9), fill=C["cell_today"])
        big = count <= 4
        text(draw, (cx, cy - dp(14 if big else 11)), "%d.%d" % (day.month, day.day),
             10 if count <= 2 else 11 if count == 4 else 10,
             C["text"] if i == 0 else (C["sun"] if (day.weekday() + 1) % 7 == 0 else
                                       C["sat"] if (day.weekday() + 1) % 7 == 6 else C["text"]), bold=True)
        text(draw, (cx, cy - dp(4 if big else 3)), DOW[(day.weekday() + 1) % 7],
             8 if count <= 2 else 9 if count == 4 else 8,
             C["text"] if i == 0 else C["dim"])
        badge(draw, cx, cy + dp(10), 20 if count <= 2 else 26, shift_of(day), shift_of(day))


def one_day_widget(draw, box):
    x0, y0, x1, y1 = box
    card(draw, box)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    text(draw, (cx, cy - dp(13)), "12.15", 11, C["text"], bold=True)
    text(draw, (cx, cy - dp(3)), "화", 8, C["dim"])
    badge(draw, cx, cy + dp(11), 22, shift_of(TODAY), shift_of(TODAY))


def three_day_widget(draw, box):
    x0, y0, x1, y1 = box
    card(draw, box)
    pad = dp(12)
    notes = ["야간 인수인계", "", "3층 배전반 점검"]
    rows = 3
    h = (y1 - y0 - 2 * pad) / rows
    for i in range(3):
        day = TODAY + dt.timedelta(days=i)
        top = y0 + pad + h * i
        text(draw, (x0 + pad, top + h * 0.26), "%d.%d (%s)" % (day.month, day.day,
                  DOW[(day.weekday() + 1) % 7]), 11, C["text"], bold=True, anchor="lm")
        badge(draw, x0 + pad + dp(13), top + h * 0.74, 22, shift_of(day), shift_of(day))
        note = notes[i]
        text(draw, (x0 + pad + (x1 - x0) * 0.44, top + h / 2 - dp(2)),
             note if note else "메모 없음", 10, C["text"] if note else C["none"], anchor="lm")
        if i < 2:
            ly = top + h
            draw.line([x0 + pad, ly, x1 - pad, ly], fill=C["line"], width=max(1, dp(1)))


def team_grid(draw, box, days, cols, letter_w, badge_box, head_size, pad_dp=5):
    x0, y0, x1, y1 = box
    pad = dp(pad_dp)
    col_w = (x1 - x0 - 2 * pad - dp(letter_w)) / cols
    head_h = dp(head_size * 1.6)
    for c, day in enumerate(days):
        cx = x0 + pad + dp(letter_w) + col_w * (c + 0.5)
        col = C["sun"] if (day.weekday() + 1) % 7 == 0 else (
            C["sat"] if (day.weekday() + 1) % 7 == 6 else C["dim"])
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
    card(draw, box)
    team_grid(draw, box, [TODAY + dt.timedelta(days=i) for i in range(7)], 7, 14, 18, 7, pad_dp=6)


def team_four_widget(draw, box):
    card(draw, box)
    team_grid(draw, box, [TODAY + dt.timedelta(days=i) for i in range(4)], 4, 12, 16, 7, pad_dp=5)


def team_month_widget(draw, box):
    x0, y0, x1, y1 = box
    card(draw, box)
    pad = dp(7)
    text(draw, ((x0 + x1) / 2, y0 + pad + dp(9)), "2026.12", 13, C["text"], bold=True)
    first = dt.date(2026, 12, 1)
    first_dow = (first.weekday() + 1) % 7
    dim_days = (dt.date(2027, 1, 1) - first).days
    weeks = (first_dow + dim_days + 6) // 7
    blocks = min(weeks, 2)
    top = y0 + pad + dp(20)
    bh = (y1 - pad - top - dp(4) * (blocks - 1)) / blocks
    for b in range(blocks):
        bx0, bx1 = x0 + pad, x1 - pad
        by0 = top + (bh + dp(4)) * b
        days = [first - dt.timedelta(days=first_dow) + dt.timedelta(days=b * 7 + c) for c in range(7)]
        team_grid(draw, (bx0, by0, bx1, by0 + bh), days, 7, 14, 18, 7, pad_dp=0)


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
    title = "교대근무표 홈 화면 위젯 10종 (v1.2.1 설계 미리보기 · 2026년 12월 기준)"
    out = os.path.join("/workspace/downloads", "교대근무표-위젯12종-색상커스텀-미리보기.png")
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
    # 각 줄 높이 = 그 줄 위젯 중 가장 높은 것 + 이름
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
