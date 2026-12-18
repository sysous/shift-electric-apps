#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""졸업까지 — 안드로이드 런처 아이콘(mipmap) 생성.

그래픽 원본(graphics/icon-1024.png)과 마스커블 아이콘에서 밀도별 PNG 를 만듭니다.
실행: python3 launch-kit/grad-credit/tools/render-android-icons.py
"""
import os
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
ROOT = os.path.dirname(KIT)
APP = os.path.join(ROOT, "grad-credit")
SRC_SQUARE = os.path.join(KIT, "graphics", "icon-1024.png")
SRC_ROUND = os.path.join(APP, "icons", "icon-maskable-512.png")
SRC_ICON = os.path.join(APP, "icons", "icon-512.png")
RES = os.path.join(KIT, "android-overlay", "app", "src", "main", "res")

LAUNCHER = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}
FOREGROUND = {"mdpi": 108, "hdpi": 162, "xhdpi": 216, "xxhdpi": 324, "xxxhdpi": 432}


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
    """적응형 아이콘 전경 — 안전 영역(66%)에 맞춰 축소하고 투명 배경."""
    im = Image.open(SRC_ROUND).convert("RGBA")
    inner = int(size * 0.78)
    im = im.resize((inner, inner), Image.LANCZOS)
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    canvas.paste(im, ((size - inner) // 2, (size - inner) // 2), im)
    return canvas


def main():
    square = Image.open(SRC_SQUARE)
    icon = Image.open(SRC_ICON)
    made = []
    for dpi, px in LAUNCHER.items():
        folder = os.path.join(RES, "mipmap-" + dpi)
        os.makedirs(folder, exist_ok=True)
        rounded(icon, px).save(os.path.join(folder, "ic_launcher.png"))
        rounded(square, px, circle=True).save(os.path.join(folder, "ic_launcher_round.png"))
        foreground(FOREGROUND[dpi]).save(os.path.join(folder, "ic_launcher_foreground.png"))
        made += [os.path.join("mipmap-" + dpi, f) for f in
                 ("ic_launcher.png", "ic_launcher_round.png", "ic_launcher_foreground.png")]

    os.makedirs(os.path.join(RES, "values"), exist_ok=True)
    with open(os.path.join(RES, "values", "ic_launcher_background.xml"), "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="utf-8"?>\n<resources>\n'
                '    <color name="ic_launcher_background">#0F766E</color>\n</resources>\n')

    print("완료 — %d개 아이콘" % len(made))
    for m in made:
        print("  ", m)


if __name__ == "__main__":
    main()
