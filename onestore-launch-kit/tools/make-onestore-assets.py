#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""원스토어(ONE store) 등록 규격 이미지 생성기.

플레이스토어용 원본(playstore-launch-kit/graphics, screenshots)을
원스토어 규격으로 변환해 onestore-launch-kit/ 아래에 저장한다.

원스토어 규격(공식 문서 기준)
  · 그래픽 이미지(피처) : 1024 x 578, JPG/PNG
  · 대표 아이콘        : 512 x 512, JPG/PNG
  · 스크린샷           : 2~8장, 1300 x 1300px 이하, 장당 1MB 이하, JPG/PNG
                         (권장 세로 720 x 1280)

변환 방식
  · 피처: 1024x500 원본은 세로가 78px 모자란다. 늘리면 글자가 찌그러지므로
    위/아래 배경 띠를 원본 가장자리 40px 을 세로로 이어 붙여 자연스럽게 채운다.
  · 스크린샷: 1080x1920 -> 720x1280 (같은 9:16 비율, LANCZOS).

실행: python3 tools/make-onestore-assets.py   (apps/onestore-launch-kit 기준)
"""
import os
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.abspath(os.path.join(HERE, '..'))          # apps/onestore-launch-kit
ROOT = os.path.abspath(os.path.join(KIT, '..'))          # apps/
SRC = os.path.join(ROOT, 'playstore-launch-kit')
OUT_G = os.path.join(KIT, 'graphics')
OUT_S = os.path.join(KIT, 'screenshots')

TARGET_W, TARGET_H = 1024, 578          # 원스토어 그래픽 이미지
SHOT_W, SHOT_H = 720, 1280              # 원스토어 권장 세로 스크린샷
MAX_BYTES = 1_000_000                   # 장당 1MB

# 원스토어에 올릴 스크린샷 순서(2~8장). 앱의 핵심 가치가 첫 장에 보이게.
# ※ phone-6/7(전기계산기·차단기)은 **다른 앱(electric-calc)** 화면이라 넣지 않는다.
#   상품과 무관한 스크린샷은 원스토어 검증에서 '메타데이터 부적합'으로 반려될 수 있다.
SHOTS = [
    ('phone-2-calendar.png', '01-달력-D-day.png'),
    ('phone-1-onboarding.png', '02-패턴-선택.png'),
    ('phone-3-day-sheet.png', '03-하루만-변경-메모.png'),
    ('phone-4-pattern-sheet.png', '04-패턴-목록.png'),
    ('phone-5-dark.png', '05-다크모드.png'),
]


def feature_graphic():
    src = Image.open(os.path.join(SRC, 'graphics', 'feature-graphic.png')).convert('RGB')
    w, h = src.size
    assert (w, h) == (1024, 500), f'예상과 다른 원본 크기: {w}x{h}'
    pad = TARGET_H - h                    # 78
    top = pad // 2                        # 39
    bot = pad - top                       # 39
    edge = 40
    band_top = src.crop((0, 0, w, edge)).resize((w, top), Image.LANCZOS)
    band_bot = src.crop((0, h - edge, w, h)).resize((w, bot), Image.LANCZOS)
    canvas = Image.new('RGB', (TARGET_W, TARGET_H))
    canvas.paste(band_top, (0, 0))
    canvas.paste(src, (0, top))
    canvas.paste(band_bot, (0, top + h))
    out = os.path.join(OUT_G, 'feature-graphic-1024x578.png')
    canvas.save(out, 'PNG', optimize=True)
    return out, canvas.size


def icon():
    src = Image.open(os.path.join(SRC, 'graphics', 'icon-512.png')).convert('RGB')
    out = os.path.join(OUT_G, 'icon-512.png')
    src.save(out, 'PNG', optimize=True)
    return out, src.size


def screenshots():
    made = []
    for src_name, out_name in SHOTS:
        p = os.path.join(SRC, 'screenshots', src_name)
        if not os.path.exists(p):
            print(f'  ! 없음: {src_name}')
            continue
        im = Image.open(p).convert('RGB')
        im = im.resize((SHOT_W, SHOT_H), Image.LANCZOS)
        out = os.path.join(OUT_S, out_name)
        im.save(out, 'PNG', optimize=True)
        size = os.path.getsize(out)
        if size > MAX_BYTES:                       # 1MB 넘으면 JPEG 로 낮춘다
            out = out[:-4] + '.jpg'
            im.save(out, 'JPEG', quality=90, optimize=True, progressive=True)
            size = os.path.getsize(out)
        made.append((os.path.basename(out), im.size, size))
    return made


def main():
    os.makedirs(OUT_G, exist_ok=True)
    os.makedirs(OUT_S, exist_ok=True)

    out, size = feature_graphic()
    print(f'그래픽 이미지: {out}  {size[0]}x{size[1]}  {os.path.getsize(out)/1024:.0f}KB')

    out, size = icon()
    print(f'대표 아이콘  : {out}  {size[0]}x{size[1]}  {os.path.getsize(out)/1024:.0f}KB')

    print('스크린샷:')
    for name, size, nbytes in screenshots():
        print(f'  {name}  {size[0]}x{size[1]}  {nbytes/1024:.0f}KB')


if __name__ == '__main__':
    main()
