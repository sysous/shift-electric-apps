#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""현장 전기·안전 계산기 — 안드로이드 런처 아이콘(mipmap) · 스플래시 생성.

웹앱 아이콘(electric-calc/icons/icon-512.png, maskable-512.png)에서 밀도별 PNG 를 만듭니다.
실행: python3 electric-calc-kit/tools/render-android-icons.py
"""
import os
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
ROOT = os.path.dirname(KIT)
APP = os.path.join(ROOT, "electric-calc")
SRC_ICON = os.path.join(APP, "icons", "icon-512.png")
SRC_ROUND = os.path.join(APP, "icons", "icon-maskable-512.png")
RES = os.path.join(KIT, "android-overlay", "app", "src", "main", "res")

LAUNCHER = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}
FOREGROUND = {"mdpi": 108, "hdpi": 162, "xhdpi": 216, "xxhdpi": 324, "xxxhdpi": 432}
BG = "#0A1428"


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
    """적응형 아이콘 전경 — 안전 영역(78%)에 맞춰 축소."""
    im = Image.open(SRC_ROUND).convert("RGBA")
    inner = int(size * 0.80)
    im = im.resize((inner, inner), Image.LANCZOS)
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    canvas.paste(im, ((size - inner) // 2, (size - inner) // 2), im)
    return canvas


def make_splash():
    size = 1440
    bg = Image.new("RGB", (size, size), BG)
    icon = Image.open(SRC_ICON).convert("RGBA")
    inner = 430
    icon = icon.resize((inner, inner), Image.LANCZOS)
    mask = Image.new("L", (inner * 4, inner * 4), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, inner * 4 - 1, inner * 4 - 1),
                                           radius=int(inner * 4 * 0.24), fill=255)
    mask = mask.resize((inner, inner), Image.LANCZOS)
    bg.paste(icon, ((size - inner) // 2, (size - inner) // 2), mask)
    out = os.path.join(RES, "drawable", "splash.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bg.save(out)
    return out


def main():
    icon = Image.open(SRC_ICON)
    square = Image.open(SRC_ROUND)
    made = []
    for dpi, px in LAUNCHER.items():
        folder = os.path.join(RES, "mipmap-" + dpi)
        os.makedirs(folder, exist_ok=True)
        rounded(icon, px).save(os.path.join(folder, "ic_launcher.png"))
        rounded(square, px, circle=True).save(os.path.join(folder, "ic_launcher_round.png"))
        foreground(FOREGROUND[dpi]).save(os.path.join(folder, "ic_launcher_foreground.png"))
        made += [os.path.join("mipmap-" + dpi, f) for f in
                 ("ic_launcher.png", "ic_launcher_round.png", "ic_launcher_foreground.png")]
    with open(os.path.join(RES, "values", "ic_launcher_background.xml"), "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="utf-8"?>\n<resources>\n'
                '    <color name="ic_launcher_background">%s</color>\n</resources>\n' % BG)
    sp = make_splash()
    print("완료 — 아이콘 %d개 + %s" % (len(made), sp))


if __name__ == "__main__":
    main()
