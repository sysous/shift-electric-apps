#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""사역 다이어리 — 홍보 이미지(배너·카드뉴스) · 스토어 그래픽 렌더러.

실제 앱 스크린샷(screenshots/phone-*.png, 720×1280)을 그대로 넣어 만듭니다.
실행: LD_LIBRARY_PATH=/workspace/work/syslibs/usr/lib/x86_64-linux-gnu \
        python3 pastor-ministry-kit/tools/render-promo.py
산출:
  pastor-ministry-kit/promo/promo_banner.png     (1200×630)
  pastor-ministry-kit/promo/promo_card_01~03.png (1080×1080)
  pastor-ministry-kit/promo/icon-512-square.png
  pastor-ministry-kit/graphics/feature-graphic.png (1024×578)
"""
import base64
import os
import shutil

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
ROOT = os.path.dirname(KIT)
APP = os.path.join(ROOT, "pastor-ministry")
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
    text(158, 188, "사역 다이어리", 60, 700, font=SERIF) + \
    text(64, 270, "심방·양육부터 셀 모임, 연간 사역까지", 33, 700, "#d9c9a2", "-0.02em") + \
    text(64, 316, "교역자·리더의 한 주를 한곳에", 33, 700, "#d9c9a2", "-0.02em") + \
    text(64, 378, "심방 기록·후속 케어 · 양육 진도 · 셀·순모임 출석과 나눔", 23, 600, "#b9c6d8", "-0.01em") + \
    text(64, 412, "2027 교회력·연간 사역 · 중보기도·할 일 · 홈 화면 위젯 2종 · 카카오톡 공유", 23, 600, "#b9c6d8", "-0.01em") + \
    chip(64, 452, 134, 52, "심방·양육", 21) + \
    chip(206, 452, 144, 52, "셀·순모임", 21) + \
    chip(358, 452, 146, 52, "연간 사역", 21) + \
    chip(512, 452, 154, 52, "기도·할 일", 21) + \
    chip(674, 452, 132, 52, "패밀리 2호", 21) + \
    text(64, 574, "무료 · 광고 없음 · 회원가입 없음 · 기록은 내 폰에만", 22, 700, "#8fa2ba", "-0.01em") + \
    phone("phone-1-today-light.png", 862, 56, 281, 500)

# ── 스토어 피처 그래픽 1024×578 ───────────────────────────────────────────
FEATURE = DEFS + """
<rect width="1024" height="578" fill="url(#bg)"/>
<rect width="1024" height="578" fill="url(#lines)"/>
<rect width="1024" height="578" fill="url(#g1)"/>
<rect width="1024" height="578" fill="url(#g2)"/>
""" + badge(52, 44, "교역자·리더 사역 앱") + icon(52, 114, 72, 18) + \
    text(140, 170, "사역 다이어리", 52, 700, font=SERIF) + \
    text(52, 250, "심방·양육 · 셀·순모임 · 연간 사역 · 중보기도 · 할 일", 26, 700, "#d9c9a2", "-0.02em") + \
    text(52, 308, "2027 교회력·공휴일 · 홈 화면 위젯 2종 · 카카오톡 공유", 21, 600, "#b9c6d8", "-0.01em") + \
    text(52, 342, "100% 오프라인 · 광고 없음 · 개인정보 수집 없음", 21, 600, "#b9c6d8", "-0.01em") + \
    chip(52, 390, 124, 48, "심방 기록", 19) + chip(186, 390, 132, 48, "양육 진도", 19) + \
    chip(328, 390, 146, 48, "셀·순모임", 19) + chip(484, 390, 146, 48, "연간 사역", 19) + \
    chip(640, 390, 118, 48, "중보기도", 19) + \
    phone("phone-5-cell-light.png", 796, 100, 200, 356)

# ── 카드뉴스 ① 심방·후속 케어·양육 ───────────────────────────────────────
CARD1 = DEFS + """
<rect width="1080" height="1080" fill="url(#bg)"/>
<rect width="1080" height="1080" fill="url(#lines)"/>
<rect width="1080" height="1080" fill="url(#g1)"/>
""" + badge(72, 68, "1 / 3") + \
    text(72, 202, "심방 기록에", 60, 700, font=SERIF) + \
    text(72, 280, "후속 케어까지", 66, 700, "#e9c87d", font=SERIF) + \
    text(74, 346, "대상·유형·본문·권면·기도제목, 그리고 후속 방문일 D-day. 양육 진도는 단계별 체크.", 24, 600, "#c4d0e0", "-0.01em") + \
    phone("phone-1-today-light.png", 58, 408, 330, 587) + \
    phone("phone-2-visit-list-light.png", 418, 438, 300, 533) + \
    card_box(752, 432, 268, 156, "오늘의 사역", ["다가오는 심방 D-day"]) + \
    card_box(752, 602, 268, 156, "심방 기록", ["병원·가정·새가족·전화·상담", "검색 · 유형 필터"], "#f7f1e2") + \
    card_box(752, 772, 268, 156, "양육 진도", ["새가족 양육·제자훈련", "단계 체크 · 수료"], "#f7f1e2") + \
    text(72, 1036, "사역 다이어리 · 심방 · 양육", 24, 700, "#8fa2ba", "-0.01em")

# ── 카드뉴스 ② 셀·순모임 출석·나눔·기도제목 공유 ──────────────────────────
CARD2 = DEFS + """
<rect width="1080" height="1080" fill="url(#bg)"/>
<rect width="1080" height="1080" fill="url(#lines)"/>
<rect width="1080" height="1080" fill="url(#g2)"/>
""" + badge(72, 68, "2 / 3") + \
    text(72, 202, "셀 모임 출석과 나눔,", 58, 700, font=SERIF) + \
    text(72, 280, "카카오톡으로 한 번에", 60, 700, "#e9c87d", font=SERIF) + \
    text(74, 346, "한 줄에 한 사람 출석 체크, 결석자 메모, 나눔·기도제목을 깔끔한 텍스트로 공유.", 24, 600, "#c4d0e0", "-0.01em") + \
    phone("phone-5-cell-light.png", 58, 408, 330, 587) + \
    phone("phone-7-meeting-list-light.png", 418, 438, 300, 533) + \
    card_box(752, 432, 268, 156, "그룹·구성원", ["목장·셀·순모임", "리더·모임 시간"]) + \
    card_box(752, 602, 268, 156, "출석 현황", ["최근 4모임 출석률", "연속 결석 관심 표시"], "#f7f1e2") + \
    card_box(752, 772, 268, 156, "모임 나눔 공유", ["출석·결석 메모·나눔·기도", "지난 기도제목 불러오기"], "#f7f1e2") + \
    text(72, 1036, "사역 다이어리 · 셀·순모임", 24, 700, "#8fa2ba", "-0.01em")

# ── 카드뉴스 ③ 2027 교회력·연간 사역·기도·할 일·위젯 ──────────────────────
CARD3 = DEFS + """
<rect width="1080" height="1080" fill="url(#bg)"/>
<rect width="1080" height="1080" fill="url(#lines)"/>
<rect width="1080" height="1080" fill="url(#g1)"/>
""" + badge(72, 68, "3 / 3") + \
    text(72, 202, "2027 교회력과", 60, 700, font=SERIF) + \
    text(72, 280, "한 해 사역을 한눈에", 62, 700, "#e9c87d", font=SERIF) + \
    text(74, 346, "공휴일 24일·교회 절기 24개·주일 교회력 52주. 교회·부서 일정과 중보기도·할 일까지.", 24, 600, "#c4d0e0", "-0.01em") + \
    phone("phone-8-year-calendar-light.png", 58, 408, 330, 587) + \
    phone("phone-10-prayer-light.png", 418, 438, 300, 533) + \
    card_box(752, 432, 268, 156, "연간 사역", ["교회·부서 일정 등록", "구분 필터 · D-day"], "#f7f1e2") + \
    card_box(752, 602, 268, 156, "중보기도·할 일", ["응답 체크 · 응답일 자동", "설교준비·심방·행정·양육·부서"]) + \
    card_box(752, 772, 268, 156, "위젯 2종·공유", ["홈 화면 위젯 4×2·4×1", "카카오톡 시스템 공유"], "#f7f1e2") + \
    text(72, 1036, "사역 다이어리 · v1.0.0 · 교회 다이어리 패밀리 2호", 24, 700, "#8fa2ba", "-0.01em")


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
        browser.close()
    shutil.copyfile(os.path.join(APP, "icons", "icon-512.png"), os.path.join(OUT, "icon-512-square.png"))
    print("완료")


if __name__ == "__main__":
    main()
