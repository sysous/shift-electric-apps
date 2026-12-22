#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""사역 다이어리 — 앱 아이콘 · 안드로이드 런처 리소스 · 스플래시 생성.

실행: LD_LIBRARY_PATH=/workspace/work/syslibs/usr/lib/x86_64-linux-gnu python3 pastor-ministry-kit/tools/render-assets.py
산출:
  pastor-ministry/icons/*.png                  (웹앱 PWA 아이콘)
  pastor-ministry-kit/graphics/icon-1024.png, icon-512-square.png
  pastor-ministry-kit/android-overlay/app/src/main/res/... (mipmap, splash, color)
"""
import os
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
ROOT = os.path.dirname(KIT)
APP = os.path.join(ROOT, "pastor-ministry")
ICONS = os.path.join(APP, "icons")
GFX = os.path.join(KIT, "graphics")
RES = os.path.join(KIT, "android-overlay", "app", "src", "main", "res")
os.makedirs(ICONS, exist_ok=True)
os.makedirs(GFX, exist_ok=True)
os.makedirs(os.path.join(RES, "values"), exist_ok=True)
os.makedirs(os.path.join(RES, "drawable"), exist_ok=True)

BG = "#0e1c30"

MOTIF = """
<g transform="translate(256 276)">
  <!-- open diary pages -->
  <path d="M0 -70 C-44 -96 -102 -102 -156 -92 V 96 C-102 86 -44 92 0 118 C44 92 102 86 156 96 V -92 C102 -102 44 -96 0 -70 Z" fill="#f7f1e2"/>
  <path d="M0 -70 C-44 -96 -102 -102 -156 -92 V 96 C-102 86 -44 92 0 118 Z" fill="#ebe0c8"/>
  <path d="M0 -70 V 118" stroke="#12233d" stroke-opacity=".30" stroke-width="5" stroke-linecap="round"/>
  <!-- left page: care heart + lines -->
  <path d="M-86 -22 c-10 -12 -28 -6 -28 8 c0 14 20 24 28 32 c8 -8 28 -18 28 -32 c0 -14 -18 -20 -28 -8 z" fill="none" stroke="#1e7a5e" stroke-width="7" stroke-linejoin="round"/>
  <g fill="none" stroke="#a9813a" stroke-opacity=".66" stroke-width="6" stroke-linecap="round">
    <path d="M-124 34 C-100 29 -76 32 -52 42"/>
    <path d="M-124 62 C-100 57 -76 60 -52 70"/>
  </g>
  <!-- right page: lines -->
  <g fill="none" stroke="#a9813a" stroke-opacity=".66" stroke-width="6" stroke-linecap="round">
    <path d="M52 -40 C76 -50 104 -54 128 -48"/>
    <path d="M52 -8 C76 -18 104 -22 128 -16"/>
    <path d="M52 24 C76 14 104 10 128 16"/>
    <path d="M52 56 C76 46 104 42 128 48"/>
  </g>
  <!-- shepherd staff (gold) on the right -->
  <path d="M142 -96 C162 -118 186 -104 186 -82 C186 -64 168 -56 156 -68" fill="none" stroke="#e0bb6e" stroke-width="9" stroke-linecap="round"/>
  <path d="M156 -68 L156 76" fill="none" stroke="#e0bb6e" stroke-width="9" stroke-linecap="round"/>
  <!-- emerald ribbon bookmark -->
  <path d="M-15 104 H 15 V 176 L 0 161 L -15 176 Z" fill="#2b9a77"/>
  <path d="M-15 104 H 15" stroke="#145a45" stroke-width="3"/>
  <!-- gold cross in circle -->
  <g transform="translate(0 -148)">
    <circle cx="0" cy="-6" r="43" fill="#12233d" fill-opacity=".55" stroke="#d8b467" stroke-opacity=".55" stroke-width="2.5"/>
    <path d="M0 -34 V 26 M-21 -12 H 21" fill="none" stroke="#e0bb6e" stroke-width="10" stroke-linecap="round"/>
  </g>
</g>
"""

DEFS = """
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#234673"/>
    <stop offset=".52" stop-color="#12233d"/>
    <stop offset="1" stop-color="#08121f"/>
  </linearGradient>
  <radialGradient id="glow" cx=".5" cy=".22" r=".66">
    <stop offset="0" stop-color="#e0bb6e" stop-opacity=".30"/>
    <stop offset="1" stop-color="#e0bb6e" stop-opacity="0"/>
  </radialGradient>
</defs>
"""


def rounded_svg(size):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 512 512">
      {DEFS}
      <rect width="512" height="512" rx="116" fill="url(#bg)"/>
      <rect width="512" height="512" rx="116" fill="url(#glow)"/>
      <rect x="24" y="24" width="464" height="464" rx="98" fill="none" stroke="#d8b467" stroke-opacity=".5" stroke-width="3"/>
      {MOTIF}
    </svg>"""


def maskable_svg(size):
    # 안전 영역(가운데 80%) 안에 모티프가 들어오도록 전체를 0.78배로
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 512 512">
      {DEFS}
      <rect width="512" height="512" fill="url(#bg)"/>
      <rect width="512" height="512" fill="url(#glow)"/>
      <g transform="translate(256 256) scale(.78) translate(-256 -258)">{MOTIF}</g>
    </svg>"""


def apple_svg(size):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 512 512">
      {DEFS}
      <rect width="512" height="512" fill="url(#bg)"/>
      <rect width="512" height="512" fill="url(#glow)"/>
      <rect x="24" y="24" width="464" height="464" rx="98" fill="none" stroke="#d8b467" stroke-opacity=".5" stroke-width="3"/>
      {MOTIF}
    </svg>"""


def render_svgs():
    jobs = [
        ("icon-1024.png", rounded_svg(1024), 1024, ICONS),
        ("icon-512.png", rounded_svg(512), 512, ICONS),
        ("icon-192.png", rounded_svg(192), 192, ICONS),
        ("icon-maskable-512.png", maskable_svg(512), 512, ICONS),
        ("icon-maskable-192.png", maskable_svg(192), 192, ICONS),
        ("apple-touch-icon.png", apple_svg(180), 180, ICONS),
        ("icon-1024.png", rounded_svg(1024), 1024, GFX),
        ("icon-512-square.png", apple_svg(512), 512, GFX),
    ]
    with sync_playwright() as p:
        b = p.chromium.launch()
        for name, svg, size, out in jobs:
            page = b.new_page(viewport={"width": size, "height": size}, device_scale_factor=1)
            page.set_content(
                "<html><body style='margin:0;background:transparent'>" + svg + "</body></html>")
            page.screenshot(path=os.path.join(out, name), omit_background=True,
                            clip={"x": 0, "y": 0, "width": size, "height": size})
            page.close()
        b.close()
    print("SVG 아이콘 렌더 완료")


def rounded(img, size, radius_ratio=0.22, circle=False):
    im = img.convert("RGBA").resize((size, size), Image.LANCZOS)
    mask = Image.new("L", (size * 4, size * 4), 0)
    d = ImageDraw.Draw(mask)
    if circle:
        d.ellipse((0, 0, size * 4 - 1, size * 4 - 1), fill=255)
    else:
        d.rounded_rectangle((0, 0, size * 4 - 1, size * 4 - 1),
                            radius=int(size * 4 * radius_ratio), fill=255)
    mask = mask.resize((size, size), Image.LANCZOS)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(im, (0, 0), mask)
    return out


def foreground(size):
    im = Image.open(os.path.join(ICONS, "icon-maskable-512.png")).convert("RGBA")
    inner = int(size * 0.86)
    im = im.resize((inner, inner), Image.LANCZOS)
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    canvas.paste(im, ((size - inner) // 2, (size - inner) // 2), im)
    return canvas


def make_splash():
    size = 1440
    bg = Image.new("RGB", (size, size), BG)
    icon = Image.open(os.path.join(ICONS, "icon-512.png")).convert("RGBA")
    inner = 400
    icon = icon.resize((inner, inner), Image.LANCZOS)
    bg.paste(icon, ((size - inner) // 2, (size - inner) // 2), icon)
    out = os.path.join(RES, "drawable", "splash.png")
    bg.save(out)
    return out


def android_res():
    icon = Image.open(os.path.join(ICONS, "icon-512.png")).convert("RGBA")
    mask = Image.open(os.path.join(ICONS, "icon-maskable-512.png")).convert("RGBA")
    launcher = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}
    fg = {"mdpi": 108, "hdpi": 162, "xhdpi": 216, "xxhdpi": 324, "xxxhdpi": 432}
    made = 0
    for dpi, px in launcher.items():
        folder = os.path.join(RES, "mipmap-" + dpi)
        os.makedirs(folder, exist_ok=True)
        rounded(icon, px).save(os.path.join(folder, "ic_launcher.png"))
        rounded(mask, px, circle=True).save(os.path.join(folder, "ic_launcher_round.png"))
        foreground(fg[dpi]).save(os.path.join(folder, "ic_launcher_foreground.png"))
        made += 3
    with open(os.path.join(RES, "values", "ic_launcher_background.xml"), "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="utf-8"?>\n<resources>\n'
                '    <color name="ic_launcher_background">%s</color>\n</resources>\n' % BG)
    sp = make_splash()
    print("안드로이드 리소스 완료 — 아이콘 %d개 + %s" % (made, sp))


if __name__ == "__main__":
    render_svgs()
    android_res()
