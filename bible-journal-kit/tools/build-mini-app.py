#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""통독·기도 다이어리 — 피클 미니앱용 경량 페이지 생성 (mini-apps/bible-journal/index.html).

웹앱(단일 index.html)을 그대로 두고 미니앱 화면에 맞는 두 가지만 바꿉니다.
  1) privacy.html 링크 → 앱 안 시트(privacy-info)로 바꿈 (미니앱에는 privacy.html 파일이 없음)
  2) 첫 실행에 기록이 비어 있으면 예시 데이터(40일 통독 159장 · 기도 6개)를 자동으로 채움
실행: python3 apps/bible-journal-kit/tools/build-mini-app.py
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
ROOT = os.path.dirname(KIT)                       # apps/
WORK = os.path.dirname(ROOT)                      # workspace
SRC = os.path.join(ROOT, "bible-journal", "index.html")
OUT_DIR = os.path.join(WORK, "mini-apps", "bible-journal")
OUT = os.path.join(OUT_DIR, "index.html")
LIMIT = 135 * 1024

src = open(SRC, encoding="utf-8").read()

# 1) 방침 링크 → 시트 버튼 (미니앱에는 privacy.html 파일이 함께 가지 않음)
old_link = '<a class="btn btn-ghost sm" href="privacy.html" target="_blank" rel="noopener">보기</a>'
new_btn = '<button type="button" class="btn btn-ghost sm" data-act="privacy-info">보기</button>'
assert src.count(old_link) == 1, "privacy link not found"
src = src.replace(old_link, new_btn)

# 1-b) 서비스 워커 등록 제거 (미니앱 화면에는 sw.js 파일이 없어 404 가 남)
sw_line = "if ('serviceWorker' in navigator && !isNative()){"
assert src.count(sw_line) == 1, "sw register line not found"
src = src.replace(sw_line, "if (false && 'serviceWorker' in navigator && !isNative()){")

# 1-c) 미니앱 화면에서는 navigator.clipboard 가 막혀 있어 복사 대신 선택 시트를 바로 띄운다
old_copy = "function copyOrSelect(text){\n  copyText(text).then(function(ok){ if (ok) toast('복사했어요 — 카카오톡에 붙여넣어 보세요'); else showSelectSheet(text); });\n}"
assert src.count(old_copy) == 1, "copyOrSelect not found"
src = src.replace(old_copy, "function copyOrSelect(text){ showSelectSheet(text); }")

# 1-d) mini-app 경고(clipboard_blocked)를 없애기 위해 clipboard 분기 제거 (선택 시트로만 공유)
old_clip = "    if (navigator.clipboard && navigator.clipboard.writeText){"
assert src.count(old_clip) == 1, "clipboard branch not found"
src = src.replace(old_clip, "    if (false && navigator.clipboard && navigator.clipboard.writeText){")

# 2) 첫 실행 자동 예시 데이터
anchor = "/* 시작 */\nsettings = loadSettings();\nensureRounds();\napplyTheme();\nrenderAll();\n})();"
assert src.count(anchor) == 1, "init anchor not found"
seed = """/* 시작 */
settings = loadSettings();
ensureRounds();
applyTheme();
renderAll();
/* 미니앱 첫 실행 — 기록이 비어 있으면 예시 데이터로 채워 바로 둘러볼 수 있게 함 */
try {
  if (!getRaw('seeded') && isEmptyApp()){
    setRaw('seeded', '1');
    seedSample();
    settings = loadSettings();
    applyTheme(); renderAll();
  }
} catch(e){}
})();"""
src = src.replace(anchor, seed)

os.makedirs(OUT_DIR, exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    f.write(src)

size = os.path.getsize(OUT)
print("미니앱 페이지:", OUT, size, "bytes", "(%.1f KB)" % (size / 1024.0))
if size > LIMIT:
    raise SystemExit("135KB 초과: %d" % size)
