#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""다음세대 다이어리 — 앱 아이콘 · 안드로이드 런처 리소스 · 스플래시 생성.

실행: LD_LIBRARY_PATH=/workspace/work/syslibs/usr/lib/x86_64-linux-gnu python3 apps/nextgen-diary-kit/tools/render-assets.py
산출:
  nextgen-diary/icons/*.png                  (웹앱 PWA 아이콘)
  nextgen-diary-kit/graphics/icon-1024.png, icon-512-square.png
  nextgen-diary-kit/android-overlay/app/src/main/res/... (mipmap, splash, color)
"""
import os
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
ROOT = os.path.dirname(KIT)
APP = os.path.join(ROOT, "nextgen-diary")
ICONS = os.path.join(APP, "icons")
GFX = os.path.join(KIT, "graphics")
RES = os.path.join(KIT, "android-overlay", "app", "src", "main", "res")
os.makedirs(ICONS, exist_ok=True)
os.makedirs(GFX, exist_ok=True)
os.makedirs(os.path.join(RES, "values"), exist_ok=True)
os.makedirs(os.path.join(RES, "drawable"), exist_ok=True)

BG = "#1c5b49"

# 햇살 아래 새싹이 자라는 다이어리 한 장 — 다음세대(아이들)와 말씀을 준비하는 교사
MOTIF = """
<g transform="translate(256 258)">
  <rect x="-118" y="-150" width="236" height="286" rx="38" fill="#fffdf6"/>
  <rect x="-118" y="-150" width="236" height="286" rx="38" fill="none" stroke="#ffffff" stroke-opacity=".55" stroke-width="4"/>
  <circle cx="66" cy="-108" r="27" fill="#e9a53d"/>
  <g stroke="#23745d" stroke-opacity=".22" stroke-width="12" stroke-linecap="round">
    <path d="M-72 98 H 44"/>
    <path d="M-72 64 H 72"/>
  </g>
  <path d="M0 36 V -32" fill="none" stroke="#23745d" stroke-width="15" stroke-linecap="round"/>
  <path d="M0 -26 C -44 -36 -66 -74 -58 -112 C -26 -102 -6 -70 0 -26 Z" fill="#2e9377"/>
  <path d="M0 -26 C 44 -36 66 -74 58 -112 C 26 -102 6 -70 0 -26 Z" fill="#62c7a4"/>
</g>
"""

DEFS = """
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#3aa384"/>
    <stop offset=".52" stop-color="#23745d"/>
    <stop offset="1" stop-color="#123a2f"/>
  </linearGradient>
  <radialGradient id="glow" cx=".82" cy=".12" r=".62">
    <stop offset="0" stop-color="#f0c572" stop-opacity=".46"/>
    <stop offset="1" stop-color="#f0c572" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="glow2" cx=".08" cy=".98" r=".55">
    <stop offset="0" stop-color="#8fe0c3" stop-opacity=".28"/>
    <stop offset="1" stop-color="#8fe0c3" stop-opacity="0"/>
  </radialGradient>
</defs>
"""


def rounded_svg(size):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 512 512">
      {DEFS}
      <rect width="512" height="512" rx="116" fill="url(#bg)"/>
      <rect width="512" height="512" rx="116" fill="url(#glow)"/>
      <rect width="512" height="512" rx="116" fill="url(#glow2)"/>
      <rect x="24" y="24" width="464" height="464" rx="98" fill="none" stroke="#ffffff" stroke-opacity=".30" stroke-width="3"/>
      {MOTIF}
    </svg>"""


def maskable_svg(size):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 512 512">
      {DEFS}
      <rect width="512" height="512" fill="url(#bg)"/>
      <rect width="512" height="512" fill="url(#glow)"/>
      <rect width="512" height="512" fill="url(#glow2)"/>
      <g transform="translate(256 256) scale(.78) translate(-256 -258)">{MOTIF}</g>
    </svg>"""


def apple_svg(size):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 512 512">
      {DEFS}
      <rect width="512" height="512" fill="url(#bg)"/>
      <rect width="512" height="512" fill="url(#glow)"/>
      <rect width="512" height="512" fill="url(#glow2)"/>
      <rect x="24" y="24" width="464" height="464" rx="98" fill="none" stroke="#ffffff" stroke-opacity=".30" stroke-width="3"/>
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
