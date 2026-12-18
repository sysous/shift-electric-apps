#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""졸업까지 — 홍보 이미지(배너·카드뉴스) 렌더러.

실제 앱 스크린샷(screenshots/*.png)을 그대로 넣어 만듭니다.
실행: python3 launch-kit/grad-credit/tools/render-promo.py
"""
import base64
import os

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
ROOT = os.path.dirname(KIT)
SHOTS = os.path.join(KIT, "screenshots")
OUT = os.path.join(KIT, "promo")

FONT = "Pretendard, 'Noto Sans KR', 'Noto Sans CJK KR', sans-serif"


def b64(path):
    with open(path, "rb") as f:
        return "data:image/png;base64," + base64.b64encode(f.read()).decode()


SHOT = {n: b64(os.path.join(SHOTS, n)) for n in os.listdir(SHOTS) if n.endswith(".png")}

DEFS = """
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#070A12"/>
    <stop offset="0.42" stop-color="#0B1220"/>
    <stop offset="1" stop-color="#1A2142"/>
  </linearGradient>
  <radialGradient id="g1" cx="0.12" cy="0.06" r="0.8">
    <stop offset="0" stop-color="#A9B4FF" stop-opacity="0.30"/>
    <stop offset="1" stop-color="#A9B4FF" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="g2" cx="0.92" cy="1" r="0.6">
    <stop offset="0" stop-color="#D9BC7F" stop-opacity="0.20"/>
    <stop offset="1" stop-color="#D9BC7F" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="teal" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="#A9B4FF"/><stop offset="1" stop-color="#A9B4FF"/>
  </linearGradient>
  <linearGradient id="gold" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="#E8D2A6"/><stop offset="1" stop-color="#C9A45C"/>
  </linearGradient>
  <filter id="phone" x="-25%" y="-20%" width="150%" height="150%">
    <feDropShadow dx="0" dy="26" stdDeviation="30" flood-color="#000" flood-opacity="0.55"/>
  </filter>
</defs>
"""


def phone(shot_key, x, y, w, h, radius=34, frame="#0F131A"):
    """스크린샷을 폰 프레임에 넣는다."""
    return ('<g filter="url(#phone)">'
            '<rect x="%d" y="%d" width="%d" height="%d" rx="%d" fill="%s"/>'
            '<clipPath id="c%d"><rect x="%d" y="%d" width="%d" height="%d" rx="%d"/></clipPath>'
            '<image x="%d" y="%d" width="%d" height="%d" preserveAspectRatio="xMidYMid slice" '
            'clip-path="url(#c%d)" href="%s"/>'
            '</g>') % (x, y, w, h, radius, frame, x, x + 7, y + 9, w - 14, h - 18, max(6, radius - 7),
                       x + 7, y + 9, w - 14, h - 18, x, SHOT[shot_key])


def text(x, y, s, size, weight=800, fill="#FFFFFF", ls="-0.03em", anchor="start", opacity=1.0):
    return ('<text x="%d" y="%d" font-family="%s" font-size="%d" font-weight="%d" fill="%s" '
            'letter-spacing="%s" text-anchor="%s" opacity="%s">%s</text>') % (
        x, y, FONT, size, weight, fill, ls, anchor, opacity, s)


def chip(x, y, w, h, s, size=26, fill="#FFFFFF", op=0.09, color="#E3E8FF"):
    return ('<rect x="%d" y="%d" width="%d" height="%d" rx="%d" fill="%s" fill-opacity="%s"/>%s') % (
        x, y, w, h, h // 2, fill, op, text(x + 26, y + h // 2 + size * 0.35, s, size, 700, color, "0"))


def badge(x, y, s, color="#D9BC7F", bg="#2A2213"):
    return ('<rect x="%d" y="%d" width="%d" height="52" rx="26" fill="%s"/>%s' % (
        x, y, 22 + len(s) * 15, bg, text(x + 22, y + 35, s, 24, 800, color, "0")))


# ── 1. 대표 배너 1200×630 ────────────────────────────────────────────────
BANNER = DEFS + """
<rect width="1200" height="630" fill="url(#bg)"/>
<rect width="1200" height="630" fill="url(#g1)"/>
<rect width="1200" height="630" fill="url(#g2)"/>
""" + badge(72, 64, "학점 · 졸업요건 관리") + \
    text(72, 196, "졸업까지", 96) + \
    text(74, 268, "남은 학점과 졸업요건을 한 화면에", 38, 700, "#B9C3FF", "0") + \
    text(74, 356, "성적표 그대로 넣으면 누적 평점·이수학점·요건 충족도가", 25, 600, "#9BA6C4", "0") + \
    text(74, 392, "자동으로 계산됩니다. 회원가입 없이, 기록은 폰에만.", 25, 600, "#9BA6C4", "0") + \
    chip(74, 448, 270, 56, "평점 자동 계산") + \
    chip(356, 448, 280, 56, "요건 충족 게이지") + \
    chip(648, 448, 190, 56, "졸업 D-day") + \
    text(74, 574, "무료 · 광고 없음 · 오프라인 동작", 22, 700, "#7A86A8", "0") + \
    phone("phone-1-home.png", 860, 70, 290, 516)

# ── 2. 카드뉴스 ① 문제 제기 ──────────────────────────────────────────────
CARD1 = DEFS + """
<rect width="1080" height="1080" fill="url(#bg)"/>
<rect width="1080" height="1080" fill="url(#g1)"/>
""" + badge(76, 78, "1 / 3") + \
    text(76, 226, "내 졸업요건,", 82) + \
    text(76, 322, "지금 몇 학점 남았어요?", 68) + \
    text(78, 392, "학사 안내 PDF와 엑셀을 뒤지지 마세요.", 30, 600, "#9BA6C4", "0") + \
    phone("phone-1-home.png", 88, 436, 378, 552) + \
    """<rect x="540" y="470" width="464" height="132" rx="26" fill="#FFFFFF" fill-opacity="0.07"/>""" + \
    text(576, 528, "38학점 남음", 40, 800, "#A9B4FF") + \
    text(576, 570, "학기당 15학점이면 3학기", 25, 700, "#AEB8DE", "0") + \
    """<rect x="540" y="622" width="464" height="132" rx="26" fill="#FFFFFF" fill-opacity="0.07"/>""" + \
    text(576, 680, "누적 3.98 / 4.5", 40, 800, "#D9BC7F") + \
    text(576, 722, "4.3 환산까지 한 번에", 25, 700, "#AEB8DE", "0") + \
    """<rect x="540" y="774" width="464" height="132" rx="26" fill="#FFFFFF" fill-opacity="0.07"/>""" + \
    text(576, 832, "요건 5개 항목", 40, 800, "#FFFFFF") + \
    text(576, 874, "부족한 항목만 골라서", 25, 700, "#AEB8DE", "0") + \
    text(76, 1026, "졸업까지 · 학점·졸업요건 관리", 24, 700, "#7A86A8", "0")

# ── 3. 카드뉴스 ② 기능 ──────────────────────────────────────────────────
CARD2 = DEFS + """
<rect width="1080" height="1080" fill="url(#bg)"/>
<rect width="1080" height="1080" fill="url(#g2)"/>
""" + badge(76, 78, "2 / 3") + \
    text(76, 226, "성적표 그대로 넣으면", 62) + \
    text(76, 302, "나머지는 알아서 계산", 62) + \
    phone("phone-2-grades.png", 648, 396, 372, 590)

FEAT = [
    ("01", "학기별 평점 그래프", "학기마다 평점 흐름을 한눈에"),
    ("02", "요건 충족 게이지", "부족한 학점을 항목별로 바로"),
    ("03", "졸업 D-day", "남은 학기와 필요 학점 계산"),
    ("04", "홈 화면 위젯", "앱을 열지 않아도 진행률 확인"),
]
CARD2 += "".join(
    ('<circle cx="112" cy="%d" r="30" fill="#2C3C8C"/>' % (400 + i * 148)) +
    text(112, 400 + i * 148 + 9, n, 22, 800, "#FFFFFF", "0", "middle") +
    text(168, 392 + i * 148, t, 32, 800, "#FFFFFF") +
    text(168, 430 + i * 148, d, 22, 600, "#9BA6C4", "0")
    for i, (n, t, d) in enumerate(FEAT))
CARD2 += text(76, 1026, "졸업까지 · 학점·졸업요건 관리", 24, 700, "#7A86A8", "0")

# ── 4. 카드뉴스 ③ 요건 화면 + CTA ────────────────────────────────────────
CARD3 = DEFS + """
<rect width="1080" height="1080" fill="url(#bg)"/>
<rect width="1080" height="1080" fill="url(#g1)"/>
""" + badge(76, 78, "3 / 3") + \
    text(76, 226, "부족한 항목부터", 66) + \
    text(76, 302, "다음 학기에 채우세요", 66) + \
    phone("phone-3-requirements.png", 90, 366, 408, 610) + \
    text(560, 440, "설치 없이 바로", 34, 700, "#9BA6C4", "0") + \
    text(560, 500, "웹앱으로 열기", 54, 800, "#FFFFFF") + \
    text(560, 560, "sysous.github.io/shift-electric-apps", 24, 700, "#A9B4FF", "0") + \
    text(560, 594, "/grad-credit/", 24, 700, "#A9B4FF", "0") + \
    """<rect x="560" y="640" width="420" height="2" fill="#FFFFFF" fill-opacity="0.14"/>""" + \
    text(560, 700, "안드로이드는 원스토어에서", 26, 700, "#E3E8FF", "0") + \
    text(560, 740, "‘졸업까지’ 검색", 26, 700, "#E3E8FF", "0") + \
    text(560, 812, "회원가입 없음", 22, 800, "#D9BC7F", "0") + \
    text(560, 850, "기록은 폰에만 저장", 22, 800, "#D9BC7F", "0") + \
    text(560, 888, "인터넷 없이 동작", 22, 800, "#D9BC7F", "0") + \
    text(76, 1026, "졸업까지 · 학점·졸업요건 관리", 24, 700, "#7A86A8", "0")


def wrap(inner, w, h):
    return ('<!DOCTYPE html><html><head><meta charset="utf-8"><style>'
            'html,body{margin:0;padding:0;width:%dpx;height:%dpx;overflow:hidden;background:#070A12}'
            'svg{display:block}</style></head><body>'
            '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">%s</svg>'
            '</body></html>') % (w, h, w, h, w, h, inner)


def main():
    os.makedirs(OUT, exist_ok=True)
    jobs = [
        ("promo_banner.png", BANNER, 1200, 630),
        ("promo_card_01.png", CARD1, 1080, 1080),
        ("promo_card_02.png", CARD2, 1080, 1080),
        ("promo_card_03.png", CARD3, 1080, 1080),
    ]
    with sync_playwright() as p:
        exe = os.environ.get("PW_CHROMIUM_EXEC")
        browser = p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()
        page = browser.new_page(device_scale_factor=1)
        for name, svg, w, h in jobs:
            page.set_viewport_size({"width": w, "height": h})
            page.set_content(wrap(svg, w, h), wait_until="load")
            page.wait_for_timeout(250)
            page.screenshot(path=os.path.join(OUT, name), omit_background=False)
            print("  ", name)
        browser.close()


if __name__ == "__main__":
    main()
