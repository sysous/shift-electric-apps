#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""사역 다이어리 — 홈 화면 위젯 미리보기 이미지.

안드로이드 위젯 고르기 화면(previewImage)에 쓰는 PNG 와,
홍보용 「홈 화면에 놓은 모습」 이미지를 만든다.

실제 위젯 레이아웃(res/layout/widget_ministry_*.xml)과 같은 배치·색으로 그린다.
실행: python3 pastor-ministry-kit/tools/render-widget-previews.py
"""
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
RES = os.path.join(KIT, "android-overlay", "app", "src", "main", "res")
PROMO = os.path.join(KIT, "promo")
os.makedirs(PROMO, exist_ok=True)

FONT_PATH = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"
if not os.path.exists(FONT_PATH):
    for cand in ("/usr/share/fonts/truetype/noto/NotoSansCJKkr-Regular.ttf",
                 "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"):
        if os.path.exists(cand):
            FONT_PATH = cand
            break
BOLD_PATH = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Bold.ttf"
if not os.path.exists(BOLD_PATH):
    BOLD_PATH = None

# 앱 v1.0.0 미색 페이퍼 / 딥 네이비 팔레트
LIGHT = dict(card="#FFFBF2", line="#E4DAC4", text="#12213A", text2="#44536B",
             muted="#7B8799", accent="#1E7A5E", gold="#A9813A")
DARK = dict(card="#112039", line="#223A5C", text="#F2ECDB", text2="#C0C9D8",
            muted="#8C99AE", accent="#58C9A1", gold="#E2BD70")

S = 2.5  # 1dp -> 2.5px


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
    """4×2 — widget_ministry_today.xml 과 같은 배치(약 148dp)."""
    img, d = rounded_card(w, h, p)
    pad = 14 * S
    text(d, (pad, 8 * S), "사역 다이어리", 9.5, p["muted"], bold=True)
    text(d, (w - pad, 8 * S), "2027 · 10일째", 9.5, p["gold"], bold=True, anchor="ra")
    y = 23 * S
    text(d, (pad, y), "1월 10일 주일", 15.5, p["text"], bold=True)
    text(d, (w - pad, y + 5 * S), "예수 수세 주일", 10, p["gold"], anchor="ra")
    y = 49 * S
    d.line([(pad, y), (w - pad, y)], fill=p["line"], width=max(1, int(S * 0.4)))
    y = 54 * S
    text(d, (pad, y), "오늘의 사역 할 일", 10.5, p["accent"], bold=True)
    text(d, (w - pad, y), "남은 2개", 10, p["muted"], bold=True, anchor="ra")
    y = 69 * S
    rows = [("★", "병원 심방 준비 · 김은혜 권사", "심방"), ("○", "주일 설교 원고 마무리", "설교준비")]
    for mark, txt, cat in rows:
        text(d, (pad, y), mark, 10.5, p["accent"], bold=True)
        text(d, (pad + 16 * S, y), txt, 11.5, p["text"], bold=True)
        text(d, (w - pad, y + 1 * S), cat, 9, p["muted"], anchor="ra")
        y += 18 * S
    text(d, (pad, 105 * S), "외 1개 더 있어요 · 모두 보기", 9.5, p["muted"])
    y = 120 * S
    d.line([(pad, y), (w - pad, y)], fill=p["line"], width=max(1, int(S * 0.4)))
    y = 125 * S
    text(d, (pad, y), "다음 심방 · 박성호 집사 D-3", 10, p["text2"])
    text(d, (w - pad, y), "기도 4", 10, p["accent"], bold=True, anchor="ra")
    img.save(os.path.join(RES, "drawable-nodpi", "widget_ministry_preview_today.png"))
    return img


def widget_summary(p=LIGHT, w=1000, h=220):
    """4×1 — widget_ministry_summary.xml 과 같은 배치."""
    img, d = rounded_card(w, h, p)
    pad = 14 * S
    text(d, (pad, 9 * S), "사역 다이어리", 10, p["muted"], bold=True)
    text(d, (w - pad - 70 * S, 9 * S), "예수 수세 주일", 10.5, p["gold"], anchor="ra")
    text(d, (w - pad, 9 * S), "기도 4", 10.5, p["accent"], bold=True, anchor="ra")
    text(d, (pad, 25 * S), "다음 심방 · 박성호 집사 D-3", 12.5, p["text"], bold=True)
    text(d, (pad, 45 * S), "1월 10일 주일 · 오늘 할 일 2개 남음", 10.5, p["text2"])
    text(d, (pad, 63 * S), "중보기도 4 · 응답 2 · 양육 3명", 9.5, p["muted"])
    img.save(os.path.join(RES, "drawable-nodpi", "widget_ministry_preview_summary.png"))
    return img


def home_mockup():
    """홍보용 — 딥 네이비 홈 화면에 위젯 2종을 놓은 모습."""
    W, H = 1080, 1180
    img = Image.new("RGB", (W, H), "#08121f")
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=(int(8 + 14 * t), int(18 + 18 * t), int(31 + 27 * t)))
    text(d, (60, 46), "9:41", 15, "#F2ECDB", bold=True)
    text(d, (W - 60, 46), "5G  100%", 12, "#8C99AE", anchor="ra")
    text(d, (60, 128), "사역 다이어리", 30, "#F2ECDB", bold=True)
    text(d, (60, 220), "앱을 열지 않아도 홈 화면에서 오늘의 사역과 다가오는 심방을.", 14, "#A8B4C8")

    p = DARK
    card_t = widget_today(p, 960, 400)
    img.paste(card_t, (60, 310), card_t)
    card_s = widget_summary(p, 960, 220)
    img.paste(card_s, (60, 770), card_s)
    text(d, (60, 1040), "위젯 2종 — 오늘의 사역·심방·할 일 (4×2) · 사역 요약 (4×1)", 13, "#8C99AE", bold=True)
    text(d, (60, 1090), "사역 다이어리 · v1.0.0", 12, "#6E7E96")
    img.save(os.path.join(PROMO, "widget_home_mockup.png"))
    return img


def main():
    os.makedirs(os.path.join(RES, "drawable-nodpi"), exist_ok=True)
    home_mockup()
    widget_today(LIGHT)
    widget_summary(LIGHT)
    print("saved widget previews + promo/widget_home_mockup.png")


if __name__ == "__main__":
    main()
