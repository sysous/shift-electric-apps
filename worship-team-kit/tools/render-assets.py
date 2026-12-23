#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""찬양팀 다이어리 — 앱 아이콘 · 안드로이드 런처 리소스 · 스플래시 생성.

실행: LD_LIBRARY_PATH=/workspace/work/syslibs/usr/lib/x86_64-linux-gnu python3 worship-team-kit/tools/render-assets.py
산출:
  worship-team/icons/*.png                  (웹앱 PWA 아이콘)
  worship-team-kit/graphics/icon-1024.png, icon-512-square.png
  worship-team-kit/android-overlay/app/src/main/res/... (mipmap, splash, color)
"""
import os
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
ROOT = os.path.dirname(KIT)
APP = os.path.join(ROOT, "worship-team")
ICONS = os.path.join(APP, "icons")
GFX = os.path.join(KIT, "graphics")
RES = os.path.join(KIT, "android-overlay", "app", "src", "main", "res")
os.makedirs(ICONS, exist_ok=True)
os.makedirs(GFX, exist_ok=True)
os.makedirs(os.path.join(RES, "values"), exist_ok=True)
os.makedirs(os.path.join(RES, "drawable"), exist_ok=True)

BG = "#16152c"

MOTIF = """
<g transform="translate(256 260)">
  <rect x="-146" y="-168" width="292" height="324" rx="46" fill="#fbfaff"/>
  <rect x="-146" y="-168" width="292" height="324" rx="46" fill="none" stroke="#a79bff" stroke-opacity=".5" stroke-width="4"/>
  <g stroke="#5b4bd6" stroke-opacity=".22" stroke-width="10" stroke-linecap="round">
    <path d="M-96 -110 H 96"/>
    <path d="M-96 -64 H 96"/>
    <path d="M-96 102 H 30"/>
  </g>
  <g transform="translate(-4 -6)">
    <path d="M-30 18 V -108 L 66 -128 V 0" fill="none" stroke="#5b4bd6" stroke-width="18" stroke-linecap="round" stroke-linejoin="round"/>
    <path d="M-30 -108 L 66 -128" stroke="#c99a44" stroke-width="22" stroke-linecap="round"/>
    <ellipse cx="-46" cy="30" rx="30" ry="22" transform="rotate(-18 -46 30)" fill="#5b4bd6"/>
    <ellipse cx="50" cy="12" rx="30" ry="22" transform="rotate(-18 50 12)" fill="#5b4bd6"/>
  </g>
  <rect x="54" y="78" width="62" height="42" rx="21" fill="#c99a44"/>
  <text x="85" y="109" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="27" font-weight="700" fill="#ffffff">D</text>
</g>
"""

DEFS = """
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#4a3cc0"/>
    <stop offset=".52" stop-color="#1f1a4e"/>
    <stop offset="1" stop-color="#0b0a18"/>
  </linearGradient>
  <radialGradient id="glow" cx=".5" cy=".2" r=".68">
    <stop offset="0" stop-color="#a79bff" stop-opacity=".42"/>
    <stop offset="1" stop-color="#a79bff" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="glow2" cx=".92" cy=".96" r=".5">
    <stop offset="0" stop-color="#c99a44" stop-opacity=".30"/>
    <stop offset="1" stop-color="#c99a44" stop-opacity="0"/>
  </radialGradient>
</defs>
"""


def rounded_svg(size):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 512 512">
      {DEFS}
      <rect width="512" height="512" rx="116" fill="url(#bg)"/>
      <rect width="512" height="512" rx="116" fill="url(#glow)"/>
      <rect width="512" height="512" rx="116" fill="url(#glow2)"/>
      <rect x="24" y="24" width="464" height="464" rx="98" fill="none" stroke="#a79bff" stroke-opacity=".45" stroke-width="3"/>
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
      <rect x="24" y="24" width="464" height="464" rx="98" fill="none" stroke="#a79bff" stroke-opacity=".45" stroke-width="3"/>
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
