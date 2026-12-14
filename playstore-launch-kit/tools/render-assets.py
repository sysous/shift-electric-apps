#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""앱 아이콘·스플래시·스토어 그래픽 렌더러.

SVG 를 헤드리스 크로미움으로 그려 PNG 로 저장한다(벡터 원본이라 어떤 크기에서도 선명).
실행: python3 tools/render-assets.py   (playstore-launch-kit 기준 상대경로)
      저장소 루트(apps/)에서 실행하면 각 앱 폴더까지 채운다.
"""
import os
import sys
from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))  # apps/
SHIFT = os.path.join(ROOT, 'shift-calendar')
CALC = os.path.join(ROOT, 'electric-calc')
KIT = os.path.join(ROOT, 'playstore-launch-kit')

# ---------------------------------------------------------------- artwork
SHIFT_ART = """
<defs>
  <linearGradient id="bg" x1="0.05" y1="0" x2="0.95" y2="1">
    <stop offset="0" stop-color="#1C2C4A"/>
    <stop offset="0.55" stop-color="#0D1524"/>
    <stop offset="1" stop-color="#060A12"/>
  </linearGradient>
  <radialGradient id="glow" cx="0.5" cy="0.28" r="0.62">
    <stop offset="0" stop-color="#38BDF8" stop-opacity="0.30"/>
    <stop offset="1" stop-color="#38BDF8" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="plate" x1="0" y1="0" x2="0.15" y2="1">
    <stop offset="0" stop-color="#FFFFFF"/>
    <stop offset="1" stop-color="#DFE9F7"/>
  </linearGradient>
  <filter id="sh" x="-40%" y="-30%" width="180%" height="170%">
    <feDropShadow dx="0" dy="16" stdDeviation="18" flood-color="#000000" flood-opacity="0.45"/>
  </filter>
</defs>
<rect width="512" height="512" fill="url(#bg)"/>
<rect width="512" height="512" fill="url(#glow)"/>
<g filter="url(#sh)">
  <rect x="178" y="120" width="24" height="50" rx="12" fill="#94A8C4"/>
  <rect x="310" y="120" width="24" height="50" rx="12" fill="#94A8C4"/>
  <rect x="132" y="146" width="248" height="252" rx="42" fill="url(#plate)"/>
  <rect x="176" y="196" width="160" height="40" rx="20" fill="#0EA5E9"/>
  <rect x="176" y="252" width="160" height="40" rx="20" fill="#6366F1"/>
  <rect x="176" y="308" width="160" height="40" rx="20" fill="#10B981"/>
</g>
"""

CALC_ART = """
<defs>
  <linearGradient id="bg" x1="0.05" y1="0" x2="0.95" y2="1">
    <stop offset="0" stop-color="#18233A"/>
    <stop offset="0.55" stop-color="#0B1120"/>
    <stop offset="1" stop-color="#060A12"/>
  </linearGradient>
  <radialGradient id="glow" cx="0.5" cy="0.3" r="0.6">
    <stop offset="0" stop-color="#3B66FF" stop-opacity="0.34"/>
    <stop offset="1" stop-color="#3B66FF" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="shield" x1="0.15" y1="0" x2="0.85" y2="1">
    <stop offset="0" stop-color="#5B87FF"/>
    <stop offset="0.5" stop-color="#2F5BFF"/>
    <stop offset="1" stop-color="#1734C0"/>
  </linearGradient>
  <filter id="sh2" x="-40%" y="-30%" width="180%" height="170%">
    <feDropShadow dx="0" dy="16" stdDeviation="18" flood-color="#000000" flood-opacity="0.5"/>
  </filter>
</defs>
<rect width="512" height="512" fill="url(#bg)"/>
<rect width="512" height="512" fill="url(#glow)"/>
<g filter="url(#sh2)">
  <path d="M256 84 L398 138 V252 C398 336 338 394 256 424 C174 394 114 336 114 252 V138 Z"
        fill="url(#shield)" stroke="url(#shield)" stroke-width="16" stroke-linejoin="round"/>
  <path d="M256 84 L398 138 V252 C398 336 338 394 256 424 C174 394 114 336 114 252 V138 Z"
        fill="none" stroke="#B9CCFF" stroke-opacity="0.30" stroke-width="3"/>
  <g transform="translate(256 240) scale(9.4) translate(-12 -12)">
    <path d="M13 2 3 14h9l-1 8 10-12h-9l1-8z" fill="#FFFFFF"/>
  </g>
</g>
"""


def icon_svg(art, size, rounded=True, art_scale=1.0):
    rx = size * 0.2237 if rounded else 0
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 512 512">'
        '%s'
        '<g transform="translate(256 256) scale(%.4f) translate(-256 -256)">%s</g>'
        '</svg>'
    ) % (size, size, art.split('<g filter')[0] if art_scale != 1.0 else art, art_scale,
         '')


def build_icon(art, size, rounded, art_scale, rx_override=None):
    """배경 사각형은 512 좌표계 기준이므로, 둥근 정도/아트 축소를 인자로 조절한다."""
    rx = (size * 0.2237) if rounded else 0
    if rx_override is not None:
        rx = size * rx_override
    head, body = art.split('<rect width="512" height="512" fill="url(#bg)"/>')
    defs = head
    rest = body.replace('<rect width="512" height="512" fill="url(#glow)"/>', '')
    glow = '<rect width="512" height="512" fill="url(#glow)"/>'
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 512 512">'
        '%s'
        '<rect width="512" height="512" rx="%.2f" fill="url(#bg)"/>%s'
        '<g transform="translate(256 256) scale(%.4f) translate(-256 -256)">%s</g>'
        '</svg>'
    ) % (size, size, defs, rx, glow, art_scale, rest)


# ---------------------------------------------------------------- feature graphic
def feature_graphic_svg():
    W, H = 1024, 500
    # 미니 달력 (오른쪽 폰 목업 안)
    codes = ['주', '주', '야', '비', '주', '주', '야', '비',
             '주', '주', '야', '비', '주', '야', '비', '주',
             '주', '야', '비', '주', '주', '야', '비', '휴',
             '주', '주', '야', '비']
    colors = {'주': ('#0EA5E9', '#E1F3FE'), '야': ('#6366F1', '#E9E9FE'),
              '비': ('#10B981', '#D8F5EA'), '휴': ('#FF7A66', '#FFE9E4')}
    cw, ch, gap = 26, 30, 3
    rows = []
    for i, c in enumerate(codes):
        r, col = divmod(i, 7)
        x = 6 + col * (cw + gap)
        y = r * (ch + gap)
        fg, bg = colors[c]
        rows.append(
            '<g transform="translate(%d %d)">'
            '<rect width="%d" height="%d" rx="7" fill="%s"/>'
            '<rect x="4" y="5" width="8" height="4" rx="2" fill="#0D1117" opacity="0.18"/>'
            '<rect x="4" y="14" width="%d" height="10" rx="5" fill="%s"/>'
            '</g>' % (x, y, cw, ch, bg, cw - 8, fg)
        )
    grid = ''.join(rows)

    return """
<svg xmlns="http://www.w3.org/2000/svg" width="%(W)d" height="%(H)d" viewBox="0 0 %(W)d %(H)d">
  <defs>
    <linearGradient id="fbg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#101B2E"/>
      <stop offset="0.5" stop-color="#0A111E"/>
      <stop offset="1" stop-color="#060A12"/>
    </linearGradient>
    <radialGradient id="fglow" cx="0.12" cy="0.06" r="0.85">
      <stop offset="0" stop-color="#2F5BFF" stop-opacity="0.26"/>
      <stop offset="0.55" stop-color="#0EA5E9" stop-opacity="0.08"/>
      <stop offset="1" stop-color="#0EA5E9" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="fglow2" cx="0.92" cy="0.9" r="0.7">
      <stop offset="0" stop-color="#10B981" stop-opacity="0.16"/>
      <stop offset="1" stop-color="#10B981" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="phone" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#233350"/>
      <stop offset="1" stop-color="#131C2E"/>
    </linearGradient>
    <linearGradient id="banner" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#1B2942"/>
      <stop offset="1" stop-color="#0D1524"/>
    </linearGradient>
    <filter id="psh" x="-30%%" y="-20%%" width="170%%" height="150%%">
      <feDropShadow dx="0" dy="26" stdDeviation="28" flood-color="#000000" flood-opacity="0.55"/>
    </filter>
    <filter id="ish" x="-30%%" y="-30%%" width="160%%" height="170%%">
      <feDropShadow dx="0" dy="12" stdDeviation="14" flood-color="#000000" flood-opacity="0.5"/>
    </filter>
    <clipPath id="screen">
      <rect x="742" y="52" width="240" height="404" rx="26"/>
    </clipPath>
  </defs>

  <rect width="1024" height="500" fill="url(#fbg)"/>
  <rect width="1024" height="500" fill="url(#fglow)"/>
  <rect width="1024" height="500" fill="url(#fglow2)"/>

  <!-- 로고 -->
  <g transform="translate(60 62) scale(0.1836)" filter="url(#ish)">
    <rect width="512" height="512" rx="114" fill="#0B1220"/>
    <g transform="translate(256 256) scale(0.92) translate(-256 -256)">
      <rect x="178" y="120" width="24" height="50" rx="12" fill="#94A8C4"/>
      <rect x="310" y="120" width="24" height="50" rx="12" fill="#94A8C4"/>
      <rect x="132" y="146" width="248" height="252" rx="42" fill="#F2F7FF"/>
      <rect x="176" y="196" width="160" height="40" rx="20" fill="#0EA5E9"/>
      <rect x="176" y="252" width="160" height="40" rx="20" fill="#6366F1"/>
      <rect x="176" y="308" width="160" height="40" rx="20" fill="#10B981"/>
    </g>
  </g>

  <!-- 타이포 -->
  <text x="164" y="120" font-family="Noto Sans CJK KR, sans-serif" font-size="44" font-weight="900"
        fill="#FFFFFF" letter-spacing="-1.4">주·야·비 교대근무표</text>
  <text x="166" y="156" font-family="Noto Sans CJK KR, sans-serif" font-size="21" font-weight="500"
        fill="#8FA6C6" letter-spacing="-0.4">3교대 · 4조 2교대 패턴을 5초에, 비번까지 한눈에</text>

  <g font-family="Noto Sans CJK KR, sans-serif" font-size="20" font-weight="700" fill="#D3DFF0">
    <circle cx="72" cy="236" r="6" fill="#38BDF8"/>
    <text x="92" y="243" letter-spacing="-0.4">패턴 한 번 고르면 달력이 자동으로 채워집니다</text>
    <circle cx="72" cy="288" r="6" fill="#818CF8"/>
    <text x="92" y="295" letter-spacing="-0.4">다음 비번까지 남은 날을 D-day 로</text>
    <circle cx="72" cy="340" r="6" fill="#34D399"/>
    <text x="92" y="347" letter-spacing="-0.4">인터넷 없이 쓰는 오프라인 앱</text>
  </g>

  <text x="60" y="436" font-family="Noto Sans CJK KR, sans-serif" font-size="17" font-weight="600"
        fill="#6B7F9C" letter-spacing="-0.3">설치 · 회원가입 · 광고 없음 &nbsp;|&nbsp; 기록은 폰 안에만</text>

  <!-- 폰 목업 -->
  <g transform="rotate(-4 862 254)" filter="url(#psh)">
    <rect x="730" y="40" width="264" height="428" rx="40" fill="url(#phone)"/>
    <rect x="742" y="52" width="240" height="404" rx="26" fill="#F5F6F8"/>
    <g clip-path="url(#screen)">
      <text x="760" y="92" font-family="Noto Sans CJK KR, sans-serif" font-size="19" font-weight="900"
            fill="#0D1117" letter-spacing="-0.6">12월</text>
      <text x="905" y="90" font-family="Noto Sans CJK KR, sans-serif" font-size="10" font-weight="700"
            fill="#8A94A2">주·야·비</text>
      <rect x="756" y="102" width="212" height="58" rx="14" fill="url(#banner)"/>
      <text x="768" y="122" font-family="Noto Sans CJK KR, sans-serif" font-size="8.5" font-weight="800"
            fill="#93A3BE" letter-spacing="1.2">다음 비번</text>
      <text x="768" y="147" font-family="Noto Sans CJK KR, sans-serif" font-size="20" font-weight="900"
            fill="#FFFFFF">D-3</text>
      <text x="812" y="147" font-family="Noto Sans CJK KR, sans-serif" font-size="9" font-weight="600"
            fill="#9DADC7">12월 18일 금요일</text>
      <text x="950" y="147" font-family="Noto Sans CJK KR, sans-serif" font-size="9" font-weight="700"
            fill="#8CEAC4" text-anchor="end">비번 8일</text>
      %(week_wrap)s
      %(grid_wrap)s
      %(stats_wrap)s
      <rect x="756" y="386" width="212" height="34" rx="11" fill="#FFFFFF"/>
      <circle cx="770" cy="403" r="7" fill="#34D399" opacity="0.25"/>
      <text x="786" y="407" font-family="Noto Sans CJK KR, sans-serif" font-size="9" font-weight="700"
            fill="#59636F">야간 전 인수인계 확인</text>
    </g>
  </g>
</svg>
""" % {'W': W, 'H': H,
       'grid_wrap': '<g transform="translate(756 196)">%s</g>' % grid,
       'week_wrap': '<g transform="translate(762 186)" font-family="Noto Sans CJK KR, sans-serif" '
                    'font-size="8" font-weight="700" fill="#98A2B3">'
                    + ''.join('<text x="%d" y="0" %s>%s</text>' % (
                        c * 29 + 8,
                        'text-anchor="middle"',
                        wd)
                        for c, wd in enumerate(['일', '월', '화', '수', '목', '금', '토']))
                    + '</g>',
       'stats_wrap': '<g transform="translate(756 330)">'
                     + ''.join('<g transform="translate(%d 0)">'
                               '<rect width="49" height="40" rx="9" fill="#FFFFFF"/>'
                               '<text x="9" y="16" font-family="Noto Sans CJK KR, sans-serif" font-size="7.5" '
                               'font-weight="700" fill="#8A94A2">%s</text>'
                               '<text x="9" y="31" font-family="Noto Sans CJK KR, sans-serif" font-size="12" '
                               'font-weight="900" fill="#0D1117">%s</text>'
                               '</g>' % (i * 54, nm, val)
                               for i, (nm, val) in enumerate([('주간', '13일'), ('야간', '9일'), ('비번', '9일'), ('휴무', '2일')]))
                     + '</g>'}


SPLASH_SVG = """
<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="2560" viewBox="0 0 1440 2560">
  <defs>
    <linearGradient id="sbg" x1="0" y1="0" x2="0.6" y2="1">
      <stop offset="0" stop-color="#101B2E"/>
      <stop offset="0.6" stop-color="#0A111E"/>
      <stop offset="1" stop-color="#060A12"/>
    </linearGradient>
    <radialGradient id="sglow" cx="0.5" cy="0.38" r="0.55">
      <stop offset="0" stop-color="#2F5BFF" stop-opacity="0.22"/>
      <stop offset="1" stop-color="#2F5BFF" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <rect width="1440" height="2560" fill="url(#sbg)"/>
  <rect width="1440" height="2560" fill="url(#sglow)"/>
  <g transform="translate(560 1000) scale(0.625)">
    <rect width="512" height="512" rx="118" fill="#12203A"/>
    <g transform="translate(256 256) scale(0.94) translate(-256 -256)">
      <rect x="178" y="120" width="24" height="50" rx="12" fill="#94A8C4"/>
      <rect x="310" y="120" width="24" height="50" rx="12" fill="#94A8C4"/>
      <rect x="132" y="146" width="248" height="252" rx="42" fill="#F2F7FF"/>
      <rect x="176" y="196" width="160" height="40" rx="20" fill="#0EA5E9"/>
      <rect x="176" y="252" width="160" height="40" rx="20" fill="#6366F1"/>
      <rect x="176" y="308" width="160" height="40" rx="20" fill="#10B981"/>
    </g>
  </g>
  <text x="720" y="1440" text-anchor="middle" font-family="Noto Sans CJK KR, sans-serif"
        font-size="64" font-weight="900" fill="#FFFFFF" letter-spacing="-2">주·야·비 교대근무표</text>
  <text x="720" y="1496" text-anchor="middle" font-family="Noto Sans CJK KR, sans-serif"
        font-size="30" font-weight="500" fill="#7F93B3" letter-spacing="-0.8">3교대 · 비번 카운트다운</text>
</svg>
"""


def main():
    targets = []

    # PWA 아이콘 (앱 폴더)
    for folder, art in ((SHIFT, SHIFT_ART), (CALC, CALC_ART)):
        ic = os.path.join(folder, 'icons')
        os.makedirs(ic, exist_ok=True)
        targets += [
            (build_icon(art, 192, True, 1.0), 192, 192, os.path.join(ic, 'icon-192.png'), False),
            (build_icon(art, 512, True, 1.0), 512, 512, os.path.join(ic, 'icon-512.png'), False),
            (build_icon(art, 192, False, 0.78), 192, 192, os.path.join(ic, 'icon-maskable-192.png'), False),
            (build_icon(art, 512, False, 0.78), 512, 512, os.path.join(ic, 'icon-maskable-512.png'), False),
            (build_icon(art, 180, False, 0.92), 180, 180, os.path.join(ic, 'apple-touch-icon.png'), False),
            (build_icon(art, 1024, False, 1.0), 1024, 1024, os.path.join(ic, 'icon-1024.png'), False),
        ]

    # 스토어 그래픽
    g = os.path.join(KIT, 'graphics')
    os.makedirs(g, exist_ok=True)
    targets += [
        (build_icon(SHIFT_ART, 512, True, 1.0), 512, 512, os.path.join(g, 'icon-512.png'), False),
        (build_icon(SHIFT_ART, 1024, False, 1.0), 1024, 1024, os.path.join(g, 'icon-1024.png'), False),
        (build_icon(CALC_ART, 512, True, 1.0), 512, 512, os.path.join(g, 'electric-icon-512.png'), False),
        (feature_graphic_svg(), 1024, 500, os.path.join(g, 'feature-graphic.png'), False),
    ]

    # 안드로이드 리소스 (Capacitor 오버레이)
    res = os.path.join(KIT, 'android-overlay', 'app', 'src', 'main', 'res')
    dpis = {'mdpi': 1.0, 'hdpi': 1.5, 'xhdpi': 2.0, 'xxhdpi': 3.0, 'xxxhdpi': 4.0}
    for dpi, k in dpis.items():
        d = os.path.join(res, 'mipmap-' + dpi)
        os.makedirs(d, exist_ok=True)
        s = int(48 * k)
        targets.append((build_icon(SHIFT_ART, s, False, 0.92), s, s, os.path.join(d, 'ic_launcher.png'), False))
        targets.append((build_icon(SHIFT_ART, s, False, 0.92), s, s, os.path.join(d, 'ic_launcher_round.png'), False))
        fs = int(108 * k)
        targets.append((build_icon(SHIFT_ART, fs, False, 0.62, rx_override=0.0),
                        fs, fs, os.path.join(d, 'ic_launcher_foreground.png'), True))
    targets.append((SPLASH_SVG, 1440, 2560, os.path.join(res, 'drawable', 'splash.png'), False))

    with sync_playwright() as p:
        exe = os.environ.get('PW_CHROMIUM_EXEC')          # 필요하면 크로미움 실행 래퍼 경로 지정
        browser = p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()
        for svg, w, h, path, transparent in targets:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            page = browser.new_page(viewport={'width': w, 'height': h}, device_scale_factor=1)
            body = svg if transparent else svg.replace(
                '<svg ', '<svg style="background:transparent" ', 1)
            page.set_content(
                '<!doctype html><html><body style="margin:0;padding:0;background:%s">%s</body></html>'
                % ('transparent' if transparent else '#000', body))
            page.wait_for_timeout(120)
            el = page.query_selector('svg')
            el.screenshot(path=path, omit_background=transparent)
            page.close()
            print('wrote', os.path.relpath(path, ROOT))
        browser.close()


if __name__ == '__main__':
    main()
