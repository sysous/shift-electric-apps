#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""찬양팀 다이어리 — 홈 화면 위젯 미리보기 이미지.

안드로이드 위젯 고르기 화면(previewImage)에 쓰는 PNG 2종.
실제 위젯 레이아웃(res/layout/widget_worship_*.xml)과 같은 배치·색으로 그린다.
실행: LD_LIBRARY_PATH=/workspace/work/syslibs/usr/lib/x86_64-linux-gnu python3 worship-team-kit/tools/render-widget-previews.py
"""
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
RES = os.path.join(KIT, "android-overlay", "app", "src", "main", "res")
OUT = os.path.join(RES, "drawable-nodpi")
os.makedirs(OUT, exist_ok=True)

FONT_PATH = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"
BOLD_PATH = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Bold.ttf"
if not os.path.exists(BOLD_PATH):
    BOLD_PATH = None

LIGHT = dict(card="#FFFFFF", line="#E4E2EC", text="#181A22", text2="#4D5360",
             muted="#8A909F", accent="#5B4BD6", amber="#A87722")

S = 2.5


def font(dp, bold=False):
    path = BOLD_PATH if (bold and BOLD_PATH) else FONT_PATH
    return ImageFont.truetype(path, int(round(dp * S)))


def text(d, xy, s, dp, color, bold=False, anchor="la"):
    stroke = max(1, int(round(S * 0.18))) if bold and not BOLD_PATH else 0
    d.text(xy, s, font=font(dp, bold), fill=color, anchor=anchor,
           stroke_width=stroke, stroke_fill=color)


def rounded_card(w, h, p, radius=20):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=int(radius * S), fill=p["card"],
                        outline=p["line"], width=max(1, int(S * 0.4)))
    return img, d


def widget_today(p=LIGHT, w=1000, h=400):
    img, d = rounded_card(w, h, p)
    pad = 14 * S
    text(d, (pad, 8 * S), "찬양팀 다이어리", 9.5, p["muted"], bold=True)
    text(d, (w - pad, 8 * S), "D-4", 9.5, p["amber"], bold=True, anchor="ra")
    y = 23 * S
    text(d, (pad, y), "12월 23일 수", 15.5, p["text"], bold=True)
    text(d, (w - pad, y + 5 * S), "주일 2부 · 송년 주일", 10.5, p["accent"], anchor="ra")
    y = 49 * S
    d.line([(pad, y), (w - pad, y)], fill=p["line"], width=max(1, int(S * 0.4)))
    y = 54 * S
    text(d, (pad, y), "다음 예배 콘티", 10.5, p["accent"], bold=True)
    text(d, (w - pad, y), "4곡 · 26분", 10, p["muted"], bold=True, anchor="ra")
    y = 70 * S
    rows = [("♪ 빛으로 비추시네", "D · 72 BPM"), ("♪ 주 은혜임을", "G · 68 BPM"), ("♪ 오신 주", "A · 76 BPM")]
    for txt, meta in rows:
        text(d, (pad, y), txt, 11.5, p["text"], bold=True)
        text(d, (w - pad, y + 1 * S), meta, 9.5, p["amber"], bold=True, anchor="ra")
        y += 19 * S
    y = 132 * S
    d.line([(pad, y), (w - pad, y)], fill=p["line"], width=max(1, int(S * 0.4)))
    y = 137 * S
    text(d, (pad, y), "리허설 3/8", 10, p["text2"])
    text(d, (w - pad, y), "봉사 5명", 10, p["accent"], bold=True, anchor="ra")
    return img


def widget_summary(p=LIGHT, w=1000, h=200):
    img, d = rounded_card(w, h, p)
    pad = 14 * S
    text(d, (pad, 9 * S), "찬양팀 다이어리", 10, p["muted"], bold=True)
    text(d, (w - pad, 9 * S), "D-4", 10, p["amber"], bold=True, anchor="ra")
    y = 26 * S
    text(d, (pad, y), "주일 2부 · 송년 주일", 14.5, p["text"], bold=True)
    text(d, (w - pad, y + 3 * S), "12.27 (주일) 11:00 · 곡 4 · 26분", 10.5, p["accent"], anchor="ra")
    text(d, (pad, 50 * S), "인도 김하늘 · 건반 이은혜 · 드럼 박서준 · 음향 최지훈", 10.5, p["text2"])
    text(d, (pad, 66 * S), "12월 23일 수 · 리허설 3/8", 9.5, p["muted"])
    return img


if __name__ == "__main__":
    t = widget_today()
    t.save(os.path.join(OUT, "widget_worship_preview_today.png"))
    s = widget_summary()
    s.save(os.path.join(OUT, "widget_worship_preview_summary.png"))
    print("위젯 미리보기 2종 저장:", OUT)
