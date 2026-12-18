#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""졸업까지 — 홈 화면 위젯 미리보기 이미지.

안드로이드 위젯 고르기 화면(previewImage)에 쓰는 PNG 와,
홍보용 「홈 화면에 놓은 모습」 이미지를 만든다.

실제 위젯 레이아웃(res/layout/widget_grad_*.xml)과 같은 배치·색·글자 크기로 그린다.
실행: python3 grad-credit-kit/tools/render-widget-previews.py
"""
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
RES = os.path.join(KIT, "android-overlay", "app", "src", "main", "res")
PROMO = os.path.join(KIT, "promo")
os.makedirs(PROMO, exist_ok=True)

FONT_PATH = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"

# 앱 v1.1.0 팔레트
LIGHT = dict(card="#FFFFFF", line="#E6E8ED", text="#0B1120", muted="#8B93A3",
             accent="#3A4DA8", gold="#8A6A32", gold_bg="#F7F2E7",
             track="#EEF0F5", ok="#2F6B57", warn="#A94742")
DARK = dict(card="#0F131A", line="#232936", text="#ECEFF4", muted="#8E96A6",
            accent="#A9B4FF", gold="#D9BC7F", gold_bg="#241F15",
            track="#232936", ok="#8FC7B3", warn="#E4958F")

S = 2.5  # 1dp -> 2.5px


def font(dp, bold=False):
    f = ImageFont.truetype(FONT_PATH, int(round(dp * S)))
    return f


def text(d, xy, s, dp, color, bold=False, anchor="la", spacing=None):
    stroke = 0
    if bold:
        stroke = max(1, int(round(S * 0.35)))
    d.text(xy, s, font=font(dp, bold), fill=color, anchor=anchor,
           stroke_width=stroke, stroke_fill=color)


def rounded_card(w, h, p, radius=20):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=int(radius * S), fill=p["card"],
                        outline=p["line"], width=max(1, int(S * 0.5)))
    return img, d


def bar(d, x, y, w, h, pct, p):
    r = h / 2
    d.rounded_rectangle([x, y, x + w, y + h], radius=r, fill=p["track"])
    fill_w = max(0, min(w, w * pct / 100.0))
    if fill_w > 1:
        d.rounded_rectangle([x, y, x + fill_w, y + h], radius=r, fill=p["accent"])


def pill(d, right_x, y, label, p, h=18):
    f = font(9.5, True)
    tw = d.textlength(label, font=f)
    pad = 7 * S
    w = tw + pad * 2
    x = right_x - w
    d.rounded_rectangle([x, y, right_x, y + h * S / 2 + 6], radius=7 * S / 2 + 3, fill=p["gold_bg"])
    text(d, (x + pad, y + 1 * S), label, 9.5, p["gold"], bold=True)
    return x


def widget_progress(p, w=500, h=380):
    img, d = rounded_card(w, h, p)
    pad = 14 * S
    text(d, (pad, pad), "졸업까지", 10.5, p["muted"], bold=True)
    label = "D-429"
    f = font(9.5, True)
    tw = d.textlength(label, font=f)
    pw = tw + 14 * S
    d.rounded_rectangle([w - pad - pw, pad - 2 * S, w - pad, pad + 15 * S], radius=7 * S, fill=p["gold_bg"])
    text(d, (w - pad - pw / 2, pad + 6.5 * S), label, 9.5, p["gold"], bold=True, anchor="mm")

    text(d, (pad, pad + 24 * S), "70.8%", 28, p["text"], bold=True)
    text(d, (pad, pad + 57 * S), "92 / 130학점", 10, p["muted"])
    bar(d, pad, pad + 74 * S, w - pad * 2, 5 * S, 70.8, p)
    text(d, (pad, pad + 85 * S), "38학점 남음", 10, p["text"], bold=True)
    foot = h - pad - 12 * S
    text(d, (pad, foot), "전공 4.01", 9.5, p["muted"])
    text(d, (w - pad, foot), "남은 3학기", 9.5, p["muted"], anchor="ra")
    img.save(os.path.join(RES, "drawable-nodpi", "widget_grad_preview_progress.png"))
    return img


def widget_summary(p, w=1000, h=200):
    img, d = rounded_card(w, h, p)
    pad = 14 * S
    text(d, (pad, pad), "졸업까지", 10, p["muted"], bold=True)
    text(d, (w - pad, pad - 1 * S), "70.8%", 11, p["accent"], bold=True, anchor="ra")

    baseline = pad + 21 * S
    text(d, (pad, baseline), "누적 3.98", 13, p["text"], bold=True)
    text(d, (w / 2, baseline), "전공 4.01", 13, p["text"], bold=True, anchor="ma")
    text(d, (w - pad, baseline + 1.5 * S), "38학점 남음", 11, p["text"], anchor="ra")
    bar(d, pad, h - pad - 4 * S, w - pad * 2, 4 * S, 70.8, p)
    img.save(os.path.join(RES, "drawable-nodpi", "widget_grad_preview_summary.png"))
    return img


def widget_req(p, w=1000, h=500):
    img, d = rounded_card(w, h, p)
    pad = 14 * S
    text(d, (pad, pad), "졸업까지", 10, p["muted"], bold=True)
    text(d, (w - pad, pad - 1 * S), "70.8%", 11, p["accent"], bold=True, anchor="ra")

    rows = [("전공필수", 22, 24, 91.7), ("전공선택", 36, 36, 100.0), ("교양필수", 25, 15, 100.0)]
    y = pad + 22 * S
    for name, got, need, pct in rows:
        text(d, (pad, y), name, 10, p["text"])
        bar(d, pad + 64 * S, y + 5 * S, w - pad * 2 - 64 * S - 54 * S, 4 * S, pct, p)
        text(d, (w - pad, y), "%d/%d" % (got, need), 9.5, p["muted"], bold=True, anchor="ra")
        y += 22 * S
    img.save(os.path.join(RES, "drawable-nodpi", "widget_grad_preview_req.png"))
    return img


def home_mockup():
    """홍보용 — 다크 홈 화면에 위젯 3종을 놓은 모습."""
    W, H = 1080, 1380
    img = Image.new("RGB", (W, H), "#0A0D14")
    d = ImageDraw.Draw(img)
    # 배경 그라데이션
    for y in range(H):
        t = y / H
        r = int(10 + 12 * t)
        g = int(13 + 14 * t)
        b = int(20 + 34 * t)
        d.line([(0, y), (W, y)], fill=(r, g, b))

    # 상태바
    text(d, (60, 46), "9:41", 15, "#E9EDF5", bold=True)
    text(d, (W - 60, 46), "5G  100%", 12, "#AAB3C6", anchor="ra")

    # 상단 문구
    text(d, (60, 150), "졸업까지", 30, "#F2F5FB", bold=True)
    text(d, (60, 285), "앱을 열지 않아도, 홈 화면에서 바로.", 15, "#9AA4B8")

    p = DARK
    # 2×2 진행률 (왼쪽)
    small = widget_progress(p, 500, 400)
    img.paste(small, (60, 345), small)
    # 2×2 옆에 요건 카드 미리보기 대신 작은 안내 카드
    card = Image.new("RGBA", (440, 420), (0, 0, 0, 0))
    cd = ImageDraw.Draw(card)
    cd.rounded_rectangle([0, 0, 439, 419], radius=int(20 * S), fill="#111725", outline="#232936", width=2)
    text(cd, (36, 34), "한눈에 보는 세 가지", 15, "#A9B4FF", bold=True)
    lines = [("진행률", "이수율·남은 학점·D-day"), ("평점", "누적·전공 평점 한 줄"), ("요건", "전공·교양 충족도")]
    yy = 96
    for a, b in lines:
        cd.ellipse([36, yy + 12, 46, yy + 22], fill="#3A4DA8")
        text(cd, (62, yy), a, 14, "#F2F5FB", bold=True)
        text(cd, (62, yy + 58), b, 11, "#9AA4B8")
        yy += 102
    img.paste(card, (580, 345), card)

    # 4×1 요약
    wide = widget_summary(p, 960, 210)
    img.paste(wide, (60, 805), wide)
    # 4×2 요건
    req = widget_req(p, 960, 430)
    img.paste(req, (60, 1065), req)

    img.save(os.path.join(PROMO, "widget_home_mockup.png"))
    return img


def main():
    os.makedirs(os.path.join(RES, "drawable-nodpi"), exist_ok=True)
    widget_progress(DARK)
    widget_summary(DARK)
    widget_req(DARK)
    home_mockup()
    print("saved widget previews + promo/widget_home_mockup.png")


if __name__ == "__main__":
    main()
