#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""통독·기도 다이어리 — 홍보 이미지(배너·카드뉴스·피처그래픽) 렌더러.

실제 앱 스크린샷(screenshots/phone-*.png, 780×1688)을 그대로 넣어 만듭니다.
실행: LD_LIBRARY_PATH=/workspace/work/syslibs/usr/lib/x86_64-linux-gnu \
        python3 apps/bible-journal-kit/tools/render-promo.py
산출:
  bible-journal-kit/promo/promo_banner.png          (1200×630)
  bible-journal-kit/promo/banner_bible_journal_1080.png (1080×1080)  ← 뮤즈 전달용 대표 배너
  bible-journal-kit/promo/promo_card_01~03.png      (1080×1080)
  bible-journal-kit/promo/icon-512-square.png
  bible-journal-kit/graphics/feature-graphic.png    (1024×578)
"""
import base64
import os
import shutil

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
ROOT = os.path.dirname(KIT)
APP = os.path.join(ROOT, "bible-journal")
SHOTS = os.path.join(KIT, "screenshots")
OUT = os.path.join(KIT, "promo")
GFX = os.path.join(KIT, "graphics")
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
    <stop offset="0" stop-color="#fdfcf8"/>
    <stop offset="0.55" stop-color="#f5f2ea"/>
    <stop offset="1" stop-color="#e6ecf7"/>
  </linearGradient>
  <radialGradient id="g1" cx="0.92" cy="0.04" r="0.62">
    <stop offset="0" stop-color="#d6a03e" stop-opacity="0.34"/>
    <stop offset="1" stop-color="#d6a03e" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="g2" cx="0.02" cy="1.0" r="0.66">
    <stop offset="0" stop-color="#3f66a4" stop-opacity="0.26"/>
    <stop offset="1" stop-color="#3f66a4" stop-opacity="0"/>
  </radialGradient>
  <filter id="phone" x="-25%" y="-20%" width="150%" height="150%">
    <feDropShadow dx="0" dy="22" stdDeviation="26" flood-color="#16264a" flood-opacity="0.32"/>
  </filter>
  <filter id="soft" x="-30%" y="-30%" width="160%" height="160%">
    <feDropShadow dx="0" dy="10" stdDeviation="18" flood-color="#16264a" flood-opacity="0.16"/>
  </filter>
  <pattern id="dots" width="34" height="34" patternUnits="userSpaceOnUse">
    <circle cx="2" cy="2" r="1.6" fill="#2d4a7c" fill-opacity="0.07"/>
  </pattern>
</defs>
"""

INK = "#17223a"
SUB = "#3e4b62"
BLUE = "#2d4a7c"
GOLD = "#94650f"


def phone(shot_key, x, y, w, h, radius=34, frame="#ffffff"):
    return ('<g filter="url(#phone)">'
            '<rect x="%d" y="%d" width="%d" height="%d" rx="%d" fill="%s"/>'
            '<clipPath id="c%d_%d"><rect x="%d" y="%d" width="%d" height="%d" rx="%d"/></clipPath>'
            '<image x="%d" y="%d" width="%d" height="%d" preserveAspectRatio="xMidYMin slice" '
            'clip-path="url(#c%d_%d)" href="%s"/>'
            '<rect x="%d" y="%d" width="%d" height="%d" rx="%d" fill="none" stroke="#2d4a7c" stroke-opacity="0.16" stroke-width="2"/>'
            '</g>') % (x, y, w, h, radius, frame, x, y, x + 6, y + 7, w - 12, h - 16, max(6, radius - 8),
                       x + 6, y + 7, w - 12, h - 16, x, y, SHOT[shot_key], x, y, w, h, radius)


def text(x, y, s, size, weight=800, fill=INK, ls="-0.03em", anchor="start", opacity=1.0):
    return ('<text x="%d" y="%d" font-family="%s" font-size="%d" font-weight="%d" fill="%s" '
            'letter-spacing="%s" text-anchor="%s" opacity="%s">%s</text>') % (
        x, y, SANS, size, weight, fill, ls, anchor, opacity, s)


def chip(x, y, w, h, s, size=22, color=BLUE):
    return ('<rect x="%d" y="%d" width="%d" height="%d" rx="%d" fill="#ffffff" fill-opacity=".85" '
            'stroke="#2d4a7c" stroke-opacity=".22" stroke-width="2"/>%s') % (
        x, y, w, h, h // 2, text(x + w // 2, y + h // 2 + size * 0.35, s, size, 700, color, "-0.01em", anchor="middle"))


def badge(x, y, s):
    return ('<rect x="%d" y="%d" width="%d" height="50" rx="25" fill="#2d4a7c"/>%s') % (
        x, y, 46 + len(s) * 22, text(x + 23, y + 34, s, 22, 800, "#fffdf6", "-0.01em"))


def icon(x, y, s, rx=24):
    return ('<clipPath id="ic%d_%d"><rect x="%d" y="%d" width="%d" height="%d" rx="%d"/></clipPath>'
            '<image x="%d" y="%d" width="%d" height="%d" clip-path="url(#ic%d_%d)" href="%s"/>') % (
        x, y, x, y, s, s, rx, x, y, s, s, x, y, ICON)


def card_box(x, y, w, h, title, lines, title_color=BLUE):
    s = '<g filter="url(#soft)"><rect x="%d" y="%d" width="%d" height="%d" rx="24" fill="#ffffff" fill-opacity=".92"/></g>' % (x, y, w, h)
    s += '<rect x="%d" y="%d" width="%d" height="%d" rx="24" fill="none" stroke="#2d4a7c" stroke-opacity=".14" stroke-width="2"/>' % (x, y, w, h)
    s += text(x + 26, y + 52, title, 27, 800, title_color)
    for i, ln in enumerate(lines):
        s += text(x + 26, y + 90 + i * 31, ln, 20, 600, SUB, "-0.01em")
    return s


# ── 대표 배너 1080×1080 (뮤즈 전달용) ─────────────────────────────────────
BANNER_1080 = DEFS + """
<rect width="1080" height="1080" fill="url(#bg)"/>
<rect width="1080" height="1080" fill="url(#dots)"/>
<rect width="1080" height="1080" fill="url(#g1)"/>
<rect width="1080" height="1080" fill="url(#g2)"/>
""" + badge(60, 52, "만년형 성경일독 · 기도수첩") + icon(60, 118, 84, 22) + \
    text(162, 178, "통독·기도 다이어리", 58, 800) + \
    text(60, 286, "성경 66권 1,189장,", 46, 800) + \
    text(60, 350, "한 장씩 체크하며 읽는 통독 수첩", 46, 800, BLUE) + \
    text(62, 408, "66권 통독표 · 중보기도와 응답 기록 · 진도 통계 · 읽기 목표", 25, 600, SUB, "-0.01em") + \
    text(62, 444, "카카오톡 공유 · JSON 백업 · 다크 모드 · 100% 오프라인", 25, 600, SUB, "-0.01em") + \
    chip(62, 474, 152, 50, "66권 1,189장", 20) + chip(224, 474, 128, 50, "원터치 체크", 20) + \
    chip(362, 474, 112, 50, "중보기도", 20) + chip(484, 474, 112, 50, "응답 기록", 20) + \
    chip(606, 474, 112, 50, "진도 통계", 20) + chip(728, 474, 112, 50, "다크 모드", 20) + \
    phone("phone-2-today-light.png", 60, 548, 288, 480) + \
    phone("phone-3-plan-light.png", 396, 574, 288, 454) + \
    phone("phone-8-stats-light.png", 732, 574, 288, 454) + \
    text(60, 1066, "무료 · 광고 없음 · 회원가입 없음 · 기록은 내 폰에만", 21, 700, SUB, "-0.01em") + \
    text(1020, 1066, "웹앱 + 안드로이드 APK", 21, 700, BLUE, "-0.01em", anchor="end")

# ── 배너 1200×630 ─────────────────────────────────────────────────────────
BANNER = DEFS + """
<rect width="1200" height="630" fill="url(#bg)"/>
<rect width="1200" height="630" fill="url(#dots)"/>
<rect width="1200" height="630" fill="url(#g1)"/>
<rect width="1200" height="630" fill="url(#g2)"/>
""" + badge(60, 48, "만년형 성경일독 · 기도수첩") + icon(60, 118, 76, 20) + \
    text(152, 178, "통독·기도 다이어리", 56, 800) + \
    text(60, 262, "66권 1,189장을 한 장씩, 기도와 응답까지 한곳에", 34, 800, INK) + \
    text(60, 312, "66권 통독표 · 중보기도와 응답 기록 · 진도 통계 · 읽기 목표", 22, 600, SUB, "-0.01em") + \
    text(60, 346, "카카오톡 공유 · JSON 백업 · 다크 모드 · 100% 오프라인 · 무료", 22, 600, SUB, "-0.01em") + \
    chip(60, 388, 152, 48, "66권 1,189장", 19) + chip(222, 388, 128, 48, "원터치 체크", 19) + \
    chip(360, 388, 112, 48, "중보기도", 19) + chip(482, 388, 112, 48, "응답 기록", 19) + \
    chip(604, 388, 112, 48, "진도 통계", 19) + chip(726, 388, 112, 48, "다크 모드", 19) + \
    text(60, 566, "무료 · 광고 없음 · 회원가입 없음 · 기록은 내 폰에만", 20, 700, SUB, "-0.01em") + \
    phone("phone-2-today-light.png", 862, 62, 281, 506)

# ── 스토어 피처 그래픽 1024×578 ───────────────────────────────────────────
FEATURE = DEFS + """
<rect width="1024" height="578" fill="url(#bg)"/>
<rect width="1024" height="578" fill="url(#dots)"/>
<rect width="1024" height="578" fill="url(#g1)"/>
<rect width="1024" height="578" fill="url(#g2)"/>
""" + badge(52, 42, "만년형 성경일독 · 기도수첩") + icon(52, 110, 72, 18) + \
    text(140, 166, "통독·기도 다이어리", 52, 800) + \
    text(52, 246, "66권 1,189장을 한 장씩, 기도와 응답까지", 27, 700, INK) + \
    text(52, 300, "66권 통독표 · 중보기도와 응답 기록 · 진도 통계 · 읽기 목표", 20, 600, SUB, "-0.01em") + \
    text(52, 334, "카카오톡 공유 · JSON 백업 · 다크 모드 · 100% 오프라인 · 무료", 20, 600, SUB, "-0.01em") + \
    chip(52, 384, 138, 46, "66권 1,189장", 18) + chip(200, 384, 116, 46, "원터치 체크", 18) + \
    chip(326, 384, 100, 46, "중보기도", 18) + chip(436, 384, 100, 46, "응답 기록", 18) + \
    chip(546, 384, 100, 46, "진도 통계", 18) + chip(656, 384, 100, 46, "다크 모드", 18) + \
    phone("phone-2-today-light.png", 796, 100, 200, 356)

# ── 카드뉴스 ① 66권 통독표 ────────────────────────────────────────────────
CARD1 = DEFS + """
<rect width="1080" height="1080" fill="url(#bg)"/>
<rect width="1080" height="1080" fill="url(#dots)"/>
<rect width="1080" height="1080" fill="url(#g1)"/>
""" + badge(72, 68, "1 / 3") + \
    text(72, 202, "66권 1,189장, 한 장씩 체크", 56, 800) + \
    text(72, 278, "책을 누르면 장 번호 그리드", 52, 800, BLUE) + \
    text(74, 342, "구약 929장 · 신약 260장. 책별 진도가 보이고, 장 번호를 누르면 바로 읽음으로 기록돼요.", 24, 600, SUB, "-0.01em") + \
    phone("phone-3-plan-light.png", 58, 404, 330, 590) + \
    phone("phone-4-book-sheet-light.png", 418, 434, 300, 536) + \
    card_box(752, 426, 268, 156, "66권 통독표", ["구약 39권 929장", "신약 27권 260장"]) + \
    card_box(752, 598, 268, 156, "원터치 체크", ["장 번호를 누르면 읽음", "다시 누르면 해제"]) + \
    card_box(752, 770, 268, 156, "만년형 회독", ["1독·2독·3독 이어서", "지난 회독은 그대로"]) + \
    text(72, 1040, "통독·기도 다이어리 · 66권 1,189장 통독표", 24, 700, SUB, "-0.01em")

# ── 카드뉴스 ② 중보기도 · 응답 기록 ──────────────────────────────────────
CARD2 = DEFS + """
<rect width="1080" height="1080" fill="url(#bg)"/>
<rect width="1080" height="1080" fill="url(#dots)"/>
<rect width="1080" height="1080" fill="url(#g2)"/>
""" + badge(72, 68, "2 / 3") + \
    text(72, 202, "중보기도와 응답을", 58, 800) + \
    text(72, 278, "한곳에 적어 두는 기도수첩", 52, 800, BLUE) + \
    text(74, 342, "대상·분류·기도 메모를 적고, 응답되면 응답일과 감사 메모를 타임라인으로 남겨요.", 24, 600, SUB, "-0.01em") + \
    phone("phone-5-prayers-light.png", 58, 404, 330, 590) + \
    phone("phone-7-answered-timeline-light.png", 418, 434, 300, 536) + \
    card_box(752, 426, 268, 156, "분류와 상태", ["가족·교회·이웃·선교", "기도중·응답됨·보류"]) + \
    card_box(752, 598, 268, 156, "응답 기록", ["응답일·감사 메모", "응답만 모아 타임라인"]) + \
    card_box(752, 770, 268, 156, "카톡으로 공유", ["기도 제목·응답 기록", "단톡방에 바로 전달"]) + \
    text(72, 1040, "통독·기도 다이어리 · 중보기도와 응답 기록", 24, 700, SUB, "-0.01em")

# ── 카드뉴스 ③ 진도 통계 · 읽기 목표 ─────────────────────────────────────
CARD3 = DEFS + """
<rect width="1080" height="1080" fill="url(#bg)"/>
<rect width="1080" height="1080" fill="url(#dots)"/>
<rect width="1080" height="1080" fill="url(#g1)"/>
""" + badge(72, 68, "3 / 3") + \
    text(72, 202, "진도가 보이니 매일 이어가요", 56, 800) + \
    text(72, 278, "하루 3장·4장, 완독 예정일까지", 52, 800, BLUE) + \
    text(74, 342, "전체·구약·신약 진도, 최근 7일과 월별 읽은 장, 연속 통독일, 기도 응답률을 한눈에.", 24, 600, SUB, "-0.01em") + \
    phone("phone-8-stats-light.png", 58, 404, 330, 590) + \
    phone("phone-11-today-dark.png", 418, 434, 300, 536) + \
    card_box(752, 426, 268, 156, "진도 통계", ["전체·구약·신약 막대", "최근 7일·월별 읽은 장"]) + \
    card_box(752, 598, 268, 156, "연속 통독일", ["오늘 이어 읽기", "오늘 읽을 말씀 4장"]) + \
    card_box(752, 770, 268, 156, "백업·다크 모드", ["JSON 내보내기·불러오기", "라이트·다크·기기 설정"]) + \
    text(72, 1040, "통독·기도 다이어리 · v1.0.0 · 교회 다이어리 패밀리 5호", 24, 700, SUB, "-0.01em")


def render(page, svg_inner, w, h, path):
    html = ('<!DOCTYPE html><html><head><meta charset="utf-8"><style>'
            'html,body{margin:0;padding:0;width:%dpx;height:%dpx;overflow:hidden;background:#f5f2ea}'
            'svg{display:block}</style></head><body>'
            '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">%s</svg>'
            '</body></html>') % (w, h, w, h, w, h, svg_inner)
    page.set_viewport_size({"width": w, "height": h})
    page.set_content(html, wait_until="load")
    page.wait_for_timeout(300)
    page.screenshot(path=path)
    print("  %s (%dx%d)" % (os.path.basename(path), w, h))


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        render(page, BANNER, 1200, 630, os.path.join(OUT, "promo_banner.png"))
        render(page, BANNER_1080, 1080, 1080, os.path.join(OUT, "banner_bible_journal_1080.png"))
        render(page, FEATURE, 1024, 578, os.path.join(GFX, "feature-graphic.png"))
        render(page, CARD1, 1080, 1080, os.path.join(OUT, "promo_card_01.png"))
        render(page, CARD2, 1080, 1080, os.path.join(OUT, "promo_card_02.png"))
        render(page, CARD3, 1080, 1080, os.path.join(OUT, "promo_card_03.png"))
        browser.close()
    shutil.copyfile(os.path.join(APP, "icons", "icon-512.png"), os.path.join(OUT, "icon-512-square.png"))
    print("완료")


if __name__ == "__main__":
    main()
