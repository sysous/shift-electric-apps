#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""찬양팀 다이어리 — 홍보 이미지(배너·카드뉴스·피처그래픽·위젯 목업) 렌더러.

실제 앱 스크린샷(screenshots/phone-*.png, 720×1280)을 그대로 넣어 만듭니다.
실행: LD_LIBRARY_PATH=/workspace/work/syslibs/usr/lib/x86_64-linux-gnu \
        python3 worship-team-kit/tools/render-promo.py
산출:
  worship-team-kit/promo/promo_banner.png        (1200×630)
  worship-team-kit/promo/banner_worship_1080.png (1080×1080)  ← 뮤즈 전달용 대표 배너
  worship-team-kit/promo/promo_card_01~03.png    (1080×1080)
  worship-team-kit/promo/icon-512-square.png
  worship-team-kit/promo/widget_home_mockup.png  (1080×1180)
  worship-team-kit/graphics/feature-graphic.png  (1024×578)
"""
import base64
import os
import shutil

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
ROOT = os.path.dirname(KIT)
APP = os.path.join(ROOT, "worship-team")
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
WIDGET_IMG = b64(os.path.join(KIT, "android-overlay", "app", "src", "main", "res", "drawable-nodpi", "widget_worship_preview_today.png"))

DEFS = """
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#4a3cc0"/>
    <stop offset="0.52" stop-color="#1c1846"/>
    <stop offset="1" stop-color="#0b0a18"/>
  </linearGradient>
  <radialGradient id="g1" cx="0.06" cy="0.02" r="0.8">
    <stop offset="0" stop-color="#a79bff" stop-opacity="0.34"/>
    <stop offset="1" stop-color="#a79bff" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="g2" cx="0.96" cy="1.0" r="0.62">
    <stop offset="0" stop-color="#c99a44" stop-opacity="0.30"/>
    <stop offset="1" stop-color="#c99a44" stop-opacity="0"/>
  </radialGradient>
  <filter id="phone" x="-25%" y="-20%" width="150%" height="150%">
    <feDropShadow dx="0" dy="26" stdDeviation="30" flood-color="#000" flood-opacity="0.55"/>
  </filter>
  <pattern id="lines" width="100" height="100" patternUnits="userSpaceOnUse">
    <path d="M0 99.5H100" fill="none" stroke="#f4f3ff" stroke-opacity="0.045" stroke-width="1"/>
  </pattern>
</defs>
"""


def phone(shot_key, x, y, w, h, radius=34, frame="#f4f3ff"):
    return ('<g filter="url(#phone)">'
            '<rect x="%d" y="%d" width="%d" height="%d" rx="%d" fill="%s"/>'
            '<clipPath id="c%d_%d"><rect x="%d" y="%d" width="%d" height="%d" rx="%d"/></clipPath>'
            '<image x="%d" y="%d" width="%d" height="%d" preserveAspectRatio="xMidYMid slice" '
            'clip-path="url(#c%d_%d)" href="%s"/>'
            '</g>') % (x, y, w, h, radius, frame, x, y, x + 7, y + 9, w - 14, h - 18, max(6, radius - 8),
                       x + 7, y + 9, w - 14, h - 18, x, y, SHOT[shot_key])


def text(x, y, s, size, weight=800, fill="#f6f4ff", ls="-0.04em", anchor="start", opacity=1.0):
    return ('<text x="%d" y="%d" font-family="%s" font-size="%d" font-weight="%d" fill="%s" '
            'letter-spacing="%s" text-anchor="%s" opacity="%s">%s</text>') % (
        x, y, SANS, size, weight, fill, ls, anchor, opacity, s)


def chip(x, y, w, h, s, size=22, op=0.10, color="#f1eeff"):
    return ('<rect x="%d" y="%d" width="%d" height="%d" rx="%d" fill="#FFFFFF" fill-opacity="%s"/>%s') % (
        x, y, w, h, h // 2, op, text(x + 22, y + h // 2 + size * 0.36, s, size, 700, color, "-0.01em"))


def badge(x, y, s, color="#d5ccff", bg="#2d2a66"):
    return ('<rect x="%d" y="%d" width="%d" height="50" rx="25" fill="%s"/>%s' % (
        x, y, 46 + len(s) * 21, bg, text(x + 23, y + 34, s, 22, 800, color, "-0.01em")))


def icon(x, y, s, rx=24):
    return ('<clipPath id="ic%d_%d"><rect x="%d" y="%d" width="%d" height="%d" rx="%d"/></clipPath>'
            '<image x="%d" y="%d" width="%d" height="%d" clip-path="url(#ic%d_%d)" href="%s"/>') % (
        x, y, x, y, s, s, rx, x, y, s, s, x, y, ICON)


def card_box(x, y, w, h, title, lines, title_color="#c5bcff"):
    s = '<rect x="%d" y="%d" width="%d" height="%d" rx="24" fill="#FFFFFF" fill-opacity="0.07"/>' % (x, y, w, h)
    s += text(x + 26, y + 56, title, 28, 800, title_color)
    for i, ln in enumerate(lines):
        s += text(x + 26, y + 94 + i * 31, ln, 20, 600, "#c9c6e8", "-0.01em")
    return s


# ── 대표 배너 1200×630 ────────────────────────────────────────────────────
BANNER = DEFS + """
<rect width="1200" height="630" fill="url(#bg)"/>
<rect width="1200" height="630" fill="url(#lines)"/>
<rect width="1200" height="630" fill="url(#g1)"/>
<rect width="1200" height="630" fill="url(#g2)"/>
""" + badge(64, 52, "찬양팀·예배봉사자 앱") + icon(64, 126, 78, 20) + \
    text(158, 188, "찬양팀 다이어리", 60, 800) + \
    text(64, 270, "예배 콘티부터 키 이조·리허설·봉사 로스터까지", 33, 700, "#d9d4ff", "-0.03em") + \
    text(64, 314, "찬양팀의 한 주를 한곳에", 33, 700, "#d9d4ff", "-0.03em") + \
    text(64, 376, "예배 콘티·세트리스트 · 곡 코드·BPM·키 이조 도우미 · 메트로놈", 23, 600, "#bdb9dd", "-0.01em") + \
    text(64, 410, "파트별 리허설 체크리스트·예배 피드백 · 봉사 로스터 · 홈 화면 위젯 · 카톡 공유", 23, 600, "#bdb9dd", "-0.01em") + \
    chip(64, 452, 124, 52, "예배 콘티", 21) + \
    chip(196, 452, 118, 52, "키 이조", 21) + \
    chip(322, 452, 118, 52, "메트로놈", 21) + \
    chip(448, 452, 140, 52, "리허설·피드백", 21) + \
    chip(596, 452, 132, 52, "봉사 로스터", 21) + \
    chip(736, 452, 118, 52, "패밀리 3호", 21) + \
    text(64, 574, "무료 · 광고 없음 · 회원가입 없음 · 오프라인 동작 · 기록은 내 폰에만", 22, 700, "#a9a5cf", "-0.01em") + \
    phone("phone-1-today-light.png", 862, 56, 281, 500)

# ── 뮤즈 전달용 1080×1080 대표 배너 ───────────────────────────────────────
BANNER_1080 = DEFS + """
<rect width="1080" height="1080" fill="url(#bg)"/>
<rect width="1080" height="1080" fill="url(#lines)"/>
<rect width="1080" height="1080" fill="url(#g1)"/>
<rect width="1080" height="1080" fill="url(#g2)"/>
""" + badge(64, 58, "찬양팀·예배봉사자 앱") + icon(64, 128, 76, 20) + \
    text(156, 190, "찬양팀 다이어리", 58, 800) + \
    text(64, 272, "예배 콘티 · 키 이조 · 리허설", 42, 800, "#e3ddff", "-0.04em") + \
    text(64, 326, "봉사 로스터까지 한곳에", 42, 800, "#e3ddff", "-0.04em") + \
    text(64, 386, "곡 코드·BPM·키 이조 도우미 · 메트로놈 · 파트별 리허설 체크", 23, 600, "#bdb9dd", "-0.01em") + \
    text(64, 420, "예배 후 피드백 · 주일·수요·금요 봉사 순번표 · 홈 화면 위젯 · 카톡 공유", 23, 600, "#bdb9dd", "-0.01em") + \
    chip(64, 456, 122, 50, "예배 콘티", 20) + \
    chip(196, 456, 112, 50, "키 이조", 20) + \
    chip(318, 456, 112, 50, "메트로놈", 20) + \
    chip(440, 456, 152, 50, "리허설·피드백", 20) + \
    chip(602, 456, 132, 50, "봉사 로스터", 20) + \
    phone("phone-1-today-light.png", 64, 520, 288, 500) + \
    phone("phone-5-song-detail-light.png", 396, 520, 288, 500) + \
    phone("phone-8-rehearsal-light.png", 728, 520, 288, 500) + \
    text(64, 1060, "무료 · 광고 없음 · 회원가입 없음 · 오프라인 동작 · 기록은 내 폰에만", 20, 700, "#a9a5cf", "-0.01em") + \
    text(1016, 1060, "웹앱 + 안드로이드 APK", 20, 700, "#c5bcff", "-0.01em", anchor="end")

# ── 스토어 피처 그래픽 1024×578 ───────────────────────────────────────────
FEATURE = DEFS + """
<rect width="1024" height="578" fill="url(#bg)"/>
<rect width="1024" height="578" fill="url(#lines)"/>
<rect width="1024" height="578" fill="url(#g1)"/>
<rect width="1024" height="578" fill="url(#g2)"/>
""" + badge(52, 44, "찬양팀·예배봉사자 앱") + icon(52, 114, 72, 18) + \
    text(140, 170, "찬양팀 다이어리", 52, 800) + \
    text(52, 250, "예배 콘티 · 키 이조 · 메트로놈 · 리허설 · 봉사 로스터", 26, 700, "#d9d4ff", "-0.03em") + \
    text(52, 306, "곡 코드·BPM 메모 · 파트별 리허설 체크리스트 · 홈 화면 위젯 2종", 21, 600, "#bdb9dd", "-0.01em") + \
    text(52, 340, "오프라인 동작 · 광고 없음 · 회원가입 없음 · 기록은 기기 안에만", 21, 600, "#bdb9dd", "-0.01em") + \
    chip(52, 390, 116, 48, "예배 콘티", 19) + chip(178, 390, 104, 48, "키 이조", 19) + \
    chip(292, 390, 104, 48, "메트로놈", 19) + chip(406, 390, 140, 48, "리허설·피드백", 19) + \
    chip(556, 390, 128, 48, "봉사 로스터", 19) + \
    phone("phone-3-conti-detail-light.png", 796, 100, 200, 356)

# ── 카드뉴스 ① 예배 콘티·세트리스트 ───────────────────────────────────────
CARD1 = DEFS + """
<rect width="1080" height="1080" fill="url(#bg)"/>
<rect width="1080" height="1080" fill="url(#lines)"/>
<rect width="1080" height="1080" fill="url(#g1)"/>
""" + badge(72, 68, "1 / 3") + \
    text(72, 202, "예배 순서를 짜고,", 62, 800) + \
    text(72, 282, "예상 시간까지 자동 합산", 58, 800, "#c5bcff") + \
    text(74, 348, "찬양·기도·봉독·봉헌·말씀·축도·광고. 순서를 위아래로 옮기고 총 소요시간을 한눈에.", 24, 600, "#c9c6e8", "-0.01em") + \
    phone("phone-1-today-light.png", 58, 408, 330, 587) + \
    phone("phone-3-conti-detail-light.png", 418, 438, 300, 533) + \
    card_box(752, 432, 268, 156, "예배 콘티", ["날짜별 순서 · 이동·삭제", "예상 총 소요시간 합산"]) + \
    card_box(752, 602, 268, 156, "순서 추가", ["곡 라이브러리에서 고르기", "직접 입력 · 기도·말씀"], "#f3e6c8") + \
    card_box(752, 772, 268, 156, "원탭 공유", ["카톡·단톡방으로 콘티 전송", "키·BPM·시간·메모 포함"], "#f3e6c8") + \
    text(72, 1036, "찬양팀 다이어리 · 예배 콘티", 24, 700, "#a9a5cf", "-0.01em")

# ── 카드뉴스 ② 키 이조 · 메트로놈 ─────────────────────────────────────────
CARD2 = DEFS + """
<rect width="1080" height="1080" fill="url(#bg)"/>
<rect width="1080" height="1080" fill="url(#lines)"/>
<rect width="1080" height="1080" fill="url(#g2)"/>
""" + badge(72, 68, "2 / 3") + \
    text(72, 202, "반음만 누르면", 62, 800) + \
    text(72, 282, "코드 진행이 따라 옮겨요", 56, 800, "#c5bcff") + \
    text(74, 348, "원키·인도키·BPM·박자·코드 진행을 저장하고, ±버튼으로 키와 코드를 실시간 변환.", 24, 600, "#c9c6e8", "-0.01em") + \
    phone("phone-5-song-detail-light.png", 58, 408, 330, 587) + \
    phone("phone-6-song-transposed-light.png", 418, 438, 300, 533) + \
    card_box(752, 432, 268, 156, "키 이조 도우미", ["± 반음 실시간 변환", "슬래시·괄호 코드도"]) + \
    card_box(752, 602, 268, 156, "메트로놈", ["Web Audio 클릭", "BPM ±5 · 박자 선택"], "#f3e6c8") + \
    card_box(752, 772, 268, 156, "곡 라이브러리", ["코드·BPM·메모·링크", "검색 · 키 필터"], "#f3e6c8") + \
    text(72, 1036, "찬양팀 다이어리 · 키 이조 · 메트로놈", 24, 700, "#a9a5cf", "-0.01em")

# ── 카드뉴스 ③ 리허설 체크리스트 · 봉사 로스터 ────────────────────────────
CARD3 = DEFS + """
<rect width="1080" height="1080" fill="url(#bg)"/>
<rect width="1080" height="1080" fill="url(#lines)"/>
<rect width="1080" height="1080" fill="url(#g1)"/>
""" + badge(72, 68, "3 / 3") + \
    text(72, 202, "리허설 준비와", 62, 800) + \
    text(72, 282, "봉사 순번표를 한곳에", 58, 800, "#c5bcff") + \
    text(74, 348, "파트별 체크리스트·메모·잘된 점/개선할 점. 월간 봉사 횟수까지 자동 집계.", 24, 600, "#c9c6e8", "-0.01em") + \
    phone("phone-8-rehearsal-light.png", 58, 408, 330, 587) + \
    phone("phone-9-roster-light.png", 418, 438, 300, 533) + \
    card_box(752, 432, 268, 156, "파트 체크리스트", ["인도·보컬·일렉·어쿠스틱", "건반·베이스·드럼·음향·자막"]) + \
    card_box(752, 602, 268, 156, "예배 후 피드백", ["잘된 점 · 개선할 점", "지난 피드백 다시 보기"], "#f3e6c8") + \
    card_box(752, 772, 268, 156, "봉사 로스터", ["대타·변경 메모", "월간 봉사 횟수 집계"], "#f3e6c8") + \
    text(72, 1036, "찬양팀 다이어리 · v1.0.0 · 교회 다이어리 패밀리 3호", 24, 700, "#a9a5cf", "-0.01em")

# ── 홈 화면 위젯 목업 1080×1180 ───────────────────────────────────────────
WIDGET_MOCK = DEFS + """
<rect width="1080" height="1180" fill="url(#bg)"/>
<rect width="1080" height="1180" fill="url(#lines)"/>
<rect width="1080" height="1180" fill="url(#g1)"/>
""" + badge(72, 64, "홈 화면 위젯 2종") + \
    text(72, 190, "휴대폰을 켜면", 60, 800) + \
    text(72, 266, "다음 예배 콘티가 먼저 보여요", 52, 800, "#c5bcff") + \
    text(74, 330, "위젯을 누르면 앱 콘티·리허설·로스터 화면으로 바로 이동합니다.", 24, 600, "#c9c6e8", "-0.01em") + \
    '<clipPath id="wclip"><rect x="72" y="392" width="936" height="374" rx="30"/></clipPath>' + \
    '<image x="72" y="392" width="936" height="374" preserveAspectRatio="xMidYMid slice" clip-path="url(#wclip)" href="%s"/>' % WIDGET_IMG + \
    phone("phone-13-today-dark.png", 72, 800, 260, 344) + \
    phone("phone-17-roster-dark.png", 372, 800, 260, 344) + \
    card_box(672, 800, 336, 150, "위젯 4×2 · 오늘의 예배", ["오늘 날짜 · 다음 예배 D-day", "콘티 곡과 키·BPM · 리허설·봉사"]) + \
    card_box(672, 968, 336, 150, "위젯 4×1 · 예배 요약", ["다음 예배 이름·시간·곡 수·예상 시간", "봉사 배정 · 리허설 현황"], "#f3e6c8") + \
    text(72, 1150, "찬양팀 다이어리 · 안드로이드 홈 화면 위젯", 22, 700, "#a9a5cf", "-0.01em")


def render(page, svg_inner, w, h, path):
    html = ('<!DOCTYPE html><html><head><meta charset="utf-8"><style>'
            'html,body{margin:0;padding:0;width:%dpx;height:%dpx;overflow:hidden;background:#0b0a18}'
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
        render(page, BANNER_1080, 1080, 1080, os.path.join(OUT, "banner_worship_1080.png"))
        render(page, FEATURE, 1024, 578, os.path.join(GFX, "feature-graphic.png"))
        render(page, CARD1, 1080, 1080, os.path.join(OUT, "promo_card_01.png"))
        render(page, CARD2, 1080, 1080, os.path.join(OUT, "promo_card_02.png"))
        render(page, CARD3, 1080, 1080, os.path.join(OUT, "promo_card_03.png"))
        render(page, WIDGET_MOCK, 1080, 1180, os.path.join(OUT, "widget_home_mockup.png"))
        browser.close()
    shutil.copyfile(os.path.join(APP, "icons", "icon-512.png"), os.path.join(OUT, "icon-512-square.png"))
    print("완료")


if __name__ == "__main__":
    main()
