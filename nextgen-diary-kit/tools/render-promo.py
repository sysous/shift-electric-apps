#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""다음세대 다이어리 — 홍보 이미지(배너·카드뉴스·피처그래픽) 렌더러.

실제 앱 스크린샷(screenshots/phone-*.png, 780×1688)을 그대로 넣어 만듭니다.
실행: LD_LIBRARY_PATH=/workspace/work/syslibs/usr/lib/x86_64-linux-gnu \
        python3 apps/nextgen-diary-kit/tools/render-promo.py
산출:
  nextgen-diary-kit/promo/promo_banner.png          (1200×630)
  nextgen-diary-kit/promo/banner_nextgen_1080.png   (1080×1080)  ← 뮤즈 전달용 대표 배너
  nextgen-diary-kit/promo/promo_card_01~03.png      (1080×1080)
  nextgen-diary-kit/promo/icon-512-square.png
  nextgen-diary-kit/graphics/feature-graphic.png    (1024×578)
"""
import base64
import os
import shutil

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
ROOT = os.path.dirname(KIT)
APP = os.path.join(ROOT, "nextgen-diary")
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
    <stop offset="0" stop-color="#fdfbf6"/>
    <stop offset="0.55" stop-color="#f7f1e4"/>
    <stop offset="1" stop-color="#eee4cf"/>
  </linearGradient>
  <radialGradient id="g1" cx="0.92" cy="0.04" r="0.62">
    <stop offset="0" stop-color="#e2a23f" stop-opacity="0.34"/>
    <stop offset="1" stop-color="#e2a23f" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="g2" cx="0.02" cy="1.0" r="0.66">
    <stop offset="0" stop-color="#3aa384" stop-opacity="0.26"/>
    <stop offset="1" stop-color="#3aa384" stop-opacity="0"/>
  </radialGradient>
  <filter id="phone" x="-25%" y="-20%" width="150%" height="150%">
    <feDropShadow dx="0" dy="22" stdDeviation="26" flood-color="#173a30" flood-opacity="0.34"/>
  </filter>
  <filter id="soft" x="-30%" y="-30%" width="160%" height="160%">
    <feDropShadow dx="0" dy="10" stdDeviation="18" flood-color="#173a30" flood-opacity="0.16"/>
  </filter>
  <pattern id="dots" width="34" height="34" patternUnits="userSpaceOnUse">
    <circle cx="2" cy="2" r="1.6" fill="#23745d" fill-opacity="0.07"/>
  </pattern>
</defs>
"""

INK = "#16302a"
SUB = "#41564f"
GREEN = "#23745d"
AMBER = "#9a5c0c"


def phone(shot_key, x, y, w, h, radius=34, frame="#ffffff"):
    return ('<g filter="url(#phone)">'
            '<rect x="%d" y="%d" width="%d" height="%d" rx="%d" fill="%s"/>'
            '<clipPath id="c%d_%d"><rect x="%d" y="%d" width="%d" height="%d" rx="%d"/></clipPath>'
            '<image x="%d" y="%d" width="%d" height="%d" preserveAspectRatio="xMidYMin slice" '
            'clip-path="url(#c%d_%d)" href="%s"/>'
            '<rect x="%d" y="%d" width="%d" height="%d" rx="%d" fill="none" stroke="#23745d" stroke-opacity="0.16" stroke-width="2"/>'
            '</g>') % (x, y, w, h, radius, frame, x, y, x + 6, y + 7, w - 12, h - 16, max(6, radius - 8),
                       x + 6, y + 7, w - 12, h - 16, x, y, SHOT[shot_key], x, y, w, h, radius)


def text(x, y, s, size, weight=800, fill=INK, ls="-0.03em", anchor="start", opacity=1.0):
    return ('<text x="%d" y="%d" font-family="%s" font-size="%d" font-weight="%d" fill="%s" '
            'letter-spacing="%s" text-anchor="%s" opacity="%s">%s</text>') % (
        x, y, SANS, size, weight, fill, ls, anchor, opacity, s)


def chip(x, y, w, h, s, size=22, color=GREEN):
    return ('<rect x="%d" y="%d" width="%d" height="%d" rx="%d" fill="#ffffff" fill-opacity=".85" '
            'stroke="#23745d" stroke-opacity=".22" stroke-width="2"/>%s') % (
        x, y, w, h, h // 2, text(x + w // 2, y + h // 2 + size * 0.35, s, size, 700, color, "-0.01em", anchor="middle"))


def badge(x, y, s):
    return ('<rect x="%d" y="%d" width="%d" height="50" rx="25" fill="#23745d"/>%s') % (
        x, y, 46 + len(s) * 22, text(x + 23, y + 34, s, 22, 800, "#fffdf6", "-0.01em"))


def icon(x, y, s, rx=24):
    return ('<clipPath id="ic%d_%d"><rect x="%d" y="%d" width="%d" height="%d" rx="%d"/></clipPath>'
            '<image x="%d" y="%d" width="%d" height="%d" clip-path="url(#ic%d_%d)" href="%s"/>') % (
        x, y, x, y, s, s, rx, x, y, s, s, x, y, ICON)


def card_box(x, y, w, h, title, lines, title_color=GREEN):
    s = '<g filter="url(#soft)"><rect x="%d" y="%d" width="%d" height="%d" rx="24" fill="#ffffff" fill-opacity=".92"/></g>' % (x, y, w, h)
    s += '<rect x="%d" y="%d" width="%d" height="%d" rx="24" fill="none" stroke="#23745d" stroke-opacity=".14" stroke-width="2"/>' % (x, y, w, h)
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
""" + badge(60, 52, "주일학교 교사 앱") + icon(60, 118, 84, 22) + \
    text(162, 178, "다음세대 다이어리", 58, 800) + \
    text(60, 286, "출석·공과·기도제목·행사 준비를", 46, 800) + \
    text(60, 350, "한곳에 모은 주일학교 교사 수첩", 46, 800, GREEN) + \
    text(62, 408, "반·학생 출석 체크 · 공과 메모 · 학생 기도제목 · 수련회 체크리스트", 25, 600, SUB, "-0.01em") + \
    text(62, 444, "카카오톡 공유 · JSON 백업 · 다크 모드 · 100% 오프라인", 25, 600, SUB, "-0.01em") + \
    chip(62, 474, 128, 50, "출석 체크", 20) + chip(200, 474, 112, 50, "공과 메모", 20) + \
    chip(322, 474, 128, 50, "학생 기도", 20) + chip(460, 474, 112, 50, "행사 체크", 20) + \
    chip(582, 474, 112, 50, "카톡 공유", 20) + chip(704, 474, 120, 50, "다크 모드", 20) + \
    phone("phone-4-today-light.png", 60, 548, 288, 480) + \
    phone("phone-5-attendance-light.png", 396, 574, 288, 454) + \
    phone("phone-14-event-detail-light.png", 732, 574, 288, 454) + \
    text(60, 1066, "무료 · 광고 없음 · 회원가입 없음 · 기록은 내 폰에만", 21, 700, SUB, "-0.01em") + \
    text(1020, 1066, "웹앱 + 안드로이드 APK", 21, 700, GREEN, "-0.01em", anchor="end")

# ── 배너 1200×630 ─────────────────────────────────────────────────────────
BANNER = DEFS + """
<rect width="1200" height="630" fill="url(#bg)"/>
<rect width="1200" height="630" fill="url(#dots)"/>
<rect width="1200" height="630" fill="url(#g1)"/>
<rect width="1200" height="630" fill="url(#g2)"/>
""" + badge(60, 48, "주일학교 교사 앱") + icon(60, 118, 76, 20) + \
    text(152, 178, "다음세대 다이어리", 56, 800) + \
    text(60, 262, "출석·공과·기도제목·행사 준비를 한곳에", 34, 800, INK) + \
    text(60, 312, "반·학생 출석 체크 · 공과 메모 · 학생 기도제목 · 수련회 체크리스트", 22, 600, SUB, "-0.01em") + \
    text(60, 346, "카카오톡 공유 · JSON 백업 · 다크 모드 · 100% 오프라인 · 무료", 22, 600, SUB, "-0.01em") + \
    chip(60, 388, 128, 48, "출석 체크", 19) + chip(198, 388, 112, 48, "공과 메모", 19) + \
    chip(320, 388, 128, 48, "학생 기도", 19) + chip(458, 388, 112, 48, "행사 체크", 19) + \
    chip(580, 388, 112, 48, "카톡 공유", 19) + chip(702, 388, 120, 48, "다크 모드", 19) + \
    text(60, 566, "무료 · 광고 없음 · 회원가입 없음 · 기록은 내 폰에만", 20, 700, SUB, "-0.01em") + \
    phone("phone-4-today-light.png", 862, 62, 281, 506)

# ── 스토어 피처 그래픽 1024×578 ───────────────────────────────────────────
FEATURE = DEFS + """
<rect width="1024" height="578" fill="url(#bg)"/>
<rect width="1024" height="578" fill="url(#dots)"/>
<rect width="1024" height="578" fill="url(#g1)"/>
<rect width="1024" height="578" fill="url(#g2)"/>
""" + badge(52, 42, "주일학교 교사 앱") + icon(52, 110, 72, 18) + \
    text(140, 166, "다음세대 다이어리", 52, 800) + \
    text(52, 246, "출석·공과·기도제목·행사 준비를 한곳에", 27, 700, INK) + \
    text(52, 300, "반·학생 출석 체크 · 공과 메모 · 학생 기도제목 · 수련회 체크리스트", 20, 600, SUB, "-0.01em") + \
    text(52, 334, "카카오톡 공유 · JSON 백업 · 다크 모드 · 100% 오프라인 · 무료", 20, 600, SUB, "-0.01em") + \
    chip(52, 384, 116, 46, "출석 체크", 18) + chip(178, 384, 100, 46, "공과 메모", 18) + \
    chip(288, 384, 116, 46, "학생 기도", 18) + chip(414, 384, 100, 46, "행사 체크", 18) + \
    chip(524, 384, 100, 46, "카톡 공유", 18) + chip(634, 384, 108, 46, "다크 모드", 18) + \
    phone("phone-4-today-light.png", 796, 100, 200, 356)

# ── 카드뉴스 ① 출석 체크 ──────────────────────────────────────────────────
CARD1 = DEFS + """
<rect width="1080" height="1080" fill="url(#bg)"/>
<rect width="1080" height="1080" fill="url(#dots)"/>
<rect width="1080" height="1080" fill="url(#g1)"/>
""" + badge(72, 68, "1 / 3") + \
    text(72, 202, "오늘 출석, 원터치로 끝", 58, 800) + \
    text(72, 278, "결석 연락 메모까지 한 번에", 52, 800, GREEN) + \
    text(74, 342, "학생 이름 옆 출석·결석·지각. 누르면 바로 저장되고, 결석이면 연락 메모 칸이 열려요.", 24, 600, SUB, "-0.01em") + \
    phone("phone-5-attendance-light.png", 58, 404, 330, 590) + \
    phone("phone-6-attendance-note-light.png", 418, 434, 300, 536) + \
    card_box(752, 426, 268, 156, "출석·결석·지각", ["한 번 누르면 저장", "다시 누르면 체크 해제"]) + \
    card_box(752, 598, 268, 156, "월 출석률", ["(출석+지각) ÷ 전체", "체크 전 학생은 제외"]) + \
    card_box(752, 770, 268, 156, "결석 연락", ["문자 보냄·여행 메모", "결석 명단 공유"]) + \
    text(72, 1040, "다음세대 다이어리 · 반·학생 출석 체크", 24, 700, SUB, "-0.01em")

# ── 카드뉴스 ② 공과 메모 ──────────────────────────────────────────────────
CARD2 = DEFS + """
<rect width="1080" height="1080" fill="url(#bg)"/>
<rect width="1080" height="1080" fill="url(#dots)"/>
<rect width="1080" height="1080" fill="url(#g2)"/>
""" + badge(72, 68, "2 / 3") + \
    text(72, 202, "공과 준비, 예배 전 5분", 58, 800) + \
    text(72, 278, "본문·핵심 포인트·질문·준비물", 52, 800, GREEN) + \
    text(74, 342, "장·절 참조와 핵심 포인트, 적용 질문, 준비물, 메모를 날짜·반별로 정리해요.", 24, 600, SUB, "-0.01em") + \
    phone("phone-8-lessons-light.png", 58, 404, 330, 590) + \
    phone("phone-9-lesson-form-light.png", 418, 434, 300, 536) + \
    card_box(752, 426, 268, 156, "공과 메모", ["날짜·반·제목·본문", "핵심 포인트·적용 질문"]) + \
    card_box(752, 598, 268, 156, "준비물·메모", ["준비물과 예배 후 메모", "반별로 모아 보기"]) + \
    card_box(752, 770, 268, 156, "카톡으로 공유", ["공과 전체를 글로 정리", "단톡방에 바로 전달"]) + \
    text(72, 1040, "다음세대 다이어리 · 공과 메모", 24, 700, SUB, "-0.01em")

# ── 카드뉴스 ③ 기도제목 · 행사 체크리스트 ─────────────────────────────────
CARD3 = DEFS + """
<rect width="1080" height="1080" fill="url(#bg)"/>
<rect width="1080" height="1080" fill="url(#dots)"/>
<rect width="1080" height="1080" fill="url(#g1)"/>
""" + badge(72, 68, "3 / 3") + \
    text(72, 202, "기도제목과 행사 준비까지", 58, 800) + \
    text(72, 278, "응답의 순간을 기록해요", 52, 800, GREEN) + \
    text(74, 342, "학생별 기도제목과 응답 표시·메모, 수련회 준비물·역할·진행을 체크리스트로.", 24, 600, SUB, "-0.01em") + \
    phone("phone-10-prayers-light.png", 58, 404, 330, 590) + \
    phone("phone-14-event-detail-light.png", 418, 434, 300, 536) + \
    card_box(752, 426, 268, 156, "학생 기도제목", ["기도 중·응답 필터", "응답일 자동 기록·메모"]) + \
    card_box(752, 598, 268, 156, "행사 체크리스트", ["준비물·역할·진행", "진행률 막대로 한눈에"]) + \
    card_box(752, 770, 268, 156, "백업·다크 모드", ["JSON 내보내기·불러오기", "라이트·다크·기기 설정"]) + \
    text(72, 1040, "다음세대 다이어리 · v1.0.0 · 교회 다이어리 패밀리 4호", 24, 700, SUB, "-0.01em")


def render(page, svg_inner, w, h, path):
    html = ('<!DOCTYPE html><html><head><meta charset="utf-8"><style>'
            'html,body{margin:0;padding:0;width:%dpx;height:%dpx;overflow:hidden;background:#f7f1e4}'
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
        render(page, BANNER_1080, 1080, 1080, os.path.join(OUT, "banner_nextgen_1080.png"))
        render(page, FEATURE, 1024, 578, os.path.join(GFX, "feature-graphic.png"))
        render(page, CARD1, 1080, 1080, os.path.join(OUT, "promo_card_01.png"))
        render(page, CARD2, 1080, 1080, os.path.join(OUT, "promo_card_02.png"))
        render(page, CARD3, 1080, 1080, os.path.join(OUT, "promo_card_03.png"))
        browser.close()
    shutil.copyfile(os.path.join(APP, "icons", "icon-512.png"), os.path.join(OUT, "icon-512-square.png"))
    print("완료")


if __name__ == "__main__":
    main()
