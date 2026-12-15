#!/usr/bin/env python3
"""위젯 헤더 아이콘(⚙ 설정 · ↻ 새로고침) PNG 생성기.

왜 벡터(VectorDrawable) 대신 PNG 인가
  RemoteViews 는 런처가 자기 Context 로 inflate 한다. v1.1.0 에서 위젯이 통째로
  "로드할 수 없습니다" 가 된 사고 뒤로는, 위젯 레이아웃에는 가장 단순한 리소스만 쓴다.
  PNG 는 어느 API 레벨에서나 그대로 그려지고, 색은 ImageView.setColorFilter(int)
  (@RemotableViewMethod)로 입힌다 → 라이트/다크 테마에 맞춰 회색·흰색으로 바뀐다.

  python3 tools/gen-widget-icons.py
"""
import math
import os

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
RES = os.path.join(KIT, "android-overlay", "app", "src", "main", "res")

BASE_DP = 24
DENSITIES = {"mdpi": 1.0, "hdpi": 1.5, "xhdpi": 2.0, "xxhdpi": 3.0, "xxxhdpi": 4.0}
SS = 8          # supersampling — 8배로 그린 뒤 줄여서 가장자리를 부드럽게
WHITE = (255, 255, 255, 255)


def px(dp, scale):
    return int(round(dp * scale * SS))


def gear(size):
    """톱니 8개 + 가운데 구멍 — 설정 아이콘."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = size / 2.0
    n = 8
    r_out = size * 0.47
    r_in = size * 0.35
    step = 2 * math.pi / n
    pts = []
    for i in range(n):
        a = i * step - math.pi / 2            # 12시 방향부터
        # 톱니 하나 = 바깥 반지름 구간 → 안쪽 반지름 구간
        t0 = a - step * 0.20
        t1 = a + step * 0.20
        pts.append((c + r_out * math.cos(t0), c + r_out * math.sin(t0)))
        pts.append((c + r_out * math.cos(t1), c + r_out * math.sin(t1)))
        pts.append((c + r_in * math.cos(t1 + step * 0.10), c + r_in * math.sin(t1 + step * 0.10)))
    d.polygon(pts, fill=WHITE)
    # 가운데 구멍
    hole = size * 0.155
    d.ellipse([c - hole, c - hole, c + hole, c + hole], fill=(0, 0, 0, 0))
    return img


def refresh(size):
    """원형 화살표 — 새로고침 아이콘 (위쪽에 틈 + 화살촉)."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = size / 2.0
    r = size * 0.36
    w = size * 0.115
    # 위쪽(12시)에서 살짝 돌아간 곳에 틈을 둔다. 각도는 화면 기준(시계 방향).
    start = math.radians(-40)                 # 틈의 오른쪽 끝
    sweep = math.radians(312)
    pts = []
    for k in range(41):
        a = start + sweep * k / 40.0
        pts.append((c + r * math.cos(a), c + r * math.sin(a)))
    d.line(pts, fill=WHITE, width=int(round(w)), joint="curve")
    # 화살촉 — 진행 방향(반시계 끝)으로 뾰족하게
    a_end = start + sweep
    ex, ey = c + r * math.cos(a_end), c + r * math.sin(a_end)
    tang = (-math.sin(a_end), math.cos(a_end))
    norm = (math.cos(a_end), math.sin(a_end))
    head = size * 0.17
    half = size * 0.115
    d.polygon([
        (ex + tang[0] * head * 0.75, ey + tang[1] * head * 0.75),
        (ex - tang[0] * head * 0.15 + norm[0] * half, ey - tang[1] * head * 0.15 + norm[1] * half),
        (ex - tang[0] * head * 0.15 - norm[0] * half, ey - tang[1] * head * 0.15 - norm[1] * half),
    ], fill=WHITE)
    return img


def emit(name, draw_fn):
    for dens, scale in DENSITIES.items():
        big = px(BASE_DP, scale)
        img = draw_fn(big).resize((int(round(BASE_DP * scale)),) * 2, Image.LANCZOS)
        out_dir = os.path.join(RES, "drawable-" + dens)
        os.makedirs(out_dir, exist_ok=True)
        img.save(os.path.join(out_dir, name + ".png"))
        print("  drawable-%s/%s.png  %dx%d" % (dens, name, img.size[0], img.size[1]))


def main():
    print("위젯 헤더 아이콘 생성:")
    emit("ic_w_gear", gear)
    emit("ic_w_refresh", refresh)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
