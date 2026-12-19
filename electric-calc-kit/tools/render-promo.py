#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""현장 전기·안전 계산기 — 홍보 이미지(배너·카드뉴스) · 스토어 그래픽 렌더러.

실제 앱 스크린샷(screenshots/*.png)을 그대로 넣어 만듭니다.
실행: python3 electric-calc-kit/tools/render-promo.py
"""
import base64
import os
import shutil

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
ROOT = os.path.dirname(KIT)
APP = os.path.join(ROOT, "electric-calc")
SHOTS = os.path.join(KIT, "screenshots")
OUT = os.path.join(KIT, "promo")
GFX = os.path.join(KIT, "graphics")
FONT = "Pretendard, 'Noto Sans KR', 'Noto Sans CJK KR', sans-serif"
os.makedirs(OUT, exist_ok=True)
os.makedirs(GFX, exist_ok=True)


def b64(path):
    with open(path, "rb") as f:
        return "data:image/png;base64," + base64.b64encode(f.read()).decode()


SHOT = {n: b64(os.path.join(SHOTS, n)) for n in os.listdir(SHOTS) if n.endswith(".png")}
ICON = b64(os.path.join(APP, "icons", "icon-512.png"))

DEFS = """
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#040912"/>
    <stop offset="0.45" stop-color="#081426"/>
    <stop offset="1" stop-color="#10264E"/>
  </linearGradient>
  <radialGradient id="g1" cx="0.10" cy="0.04" r="0.8">
    <stop offset="0" stop-color="#5B8CFF" stop-opacity="0.32"/>
    <stop offset="1" stop-color="#5B8CFF" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="g2" cx="0.94" cy="0.98" r="0.55">
    <stop offset="0" stop-color="#F2B84B" stop-opacity="0.18"/>
    <stop offset="1" stop-color="#F2B84B" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="blue" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="#8FB2FF"/><stop offset="1" stop-color="#5B8CFF"/>
  </linearGradient>
  <filter id="phone" x="-25%" y="-20%" width="150%" height="150%">
    <feDropShadow dx="0" dy="26" stdDeviation="30" flood-color="#000" flood-opacity="0.55"/>
  </filter>
  <pattern id="grid" width="46" height="46" patternUnits="userSpaceOnUse">
    <path d="M46 0H0V46" fill="none" stroke="#7CA0FF" stroke-opacity="0.06" stroke-width="1"/>
  </pattern>
</defs>
"""


def phone(shot_key, x, y, w, h, radius=34, frame="#0D1524"):
    return ('<g filter="url(#phone)">'
            '<rect x="%d" y="%d" width="%d" height="%d" rx="%d" fill="%s"/>'
            '<clipPath id="c%d_%d"><rect x="%d" y="%d" width="%d" height="%d" rx="%d"/></clipPath>'
            '<image x="%d" y="%d" width="%d" height="%d" preserveAspectRatio="xMidYMid slice" '
            'clip-path="url(#c%d_%d)" href="%s"/>'
            '</g>') % (x, y, w, h, radius, frame, x, y, x + 8, y + 10, w - 16, h - 20, max(6, radius - 8),
                       x + 8, y + 10, w - 16, h - 20, x, y, SHOT[shot_key])


def text(x, y, s, size, weight=800, fill="#FFFFFF", ls="-0.03em", anchor="start", opacity=1.0):
    return ('<text x="%d" y="%d" font-family="%s" font-size="%d" font-weight="%d" fill="%s" '
            'letter-spacing="%s" text-anchor="%s" opacity="%s">%s</text>') % (
        x, y, FONT, size, weight, fill, ls, anchor, opacity, s)


def chip(x, y, w, h, s, size=26, op=0.09, color="#DCE7FF"):
    return ('<rect x="%d" y="%d" width="%d" height="%d" rx="%d" fill="#FFFFFF" fill-opacity="%s"/>%s') % (
        x, y, w, h, h // 2, op, text(x + 24, y + h // 2 + size * 0.35, s, size, 700, color, "-0.01em"))


def badge(x, y, s, color="#F2B84B", bg="#2A2213"):
    return ('<rect x="%d" y="%d" width="%d" height="52" rx="26" fill="%s"/>%s' % (
        x, y, 40 + len(s) * 17, bg, text(x + 22, y + 35, s, 24, 800, color, "-0.01em")))


def icon(x, y, s, rx=24):
    return ('<clipPath id="ic%d_%d"><rect x="%d" y="%d" width="%d" height="%d" rx="%d"/></clipPath>'
            '<image x="%d" y="%d" width="%d" height="%d" clip-path="url(#ic%d_%d)" href="%s"/>') % (
        x, y, x, y, s, s, rx, x, y, s, s, x, y, ICON)


# ── 대표 배너 1200×630 ────────────────────────────────────────────────────
BANNER = DEFS + """
<rect width="1200" height="630" fill="url(#bg)"/>
<rect width="1200" height="630" fill="url(#grid)"/>
<rect width="1200" height="630" fill="url(#g1)"/>
<rect width="1200" height="630" fill="url(#g2)"/>
""" + badge(64, 54, "KEC · IEC 기준") + icon(64, 128, 78, 20) + \
    text(158, 190, "현장 전기·안전 계산기", 62) + \
    text(64, 276, "전압강하부터 단락전류까지, 4가지 계산을 한 손에", 33, 700, "#9DB9FF", "-0.02em") + \
    text(64, 344, "KEC 232.3.9 전압강하 · IEC 60364-5-52 허용전류표 · MCB/MCCB/ELB 선정", 23, 600, "#92A6C9", "-0.01em") + \
    text(64, 380, "변압기 용량 · 역률 개선 콘덴서 · 접지저항(4전극법) · 3상 단락전류", 23, 600, "#92A6C9", "-0.01em") + \
    chip(64, 430, 150, 54, "전압강하", 23) + \
    chip(226, 430, 196, 54, "차단기·전선", 23) + \
    chip(434, 430, 176, 54, "변압기·역률", 23) + \
    chip(622, 430, 150, 54, "접지·단락", 23) + \
    text(64, 574, "무료 · 광고 없음 · 100% 오프라인 · 개인정보 수집 없음", 22, 700, "#6F82A3", "-0.01em") + \
    phone("phone-2-drop-result-light.png", 900, 52, 250, 526)

# ── 스토어 피처 그래픽 1024×578 ───────────────────────────────────────────
FEATURE = DEFS + """
<rect width="1024" height="578" fill="url(#bg)"/>
<rect width="1024" height="578" fill="url(#grid)"/>
<rect width="1024" height="578" fill="url(#g1)"/>
<rect width="1024" height="578" fill="url(#g2)"/>
""" + badge(52, 46, "KEC · IEC 기준", color="#9DB9FF", bg="#12264E") + icon(52, 118, 72, 18) + \
    text(140, 174, "현장 전기·안전 계산기", 54) + \
    text(52, 256, "전압강하 · 차단기·전선 · 변압기·역률 · 접지·단락", 30, 700, "#9DB9FF", "-0.02em") + \
    text(52, 316, "KEC 232.3.9 · IEC 60364-5-52 기준을 내장한 현장 계산기", 22, 600, "#92A6C9", "-0.01em") + \
    text(52, 350, "100% 오프라인 · 광고 없음 · 개인정보 수집 없음", 22, 600, "#92A6C9", "-0.01em") + \
    chip(52, 398, 150, 50, "전압강하", 21) + chip(212, 398, 190, 50, "차단기·전선", 21) + \
    chip(412, 398, 172, 50, "변압기·역률", 21) + chip(594, 398, 146, 50, "접지·단락", 21) + \
    phone("phone-9-drop-dark.png", 806, 40, 190, 498)

# ── 카드뉴스 ① 한 화면에 4가지 계산 ───────────────────────────────────────
CARD1 = DEFS + """
<rect width="1080" height="1080" fill="url(#bg)"/>
<rect width="1080" height="1080" fill="url(#grid)"/>
<rect width="1080" height="1080" fill="url(#g1)"/>
""" + badge(72, 72, "1 / 3") + \
    text(72, 214, "현장에서 바로 꺼내 쓰는", 66) + \
    text(72, 304, "전기 계산 4종", 84) + \
    text(74, 372, "KEC · IEC 기준을 앱 안에 그대로 담았습니다.", 30, 600, "#9DB9FF", "-0.01em") + \
    phone("phone-9-drop-dark.png", 68, 424, 360, 560) + \
    '<rect x="480" y="448" width="528" height="140" rx="26" fill="#FFFFFF" fill-opacity="0.07"/>' + \
    text(514, 504, "전압강하 · KEC 232.3.9", 33, 800, "#9DB9FF") + \
    text(514, 550, "3% / 5% 기준 즉시 판정 · 100m 초과 가산 · 최소 굵기", 22, 600, "#AEBBD9", "-0.01em") + \
    '<rect x="480" y="604" width="528" height="140" rx="26" fill="#FFFFFF" fill-opacity="0.07"/>' + \
    text(514, 660, "차단기·전선 · IEC 60364-5-52", 33, 800, "#F2B84B") + \
    text(514, 706, "MCB/MCCB·ELB 정격 · 온도·집합 보정 허용전류표", 22, 600, "#AEBBD9", "-0.01em") + \
    '<rect x="480" y="760" width="528" height="140" rx="26" fill="#FFFFFF" fill-opacity="0.07"/>' + \
    text(514, 816, "변압기·역률 · 접지·단락", 33, 800, "#FFFFFF") + \
    text(514, 862, "표준 용량 · 콘덴서 µF · 접지저항 · %Z 단락전류", 22, 600, "#AEBBD9", "-0.01em") + \
    text(72, 1034, "현장 전기·안전 계산기 · 하얀포도", 24, 700, "#6F82A3", "-0.01em")

# ── 카드뉴스 ② 차단기·전선 ────────────────────────────────────────────────
CARD2 = DEFS + """
<rect width="1080" height="1080" fill="url(#bg)"/>
<rect width="1080" height="1080" fill="url(#grid)"/>
<rect width="1080" height="1080" fill="url(#g1)"/>
""" + badge(72, 72, "2 / 3") + \
    text(72, 212, "차단기·전선,", 82) + \
    text(72, 306, "이제 표 찾지 마세요", 72) + \
    text(74, 374, "부하 kW만 넣으면 정격·케이블·전압강하까지 계산됩니다.", 28, 600, "#9DB9FF", "-0.01em") + \
    phone("phone-3-breaker-result-light.png", 64, 424, 330, 560) + \
    phone("phone-4-wire-table-light.png", 418, 476, 300, 500) + \
    '<rect x="760" y="452" width="260" height="150" rx="24" fill="#FFFFFF" fill-opacity="0.07"/>' + \
    text(784, 512, "26.81A", 46, 800, "#9DB9FF", "-0.02em") + \
    text(784, 552, "부하전류", 22, 700, "#AEBBD9", "-0.01em") + \
    text(784, 582, "→ 설계 33.51A", 22, 600, "#AEBBD9", "-0.01em") + \
    '<rect x="760" y="620" width="260" height="150" rx="24" fill="#FFFFFF" fill-opacity="0.07"/>' + \
    text(784, 680, "MCB 40A·3P", 40, 800, "#F2B84B", "-0.02em") + \
    text(784, 720, "ELB 30mA · 3P", 24, 700, "#AEBBD9", "-0.01em") + \
    text(784, 752, "CV 6SQ (44A)", 24, 600, "#AEBBD9", "-0.01em") + \
    text(72, 1034, "현장 전기·안전 계산기 · 하얀포도", 24, 700, "#6F82A3", "-0.01em")

# ── 카드뉴스 ③ 오프라인·안심 ──────────────────────────────────────────────
CARD3 = DEFS + """
<rect width="1080" height="1080" fill="url(#bg)"/>
<rect width="1080" height="1080" fill="url(#grid)"/>
<rect width="1080" height="1080" fill="url(#g2)"/>
""" + badge(72, 72, "3 / 3") + \
    text(72, 212, "지하 기계실에서도", 74) + \
    text(72, 302, "인터넷 없이 그대로", 74) + \
    text(74, 372, "처음 한 번만 열어 두면, 그다음부터는 완전 오프라인.", 28, 600, "#9DB9FF", "-0.01em") + \
    phone("phone-10-breaker-dark.png", 70, 428, 340, 560) + \
    phone("phone-6-capacitor-light.png", 440, 470, 340, 516) + \
    '<rect x="800" y="470" width="220" height="468" rx="26" fill="#FFFFFF" fill-opacity="0.07"/>' + \
    text(824, 532, "✓", 40, 800, "#39D98A") + \
    text(824, 580, "외부 요청 0건", 27, 800, "#FFFFFF", "-0.02em") + \
    text(824, 616, "완전 오프라인", 20, 600, "#AEBBD9", "-0.01em") + \
    text(824, 692, "✓", 40, 800, "#39D98A") + \
    text(824, 740, "광고·추적 없음", 27, 800, "#FFFFFF", "-0.02em") + \
    text(824, 776, "개인정보 수집 0", 20, 600, "#AEBBD9", "-0.01em") + \
    text(824, 852, "✓", 40, 800, "#39D98A") + \
    text(824, 900, "자동 저장·복사", 27, 800, "#FFFFFF", "-0.02em") + \
    text(824, 936, "즐겨찾기 · 현장 모드", 20, 600, "#AEBBD9", "-0.01em") + \
    text(72, 1034, "현장 전기·안전 계산기 · v1.1.0 · 하얀포도", 24, 700, "#6F82A3", "-0.01em")


def render(page, svg_inner, w, h, path):
    html = ('<!DOCTYPE html><html><head><meta charset="utf-8"><style>'
            'html,body{margin:0;padding:0;width:%dpx;height:%dpx;overflow:hidden;background:#040912}'
            'svg{display:block}</style></head><body>'
            '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">%s</svg>'
            '</body></html>') % (w, h, w, h, w, h, svg_inner)
    page.set_viewport_size({"width": w, "height": h})
    page.set_content(html, wait_until="load")
    page.wait_for_timeout(200)
    page.screenshot(path=path)
    print("  %s (%dx%d)" % (os.path.basename(path), w, h))


def main():
    with sync_playwright() as p:
        exe = os.environ.get("PW_CHROMIUM_EXEC")
        browser = p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()
        page = browser.new_page()
        render(page, BANNER, 1200, 630, os.path.join(OUT, "promo_banner.png"))
        render(page, FEATURE, 1024, 578, os.path.join(GFX, "feature-graphic.png"))
        render(page, CARD1, 1080, 1080, os.path.join(OUT, "promo_card_01.png"))
        render(page, CARD2, 1080, 1080, os.path.join(OUT, "promo_card_02.png"))
        render(page, CARD3, 1080, 1080, os.path.join(OUT, "promo_card_03.png"))
        browser.close()
    # 스토어용 아이콘 원본
    shutil.copyfile(os.path.join(APP, "icons", "icon-1024.png"), os.path.join(GFX, "icon-1024.png"))
    shutil.copyfile(os.path.join(APP, "icons", "icon-512.png"), os.path.join(GFX, "icon-512-square.png"))
    shutil.copyfile(os.path.join(APP, "icons", "icon-512.png"), os.path.join(OUT, "icon-512-square.png"))
    print("완료")


if __name__ == "__main__":
    main()
