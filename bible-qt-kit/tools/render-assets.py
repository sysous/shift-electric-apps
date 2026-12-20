#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""말씀 암송·QT 노트 — 앱 아이콘 · 안드로이드 런처 리소스 · 스플래시 생성.

실행: python3 bible-qt-kit/tools/render-assets.py
산출:
  bible-qt/icons/*.png                      (웹앱 PWA 아이콘)
  bible-qt-kit/graphics/icon-1024.png, icon-512-square.png
  bible-qt-kit/android-overlay/app/src/main/res/... (mipmap, splash, color)
"""
import os
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
ROOT = os.path.dirname(KIT)
APP = os.path.join(ROOT, "bible-qt")
ICONS = os.path.join(APP, "icons")
GFX = os.path.join(KIT, "graphics")
RES = os.path.join(KIT, "android-overlay", "app", "src", "main", "res")
os.makedirs(ICONS, exist_ok=True)
os.makedirs(GFX, exist_ok=True)
os.makedirs(os.path.join(RES, "values"), exist_ok=True)
os.makedirs(os.path.join(RES, "drawable"), exist_ok=True)

BG = "#4a5f30"

MOTIF = """
<g transform="translate(256 268) scale(1)">
  <g fill="none" stroke="#fcf6e6" stroke-width="15" stroke-linecap="round" stroke-linejoin="round">
    <path d="M0 -86 C-44 -116 -96 -122 -150 -114 V 112 C-96 104 -44 110 0 140 C44 110 96 104 150 112 V -114 C96 -122 44 -116 0 -86 Z"/>
    <path d="M0 -86 V 140"/>
  </g>
  <g fill="none" stroke="#fcf6e6" stroke-opacity=".55" stroke-width="10" stroke-linecap="round">
    <path d="M-112 -52 C-80 -56 -50 -52 -30 -40"/>
    <path d="M-112 -4 C-80 -8 -50 -4 -30 8"/>
    <path d="M-112 44 C-80 40 -50 44 -30 56"/>
    <path d="M34 -40 C54 -52 82 -56 114 -52"/>
    <path d="M34 8 C54 -4 82 -8 114 -4"/>
    <path d="M34 56 C54 44 82 40 114 44"/>
  </g>
  <g fill="none" stroke="#e5b968" stroke-width="10" stroke-linecap="round">
    <path d="M0 -206 V -236"/>
    <path d="M-46 -194 L -62 -218"/>
    <path d="M46 -194 L 62 -218"/>
    <path d="M-70 -158 H -100"/>
    <path d="M70 -158 H 100"/>
  </g>
  <circle cx="0" cy="-160" r="20" fill="#e5b968"/>
</g>
"""

DEFS = """
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#6a8549"/>
    <stop offset=".55" stop-color="#4d6332"/>
    <stop offset="1" stop-color="#33451f"/>
  </linearGradient>
  <radialGradient id="glow" cx=".5" cy=".26" r=".62">
    <stop offset="0" stop-color="#fff3cf" stop-opacity=".30"/>
    <stop offset="1" stop-color="#fff3cf" stop-opacity="0"/>
  </radialGradient>
</defs>
"""


def rounded_svg(size):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 512 512">
      {DEFS}
      <rect width="512" height="512" rx="116" fill="url(#bg)"/>
      <rect width="512" height="512" rx="116" fill="url(#glow)"/>
      {MOTIF}
    </svg>"""


def maskable_svg(size):
    # 안전 영역(가운데 80%) 안에 모티프가 들어오도록 전체를 0.78배로
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 512 512">
      {DEFS}
      <rect width="512" height="512" fill="url(#bg)"/>
      <rect width="512" height="512" fill="url(#glow)"/>
      <g transform="translate(256 256) scale(.78) translate(-256 -268)">{MOTIF}</g>
    </svg>"""


def apple_svg(size):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 512 512">
      {DEFS}
      <rect width="512" height="512" fill="url(#bg)"/>
      <rect width="512" height="512" fill="url(#glow)"/>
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
    bg = Image.new("RGB", (size, size), "#f3eee0")
    icon = Image.open(os.path.join(ICONS, "icon-512.png")).convert("RGBA")
    inner = 420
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
