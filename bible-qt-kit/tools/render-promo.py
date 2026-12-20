#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""말씀 암송·QT 노트 — 홍보 이미지(배너·카드뉴스) · 스토어 그래픽 렌더러.

실제 앱 스크린샷(screenshots/*.png, 720×1280)을 그대로 넣어 만듭니다.
실행: LD_LIBRARY_PATH=... python3 bible-qt-kit/tools/render-promo.py
"""
import base64
import os
import shutil

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
ROOT = os.path.dirname(KIT)
APP = os.path.join(ROOT, "bible-qt")
SHOTS = os.path.join(KIT, "screenshots")
OUT = os.path.join(KIT, "promo")
GFX = os.path.join(KIT, "graphics")
SERIF = "'Noto Serif CJK KR', 'Nanum Myeongjo', serif"
SANS = "'Noto Sans KR', 'Noto Sans CJK KR', 'Pretendard', sans-serif"
os.makedirs(OUT, exist_ok=True)
os.makedirs(GFX, exist_ok=True)


def b64(path):
    with open(path, "rb") as f:
        return "data:image/png;base64," + base64.b64encode(f.read()).decode()


SHOT = {n: b64(os.path.join(SHOTS, n)) for n in os.listdir(SHOTS)
        if n.startswith("phone-") and n.endswith(".png")}
ICON = b64(os.path.join(APP, "icons", "icon-512.png"))

DEFS = """
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#3b4d26"/>
    <stop offset="0.5" stop-color="#2b381c"/>
    <stop offset="1" stop-color="#1c2512"/>
  </linearGradient>
  <radialGradient id="g1" cx="0.08" cy="0.02" r="0.8">
    <stop offset="0" stop-color="#e5b968" stop-opacity="0.26"/>
    <stop offset="1" stop-color="#e5b968" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="g2" cx="0.95" cy="1.0" r="0.6">
    <stop offset="0" stop-color="#b3c987" stop-opacity="0.20"/>
    <stop offset="1" stop-color="#b3c987" stop-opacity="0"/>
  </radialGradient>
  <filter id="phone" x="-25%" y="-20%" width="150%" height="150%">
    <feDropShadow dx="0" dy="26" stdDeviation="30" flood-color="#000" flood-opacity="0.55"/>
  </filter>
  <pattern id="lines" width="100" height="100" patternUnits="userSpaceOnUse">
    <path d="M0 99.5H100" fill="none" stroke="#fbf5e4" stroke-opacity="0.045" stroke-width="1"/>
  </pattern>
</defs>
"""


def phone(shot_key, x, y, w, h, radius=34, frame="#f7f1e2"):
    return ('<g filter="url(#phone)">'
            '<rect x="%d" y="%d" width="%d" height="%d" rx="%d" fill="%s"/>'
            '<clipPath id="c%d_%d"><rect x="%d" y="%d" width="%d" height="%d" rx="%d"/></clipPath>'
            '<image x="%d" y="%d" width="%d" height="%d" preserveAspectRatio="xMidYMid slice" '
            'clip-path="url(#c%d_%d)" href="%s"/>'
            '</g>') % (x, y, w, h, radius, frame, x, y, x + 7, y + 9, w - 14, h - 18, max(6, radius - 8),
                       x + 7, y + 9, w - 14, h - 18, x, y, SHOT[shot_key])


def text(x, y, s, size, weight=800, fill="#fbf5e4", ls="-0.03em", anchor="start", opacity=1.0, font=SANS):
    return ('<text x="%d" y="%d" font-family="%s" font-size="%d" font-weight="%d" fill="%s" '
            'letter-spacing="%s" text-anchor="%s" opacity="%s">%s</text>') % (
        x, y, font, size, weight, fill, ls, anchor, opacity, s)


def chip(x, y, w, h, s, size=24, op=0.10, color="#f3efd9"):
    return ('<rect x="%d" y="%d" width="%d" height="%d" rx="%d" fill="#FFFFFF" fill-opacity="%s"/>%s') % (
        x, y, w, h, h // 2, op, text(x + 24, y + h // 2 + size * 0.35, s, size, 700, color, "-0.01em"))


def badge(x, y, s, color="#e5b968", bg="#4a3b1c"):
    return ('<rect x="%d" y="%d" width="%d" height="50" rx="25" fill="%s"/>%s' % (
        x, y, 44 + len(s) * 19, bg, text(x + 22, y + 34, s, 23, 800, color, "-0.01em")))


def icon(x, y, s, rx=24):
    return ('<clipPath id="ic%d_%d"><rect x="%d" y="%d" width="%d" height="%d" rx="%d"/></clipPath>'
            '<image x="%d" y="%d" width="%d" height="%d" clip-path="url(#ic%d_%d)" href="%s"/>') % (
        x, y, x, y, s, s, rx, x, y, s, s, x, y, ICON)


# ── 대표 배너 1200×630 ────────────────────────────────────────────────────
BANNER = DEFS + """
<rect width="1200" height="630" fill="url(#bg)"/>
<rect width="1200" height="630" fill="url(#lines)"/>
<rect width="1200" height="630" fill="url(#g1)"/>
<rect width="1200" height="630" fill="url(#g2)"/>
""" + badge(64, 52, "개역한글 24구절 · 완전 오프라인") + icon(64, 126, 78, 20) + \
    text(158, 188, "말씀 암송·QT 노트", 60, 700, font=SERIF) + \
    text(64, 270, "오늘의 말씀부터 성경 일독까지,", 34, 700, "#d9e3bd", "-0.02em") + \
    text(64, 316, "하루 묵상을 한 권의 노트로", 34, 700, "#d9e3bd", "-0.02em") + \
    text(64, 378, "5단계 QT 묵상 노트 · 빈칸 가리기·플래시카드·퀴즈 암송", 23, 600, "#b9c6a0", "-0.01em") + \
    text(64, 412, "성경 66권 1,189장 일독 진도표 · JSON 백업", 23, 600, "#b9c6a0", "-0.01em") + \
    chip(64, 452, 168, 52, "QT 5단계", 22) + \
    chip(244, 452, 178, 52, "암송 퀴즈", 22) + \
    chip(434, 452, 204, 52, "일독 66권", 22) + \
    chip(650, 452, 148, 52, "다크 모드", 22) + \
    text(64, 574, "무료 · 광고 없음 · 회원가입 없음 · 기록은 내 폰에만", 22, 700, "#93a17a", "-0.01em") + \
    phone("phone-1-today-light.png", 862, 56, 281, 500)

# ── 스토어 피처 그래픽 1024×578 ───────────────────────────────────────────
FEATURE = DEFS + """
<rect width="1024" height="578" fill="url(#bg)"/>
<rect width="1024" height="578" fill="url(#lines)"/>
<rect width="1024" height="578" fill="url(#g1)"/>
<rect width="1024" height="578" fill="url(#g2)"/>
""" + badge(52, 44, "매일 쓰는 묵상 노트", color="#e5b968", bg="#4a3b1c") + icon(52, 114, 72, 18) + \
    text(140, 170, "말씀 암송·QT 노트", 52, 700, font=SERIF) + \
    text(52, 250, "오늘의 말씀 · 5단계 QT 노트 · 암송 · 성경 일독", 29, 700, "#d9e3bd", "-0.02em") + \
    text(52, 308, "빈칸 가리기·플래시카드·퀴즈로 외우고, 66권 진도표로 읽습니다", 21, 600, "#b9c6a0", "-0.01em") + \
    text(52, 342, "100% 오프라인 · 광고 없음 · 개인정보 수집 없음", 21, 600, "#b9c6a0", "-0.01em") + \
    chip(52, 390, 156, 48, "QT 5단계", 20) + chip(220, 390, 166, 48, "암송 퀴즈", 20) + \
    chip(398, 390, 184, 48, "일독 66권", 20) + chip(594, 390, 150, 48, "다크 모드", 20) + \
    phone("phone-4-qt-light.png", 792, 100, 200, 356)

# ── 카드뉴스 ① 오늘의 말씀 + QT 5단계 ─────────────────────────────────────
CARD1 = DEFS + """
<rect width="1080" height="1080" fill="url(#bg)"/>
<rect width="1080" height="1080" fill="url(#lines)"/>
<rect width="1080" height="1080" fill="url(#g1)"/>
""" + badge(72, 68, "1 / 3") + \
    text(72, 206, "오늘의 말씀 한 구절로", 62, 700, font=SERIF) + \
    text(72, 288, "5단계 QT 묵상 노트", 68, 700, "#e5b968", font=SERIF) + \
    text(74, 356, "관찰 · 묵상 · 적용 · 기도 · 감사. 적는 즉시 내 폰에 자동 저장.", 27, 600, "#c3d0a9", "-0.01em") + \
    phone("phone-4-qt-light.png", 64, 418, 324, 576) + \
    '<rect x="474" y="440" width="534" height="128" rx="26" fill="#FFFFFF" fill-opacity="0.07"/>' + \
    text(506, 496, "① 관찰 ② 묵상 ③ 적용", 34, 800, "#e5b968", font=SERIF) + \
    text(506, 540, "본문에서 눈에 띄는 것, 지금 내게 주시는 뜻", 21, 600, "#c3d0a9", "-0.01em") + \
    '<rect x="474" y="586" width="534" height="128" rx="26" fill="#FFFFFF" fill-opacity="0.07"/>' + \
    text(506, 642, "④ 기도 ⑤ 감사", 34, 800, "#fbf5e4", font=SERIF) + \
    text(506, 686, "4단계 간단 노트로 바꿔 빠르게 남길 수도 있습니다", 21, 600, "#c3d0a9", "-0.01em") + \
    '<rect x="474" y="732" width="534" height="128" rx="26" fill="#FFFFFF" fill-opacity="0.07"/>' + \
    text(506, 788, "지난 날 노트 · 검색", 34, 800, "#fbf5e4", font=SERIF) + \
    text(506, 832, "달력에서 그날의 묵상을 다시 꺼내 보고, 단어로 찾습니다", 21, 600, "#c3d0a9", "-0.01em") + \
    text(72, 1034, "말씀 암송·QT 노트 · 하얀포도", 24, 700, "#8b9a74", "-0.01em")

# ── 카드뉴스 ② 암송 ───────────────────────────────────────────────────────
CARD2 = DEFS + """
<rect width="1080" height="1080" fill="url(#bg)"/>
<rect width="1080" height="1080" fill="url(#lines)"/>
<rect width="1080" height="1080" fill="url(#g2)"/>
""" + badge(72, 68, "2 / 3") + \
    text(72, 206, "빈칸 가리기 · 플래시카드 · 퀴즈", 56, 700, font=SERIF) + \
    text(72, 286, "세 가지 방식으로 말씀을 마음에 새깁니다", 34, 700, "#e5b968", "-0.01em") + \
    phone("phone-5-memo-hide-light.png", 50, 380, 300, 533) + \
    phone("phone-6-memo-flash-light.png", 390, 380, 300, 533) + \
    phone("phone-7-memo-quiz-light.png", 730, 380, 300, 533) + \
    text(50, 944, "빈칸 가리기 4단계", 27, 800, "#fbf5e4") + \
    text(390, 944, "플래시카드", 27, 800, "#fbf5e4") + \
    text(730, 944, "4지선다 퀴즈", 27, 800, "#fbf5e4") + \
    text(50, 982, "눌러서 확인 · 4단계 강도", 20, 600, "#b9c6a0", "-0.01em") + \
    text(390, 982, "탭해서 뒤집기 · 다음 카드", 20, 600, "#b9c6a0", "-0.01em") + \
    text(730, 982, "구절↔본문 · 5문제마다 점수", 20, 600, "#b9c6a0", "-0.01em") + \
    text(72, 1036, "말씀 암송·QT 노트 · 내 말씀 추가·태그·검색 지원", 23, 700, "#8b9a74", "-0.01em")

# ── 카드뉴스 ③ 성경 일독 + 기록 ──────────────────────────────────────────
CARD3 = DEFS + """
<rect width="1080" height="1080" fill="url(#bg)"/>
<rect width="1080" height="1080" fill="url(#lines)"/>
<rect width="1080" height="1080" fill="url(#g1)"/>
""" + badge(72, 68, "3 / 3") + \
    text(72, 206, "성경 일독 66권,", 66, 700, font=SERIF) + \
    text(72, 290, "1,189장 진도표", 72, 700, "#e5b968", font=SERIF) + \
    text(74, 360, "6개월·1년·2년 목표에 맞춰 오늘 읽을 분량을 알려 줍니다.", 27, 600, "#c3d0a9", "-0.01em") + \
    phone("phone-8-read-light.png", 64, 416, 296, 526) + \
    phone("phone-10-log-calendar-light.png", 404, 452, 272, 484) + \
    '<rect x="768" y="436" width="250" height="150" rx="24" fill="#FFFFFF" fill-opacity="0.07"/>' + \
    text(790, 492, "3가지 기록", 30, 800, "#e5b968", font=SERIF) + \
    text(790, 530, "QT · 암송 · 일독을", 21, 600, "#c3d0a9", "-0.01em") + \
    text(790, 562, "달력에 한눈에", 21, 600, "#c3d0a9", "-0.01em") + \
    '<rect x="768" y="602" width="250" height="150" rx="24" fill="#FFFFFF" fill-opacity="0.07"/>' + \
    text(790, 658, "연속 일수", 30, 800, "#fbf5e4", font=SERIF) + \
    text(790, 696, "매일의 작은 기록이", 21, 600, "#c3d0a9", "-0.01em") + \
    text(790, 728, "이어지도록", 21, 600, "#c3d0a9", "-0.01em") + \
    '<rect x="768" y="768" width="250" height="150" rx="24" fill="#FFFFFF" fill-opacity="0.07"/>' + \
    text(790, 824, "JSON 백업", 30, 800, "#fbf5e4", font=SERIF) + \
    text(790, 862, "폰을 바꿔도 기록을", 21, 600, "#c3d0a9", "-0.01em") + \
    text(790, 894, "그대로 옮깁니다", 21, 600, "#c3d0a9", "-0.01em") + \
    text(72, 1034, "말씀 암송·QT 노트 · v1.1.0 · 하얀포도", 24, 700, "#8b9a74", "-0.01em")


def render(page, svg_inner, w, h, path):
    html = ('<!DOCTYPE html><html><head><meta charset="utf-8"><style>'
            'html,body{margin:0;padding:0;width:%dpx;height:%dpx;overflow:hidden;background:#1c2512}'
            'svg{display:block}</style></head><body>'
            '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">%s</svg>'
            '</body></html>') % (w, h, w, h, w, h, svg_inner)
    page.set_viewport_size({"width": w, "height": h})
    page.set_content(html, wait_until="load")
    page.wait_for_timeout(250)
    page.screenshot(path=path)
    print("  %s (%dx%d)" % (os.path.basename(path), w, h))


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        render(page, BANNER, 1200, 630, os.path.join(OUT, "promo_banner.png"))
        render(page, FEATURE, 1024, 578, os.path.join(GFX, "feature-graphic.png"))
        render(page, CARD1, 1080, 1080, os.path.join(OUT, "promo_card_01.png"))
        render(page, CARD2, 1080, 1080, os.path.join(OUT, "promo_card_02.png"))
        render(page, CARD3, 1080, 1080, os.path.join(OUT, "promo_card_03.png"))
        browser.close()
    shutil.copyfile(os.path.join(APP, "icons", "icon-512.png"), os.path.join(OUT, "icon-512-square.png"))
    print("완료")


if __name__ == "__main__":
    main()
