#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""교회 다이어리 — 홍보 이미지(배너·카드뉴스) · 스토어 그래픽 렌더러.

실제 앱 스크린샷(screenshots/phone-*.png, 720×1280)을 그대로 넣어 만듭니다.
실행: LD_LIBRARY_PATH=/workspace/work/syslibs/usr/lib/x86_64-linux-gnu \
        python3 church-diary-kit/tools/render-promo.py
산출:
  church-diary-kit/promo/promo_banner.png    (1200×630)
  church-diary-kit/promo/promo_card_01~03.png (1080×1080)
  church-diary-kit/promo/icon-512-square.png
  church-diary-kit/graphics/feature-graphic.png (1024×578)
"""
import base64
import os
import shutil

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
ROOT = os.path.dirname(KIT)
APP = os.path.join(ROOT, "church-diary")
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
    <stop offset="0" stop-color="#22436c"/>
    <stop offset="0.52" stop-color="#12233d"/>
    <stop offset="1" stop-color="#08121f"/>
  </linearGradient>
  <radialGradient id="g1" cx="0.06" cy="0.02" r="0.78">
    <stop offset="0" stop-color="#e0bb6e" stop-opacity="0.26"/>
    <stop offset="1" stop-color="#e0bb6e" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="g2" cx="0.96" cy="1.0" r="0.62">
    <stop offset="0" stop-color="#2b9a77" stop-opacity="0.26"/>
    <stop offset="1" stop-color="#2b9a77" stop-opacity="0"/>
  </radialGradient>
  <filter id="phone" x="-25%" y="-20%" width="150%" height="150%">
    <feDropShadow dx="0" dy="26" stdDeviation="30" flood-color="#000" flood-opacity="0.55"/>
  </filter>
  <pattern id="lines" width="100" height="100" patternUnits="userSpaceOnUse">
    <path d="M0 99.5H100" fill="none" stroke="#f7f1e2" stroke-opacity="0.04" stroke-width="1"/>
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


def text(x, y, s, size, weight=800, fill="#f7f1e2", ls="-0.03em", anchor="start", opacity=1.0, font=SANS):
    return ('<text x="%d" y="%d" font-family="%s" font-size="%d" font-weight="%d" fill="%s" '
            'letter-spacing="%s" text-anchor="%s" opacity="%s">%s</text>') % (
        x, y, font, size, weight, fill, ls, anchor, opacity, s)


def chip(x, y, w, h, s, size=22, op=0.09, color="#f1ead6"):
    return ('<rect x="%d" y="%d" width="%d" height="%d" rx="%d" fill="#FFFFFF" fill-opacity="%s"/>%s') % (
        x, y, w, h, h // 2, op, text(x + 22, y + h // 2 + size * 0.35, s, size, 700, color, "-0.01em"))


def badge(x, y, s, color="#e9c87d", bg="#3c3318"):
    return ('<rect x="%d" y="%d" width="%d" height="50" rx="25" fill="%s"/>%s' % (
        x, y, 46 + len(s) * 21, bg, text(x + 23, y + 34, s, 22, 800, color, "-0.01em")))


def icon(x, y, s, rx=24):
    return ('<clipPath id="ic%d_%d"><rect x="%d" y="%d" width="%d" height="%d" rx="%d"/></clipPath>'
            '<image x="%d" y="%d" width="%d" height="%d" clip-path="url(#ic%d_%d)" href="%s"/>') % (
        x, y, x, y, s, s, rx, x, y, s, s, x, y, ICON)


def card_box(x, y, w, h, title, lines, title_color="#e9c87d"):
    s = '<rect x="%d" y="%d" width="%d" height="%d" rx="24" fill="#FFFFFF" fill-opacity="0.07"/>' % (x, y, w, h)
    s += text(x + 26, y + 58, title, 30, 800, title_color, font=SERIF)
    for i, ln in enumerate(lines):
        s += text(x + 26, y + 98 + i * 32, ln, 21, 600, "#c4d0e0", "-0.01em")
    return s


# ── 대표 배너 1200×630 ────────────────────────────────────────────────────
BANNER = DEFS + """
<rect width="1200" height="630" fill="url(#bg)"/>
<rect width="1200" height="630" fill="url(#lines)"/>
<rect width="1200" height="630" fill="url(#g1)"/>
<rect width="1200" height="630" fill="url(#g2)"/>
""" + badge(64, 52, "2027 교회력 · 100% 오프라인") + icon(64, 126, 78, 20) + \
    text(158, 188, "교회 다이어리", 60, 700, font=SERIF) + \
    text(64, 270, "설교 노트부터 QT·감사·기도,", 33, 700, "#d9c9a2", "-0.02em") + \
    text(64, 316, "할 일 To-Do·성경 통독까지", 33, 700, "#d9c9a2", "-0.02em") + \
    text(64, 378, "2027 절기·공휴일 달력 · 주일 설교 노트 · QT·감사·기도제목", 23, 600, "#b9c6d8", "-0.01em") + \
    text(64, 412, "할 일 To-Do · 홈 화면 위젯 2종 · 카카오톡 공유 · 1,189장 통독표", 23, 600, "#b9c6d8", "-0.01em") + \
    chip(64, 452, 134, 52, "설교 노트", 21) + \
    chip(206, 452, 144, 52, "QT·기도", 21) + \
    chip(358, 452, 156, 52, "할 일 To-Do", 21) + \
    chip(522, 452, 164, 52, "일독 1,189장", 21) + \
    chip(694, 452, 124, 52, "2027 달력", 21) + \
    text(64, 574, "무료 · 광고 없음 · 회원가입 없음 · 기록은 내 폰에만", 22, 700, "#8fa2ba", "-0.01em") + \
    phone("phone-1-today-light.png", 862, 56, 281, 500)

# ── 스토어 피처 그래픽 1024×578 ───────────────────────────────────────────
FEATURE = DEFS + """
<rect width="1024" height="578" fill="url(#bg)"/>
<rect width="1024" height="578" fill="url(#lines)"/>
<rect width="1024" height="578" fill="url(#g1)"/>
<rect width="1024" height="578" fill="url(#g2)"/>
""" + badge(52, 44, "매일 쓰는 교회 다이어리") + icon(52, 114, 72, 18) + \
    text(140, 170, "교회 다이어리", 52, 700, font=SERIF) + \
    text(52, 250, "설교 노트 · QT·감사·기도 · 할 일 To-Do · 성경 통독", 26, 700, "#d9c9a2", "-0.02em") + \
    text(52, 308, "2027 절기·공휴일 달력 · 홈 화면 위젯 2종 · 카카오톡 공유", 21, 600, "#b9c6d8", "-0.01em") + \
    text(52, 342, "100% 오프라인 · 광고 없음 · 개인정보 수집 없음", 21, 600, "#b9c6d8", "-0.01em") + \
    chip(52, 390, 124, 48, "설교 노트", 19) + chip(186, 390, 132, 48, "QT·기도", 19) + \
    chip(328, 390, 156, 48, "할 일 To-Do", 19) + chip(494, 390, 164, 48, "일독 1,189장", 19) + \
    chip(668, 390, 110, 48, "2027 달력", 19) + \
    phone("phone-8-read-light.png", 796, 100, 200, 356)

# ── 카드뉴스 ① 주일 설교 노트 ─────────────────────────────────────────────
CARD1 = DEFS + """
<rect width="1080" height="1080" fill="url(#bg)"/>
<rect width="1080" height="1080" fill="url(#lines)"/>
<rect width="1080" height="1080" fill="url(#g1)"/>
""" + badge(72, 68, "1 / 4") + \
    text(72, 202, "주일 설교를", 60, 700, font=SERIF) + \
    text(72, 280, "세 줄로 남기다", 66, 700, "#e9c87d", font=SERIF) + \
    text(74, 346, "제목·본문·핵심 3줄·적용 한 걸음. 적는 즉시 자동 저장, 공유하기까지.", 24, 600, "#c4d0e0", "-0.01em") + \
    phone("phone-4-sermon-list-light.png", 58, 408, 330, 587) + \
    phone("phone-5-sermon-form-light.png", 418, 438, 300, 533) + \
    card_box(752, 432, 268, 156, "설교 노트", ["날짜·제목·본문·설교자"]) + \
    card_box(752, 602, 268, 156, "핵심 메시지 3줄", ["그리고 적용 한 걸음"], "#f7f1e2") + \
    card_box(752, 772, 268, 156, "실천 체크·공유하기", ["카카오톡으로 바로 전하기"], "#f7f1e2") + \
    text(72, 1036, "교회 다이어리 · 주일 설교 노트", 24, 700, "#8fa2ba", "-0.01em")

# ── 카드뉴스 ② QT·감사·기도 ───────────────────────────────────────────────
CARD2 = DEFS + """
<rect width="1080" height="1080" fill="url(#bg)"/>
<rect width="1080" height="1080" fill="url(#lines)"/>
<rect width="1080" height="1080" fill="url(#g2)"/>
""" + badge(72, 68, "2 / 4") + \
    text(72, 202, "QT·감사·기도를", 60, 700, font=SERIF) + \
    text(72, 280, "한곳에 담다", 66, 700, "#e9c87d", font=SERIF) + \
    text(74, 346, "오늘의 본문과 묵상, 감사 3가지, 기도제목과 응답의 날까지.", 25, 600, "#c4d0e0", "-0.01em") + \
    phone("phone-6-qt-light.png", 58, 408, 330, 587) + \
    phone("phone-7-qt-prayer-light.png", 418, 438, 300, 533) + \
    card_box(752, 432, 268, 156, "QT 노트", ["본문·묵상·감사 3가지"]) + \
    card_box(752, 602, 268, 156, "기도제목", ["기도 중·응답 필터", "기도제목 추가·삭제"], "#f7f1e2") + \
    card_box(752, 772, 268, 156, "응답 기록·공유하기", ["응답 체크와 응답일", "공유하기로 나누기"], "#f7f1e2") + \
    text(72, 1036, "교회 다이어리 · 말씀 QT · 감사 · 기도", 24, 700, "#8fa2ba", "-0.01em")

# ── 카드뉴스 ③ 2027 달력 + 일독 ──────────────────────────────────────────
CARD3 = DEFS + """
<rect width="1080" height="1080" fill="url(#bg)"/>
<rect width="1080" height="1080" fill="url(#lines)"/>
<rect width="1080" height="1080" fill="url(#g1)"/>
""" + badge(72, 68, "3 / 4") + \
    text(72, 202, "2027 교회 달력,", 62, 700, font=SERIF) + \
    text(72, 284, "할 일·1,189장 통독표까지", 58, 700, "#e9c87d", font=SERIF) + \
    text(74, 350, "공휴일 24일·교회 절기 24개·기록 배지. 할 일·통독까지 한눈에.", 24, 600, "#c4d0e0", "-0.01em") + \
    phone("phone-2-calendar-light.png", 58, 408, 330, 587) + \
    phone("phone-8-read-light.png", 418, 438, 300, 533) + \
    card_box(752, 432, 268, 156, "절기·공휴일", ["2027 공휴일 24일", "주요 교회 절기 24"], "#f7f1e2") + \
    card_box(752, 602, 268, 156, "할 일 To-Do", ["날짜·상시·카테고리", "오늘 화면·달력 연동"]) + \
    card_box(752, 772, 268, 156, "성경 일독", ["66권 1,189장 진행률", "오늘의 읽기 제안"], "#f7f1e2") + \
    text(72, 1036, "교회 다이어리 · v1.1.0 · 100% 오프라인", 24, 700, "#8fa2ba", "-0.01em")

# ── 카드뉴스 ④ 할 일 To-Do · 홈 화면 위젯 · 카카오톡 공유 ────────────────────
CARD4 = DEFS + """
<rect width="1080" height="1080" fill="url(#bg)"/>
<rect width="1080" height="1080" fill="url(#lines)"/>
<rect width="1080" height="1080" fill="url(#g2)"/>
""" + badge(72, 68, "4 / 4") + \
    text(72, 202, "할 일도 위젯도", 60, 700, font=SERIF) + \
    text(72, 280, "카카오톡 공유까지", 62, 700, "#e9c87d", font=SERIF) + \
    text(74, 346, "오늘 할 일은 홈 화면 위젯에서, 만든 기록은 공유하기로 카카오톡에.", 24, 600, "#c4d0e0", "-0.01em") + \
    phone("phone-12-todo-light.png", 58, 408, 330, 587) + \
    phone("phone-1-today-light.png", 418, 438, 300, 533) + \
    card_box(752, 432, 268, 156, "할 일 To-Do", ["사역·봉사·말씀·일상", "날짜·상시 · ★ 중요"]) + \
    card_box(752, 602, 268, 156, "홈 화면 위젯 2종", ["오늘·할 일 (4×2)", "말씀·일독 요약 (4×1)"], "#f7f1e2") + \
    card_box(752, 772, 268, 156, "공유하기", ["설교·QT·할 일·일독", "안드로이드 공유 시트"], "#f7f1e2") + \
    text(72, 1036, "교회 다이어리 · v1.1.0 · 100% 오프라인", 24, 700, "#8fa2ba", "-0.01em")


def render(page, svg_inner, w, h, path):
    html = ('<!DOCTYPE html><html><head><meta charset="utf-8"><style>'
            'html,body{margin:0;padding:0;width:%dpx;height:%dpx;overflow:hidden;background:#08121f}'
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
        render(page, FEATURE, 1024, 578, os.path.join(GFX, "feature-graphic.png"))
        render(page, CARD1, 1080, 1080, os.path.join(OUT, "promo_card_01.png"))
        render(page, CARD2, 1080, 1080, os.path.join(OUT, "promo_card_02.png"))
        render(page, CARD3, 1080, 1080, os.path.join(OUT, "promo_card_03.png"))
        render(page, CARD4, 1080, 1080, os.path.join(OUT, "promo_card_04.png"))
        browser.close()
    shutil.copyfile(os.path.join(APP, "icons", "icon-512.png"), os.path.join(OUT, "icon-512-square.png"))
    print("완료")


if __name__ == "__main__":
    main()
