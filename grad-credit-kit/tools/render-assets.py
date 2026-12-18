#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""졸업까지 — 앱 아이콘·스토어 그래픽 렌더러.

SVG 를 헤드리스 크로미움으로 그려 PNG 로 저장합니다(벡터 원본이라 어떤 크기에서도 선명).
실행: python3 launch-kit/grad-credit/tools/render-assets.py
"""
import os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)                     # apps/grad-credit-kit
ROOT = os.path.dirname(KIT)                     # apps/
APP = os.path.join(ROOT, "grad-credit")
ICONS = os.path.join(APP, "icons")
GFX = os.path.join(KIT, "graphics")

BRAND_D, BRAND, BRAND_L = "#080C18", "#141C33", "#2E3D78"
GOLD = "#D9BC7F"

ART_CORE = """
<defs>
  <linearGradient id="bg" x1="0.05" y1="0" x2="0.95" y2="1">
    <stop offset="0" stop-color="{bd}"/>
    <stop offset="0.55" stop-color="{b}"/>
    <stop offset="1" stop-color="{bl}"/>
  </linearGradient>
  <radialGradient id="glow" cx="0.26" cy="0.10" r="0.85">
    <stop offset="0" stop-color="#B9C3FF" stop-opacity="0.34"/>
    <stop offset="1" stop-color="#B9C3FF" stop-opacity="0"/>
  </radialGradient>
  <filter id="sh" x="-30%" y="-20%" width="160%" height="150%">
    <feDropShadow dx="0" dy="10" stdDeviation="14" flood-color="#04070F" flood-opacity="0.35"/>
  </filter>
</defs>
<circle cx="256" cy="256" r="186" fill="none" stroke="#FFFFFF" stroke-opacity="0.14" stroke-width="14"/>
<circle cx="256" cy="256" r="186" fill="none" stroke="{ring}" stroke-width="14" stroke-linecap="round"
        stroke-dasharray="1168.7" stroke-dashoffset="409"
        transform="rotate(-90 256 256)"/>
<g filter="url(#sh)">
  <!-- gown / head under the board -->
  <path d="M188 244 v52 c0 26 30 45 68 45 s68-19 68-45 v-52" fill="#FFFFFF" opacity="0.94"/>
  <!-- mortarboard -->
  <path d="M256 126 L420 206 L256 286 L92 206 Z" fill="#FFFFFF"/>
  <path d="M256 162 L360 212 L256 262 L152 212 Z" fill="{b}" opacity="0.09"/>
  <!-- tassel -->
  <path d="M420 206 v52" stroke="{g}" stroke-width="13" stroke-linecap="round"/>
  <circle cx="420" cy="272" r="19" fill="{g}"/>
</g>
""".format(bd=BRAND_D, b=BRAND, bl=BRAND_L, g=GOLD, ring="#8E9BF0")

_cut = ART_CORE.index("</defs>") + len("</defs>")
DEFS, BODY = ART_CORE[:_cut], ART_CORE[_cut:]
BG = '<rect width="512" height="512" fill="url(#bg)"/><rect width="512" height="512" fill="url(#glow)"/>'
ART = DEFS + BG + BODY
ART_CORE = DEFS + BODY
# maskable: 안전 영역(중앙 80%) 안에 들어오도록 축소하고 배경은 꽉 채운다
ART_SAFE = DEFS + BG + '<g transform="translate(256,256) scale(0.78) translate(-256,-256)">' + BODY + "</g>"


def page_html(body, w, h):
    return """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    html,body{{margin:0;padding:0;width:{w}px;height:{h}px;overflow:hidden;background:transparent}}
    svg{{display:block}}</style></head><body>{b}</body></html>""".format(w=w, h=h, b=body)


def shot(page, html, w, h, path, omit=True):
    page.set_viewport_size({"width": w, "height": h})
    page.set_content(html, wait_until="load")
    page.wait_for_timeout(120)
    page.screenshot(path=path, omit_background=omit)


def svg(w, h, inner, rounded=True):
    rx = 112 if rounded else 0
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 512 512">'
            '<defs><clipPath id="cp"><rect width="512" height="512" rx="%d"/></clipPath></defs>'
            '<g clip-path="url(#cp)">%s</g></svg>') % (w, h, rx, inner)


def svg_maskable(w, h):
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 512 512">%s</svg>'
            % (w, h, ART_SAFE))


FEATURE = """
<defs>
  <linearGradient id="fbg" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#070A12"/>
    <stop offset="0.45" stop-color="#0B1220"/>
    <stop offset="1" stop-color="#1A2142"/>
  </linearGradient>
  <radialGradient id="fglow" cx="0.16" cy="0.1" r="0.75">
    <stop offset="0" stop-color="#A9B4FF" stop-opacity="0.30"/>
    <stop offset="1" stop-color="#A9B4FF" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="fglow2" cx="0.88" cy="0.95" r="0.6">
    <stop offset="0" stop-color="#D9BC7F" stop-opacity="0.22"/>
    <stop offset="1" stop-color="#D9BC7F" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="gtxt" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="#C7CEFF"/><stop offset="1" stop-color="#D9BC7F"/>
  </linearGradient>
</defs>
<rect width="1024" height="578" fill="url(#fbg)"/>
<rect width="1024" height="578" fill="url(#fglow)"/>
<rect width="1024" height="578" fill="url(#fglow2)"/>
<g opacity="0.14" stroke="#B9C3FF" stroke-width="1" fill="none">
  <path d="M0 486 H1024"/><path d="M0 512 H1024"/><path d="M0 538 H1024"/>
</g>
<g transform="translate(56,74)">
  <rect width="86" height="86" rx="24" fill="#2C3C8C"/>
  <g transform="translate(8,8) scale(0.137)">
    __ICON__
  </g>
  <text x="108" y="40" font-family="Pretendard, 'Noto Sans KR', sans-serif" font-size="20" font-weight="800"
        fill="#B9C3FF" letter-spacing="3">학점 · 졸업요건 관리</text>
  <text x="0" y="188" font-family="Pretendard, 'Noto Sans KR', sans-serif" font-size="70" font-weight="800"
        fill="#FFFFFF" letter-spacing="-3">졸업까지</text>
  <text x="0" y="250" font-family="Pretendard, 'Noto Sans KR', sans-serif" font-size="33" font-weight="700"
        fill="#9FE3D6" letter-spacing="-1">남은 학점과 졸업요건을 한 화면에</text>
  <g font-family="Pretendard, 'Noto Sans KR', sans-serif" font-size="19" font-weight="700">
    <rect x="0" y="288" width="176" height="46" rx="23" fill="#FFFFFF" fill-opacity="0.09"/>
    <text x="22" y="317" fill="#DFF7F1">평점 자동 계산</text>
    <rect x="188" y="288" width="192" height="46" rx="23" fill="#FFFFFF" fill-opacity="0.09"/>
    <text x="210" y="317" fill="#DFF7F1">요건 충족 게이지</text>
    <rect x="392" y="288" width="138" height="46" rx="23" fill="#FFFFFF" fill-opacity="0.09"/>
    <text x="414" y="317" fill="#DFF7F1">졸업 D-day</text>
  </g>
  <text x="0" y="414" font-family="Pretendard, 'Noto Sans KR', sans-serif" font-size="18" font-weight="700"
        fill="#79A9A0" letter-spacing="0.5">회원가입 없음 · 기록은 폰에만 · 인터넷 없이 동작</text>
</g>
<!-- 오른쪽: 앱 화면 목업 -->
<g transform="translate(668,44)">
  <rect x="0" y="0" width="300" height="490" rx="36" fill="#0A1512" stroke="#274C46" stroke-width="2"/>
  <rect x="10" y="10" width="280" height="470" rx="28" fill="#F4F7F5"/>
  <text x="34" y="54" font-family="Pretendard, 'Noto Sans KR', sans-serif" font-size="13" font-weight="800" fill="#879792">졸업 진척도</text>
  <rect x="196" y="36" width="76" height="24" rx="12" fill="#FBF2DC"/>
  <text x="210" y="53" font-family="Pretendard, 'Noto Sans KR', sans-serif" font-size="12" font-weight="800" fill="#A8791A">D-428</text>
  <g transform="translate(34,76)">
    <circle cx="46" cy="46" r="46" fill="none" stroke="#E2E9E6" stroke-width="10"/>
    <circle cx="46" cy="46" r="46" fill="none" stroke="#12A594" stroke-width="10" stroke-linecap="round"
            stroke-dasharray="289" stroke-dashoffset="60" transform="rotate(-90 46 46)"/>
    <text x="46" y="52" text-anchor="middle" font-family="Pretendard, 'Noto Sans KR', sans-serif" font-size="20" font-weight="800" fill="#0C1917">79%</text>
  </g>
  <text x="140" y="104" font-family="Pretendard, 'Noto Sans KR', sans-serif" font-size="16" font-weight="800" fill="#0C1917">졸업까지 27학점</text>
  <text x="140" y="126" font-family="Pretendard, 'Noto Sans KR', sans-serif" font-size="11.5" font-weight="700" fill="#52625D">학기당 15학점이면 2학기</text>
  <g transform="translate(26,186)">
    <rect width="82" height="62" rx="14" fill="#FFFFFF" stroke="#E2E9E6"/>
    <text x="12" y="22" font-family="Pretendard, sans-serif" font-size="9.5" font-weight="800" fill="#879792">누적 평점</text>
    <text x="12" y="46" font-family="Pretendard, sans-serif" font-size="18" font-weight="800" fill="#0C1917">3.72</text>
    <rect x="94" width="82" height="62" rx="14" fill="#FFFFFF" stroke="#E2E9E6"/>
    <text x="106" y="22" font-family="Pretendard, sans-serif" font-size="9.5" font-weight="800" fill="#879792">이수 학점</text>
    <text x="106" y="46" font-family="Pretendard, sans-serif" font-size="18" font-weight="800" fill="#0C1917">103</text>
    <rect x="188" width="62" height="62" rx="14" fill="#FFFFFF" stroke="#E2E9E6"/>
    <text x="200" y="22" font-family="Pretendard, sans-serif" font-size="9.5" font-weight="800" fill="#879792">남은</text>
    <text x="200" y="46" font-family="Pretendard, sans-serif" font-size="18" font-weight="800" fill="#0C1917">2</text>
  </g>
  <g transform="translate(26,264)">
    <rect width="248" height="196" rx="18" fill="#FFFFFF" stroke="#E2E9E6"/>
    <text x="16" y="28" font-family="Pretendard, sans-serif" font-size="11.5" font-weight="800" fill="#52625D">요건 충족</text>
    <!-- rows -->
    <g font-family="Pretendard, sans-serif">
      <circle cx="22" cy="56" r="3.5" fill="#2C3C8C"/><text x="34" y="60" font-size="11" font-weight="800" fill="#0C1917">전공필수</text>
      <text x="196" y="60" font-size="10.5" font-weight="800" fill="#0C1917">24/24</text>
      <rect x="16" y="70" width="216" height="6" rx="3" fill="#EDF2F0"/><rect x="16" y="70" width="216" height="6" rx="3" fill="#2C3C8C"/>
      <circle cx="22" cy="100" r="3.5" fill="#6D5BD0"/><text x="34" y="104" font-size="11" font-weight="800" fill="#0C1917">전공선택</text>
      <text x="196" y="104" font-size="10.5" font-weight="800" fill="#0C1917">30/36</text>
      <rect x="16" y="114" width="216" height="6" rx="3" fill="#EDF2F0"/><rect x="16" y="114" width="180" height="6" rx="3" fill="#6D5BD0"/>
      <circle cx="22" cy="144" r="3.5" fill="#A8791A"/><text x="34" y="148" font-size="11" font-weight="800" fill="#0C1917">교양필수</text>
      <text x="196" y="148" font-size="10.5" font-weight="800" fill="#0C1917">13/15</text>
      <rect x="16" y="158" width="216" height="6" rx="3" fill="#EDF2F0"/><rect x="16" y="158" width="186" height="6" rx="3" fill="#A8791A"/>
      <circle cx="22" cy="180" r="3.5" fill="#879792"/><text x="34" y="184" font-size="11" font-weight="800" fill="#0C1917">일반선택</text>
      <text x="196" y="184" font-size="10.5" font-weight="800" fill="#0C1917">36/35</text>
    </g>
  </g>
</g>
"""


def main():
    os.makedirs(ICONS, exist_ok=True)
    os.makedirs(GFX, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(device_scale_factor=1)

        # 아이콘 (라운드 사각형 · any)
        for size, name in [(192, "icon-192.png"), (512, "icon-512.png"),
                           (180, "apple-touch-icon.png")]:
            shot(page, page_html(svg(size, size, ART), size, size), size, size, os.path.join(ICONS, name))

        # 마스커블 (배경 꽉 참)
        for size, name in [(192, "icon-maskable-192.png"), (512, "icon-maskable-512.png")]:
            shot(page, page_html(svg_maskable(size, size), size, size), size, size,
                 os.path.join(ICONS, name), omit=False)

        # 스토어 그래픽: 512 아이콘(사각 배경), 1024 아이콘, 피처 그래픽 1024x578
        shot(page, page_html(svg(512, 512, ART, rounded=False), 512, 512), 512, 512,
             os.path.join(GFX, "icon-512-square.png"), omit=False)
        shot(page, page_html(svg(1024, 1024, ART, rounded=False), 1024, 1024), 1024, 1024,
             os.path.join(GFX, "icon-1024.png"), omit=False)

        icon_inner = ART_CORE
        feature = FEATURE.replace("__ICON__", icon_inner)
        feature = ('<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="578" '
                   'viewBox="0 0 1024 578">%s</svg>') % feature
        shot(page, page_html(feature, 1024, 578), 1024, 578, os.path.join(GFX, "feature-graphic.png"))

        browser.close()
    print("완료:")
    for d in (ICONS, GFX):
        for f in sorted(os.listdir(d)):
            if f.endswith(".png"):
                print("  ", os.path.relpath(os.path.join(d, f), ROOT))


if __name__ == "__main__":
    main()
