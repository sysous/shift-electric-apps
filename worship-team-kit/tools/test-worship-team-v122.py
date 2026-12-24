#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""찬양팀 다이어리 v1.2.2 — 오늘 탭 「악보 보기」 전체화면 개편 검수.

실행:
  LD_LIBRARY_PATH=/workspace/work/syslibs/usr/lib/x86_64-linux-gnu \\
    python3 apps/worship-team-kit/tools/test-worship-team-v121.py

검증 항목
  A) 정적 점검 — 버전 1.2.2 · versionCode 5 · 서비스워커 캐시 · privacy · 금지어 · v1.2.0 기능 유지
  B) 로컬 모드 390×844 라이트
     · 오늘 탭: 「다음 예배 콘티」 미리보기 제거 · 그 자리에 큰 「악보 보기」 카드(오늘 콘티 요약)
     · 카드 탭 → 전체화면(390×844 꽉 채움 · 어두운 무대 모드) 악보 뷰어
       곡 1(팀 공유 v2) → 2(이 기기 v1) → 3(악보 없음 빈 상태) → 4(팀 공유 v1)
       좌우 큰 버튼 · 하단 이전/다음 · 곡 칩 점프 · 키보드 ←/→/PageUp/PageDown/Esc
       가로 스와이프 · 화면 탭으로 조작 막대 숨김/표시 · 더블탭·핀치·+/− 확대·맞춤
       빈 상태에서 「다음 곡 →」 · 「악보 사진 올리기」로 바로 업로드 → 오늘 카드 「악보 4/4」 갱신
     · 곡 라이브러리 미등록 항목: 빈 카드 + 업로드 시 곡으로 저장·콘티 연결
     · 기존 기능 회귀: 콘티 탭·곡 상세·악보 확대 보기 시트
     · 콘솔 에러 0 · 페이지 에러 0 · 외부 요청 0(Firebase SDK 제외) · 가로 오버플로 0
  C) 다크 모드 390×844 — 오늘 카드·뷰어 표시 · 스크린샷
  D) 오늘 콘티 없음 → 가장 가까운 콘티 안내 문구와 함께 열림
  E) 콘티 자체가 없음 → 「오늘 콘티가 아직 없어요」 + 「콘티에서 새 예배 만들기」 이동
  F) 오늘 콘티에 찬양 곡 없음 → 「이 콘티에는 아직 찬양 곡이 없어요」 + 「콘티에서 순서 채우기」 이동
  스크린샷 (390×844 @2x → 780×1688): documents/app-upgrades/worship-team-v1.2.2/screenshots/
     v122-01-today-light.png · v122-02-today-dark.png · v122-03-fullscreen-sheet-viewer.png
     v122-04-fullscreen-empty-fallback.png (+ v122-05 chrome hidden, v122-06 fallback upcoming, v122-07 no setlist)
"""
import base64
import io
import json
import os
import re
import sys
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
ROOT = os.path.dirname(KIT)                  # apps/
WS = os.path.dirname(ROOT)                   # /workspace
APP_DIR = os.path.join(ROOT, "worship-team")
DOCS = os.path.join(WS, "documents", "app-upgrades", "worship-team-v1.2.2")
SHOTS = os.path.join(DOCS, "screenshots")
EVID = os.path.join(DOCS, "evidence")
SHEET_DIR = os.path.join(WS, "tmp", "worship-v121", "sheets")
os.makedirs(SHOTS, exist_ok=True)
os.makedirs(EVID, exist_ok=True)
os.makedirs(SHEET_DIR, exist_ok=True)

RESULTS = []
BASE_URL = None
ALLOWED_EXT_HOSTS = ("https://www.gstatic.com/firebasejs/", "https://identitytoolkit.googleapis.com/",
                     "https://firestore.googleapis.com/", "https://securetoken.googleapis.com/",
                     "https://firebaseinstallations.googleapis.com/", "https://worship-team-diary.firebaseapp.com/")


def check(cond, msg):
    ok = bool(cond)
    RESULTS.append((ok, msg))
    print(("PASS  " if ok else "FAIL  ") + msg)
    return ok


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass


def start_server():
    handler = partial(QuietHandler, directory=ROOT)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, "http://127.0.0.1:%d/worship-team/" % port


def mock_date_js(iso):
    return r"""
(function(){
  var _Date = Date;
  var FIXED = new _Date('%s').getTime();
  function MockDate(){
    if (arguments.length === 0) return new _Date(FIXED);
    if (arguments.length === 1) return new _Date(arguments[0]);
    if (arguments.length === 2) return new _Date(arguments[0], arguments[1]);
    if (arguments.length === 3) return new _Date(arguments[0], arguments[1], arguments[2]);
    if (arguments.length === 4) return new _Date(arguments[0], arguments[1], arguments[2], arguments[3]);
    if (arguments.length === 5) return new _Date(arguments[0], arguments[1], arguments[2], arguments[3], arguments[4]);
    if (arguments.length === 6) return new _Date(arguments[0], arguments[1], arguments[2], arguments[3], arguments[4], arguments[5]);
    return new _Date(arguments[0], arguments[1], arguments[2], arguments[3], arguments[4], arguments[5], arguments[6]);
  }
  MockDate.prototype = _Date.prototype;
  MockDate.now = function(){ return FIXED; };
  MockDate.parse = _Date.parse;
  MockDate.UTC = _Date.UTC;
  window.Date = MockDate;
})();
""" % iso


def ls(page, key):
    return page.evaluate("k => { try { return JSON.parse(localStorage.getItem('wt.' + k) || 'null'); } catch(e) { return null; } }", key)


def wait_until(page, js, timeout=8000, step=150):
    t0 = time.time()
    while (time.time() - t0) * 1000 < timeout:
        try:
            if page.evaluate(js):
                return True
        except Exception:
            pass
        page.wait_for_timeout(step)
    return False


def settle(page, ms=260):
    """토스트가 사라질 때까지 잠깐 기다린 뒤 스크롤을 맨 위로."""
    try:
        wait_until(page, "(function(){var t=document.getElementById('toast'); return !t || t.hidden;})()", 3500, 100)
    except Exception:
        pass
    page.wait_for_timeout(ms)


def shot(page, name):
    page.evaluate("() => { var t = document.querySelector('#toast'); if (t) t.hidden = true; }")
    page.wait_for_timeout(140)
    path = os.path.join(SHOTS, name)
    page.screenshot(path=path)
    im = Image.open(path)
    return im.size


def viewer_state(page):
    return page.evaluate("() => window.__worshipViewerState()")


def vx(page, js):
    return page.evaluate(js)


def drag(page, x0, y0, x1, y1, steps=8):
    page.mouse.move(x0, y0)
    page.mouse.down()
    page.mouse.move(x1, y1, steps=steps)
    page.mouse.up()
    page.wait_for_timeout(230)


def canvas_center(page):
    box = page.locator("#svCanvas").bounding_box()
    return box["x"] + box["width"] / 2.0, box["y"] + box["height"] / 2.0


def make_sheet(title, key, bpm, meter, section, color=(91, 75, 214), size=(1080, 1400)):
    """합성 악보 이미지(제목·키·BPM·박자·코드·가사·송폼 박스)."""
    w, h = size
    im = Image.new("RGB", (w, h), "white")
    d = ImageDraw.Draw(im)
    ft = ImageFont.truetype("/usr/share/fonts/pickle-hwp/NotoSerifCJKkr-Regular.ttf", 66)
    fm = ImageFont.truetype("/workspace/work/shorts-bethlehem/fonts/NanumGothic-Regular.ttf", 34)
    fb = ImageFont.truetype("/workspace/work/fonts_hp/NanumGothic-Bold.ttf", 30)
    bb = d.textbbox((0, 0), title, font=ft)
    d.text(((w - (bb[2] - bb[0])) / 2, 70), title, font=ft, fill=(20, 22, 30))
    d.text((90, 180), "Key: %s      ♩ = %s      %s" % (key, bpm, meter), font=fm, fill=(60, 60, 70))
    d.text((w - 300, 96), "작사 / 작곡  찬양팀", font=fb, fill=(90, 90, 100))
    y = 260
    chords = ["G          D/F#        Em          C", "C          G/B         Am7         D"]
    lyrics = ["빛으로 비추시네 어둔 밤 길 위에도", "주의 은혜 넘치니 내 영혼 노래하네"]
    for s in range(4):
        for i in range(5):
            d.line([(80, y + i * 14), (w - 80, y + i * 14)], fill=(205, 205, 215), width=2)
        y += 92
        d.text((90, y - 26), chords[s % 2], font=fb, fill=color)
        y += 26
        d.text((90, y), lyrics[s % 2], font=fm, fill=(30, 30, 40))
        y += 78
        d.rounded_rectangle([84, y, 152, y + 44], radius=6, fill=color)
        d.text((100, y + 6), section, font=fb, fill="white")
        y += 86
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=72)
    b64 = base64.b64encode(buf.getvalue()).decode()
    return "data:image/jpeg;base64," + b64, w, h


def prepare_images():
    img1, w, h = make_sheet("빛으로 비추시네", "D", 72, "4/4", "A")
    img2, _, _ = make_sheet("주의 은혜라", "G", 68, "3/4", "B", (30, 122, 114))
    img3, _, _ = make_sheet("천사 찬송하기를", "F", 84, "4/4", "A", (143, 101, 24))
    # 뷰어 빈 상태에서 바로 올릴 사진 2장(로컬 파일)
    up1 = os.path.join(SHEET_DIR, "upload-eunhye.jpg")
    Image.open(io.BytesIO(base64.b64decode(img2.split(",", 1)[1]))).save(up1, "JPEG", quality=70)
    up2 = os.path.join(SHEET_DIR, "upload-sarang.jpg")
    Image.open(io.BytesIO(base64.b64decode(img3.split(",", 1)[1]))).save(up2, "JPEG", quality=70)
    return (img1, w, h), (img2, w, h), (img3, w, h), up1, up2


NOW = 1798000000000
SONGS = [
    {"id": "sg1", "title": "빛으로 비추시네", "artist": "어노인팅", "origKey": "G", "perfKey": "D", "bpm": 72, "meter": "4/4", "chords": "V1 G D/F# Em C", "memo": "", "link": "", "createdAt": NOW, "updatedAt": NOW},
    {"id": "sg2", "title": "주의 은혜라", "artist": "", "origKey": "G", "perfKey": "", "bpm": 68, "meter": "3/4", "chords": "", "memo": "", "link": "", "createdAt": NOW, "updatedAt": NOW},
    {"id": "sg3", "title": "천사 찬송하기를", "artist": "새찬송가 126장", "origKey": "F", "perfKey": "", "bpm": 84, "meter": "4/4", "chords": "", "memo": "", "link": "", "createdAt": NOW, "updatedAt": NOW},
    {"id": "sg4", "title": "은혜의 강가로", "artist": "", "origKey": "A", "perfKey": "", "bpm": 66, "meter": "4/4", "chords": "", "memo": "", "link": "", "createdAt": NOW, "updatedAt": NOW},
]


def today_service(title="송년 주일 · 성탄 감사"):
    items = [
        {"id": "it1", "type": "찬양", "songId": "sg1", "title": "빛으로 비추시네", "key": "D", "bpm": 72, "minutes": 5, "note": "1절·후렴 반복"},
        {"id": "it2", "type": "찬양", "songId": "sg2", "title": "주의 은혜라", "key": "G", "bpm": 68, "minutes": 5, "note": ""},
        {"id": "it3", "type": "기도", "songId": "", "title": "대표 기도", "key": "", "bpm": 0, "minutes": 3, "note": ""},
        {"id": "it4", "type": "찬양", "songId": "sg4", "title": "은혜의 강가로", "key": "A", "bpm": 66, "minutes": 6, "note": "2절 후 브릿지"},
        {"id": "it5", "type": "찬양", "songId": "sg3", "title": "천사 찬송하기를", "key": "F", "bpm": 84, "minutes": 6, "note": "2절 후 후렴 한 번 더"},
        {"id": "it6", "type": "말씀", "songId": "", "title": "말씀 선포", "key": "", "bpm": 0, "minutes": 25, "note": ""},
    ]
    return {"id": "sv1", "date": "2026-12-27", "time": "11:00", "kind": "주일 2부", "title": title, "leader": "", "notes": "", "items": items,
            "rehearsal": {"at": "12/26 (토) 19:30", "memo": "", "checks": {}, "good": "", "improve": ""}, "createdAt": NOW, "updatedAt": NOW}


def sheets_of(imgs):
    (img1, w, h), (img2, _, _), (img3, _, _) = imgs[0], imgs[1], imgs[2]
    return [
        {"songId": "sg1", "title": "빛으로 비추시네", "dataUrl": img1, "mime": "image/jpeg", "width": w, "height": h, "version": 2, "updatedBy": "u1", "updatedByName": "수빈", "updatedAt": NOW, "createdBy": "u2", "createdByName": "지훈", "createdAt": NOW, "scope": "team"},
        {"songId": "sg2", "title": "주의 은혜라", "dataUrl": img2, "mime": "image/jpeg", "width": w, "height": h, "version": 1, "updatedBy": "local", "updatedByName": "내 기기", "updatedAt": NOW, "createdBy": "local", "createdByName": "내 기기", "createdAt": NOW, "scope": "local"},
        {"songId": "sg3", "title": "천사 찬송하기를", "dataUrl": img3, "mime": "image/jpeg", "width": w, "height": h, "version": 1, "updatedBy": "u2", "updatedByName": "지훈", "updatedAt": NOW, "createdBy": "u2", "createdByName": "지훈", "createdAt": NOW, "scope": "team"},
    ]


def seed(page, songs, services, sheets, theme="light"):
    page.evaluate("""(d) => {
      localStorage.clear();
      if (d.songs) localStorage.setItem('wt.songs', JSON.stringify(d.songs));
      if (d.services) localStorage.setItem('wt.services', JSON.stringify(d.services));
      localStorage.setItem('wt.settings', JSON.stringify({theme: d.theme || 'light'}));
    }""", {"songs": songs, "services": services, "theme": theme})
    for sh in sheets:
        page.evaluate("""async (rec) => {
          await new Promise((res) => {
            const req = indexedDB.open('worship-team-sheets', 1);
            req.onupgradeneeded = () => { const db = req.result; if (!db.objectStoreNames.contains('sheets')) db.createObjectStore('sheets', {keyPath: 'songId'}); };
            req.onsuccess = () => {
              const db = req.result;
              const tx = db.transaction('sheets', 'readwrite');
              tx.objectStore('sheets').put(rec);
              tx.oncomplete = () => { db.close(); res(); };
              tx.onerror = () => res();
            };
            req.onerror = () => res();
          });
        }""", sh)
    page.reload()
    page.wait_for_timeout(650)


def new_page(b, date_iso, theme="light", viewport=(390, 844)):
    ctx = b.new_context(viewport={"width": viewport[0], "height": viewport[1]}, device_scale_factor=2, locale="ko-KR")
    page = ctx.new_page()
    bag = {"console": [], "pageerrors": [], "external": []}
    page.on("console", lambda m: bag["console"].append(m.text) if (m.type == "error" and "Failed to load resource" not in m.text) else None)
    page.on("pageerror", lambda e: bag["pageerrors"].append(str(e)))
    page.on("request", lambda r: bag["external"].append(r.url) if not (r.url.startswith(BASE_URL) or r.url.startswith("data:") or r.url.startswith("blob:")) else None)
    page.add_init_script(mock_date_js(date_iso))
    page.goto(BASE_URL)
    page.wait_for_timeout(450)
    return ctx, page, bag


def no_overflow(page, label):
    over = page.evaluate("""() => {
      const w = window.innerWidth, out = [];
      for (const el of document.querySelectorAll('body *')) {
        const cs = getComputedStyle(el);
        if (cs.display === 'none' || cs.visibility === 'hidden' || cs.position === 'fixed') continue;
        const r = el.getBoundingClientRect();
        if (r.width === 0 || r.height === 0) continue;
        if (r.right > w + 1.5 || r.left < -1.5) {
          let p = el.parentElement, clipped = false;
          while (p && p !== document.body) {
            const pcs = getComputedStyle(p);
            if (/(hidden|auto|scroll|clip)/.test(pcs.overflowX)) { clipped = true; break; }
            p = p.parentElement;
          }
          if (!clipped) out.push((el.tagName + '.' + (typeof el.className === 'string' ? el.className : '')).slice(0, 48));
        }
      }
      return { doc: document.documentElement.scrollWidth > w + 1, items: out.slice(0, 5) };
    }""")
    return check(not over["doc"] and not over["items"], "390px 가로 오버플로 0 — %s %s" % (label, "" if not (over["doc"] or over["items"]) else str(over)[:180]))


def viewer_no_overflow(page, label):
    over = page.evaluate("""() => {
      const root = document.querySelector('#sheetViewer'); if (!root) return { doc: false, items: ['no-root'] };
      const w = window.innerWidth, out = [];
      for (const el of root.querySelectorAll('*')) {
        const cs = getComputedStyle(el);
        if (cs.display === 'none' || cs.visibility === 'hidden') continue;
        const r = el.getBoundingClientRect();
        if (r.width === 0 || r.height === 0) continue;
        if (r.right > w + 1.5 || r.left < -1.5) {
          let p = el.parentElement, clipped = false;
          while (p && p !== root && p !== document.body) {
            const pcs = getComputedStyle(p);
            if (/(hidden|auto|scroll|clip)/.test(pcs.overflowX)) { clipped = true; break; }
            p = p.parentElement;
          }
          if (!clipped) out.push((el.tagName + '.' + (typeof el.className === 'string' ? el.className : '')).slice(0, 48));
        }
      }
      return { doc: document.documentElement.scrollWidth > w + 1, items: out.slice(0, 6) };
    }""")
    return check(not over["doc"] and not over["items"], "뷰어 가로 오버플로 0 — %s %s" % (label, "" if not (over["doc"] or over["items"]) else str(over)[:200]))


def main():
    global BASE_URL
    srv, BASE_URL = start_server()
    imgs = prepare_images()
    img1, img2, img3, up1, up2 = imgs
    print("[준비] 합성 악보 이미지 5장 준비 완료")

    # ══════════════════ A) 정적 점검 ══════════════════
    print("\n[A] 정적 점검 — 버전 · 서비스워커 · privacy · 금지어 · v1.2.0 기능 유지")
    html = open(os.path.join(APP_DIR, "index.html"), encoding="utf-8").read()
    privacy = open(os.path.join(APP_DIR, "privacy.html"), encoding="utf-8").read()
    swjs = open(os.path.join(APP_DIR, "sw.js"), encoding="utf-8").read()
    manifest = open(os.path.join(APP_DIR, "manifest.json"), encoding="utf-8").read()
    cfgjs = open(os.path.join(APP_DIR, "firebase-config.js"), encoding="utf-8").read()
    rules = open(os.path.join(KIT, "firebase", "firestore.rules"), encoding="utf-8").read()
    buildsh = open(os.path.join(ROOT, "scripts", "build-worship-apk.sh"), encoding="utf-8").read()

    banned = ["하얀포도", "Hayanpodo", "성도용", "관리집사", "오늘근무", "박윤재"]
    hits = []
    for fn, txt in (("index.html", html), ("privacy.html", privacy), ("sw.js", swjs), ("manifest.json", manifest), ("firebase-config.js", cfgjs), ("firestore.rules", rules), ("build-worship-apk.sh", buildsh)):
        for w in banned:
            if w in txt:
                hits.append((fn, w))
    check(not hits, "금지어·실명 0건 (%s)" % (hits[:3] or ""))
    check("VERSION = '1.2.2'" in html and "worship-team-v1.2.2" in swjs, "버전 v1.2.2 표기 (앱·서비스워커 캐시 키)")
    check('VERSION_NAME="1.2.2"' in buildsh and 'VERSION_CODE="5"' in buildsh, "빌드 스크립트 versionName 1.2.2 · versionCode 5")
    check("<h2>다음 예배 콘티</h2>" not in html, "오늘 탭 「다음 예배 콘티」 미리보기 카드 제거(정적)")
    check(('class="score-cta"' in html) and ('class="score-cta-title">악보 보기' in html) and ('data-act="sv-open"' in html), "큰 「악보 보기」 카드(score-cta · data-act=sv-open) 존재")
    check(("id=\"sheetViewer\"" in html) and (".sv{position:fixed; inset:0;" in html) and ("function renderViewer()" in html) and ("function openScoreViewer(" in html), "전체화면 악보 뷰어 (fixed inset:0 · renderViewer · openScoreViewer)")
    check(("function viewerEntries(" in html) and ("scoreSheets" in html) and ("sheetImgCache" in html) and ("sheetIdbGet" in html), "팀 공유 scoreSheets·이 기기 IndexedDB 악보를 뷰어가 함께 읽음")
    check(("data-act=\"sv-prev\"" in html) and ("data-act=\"sv-next\"" in html) and ("data-act=\"sv-jump\"" in html) and ("data-act=\"sv-close\"" in html), "이전/다음 · 곡 칩 점프 · 닫기 컨트롤")
    check(("data-act=\"sv-zoom-in\"" in html) and ("data-act=\"sv-zoom-out\"" in html) and ("data-act=\"sv-fit\"" in html) and ("data-act=\"sv-toggle-ui\"" in html), "+/− 확대 · 맞춤 · 조작 숨기기 버튼")
    check(("ArrowLeft" in html) and ("ArrowRight" in html) and ("PageUp" in html) and ("PageDown" in html) and ("Escape" in html) and ("viewerGo(null, 1)" in html), "키보드 ←/→/PageUp/PageDown/Esc · 블루투스 페달 페이징")
    check(("pointerdown" in html) and ("touch-action:none" in html) and ("svPinch" in html) and ("Math.hypot" in html), "스와이프 · 핀치 · 팬(pointer 이벤트) 코드")
    check(("오늘 콘티가 없어 가장 가까운 콘티를 열어요" in html) and ("오늘 콘티가 아직 없어요" in html) and ("이 콘티에는 아직 찬양 곡이 없어요" in html) and ("아직 이 곡의 악보가 없어요" in html), "빈 상태 4종 안내 문구(오늘 없음·가까운 콘티·찬양 없음·악보 없음)")
    check(("e.repeat" in html) and ("viewerZoomAtPoint" in html) and ("uploadItemId" in html) and ("navigator.wakeLock" in html) and ("popstate" in html) and ("hydrateViewerSheets" in html), "교차검수 반영 코드 — 키 반복 무시·더블탭 지점 확대·업로드 대상 고정·화면 켜짐 유지·뒤로가기·불러오기")
    check(("svg.chrome === false && e.hasSheet" in html) and ("if (!cur || !cur.hasSheet) return;" in html) and ("악보를 불러오는 중이에요" in html), "교차검수 반영 — 조작 막대 숨김은 악보 있는 곡에만(갇힘 방지)·불러오는 중 상태")
    check(("viewerFocusRoot" in html) and ("img.offsetWidth * z" in html) and ("viewerRemember" in html) and ("!sheetImgCache[id]" in html), "교차검수 반영 — 뷰어 포커스 이동·이미지 기준 팬 범위·마지막 곡 기억·캐시 재수신")
    # v1.2.0 기능 유지 (정적)
    check("indexedDB" in html and "SHEET_IDB_NAME" in html, "v1.2.0 유지 · 악보 이미지 IndexedDB 저장 코드")
    check("Tesseract" in html and "cdn.jsdelivr.net/npm/tesseract.js" in html and "createWorker('kor+eng'" in html, "v1.2.0 유지 · Tesseract.js(kor+eng) 동적 로드")
    check("scoreSheets" in html and "'notifications'" in html and "onRemoteSheets" in html and "onRemoteNotifs" in html, "v1.2.0 유지 · 팀 공유 악보(scoreSheets)·알림(notifications) 동기화")
    check("악보 이미지는 이 기기에만 저장돼요" in html and "팀원끼리만 비공개 공유돼요" in html and "악보가 수정됐어요" in html, "v1.2.0 유지 · 안내 문구 2종·악보 수정 알림 문구")
    check("data-act=\"sheet-zoom\"" in html and "zoom-img" in html and "data-act=\"notif-sheet-open\"" in html, "v1.2.0 유지 · 곡 상세 확대 보기 시트·알림 배너 악보 보기")
    check("firebase" in html.lower() and "'services'" in html and "'songs'" in html and "'roster'" in html and "rehearsal" in html, "v1.0~v1.1 유지 · 콘티·곡·리허설·로스터 저장 구조")
    rules_code = "\n".join(re.sub(r"//.*$", "", ln) for ln in rules.splitlines())
    check("allow read, write: if true" not in rules_code and "allow read, write: if true" not in html, "'allow read, write: if true' 0건(규칙 본문 기준)")
    check("match /teams/{teamId}/scoreSheets/{songId}" in rules and "match /teams/{teamId}/notifications/{notifId}" in rules and "isMember(teamId)" in rules, "Firestore 규칙 파일 변경 없음 · scoreSheets·notifications·isMember 유지")
    check("v1.2.2" in privacy and all(k in privacy for k in ("IndexedDB", "Tesseract", "scoreSheets", "notifications")), "개인정보처리방침 v1.2.2 — 기존 악보·팀 공유 항목 유지")
    check(all(k in privacy for k in ("Firebase", "익명", "Firestore", "푸시 토큰", "FCM", "팀에서 나가기", "팀 해산하기")), "개인정보처리방침 · 기존 항목(Firebase·익명·Firestore·FCM·나가기·해산) 유지")
    check("악보" in manifest and "자동" in manifest and "악보 보기" in manifest and "전체화면" in manifest, "manifest 설명에 악보 보기 전체화면 반영")
    check("'worship-team-diary'" in cfgjs and "YOUR_API_KEY" not in cfgjs, "firebase-config.js · 실제 프로젝트(worship-team-diary) 설정 유지")

    with sync_playwright() as p:
        b = p.chromium.launch()

        # ══════════════════ B) 로컬 모드 390×844 라이트 ══════════════════
        print("\n[B] 로컬 모드 390×844 라이트 — 오늘 탭 · 전체화면 악보 뷰어")
        ctx, page, bag = new_page(b, "2026-12-27T10:20:00+09:00", "light")
        seed(page, SONGS, [today_service()], sheets_of(imgs), "light")
        wait_until(page, "() => { var c = document.getElementById('scoreCta'); return c && c.innerText.indexOf('악보 3/4') >= 0; }", 6000)
        page.wait_for_timeout(150)

        today_txt = page.inner_text("#view")
        cta_txt = page.inner_text("#scoreCta")
        cta_tc = page.eval_on_selector("#scoreCta", "e => e.textContent.replace(/\\s+/g, ' ')")
        heads = page.eval_on_selector_all("#view h2", "els => els.map(e => e.textContent.trim())")
        check(page.locator("#scoreCta").count() == 1 and "악보 보기" in cta_txt, "오늘 탭 · 큰 「악보 보기」 카드 표시")
        check("오늘 콘티 악보" in cta_txt, "카드 머리말 = 오늘 콘티 악보(오늘 예배 기준)")
        check("주일 2부" in cta_txt and "12.27 (주일) 11:00" in cta_txt, "카드에 예배 요약(주일 2부 · 12.27 (주일) 11:00)")
        check("찬양 4곡" in cta_tc and "악보 3/4" in cta_tc and "예상 50분" in cta_tc, "카드 요약 칩 — 찬양 4곡 · 악보 3/4 · 예상 50분")
        check("바로 열기" in cta_txt, "카드에 「바로 열기」 표시")
        check("다음 예배 콘티" not in today_txt and page.locator("#view .setlist").count() == 0 and page.locator('#view button.link[data-act="conti-open"]').count() == 0, "「다음 예배 콘티」 미리보기 카드가 오늘 탭에서 사라짐")
        check(page.locator('.score-cta-main[data-act="sv-open"]').count() == 1, "「악보 보기」 카드 전체가 한 번에 누르는 큰 버튼(data-act=sv-open)")
        cta_box = page.locator(".score-cta-main").bounding_box()
        title_fs = page.evaluate("() => parseFloat(getComputedStyle(document.querySelector('.score-cta-title')).fontSize)")
        check(cta_box["height"] >= 110 and title_fs >= 26, "카드 크기 — 버튼 높이 %.0fpx(≥110) · 제목 글자 %.0fpx(≥26)" % (cta_box["height"], title_fs))
        check(page.locator('#scoreCta [data-act="share-today"]').count() == 1, "기존 「오늘의 예배 요약 공유」 버튼 유지(카드 아래 줄)")
        sw_ok = page.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")
        check(sw_ok, "오늘 탭 390px 가로 오버플로 0 (라이트)")
        check(not any(h == "다음 예배 콘티" for h in heads) and any("다가오는 예배" in h for h in heads), "오늘 탭 제목 목록 — 「다음 예배 콘티」 없음 · 「다가오는 예배」 유지")
        sz = shot(page, "v122-01-today-light.png")
        check(sz == (780, 1688), "스크린샷 v122-01-today-light.png = %s (390×844 @2x)" % (sz,))

        # 카드 탭 → 전체화면 뷰어
        page.click('.score-cta-main[data-act="sv-open"]')
        page.wait_for_timeout(350)
        vs = viewer_state(page)
        vis = page.locator("#sheetViewer").is_visible()
        geom = page.evaluate("""() => { const r = document.querySelector('#sheetViewer').getBoundingClientRect(); const cs = getComputedStyle(document.querySelector('#sheetViewer'));
          return { x:r.x, y:r.y, w:r.width, h:r.height, pos:cs.position, z: cs.zIndex, bg: cs.backgroundColor, bgImg: cs.backgroundImage, vw: window.innerWidth, vh: window.innerHeight }; }""")
        check(vis and vs and vs["svcId"] == "sv1" and vs["idx"] == 0 and vs["isToday"] is True, "카드 탭 → 악보 뷰어 열림(오늘 콘티 sv1 · 첫 곡)")
        check(geom["pos"] == "fixed" and abs(geom["x"]) < 0.6 and abs(geom["y"]) < 0.6 and abs(geom["w"] - geom["vw"]) < 0.6 and abs(geom["h"] - geom["vh"]) < 0.6, "뷰어가 화면 전체를 꽉 채움(fixed 0,0 390×844) — %s" % ({k: geom[k] for k in ("x", "y", "w", "h")},))
        bg_img = (geom["bgImg"] or "").replace(" ", "")
        check("gradient" in bg_img and ("rgb(12,12,19)" in bg_img or "rgb(7,7,9)" in bg_img), "무대 모드 어두운 배경(짙은 남흑 그라디언트) — %s" % bg_img[:90])
        check(vx(page, "() => document.body.classList.contains('sv-open') && getComputedStyle(document.body).overflow === 'hidden'"), "뷰어 열림 동안 뒤 화면 스크롤 잠금")
        check(page.inner_text("#svSongTitle").strip() == "빛으로 비추시네", "1번 곡 제목 = 빛으로 비추시네")
        check(page.inner_text("#svCount").replace(" ", "").replace("\n", "") == "1/4", "페이지 표시 1 / 4 (%s)" % page.inner_text("#svCount").replace("\n", " "))
        ey = page.inner_text(".sv-top .sv-eyebrow")
        check("주일 2부" in ey and "12.27 (주일) 11:00" in ey, "상단에 예배 이름·날짜 표시 (%s)" % ey)
        check(page.locator(".sv-close").is_visible() and "닫기" in page.inner_text(".sv-close"), "닫기(✕ 닫기) 버튼 표시")
        img_ok = page.evaluate("() => { const i = document.querySelector('#svImg'); if (!i) return null; const r = i.getBoundingClientRect(); return { nw: i.naturalWidth, nh: i.naturalHeight, src: i.src.slice(0, 23), w: r.width, h: r.height, top: r.top, bottom: r.bottom, left: r.left, right: r.right }; }")
        check(img_ok and img_ok["nw"] == 1080 and img_ok["src"].startswith("data:image/jpeg"), "팀 공유 악보 이미지 표시(data:image/jpeg · 1080px) (%s)" % (img_ok and {k: img_ok[k] for k in ("nw", "nh")},))
        check(img_ok and img_ok["left"] >= -1 and img_ok["right"] <= 391 and img_ok["top"] >= 0 and img_ok["bottom"] <= 844, "악보 이미지가 화면 안에 맞춤(맞춤 100%%) — %s" % (img_ok and {k: round(img_ok[k]) for k in ("left", "right", "top", "bottom")},))
        meta_txt = page.inner_text("#svMeta")
        check("D" in meta_txt and "72 BPM" in meta_txt and "4/4" in meta_txt, "키/BPM 칩 — D · 72 BPM · 4/4")
        check("팀 공유 악보 · v2" in meta_txt, "팀 공유 악보 · v2 표시 (scoreSheets 동기화 캐시)")
        strip_titles = page.eval_on_selector_all("#svStrip .sv-jchip", "els => els.map(e => e.innerText.replace(/\\s+/g, ' ').trim())")
        check(len(strip_titles) == 4 and page.locator("#svStrip .sv-jchip.on").count() == 1 and page.locator("#svStrip .sv-jchip.on").get_attribute("data-idx") == "0", "곡 스트립 4개(찬양 곡만) · 1번 활성 (%s)" % strip_titles)
        check(page.locator("#svStrip .sv-jchip.no").count() == 1 and "은혜의 강가로" in page.inner_text("#svStrip .sv-jchip.no"), "악보 없는 곡 스트립에 점선 표시 (은혜의 강가로)")
        check(page.locator(".sv-arrow.sv-prev").is_disabled() and not page.locator(".sv-arrow.sv-next").is_disabled(), "첫 곡 — 이전 버튼 비활성 · 다음 버튼 활성")
        ar = page.locator(".sv-arrow.sv-next").bounding_box()
        check(ar["width"] >= 44 and ar["height"] >= 44, "좌우 넘김 버튼 큰 터치 영역 (%.0f×%.0f)" % (ar["width"], ar["height"]))
        viewer_no_overflow(page, "1번 곡")
        sz = shot(page, "v122-03-fullscreen-sheet-viewer.png")
        check(sz == (780, 1688), "스크린샷 v122-03-fullscreen-sheet-viewer.png = %s" % (sz,))

        # 다음 곡 (하단 버튼)
        page.click('.sv-tools [data-act="sv-next"]')
        page.wait_for_timeout(260)
        vs = viewer_state(page)
        check(vs["idx"] == 1 and page.inner_text("#svSongTitle").strip() == "주의 은혜라" and page.inner_text("#svCount").replace(" ", "").replace("\n", "") == "2/4", "하단 「다음 ›」 → 2/4 주의 은혜라")
        meta_txt = page.inner_text("#svMeta")
        check("G" in meta_txt and "68 BPM" in meta_txt and "3/4" in meta_txt, "2번 곡 키/BPM/박자 — G · 68 BPM · 3/4")
        check("이 기기 악보 · v1" in meta_txt, "이 기기 전용 악보(IndexedDB) 표시 — 이 기기 악보 · v1")
        wait_until(page, "() => { var i = document.querySelector('#svImg'); return !!(i && i.complete && i.naturalWidth > 0); }", 4000)
        src2 = vx(page, "() => { var i = document.querySelector('#svImg'); return i ? i.naturalWidth : 0; }")
        check(src2 == 1080 and vx(page, "() => document.querySelector('#svImg').src.indexOf('data:image/jpeg;base64,') === 0"), "2번 곡 이 기기 악보 이미지 표시 (nw=%s)" % src2)
        check(page.locator("#svStrip .sv-jchip.on").get_attribute("data-idx") == "1", "스트립 활성 칩이 2번으로 이동")

        # 다음 곡 (옆 화살표) → 악보 없는 곡(3번)
        page.click(".sv-arrow.sv-next")
        page.wait_for_timeout(260)
        vs = viewer_state(page)
        check(vs["idx"] == 2 and page.inner_text("#svSongTitle").strip() == "은혜의 강가로" and page.inner_text("#svCount").replace(" ", "").replace("\n", "") == "3/4", "옆 화살표 → 3/4 은혜의 강가로")
        empty_txt = page.inner_text("#svEmptySheet")
        check(page.locator("#svEmptySheet").is_visible() and "아직 이 곡의 악보가 없어요" in empty_txt, "악보 없는 곡 — 빈 악보 안내 카드 표시")
        check("은혜의 강가로" in empty_txt and "66 BPM" in empty_txt and "A" in empty_txt, "빈 카드에 곡 제목·키(A)·BPM(66) 표시")
        check("2절 후 브릿지" in empty_txt, "빈 카드에 콘티 메모(2절 후 브릿지) 표시")
        check(page.locator('#svEmptySheet [data-act="sv-upload"]').count() == 1 and "악보 사진 올리기" in empty_txt, "빈 카드에 「악보 사진 올리기」 버튼")
        check(page.locator('#svEmptySheet [data-act="sv-next"]').count() == 1 and "다음 곡 →" in empty_txt, "빈 카드에 「다음 곡 →」 버튼(마지막 곡이 아닐 때)")
        check("악보 없음" in page.inner_text("#svMeta") and page.locator("#svImg").count() == 0, "빈 카드 상태 — 「악보 없음」 칩 · 이미지 없음")
        check(page.locator(".sv-arrow.sv-next").count() == 0, "빈 카드에서는 좌우 화살표를 겹치지 않게 숨김(하단 이전/다음·다음 곡 버튼 사용)")
        viewer_no_overflow(page, "빈 악보 카드")
        sz = shot(page, "v122-04-fullscreen-empty-fallback.png")
        check(sz == (780, 1688), "스크린샷 v122-04-fullscreen-empty-fallback.png = %s" % (sz,))

        # 빈 카드 「다음 곡 →」 → 4번
        page.click('#svEmptySheet [data-act="sv-next"]')
        page.wait_for_timeout(260)
        vs = viewer_state(page)
        check(vs["idx"] == 3 and page.inner_text("#svSongTitle").strip() == "천사 찬송하기를" and page.inner_text("#svCount").replace(" ", "").replace("\n", "") == "4/4", "빈 카드 「다음 곡 →」 → 4/4 천사 찬송하기를")
        check("팀 공유 악보 · v1" in page.inner_text("#svMeta"), "4번 곡 팀 공유 악보 · v1")
        check(page.locator(".sv-arrow.sv-next").is_disabled() and page.locator('.sv-tools [data-act="sv-next"]').is_disabled(), "마지막 곡 — 다음 버튼 비활성")

        # 스트립 점프 → 1번
        page.click('#svStrip .sv-jchip[data-idx="0"]')
        page.wait_for_timeout(260)
        vs = viewer_state(page)
        check(vs["idx"] == 0 and page.inner_text("#svSongTitle").strip() == "빛으로 비추시네" and page.locator("#svImg").count() == 1, "곡 스트립 1번 칩 → 1/4 빛으로 비추시네(악보)로 바로 이동")

        # 키보드 ← → PageUp PageDown
        page.keyboard.press("ArrowRight"); page.wait_for_timeout(300)
        k1 = viewer_state(page)["idx"]
        page.keyboard.press("PageDown"); page.wait_for_timeout(300)
        k2 = viewer_state(page)["idx"]
        page.keyboard.press("ArrowLeft"); page.wait_for_timeout(300)
        k3 = viewer_state(page)["idx"]
        page.keyboard.press("PageUp"); page.wait_for_timeout(300)
        k4 = viewer_state(page)["idx"]
        check((k1, k2) == (1, 2), "키보드 다음 — ArrowRight→2번 · PageDown→3번 (블루투스 페달 페이징)")
        check((k3, k4) == (1, 0), "키보드 이전 — ArrowLeft→2번 · PageUp→1번")
        page.keyboard.press("ArrowLeft"); page.wait_for_timeout(300)
        check(viewer_state(page)["idx"] == 0, "첫 곡에서 ArrowLeft — 그대로 1번(경계 유지)")

        # 가로 스와이프
        cx, cy = canvas_center(page)
        drag(page, cx + 120, cy, cx - 120, cy, 8)
        check(viewer_state(page)["idx"] == 1 and page.inner_text("#svSongTitle").strip() == "주의 은혜라", "가로 스와이프 ←(왼쪽으로) → 다음 곡 2/4")
        cx, cy = canvas_center(page)
        drag(page, cx - 120, cy, cx + 120, cy, 8)
        check(viewer_state(page)["idx"] == 0 and page.inner_text("#svSongTitle").strip() == "빛으로 비추시네", "가로 스와이프 →(오른쪽으로) → 이전 곡 1/4")

        # 확대 · 맞춤
        page.click('.sv [data-act="sv-zoom-in"]'); page.wait_for_timeout(120)
        z1 = viewer_state(page)["zoom"]; zl = page.inner_text("#svZoomVal")
        tf = vx(page, "() => document.querySelector('#svImg').style.transform")
        check(abs(z1 - 1.25) < 0.001 and zl == "125%" and "scale(1.25)" in tf, "+ 버튼 → 125%% 확대 (%s)" % tf)
        page.click('.sv [data-act="sv-zoom-in"]'); page.click('.sv [data-act="sv-zoom-in"]'); page.wait_for_timeout(120)
        check(abs(viewer_state(page)["zoom"] - 1.75) < 0.001 and page.inner_text("#svZoomVal") == "175%", "+ 두 번 더 → 175%")
        page.click('.sv [data-act="sv-zoom-out"]'); page.wait_for_timeout(120)
        check(abs(viewer_state(page)["zoom"] - 1.5) < 0.001, "− 버튼 → 150%")
        page.click('.sv [data-act="sv-fit"]'); page.wait_for_timeout(120)
        tf = vx(page, "() => document.querySelector('#svImg').style.transform")
        check(abs(viewer_state(page)["zoom"] - 1) < 0.001 and page.inner_text("#svZoomVal") == "100%" and "scale(1)" in tf and page.locator('.sv [data-act="sv-zoom-out"]').is_disabled(), "맞춤 → 100%% · 축소 버튼 비활성 (%s)" % tf)
        # 확대 상태에서 드래그 = 팬(이동), 곡 넘김 아님
        page.click('.sv [data-act="sv-zoom-in"]'); page.click('.sv [data-act="sv-zoom-in"]'); page.click('.sv [data-act="sv-zoom-in"]'); page.wait_for_timeout(120)
        before_idx = viewer_state(page)["idx"]
        cx, cy = canvas_center(page)
        drag(page, cx, cy, cx - 70, cy - 40, 6)
        tf = vx(page, "() => document.querySelector('#svImg').style.transform")
        check(viewer_state(page)["idx"] == before_idx and "translate(-" in tf.replace("translate(-0px", "translate(0px"), "확대 상태에서 드래그 — 곡 넘김 없이 화면 이동(팬) (%s)" % tf)
        page.click('.sv [data-act="sv-fit"]'); page.wait_for_timeout(120)
        # 키보드 + / 0 / -
        page.keyboard.press("+"); page.wait_for_timeout(120)
        kz = viewer_state(page)["zoom"]
        page.keyboard.press("0"); page.wait_for_timeout(120)
        kz0 = viewer_state(page)["zoom"]
        page.keyboard.press("-"); page.wait_for_timeout(120)
        check(abs(kz - 1.25) < 0.001 and abs(kz0 - 1) < 0.001 and abs(viewer_state(page)["zoom"] - 1) < 0.001, "키보드 + → 125% · 0 → 맞춤(100%) · − 는 100% 아래로 안 내려감")

        # 더블탭 확대 / 원복
        cx, cy = canvas_center(page)
        page.mouse.move(cx, cy); page.mouse.down(); page.mouse.up(); page.wait_for_timeout(70)
        page.mouse.down(); page.mouse.up(); page.wait_for_timeout(180)
        dz = viewer_state(page)["zoom"]
        check(abs(dz - 2.25) < 0.001 and page.inner_text("#svZoomVal") == "225%", "더블탭 → 225%% 확대 (%s)" % dz)
        cx, cy = canvas_center(page)
        page.mouse.move(cx, cy); page.mouse.down(); page.mouse.up(); page.wait_for_timeout(70)
        page.mouse.down(); page.mouse.up(); page.wait_for_timeout(180)
        check(abs(viewer_state(page)["zoom"] - 1) < 0.001, "더블탭 한 번 더 → 100% 원복")

        # 핀치(두 손가락) 확대
        page.evaluate("""() => {
          const c = document.querySelector('#svCanvas');
          const mk = (type, id, x, y) => new PointerEvent(type, {pointerId: id, pointerType: 'touch', clientX: x, clientY: y, bubbles: true, cancelable: true, isPrimary: id === 11});
          c.dispatchEvent(mk('pointerdown', 11, 150, 420));
          c.dispatchEvent(mk('pointerdown', 12, 240, 420));
          c.dispatchEvent(mk('pointermove', 12, 330, 420));
          c.dispatchEvent(mk('pointerup', 12, 330, 420));
          c.dispatchEvent(mk('pointerup', 11, 150, 420));
        }""")
        page.wait_for_timeout(150)
        pz = viewer_state(page)["zoom"]
        check(abs(pz - 2.0) < 0.05 and viewer_state(page)["idx"] == 0, "두 손가락 핀치 벌리기(90→180px) → 약 2.0배 확대 (%s)" % pz)
        page.click('.sv [data-act="sv-fit"]'); page.wait_for_timeout(120)

        # 화면 탭 → 조작 막대 숨김 / 다시 탭 → 표시
        cx, cy = canvas_center(page)
        page.mouse.move(cx, cy); page.mouse.down(); page.mouse.up(); page.wait_for_timeout(120)
        check(viewer_state(page)["chrome"] is True and "sv-noui" not in (page.get_attribute("#sheetViewer", "class") or ""), "화면 한 번 탭(더블탭 아님) → 아직 조작 막대 유지(더블탭 대기)")
        page.wait_for_timeout(330)
        check(viewer_state(page)["chrome"] is False and page.locator(".sv-top").is_hidden() and page.locator(".sv-bottom").is_hidden() and page.locator(".sv-arrow").count() == 0 or page.locator(".sv-arrow:visible").count() == 0, "화면 탭 → 상·하단 조작 막대 숨김(몰입 전체화면)")
        g_noui = vx(page, "() => { const i = document.querySelector('#svImg').getBoundingClientRect(); return { l: i.left, r: i.right, t: i.top, b: i.bottom, w: i.width, h: i.height }; }")
        check(page.locator("#svImg").is_visible() and g_noui["w"] >= 376 and g_noui["l"] <= 8 and g_noui["r"] >= 382, "조작 막대 숨김 — 악보가 화면 너비 가득(%.0fpx, 좌우 %s)" % (g_noui["w"], {k: round(g_noui[k]) for k in ("l", "r")}))
        shot(page, "v122-05-viewer-chrome-hidden.png")
        # 숨김 상태에서도 스와이프로 곡 넘김
        cx, cy = canvas_center(page)
        drag(page, cx + 120, cy, cx - 120, cy, 8)
        check(viewer_state(page)["idx"] == 1 and viewer_state(page)["chrome"] is False, "조작 막대 숨김 상태에서도 스와이프 → 2번 곡")
        # 다시 탭 → 조작 막대 복귀
        cx, cy = canvas_center(page)
        page.mouse.move(cx, cy); page.mouse.down(); page.mouse.up(); page.wait_for_timeout(430)
        check(viewer_state(page)["chrome"] is True and page.locator(".sv-top").is_visible() and page.locator(".sv-bottom").is_visible(), "화면 다시 탭 → 상·하단 조작 막대 표시")
        # 「조작 숨기기」 버튼 → 숨김, 탭으로 복귀
        page.click('.sv [data-act="sv-toggle-ui"]'); page.wait_for_timeout(150)
        hidden_by_btn = viewer_state(page)["chrome"] is False and "sv-noui" in (page.get_attribute("#sheetViewer", "class") or "")
        cx, cy = canvas_center(page)
        page.mouse.move(cx, cy); page.mouse.down(); page.mouse.up(); page.wait_for_timeout(430)
        check(hidden_by_btn and viewer_state(page)["chrome"] is True, "「조작 숨기기」 버튼 → 숨김 · 화면 탭 → 복귀")
        # 키보드 f 로 숨김/복귀
        page.keyboard.press("f"); page.wait_for_timeout(120)
        fh = viewer_state(page)["chrome"] is False
        page.keyboard.press("f"); page.wait_for_timeout(120)
        check(fh and viewer_state(page)["chrome"] is True, "키보드 F → 조작 막대 숨김/표시")
        # 첫 곡으로 돌아가기
        page.click('#svStrip .sv-jchip[data-idx="0"]'); page.wait_for_timeout(220)

        # 5) 빈 카드에서 바로 악보 올리기
        page.click('#svStrip .sv-jchip[data-idx="2"]'); page.wait_for_timeout(220)
        check(page.locator("#svEmptySheet").is_visible(), "3번 곡(악보 없음) 빈 카드로 이동")
        page.set_input_files("#svFileInput", up1)
        ok_up = wait_until(page, "() => { var s = window.__worshipViewerState(); return s && s.uploading === false && document.querySelector('#svImg') && document.querySelector('#svSongTitle').textContent.trim() === '은혜의 강가로'; }", 12000, 200)
        page.wait_for_timeout(300)
        cache = vx(page, "() => window.__worshipSheetCache()")
        check(ok_up and page.locator("#svImg").count() == 1, "빈 카드 「악보 사진 올리기」 → 업로드 후 같은 곡 악보가 바로 표시")
        check("sg4" in cache["imgs"] and (cache["recs"].get("sg4") or {}).get("scope") == "local" and (cache["recs"].get("sg4") or {}).get("version") == 1, "업로드 악보가 로컬 v1로 IndexedDB 캐시에 저장(sg4·local·v1)")
        check("이 기기 악보 · v1" in page.inner_text("#svMeta") and viewer_state(page)["idx"] == 2, "업로드 직후 메타 칩 「이 기기 악보 · v1」 · 3번 곡 유지")
        check(page.locator("#svStrip .sv-jchip.no").count() == 0, "스트립에서 점선(악보 없음) 표시 사라짐")

        # 닫기 버튼 → 오늘 탭 복귀 · 카드 갱신
        page.click(".sv-close")
        page.wait_for_timeout(300)
        check(page.locator("#sheetViewer").is_hidden() and not vx(page, "() => document.body.classList.contains('sv-open')") and viewer_state(page) is None, "「✕ 닫기」 → 뷰어 닫힘 · 스크롤 잠금 해제")
        wait_until(page, "() => { var c = document.getElementById('scoreCta'); return c && c.innerText.indexOf('악보 4/4') >= 0; }", 4000)
        check(page.get_attribute("#view", "data-tab") == "today" and "악보 4/4" in page.inner_text("#scoreCta"), "닫은 뒤 오늘 탭 그대로 · 카드 「악보 4/4」로 갱신")

        # 6) 기존 기능 회귀 (콘티 탭 · 곡 상세 · 확대 보기)
        page.click('.tab[data-tab="conti"]'); page.wait_for_timeout(260)
        conti_txt = page.inner_text("#view")
        check("예배 콘티" in conti_txt and "주일 2부" in conti_txt and page.locator(".sv-row").count() >= 1, "v1.0 유지 · 콘티 탭 목록 정상")
        page.click('.sv-row:has-text("주일 2부")'); page.wait_for_timeout(300)
        check(page.locator("#view .sl-item").count() == 6 and "빛으로 비추시네" in page.inner_text("#view") and page.locator('[data-act="share-conti"]').count() >= 1, "v1.0 유지 · 콘티 상세 순서 6개·공유 버튼 그대로")
        page.click('.tab[data-tab="songs"]'); page.wait_for_timeout(260)
        page.click('.song-card:has-text("빛으로 비추시네")'); page.wait_for_timeout(300)
        check(page.locator("#sheetCard img").count() == 1 and "팀 공유 악보 · v2" in page.inner_text("#sheetCard"), "v1.2.0 유지 · 곡 상세 악보 카드(팀 공유 v2)")
        page.click('#sheetCard [data-act="sheet-zoom"]'); page.wait_for_timeout(260)
        check(page.locator("#sheetBack").is_visible() and page.locator(".sheet .zoom-img").count() == 1, "v1.2.0 유지 · 악보 확대 보기 시트 정상")
        page.click('#sheet [data-act="sheet-close"]'); page.wait_for_timeout(200)
        page.click('.tab[data-tab="today"]'); page.wait_for_timeout(260)

        # 7) 뷰어 열림 중 탭 전환(brige) — __worshipOpenTab 이 뷰어까지 닫는지
        page.click('.score-cta-main'); page.wait_for_timeout(260)
        vx(page, "() => window.__worshipOpenTab('roster')"); page.wait_for_timeout(260)
        check(page.locator("#sheetViewer").is_hidden() and page.get_attribute("#view", "data-tab") == "roster" and viewer_state(page) is None, "뷰어 열린 채 다른 탭 열기(__worshipOpenTab) → 뷰어 닫고 이동")
        page.click('.tab[data-tab="today"]'); page.wait_for_timeout(220)

        # 8) 곡 라이브러리 미등록 항목: 빈 카드 + 업로드 시 곡으로 저장·콘티 연결
        svc_noid = today_service("미등록 곡 테스트")
        svc_noid["id"] = "sv_noid"
        svc_noid["items"] = [{"id": "itx", "type": "찬양", "songId": "", "title": "주님의 사랑", "key": "E", "bpm": 78, "minutes": 5, "note": "도입 4마디"}]
        seed(page, SONGS, [svc_noid], sheets_of(imgs), "light")
        wait_until(page, "() => { var c = document.getElementById('scoreCta'); return c && c.innerText.indexOf('악보 0/1') >= 0; }", 6000)
        page.click(".score-cta-main"); page.wait_for_timeout(280)
        empty_txt = page.inner_text("#svEmptySheet")
        check("곡 라이브러리 미등록" in empty_txt and "주님의 사랑" in empty_txt and "78 BPM" in empty_txt, "라이브러리 미등록 곡 — 「곡 라이브러리 미등록」 표시 + 제목·BPM")
        page.set_input_files("#svFileInput", up2)
        ok_up2 = wait_until(page, "() => { var s = window.__worshipViewerState(); return s && s.uploading === false && document.querySelector('#svImg') && document.querySelector('#svSongTitle').textContent.trim() === '주님의 사랑'; }", 12000, 200)
        page.wait_for_timeout(300)
        songs_now = ls(page, "songs")
        svcs_now = ls(page, "services")
        made = [s for s in (songs_now or []) if s.get("title") == "주님의 사랑"]
        linked = [it for it in (svcs_now or [{}])[0].get("items", []) if it.get("id") == "itx"]
        check(ok_up2 and page.locator("#svImg").count() == 1, "미등록 곡에 악보 업로드 → 화면에 악보 표시")
        check(len(made) == 1 and made[0].get("origKey") == "E" and made[0].get("bpm") == 78, "업로드 시 곡 라이브러리에 자동 등록(키 E · BPM 78)")
        check(len(linked) == 1 and linked[0].get("songId") == made[0].get("id") if made else False, "콘티 순서 항목이 새 곡과 연결됨(songId)")
        page.keyboard.press("Escape"); page.wait_for_timeout(260)
        check(page.locator("#sheetViewer").is_hidden() and page.locator("#sheetBack").is_hidden(), "Escape → 뷰어 닫힘(뒤 확인 시트도 열려 있지 않음)")

        # 9) 콘솔 · 에러 · 외부 요청
        check(len(bag["console"]) == 0, "로컬 모드 · 콘솔 에러 0 (%s)" % (bag["console"][:2] if bag["console"] else 0))
        check(len(bag["pageerrors"]) == 0, "로컬 모드 · 페이지 에러 0 (%s)" % (bag["pageerrors"][:2] if bag["pageerrors"] else 0))
        ext = [u for u in bag["external"] if not u.startswith(ALLOWED_EXT_HOSTS) and not u.startswith("https://cdn.jsdelivr.net/npm/tesseract.js")]
        check(len(ext) == 0, "로컬 모드 · 외부 요청 0 (Firebase SDK 제외 · %s)" % (ext[:2] if ext else "0"))
        ctx.close()

        # ══════════════════ C) 다크 모드 390×844 ══════════════════
        print("\n[C] 다크 모드 390×844 — 오늘 카드 · 뷰어")
        ctxD, pageD, bagD = new_page(b, "2026-12-27T10:20:00+09:00", "dark")
        seed(pageD, SONGS, [today_service()], sheets_of(imgs), "dark")
        wait_until(pageD, "() => { var c = document.getElementById('scoreCta'); return c && c.innerText.indexOf('악보 3/4') >= 0; }", 6000)
        pageD.wait_for_timeout(150)
        check(pageD.get_attribute("html", "data-theme") == "dark" and "악보 보기" in pageD.inner_text("#scoreCta") and "오늘 콘티 악보" in pageD.inner_text("#scoreCta"), "다크 모드 오늘 탭 — 악보 보기 카드 표시")
        sw_dark = pageD.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")
        check(sw_dark, "오늘 탭 390px 가로 오버플로 0 (다크)")
        sz = shot(pageD, "v122-02-today-dark.png")
        check(sz == (780, 1688), "스크린샷 v122-02-today-dark.png = %s" % (sz,))
        pageD.click(".score-cta-main"); pageD.wait_for_timeout(300)
        check(pageD.locator("#sheetViewer").is_visible() and pageD.locator("#svImg").count() == 1 and "팀 공유 악보 · v2" in pageD.inner_text("#svMeta"), "다크 모드에서도 뷰어 정상 — 악보·메타 표시")
        viewer_no_overflow(pageD, "다크 모드 1번 곡")
        pageD.click(".sv-close"); pageD.wait_for_timeout(200)
        check(len(bagD["console"]) == 0 and len(bagD["pageerrors"]) == 0, "다크 모드 · 콘솔/페이지 에러 0 (%s / %s)" % (bagD["console"][:1], bagD["pageerrors"][:1]))
        ctxD.close()

        # ══════════════════ D) 오늘 콘티 없음 → 가장 가까운 콘티 ══════════════════
        print("\n[D] 오늘(12.24 목) 콘티 없음 → 가장 가까운 콘티(12.27 주일) 안내")
        ctxU, pageU, bagU = new_page(b, "2026-12-24T09:00:00+09:00", "light")
        seed(pageU, SONGS, [today_service()], sheets_of(imgs), "light")
        wait_until(pageU, "() => { var c = document.getElementById('scoreCta'); return c && c.innerText.indexOf('악보 3/4') >= 0; }", 6000)
        pageU.wait_for_timeout(150)
        cta_u = pageU.inner_text("#scoreCta")
        check("다음 예배 콘티 악보" in cta_u and "주일 2부" in cta_u and "12.27 (주일) 11:00" in cta_u, "오늘 콘티가 없으면 카드 머리말이 「다음 예배 콘티 악보」 · 가장 가까운 예배 요약")
        pageU.click(".score-cta-main"); pageU.wait_for_timeout(300)
        vs = viewer_state(pageU)
        check(vs and vs["isToday"] is False and vs["svcId"] == "sv1" and pageU.locator("#svImg").count() == 1, "카드 탭 → 가장 가까운 콘티로 뷰어 열림(오늘 아님)")
        notice = pageU.inner_text("#svFallbackNotice") if pageU.locator("#svFallbackNotice").count() else ""
        check("오늘 콘티가 없어 가장 가까운 콘티를 열어요" in notice and "주일 2부" in notice and "12.27 (주일) 11:00" in notice, "안내 띠 「오늘 콘티가 없어 가장 가까운 콘티를 열어요 · 주일 2부 · 12.27 (주일) 11:00」")
        viewer_no_overflow(pageU, "가까운 콘티")
        shot(pageU, "v122-06-fallback-upcoming.png")
        pageU.click(".sv-close"); pageU.wait_for_timeout(200)
        check(pageU.locator("#sheetViewer").is_hidden(), "닫기 → 오늘 탭 복귀")
        check(len(bagU["console"]) == 0 and len(bagU["pageerrors"]) == 0, "가까운 콘티 · 콘솔/페이지 에러 0 (%s / %s)" % (bagU["console"][:1], bagU["pageerrors"][:1]))
        ctxU.close()

        # ══════════════════ E) 콘티 자체가 없음 ══════════════════
        print("\n[E] 콘티 없음 — 빈 화면 대신 새 예배 만들기 안내")
        ctxN, pageN, bagN = new_page(b, "2026-12-24T09:00:00+09:00", "light")
        seed(pageN, [], [], [], "light")
        pageN.wait_for_timeout(300)
        cta_n = pageN.inner_text("#scoreCta")
        check("악보 보기" in cta_n and "아직 예배 콘티가 없어요" in cta_n and "콘티 만들기" in cta_n, "콘티 없음 — 「악보 보기」 카드에 「아직 예배 콘티가 없어요 · …」 안내")
        pageN.click(".score-cta-main"); pageN.wait_for_timeout(300)
        empty_n = pageN.inner_text("#svEmptyNoService") if pageN.locator("#svEmptyNoService").count() else ""
        check(pageN.locator("#sheetViewer").is_visible() and "오늘 콘티가 아직 없어요" in empty_n and "콘티에서 새 예배 만들기" in empty_n, "빈 상태 — 「오늘 콘티가 아직 없어요」 · 「콘티에서 새 예배 만들기」 버튼(빈 화면 아님)")
        viewer_no_overflow(pageN, "콘티 없음 빈 상태")
        shot(pageN, "v122-07-empty-no-setlist.png")
        pageN.click('#svEmptyNoService [data-act="sv-goto-new"]'); pageN.wait_for_timeout(320)
        check(pageN.locator("#sheetViewer").is_hidden() and pageN.get_attribute("#view", "data-tab") == "conti" and pageN.locator(".form-card").count() == 1 and "새 예배 만들기" in pageN.inner_text(".form-card"), "「콘티에서 새 예배 만들기」 → 콘티 탭 · 새 예배 폼 열림")
        # 다시 열어 「닫기」 버튼 확인
        pageN.click('.tab[data-tab="today"]'); pageN.wait_for_timeout(220)
        pageN.click(".score-cta-main"); pageN.wait_for_timeout(260)
        pageN.click('#svEmptyNoService .sv-btn[data-act="sv-close"]'); pageN.wait_for_timeout(220)
        check(pageN.locator("#sheetViewer").is_hidden() and pageN.get_attribute("#view", "data-tab") == "today", "빈 상태 「닫기」 → 오늘 탭으로 깨끗하게 복귀")
        check(len(bagN["console"]) == 0 and len(bagN["pageerrors"]) == 0, "콘티 없음 · 콘솔/페이지 에러 0 (%s / %s)" % (bagN["console"][:1], bagN["pageerrors"][:1]))
        ctxN.close()

        # ══════════════════ F) 오늘 콘티에 찬양 곡 없음 ══════════════════
        print("\n[F] 오늘 콘티에 찬양 곡 없음 — 순서 채우기 안내")
        ctxF, pageF, bagF = new_page(b, "2026-12-27T10:20:00+09:00", "light")
        svc_f = today_service("찬양 없는 예배")
        svc_f["items"] = [{"id": "f1", "type": "기도", "songId": "", "title": "대표 기도", "key": "", "bpm": 0, "minutes": 3, "note": ""},
                          {"id": "f2", "type": "말씀", "songId": "", "title": "말씀 선포", "key": "", "bpm": 0, "minutes": 25, "note": ""}]
        seed(pageF, [], [svc_f], [], "light")
        pageF.wait_for_timeout(300)
        cta_f = pageF.inner_text("#scoreCta")
        check("찬양 0곡" in cta_f.replace("\n", " ") or "찬양 0곡" in cta_f, "찬양 곡 없는 콘티 — 카드에 찬양 0곡")
        pageF.click(".score-cta-main"); pageF.wait_for_timeout(300)
        empty_f = pageF.inner_text("#svEmptyNoSongs") if pageF.locator("#svEmptyNoSongs").count() else ""
        check("이 콘티에는 아직 찬양 곡이 없어요" in empty_f and "콘티에서 순서 채우기" in empty_f, "빈 상태 — 「이 콘티에는 아직 찬양 곡이 없어요」 · 「콘티에서 순서 채우기」")
        pageF.click('#svEmptyNoSongs [data-act="sv-goto-conti"]'); pageF.wait_for_timeout(320)
        check(pageF.locator("#sheetViewer").is_hidden() and pageF.get_attribute("#view", "data-tab") == "conti" and "찬양 없는 예배" in pageF.inner_text("#view"), "「콘티에서 순서 채우기」 → 해당 콘티 상세로 이동")
        check(len(bagF["console"]) == 0 and len(bagF["pageerrors"]) == 0, "찬양 없음 · 콘솔/페이지 에러 0 (%s / %s)" % (bagF["console"][:1], bagF["pageerrors"][:1]))
        ctxF.close()

        # ══════════════════ G) Claude 교차검수 반영 확인 ══════════════════
        print("\n[G] Claude 교차검수 반영 — 포커스·Enter·키 반복·↑↓ 페이징·숨김+빈 곡·팬 범위·지점 확대·기억·뒤로가기·업로드 대상·오늘 예배 선택")
        # G-1) 포커스 이동, 열자마자 Enter, 키 반복 무시, ↑/↓ 페이징, 숨김 상태에서 악보 없는 곡
        ctxG, pageG, bagG = new_page(b, "2026-12-27T10:20:00+09:00", "light")
        seed(pageG, SONGS, [today_service()], sheets_of(imgs), "light")
        wait_until(pageG, "() => { var c = document.getElementById('scoreCta'); return c && c.innerText.indexOf('악보 3/4') >= 0; }", 6000)
        pageG.click(".score-cta-main"); pageG.wait_for_timeout(320)
        check(pageG.evaluate("document.activeElement && document.activeElement.id") == "sheetViewer", "뷰어를 열면 포커스가 뷰어(#sheetViewer)로 이동")
        pageG.keyboard.press("Enter"); pageG.wait_for_timeout(240)
        vs = viewer_state(pageG)
        check(vs["idx"] == 1 and pageG.locator("#sheetViewer").is_visible() and pageG.inner_text("#svSongTitle").strip() == "주의 은혜라", "뷰어 연 직후 Enter(페달) → 다음 곡 2/4 (뷰어가 다시 열리지 않음)")
        pageG.evaluate("document.activeElement.dispatchEvent(new KeyboardEvent('keydown', {key: 'ArrowRight', repeat: true, bubbles: true, cancelable: true}))")
        pageG.wait_for_timeout(200)
        check(viewer_state(pageG)["idx"] == 1, "키 자동 반복(repeat:true) → 곡 넘김 무시(여러 곡 건너뛰기 방지)")
        pageG.keyboard.press("ArrowUp"); pageG.wait_for_timeout(220)
        up_i = viewer_state(pageG)["idx"]
        pageG.keyboard.press("ArrowDown"); pageG.wait_for_timeout(220)
        check(up_i == 0 and viewer_state(pageG)["idx"] == 1, "ArrowUp = 이전 · ArrowDown = 다음 (↑/↓ 를 보내는 페달 모드 대응)")
        pageG.keyboard.press("f"); pageG.wait_for_timeout(150)
        check(viewer_state(pageG)["chrome"] is False and "sv-noui" in (pageG.get_attribute("#sheetViewer", "class") or ""), "조작 막대 숨김(F) — 악보 있는 2번 곡")
        pageG.keyboard.press("ArrowRight"); pageG.wait_for_timeout(280)
        cls2 = pageG.get_attribute("#sheetViewer", "class") or ""
        check(viewer_state(pageG)["idx"] == 2 and "sv-noui" not in cls2 and pageG.locator(".sv-top").is_visible() and pageG.locator(".sv-close").is_visible() and pageG.locator("#svEmptySheet").is_visible(), "숨김 상태에서 악보 없는 곡(3번)으로 이동 → 조작 막대 자동 표시(닫기 가능 · 갇힘 방지)")
        pageG.keyboard.press("ArrowRight"); pageG.wait_for_timeout(280)
        cls3 = pageG.get_attribute("#sheetViewer", "class") or ""
        check(viewer_state(pageG)["idx"] == 3 and "sv-noui" in cls3, "다시 악보 있는 곡(4번)으로 가면 숨김 설정 유지")
        pageG.keyboard.press("f"); pageG.wait_for_timeout(150)
        check(viewer_state(pageG)["chrome"] is True and "sv-noui" not in (pageG.get_attribute("#sheetViewer", "class") or ""), "F 다시 → 조작 막대 표시")
        # G-2) 확대 팬 범위(이미지 기준) — 끝까지 끌어도 악보가 화면 밖으로 완전히 나가지 않음
        pageG.click(".sv-close"); pageG.wait_for_timeout(240)
        pageG.click(".score-cta-main"); pageG.wait_for_timeout(300)
        pageG.click('.sv [data-act="sv-fit"]'); pageG.wait_for_timeout(100)
        for _ in range(4):
            pageG.keyboard.press("+")
        pageG.wait_for_timeout(150)
        z4 = viewer_state(pageG)["zoom"]
        cx, cy = canvas_center(pageG)
        drag(pageG, cx + 300, cy, cx - 300, cy, 10)
        cx, cy = canvas_center(pageG)
        drag(pageG, cx, cy + 300, cx, cy - 300, 10)
        cl = pageG.evaluate("""() => { const i = document.querySelector('#svImg').getBoundingClientRect(); const c = document.querySelector('#svCanvas').getBoundingClientRect(); return { l: i.left, r: i.right, t: i.top, b: i.bottom, cl: c.left, cr: c.right, ct: c.top, cb: c.bottom }; }""")
        check(abs(z4 - 2) < 0.001 and cl["l"] <= cl["cl"] + 1 and cl["r"] >= cl["cr"] - 1, "2배 확대 후 끝까지 드래그해도 악보가 화면 밖으로 완전히 나가지 않음(이미지 기준 clamp) %s" % {k: round(v) for k, v in cl.items()})
        pageG.click('.sv [data-act="sv-fit"]'); pageG.wait_for_timeout(120)
        # G-3) 더블탭한 지점 기준 확대
        bx = pageG.locator("#svCanvas").bounding_box()
        px, py = bx["x"] + bx["width"] * 0.8, bx["y"] + bx["height"] * 0.7
        pageG.mouse.move(px, py); pageG.mouse.down(); pageG.mouse.up(); pageG.wait_for_timeout(70)
        pageG.mouse.down(); pageG.mouse.up(); pageG.wait_for_timeout(220)
        tf = pageG.evaluate("document.querySelector('#svImg').style.transform")
        check(abs(viewer_state(pageG)["zoom"] - 2.25) < 0.001 and "scale(2.25)" in tf and ("translate(0px, 0px)" not in tf), "더블탭한 지점 기준으로 확대(중앙 고정 아님) — %s" % tf)
        pageG.click('.sv [data-act="sv-fit"]'); pageG.wait_for_timeout(120)
        # G-4) 화면 탭 → 숨김이 예약된 직후 곡을 넘기면 새 곡에서 토글되지 않음
        pageG.click('#svStrip .sv-jchip[data-idx="0"]'); pageG.wait_for_timeout(260)
        cx, cy = canvas_center(pageG)
        pageG.mouse.move(cx, cy); pageG.mouse.down(); pageG.mouse.up()
        pageG.wait_for_timeout(60)
        pageG.keyboard.press("ArrowRight"); pageG.wait_for_timeout(420)
        check(viewer_state(pageG)["idx"] == 1 and viewer_state(pageG)["chrome"] is True, "화면 탭 직후 곡을 넘기면(예약 취소) 새 곡에서 조작 막대가 숨겨지지 않음 (%s)" % viewer_state(pageG))
        check(len(bagG["console"]) == 0 and len(bagG["pageerrors"]) == 0, "교차검수 반영 G-1 · 콘솔/페이지 에러 0 (%s / %s)" % (bagG["console"][:1], bagG["pageerrors"][:1]))
        ctxG.close()

        # G-5) 마지막 곡이 악보 없음 — 숨김 상태로 넘어와도 갇히지 않음 · 마지막 본 곡 기억 · 뒤로가기
        ctxH, pageH, bagH = new_page(b, "2026-12-27T10:20:00+09:00", "light")
        svc_last = today_service("마지막 곡 악보 없음")
        svc_last["id"] = "sv_last"
        svc_last["items"] = [
            {"id": "l1", "type": "찬양", "songId": "sg1", "title": "빛으로 비추시네", "key": "D", "bpm": 72, "minutes": 5, "note": ""},
            {"id": "l2", "type": "찬양", "songId": "sg4", "title": "은혜의 강가로", "key": "A", "bpm": 66, "minutes": 5, "note": ""},
        ]
        seed(pageH, SONGS, [svc_last], sheets_of(imgs), "light")
        wait_until(pageH, "() => { var c = document.getElementById('scoreCta'); return c && c.innerText.indexOf('악보 1/2') >= 0; }", 6000)
        pageH.click(".score-cta-main"); pageH.wait_for_timeout(300)
        pageH.keyboard.press("f"); pageH.wait_for_timeout(120)
        pageH.keyboard.press("ArrowRight"); pageH.wait_for_timeout(300)
        check(viewer_state(pageH)["idx"] == 1 and pageH.locator("#svEmptySheet").is_visible() and pageH.locator(".sv-close").is_visible() and "sv-noui" not in (pageH.get_attribute("#sheetViewer", "class") or ""), "마지막 곡이 악보 없음 — 숨김 상태에서 넘어와도 닫기 버튼·안내 카드 보임(갇힘 없음)")
        pageH.click(".sv-close"); pageH.wait_for_timeout(300)
        check(pageH.locator("#sheetViewer").is_hidden(), "닫기 정상")
        pageH.click(".score-cta-main"); pageH.wait_for_timeout(340)
        check(viewer_state(pageH)["idx"] == 1 and pageH.inner_text("#svSongTitle").strip() == "은혜의 강가로", "다시 열면 지난번에 보던 곡(2/2 은혜의 강가로)부터 시작")
        pageH.go_back(); pageH.wait_for_timeout(400)
        check(pageH.locator("#sheetViewer").is_hidden() and viewer_state(pageH) is None and pageH.locator("#scoreCta").count() == 1, "브라우저/Android 뒤로가기 → 앱을 벗어나지 않고 뷰어만 닫힘(오늘 탭 유지)")
        check(pageH.title() == "찬양팀 다이어리" and pageH.get_attribute("#view", "data-tab") == "today", "뒤로가기 후에도 같은 페이지 · 오늘 탭")
        check(len(bagH["console"]) == 0 and len(bagH["pageerrors"]) == 0, "교차검수 반영 G-5 · 콘솔/페이지 에러 0 (%s / %s)" % (bagH["console"][:1], bagH["pageerrors"][:1]))
        ctxH.close()

        # G-6) 업로드 대상 고정 — 「악보 올리기」를 누른 곡(itemId) 기준(파일 고르는 사이 콘티 순서가 바뀌어도)
        ctxI, pageI, bagI = new_page(b, "2026-12-27T10:20:00+09:00", "light")
        seed(pageI, SONGS, [today_service()], sheets_of(imgs), "light")
        wait_until(pageI, "() => { var c = document.getElementById('scoreCta'); return c && c.innerText.indexOf('악보 3/4') >= 0; }", 6000)
        pageI.click(".score-cta-main"); pageI.wait_for_timeout(300)
        pageI.click('#svStrip .sv-jchip[data-idx="2"]'); pageI.wait_for_timeout(260)
        check(pageI.locator("#svEmptySheet").is_visible() and pageI.inner_text("#svSongTitle").strip() == "은혜의 강가로", "업로드 대상 테스트 — 3번 은혜의 강가로(악보 없음) 빈 카드")
        pageI.click('.sv-tools [data-act="sv-upload"]'); pageI.wait_for_timeout(150)
        # 파일을 고르는 사이 콘티 순서가 바뀐 상황(은혜의 강가로를 맨 앞으로 이동)
        pageI.evaluate("""() => { const sv = JSON.parse(localStorage.getItem('wt.services')); const it = sv[0].items; const k = it.findIndex(x => x.id === 'it4'); if (k > 0){ const x = it.splice(k, 1)[0]; it.unshift(x); } localStorage.setItem('wt.services', JSON.stringify(sv)); }""")
        pageI.set_input_files("#svFileInput", up1)
        ok_re = wait_until(pageI, "() => { var s = window.__worshipViewerState(); return s && s.uploading === false && window.__worshipSheetCache().imgs.indexOf('sg4') >= 0; }", 12000, 200)
        pageI.wait_for_timeout(300)
        cache_i = pageI.evaluate("() => window.__worshipSheetCache()")
        rec_sg4 = cache_i["recs"].get("sg4") or {}
        rec_sg2 = cache_i["recs"].get("sg2") or {}
        check(ok_re and rec_sg4.get("scope") == "local" and rec_sg4.get("version") == 1, "순서가 바뀌어도 누른 곡(은혜의 강가로·sg4)에 업로드됨")
        check(rec_sg2.get("version") == 1 and rec_sg2.get("scope") == "local", "다른 곡(주의 은혜라·sg2) 악보는 건드리지 않음")
        check(viewer_state(pageI)["idx"] == 2 and pageI.inner_text("#svSongTitle").strip() == "주의 은혜라", "업로드가 끝나도 보던 자리(3번 자리)를 유지 — 원래 곡으로 되돌아가지 않음")
        pageI.keyboard.press("Escape"); pageI.wait_for_timeout(240)
        check(len(bagI["console"]) == 0 and len(bagI["pageerrors"]) == 0, "교차검수 반영 G-6 · 콘솔/페이지 에러 0 (%s / %s)" % (bagI["console"][:1], bagI["pageerrors"][:1]))
        ctxI.close()

        # G-7) 오늘 예배 선택 — 1부(09:00) 진행 중(10:01)엔 1부, 2부 시간(11:30)엔 2부, 밤(21:00)엔 그날 마지막(2부)
        svc_a = today_service("주일 1부 예배"); svc_a["id"] = "sv_a"; svc_a["time"] = "09:00"; svc_a["kind"] = "주일 1부"
        svc_b = today_service("주일 2부 예배"); svc_b["id"] = "sv_b"; svc_b["time"] = "11:00"; svc_b["kind"] = "주일 2부"
        picks = {}
        for label, iso in (("1001", "2026-12-27T10:01:00+09:00"), ("1130", "2026-12-27T11:30:00+09:00"), ("2100", "2026-12-27T21:00:00+09:00")):
            cT, pT, bT = new_page(b, iso, "light")
            seed(pT, SONGS, [svc_a, svc_b], sheets_of(imgs), "light")
            pT.wait_for_timeout(300)
            picks[label] = pT.inner_text("#scoreCta").replace("\n", " | ")
            cT.close()
        check("주일 1부" in picks["1001"] and "주일 1부 예배" in picks["1001"], "오늘 예배 선택 — 10:01(1부 09:00 진행 중)엔 2부가 아니라 1부 (%s)" % picks["1001"][:60])
        check("주일 2부" in picks["1130"] and "주일 2부 예배" in picks["1130"], "오늘 예배 선택 — 11:30엔 2부 (%s)" % picks["1130"][:60])
        check("주일 2부" in picks["2100"], "오늘 예배 선택 — 21:00(모두 지난 뒤)엔 그날 마지막 예배(2부)")

        b.close()

    # 스크린샷 규격 확인 (390×844 @2x = 780×1688)
    files = sorted(f for f in os.listdir(SHOTS) if f.startswith("v122-") and f.endswith(".png"))
    sizes_ok = all(Image.open(os.path.join(SHOTS, f)).size == (780, 1688) for f in files)
    check(len(files) >= 4 and sizes_ok, "v121 스크린샷 %d장 모두 780×1688 (390×844 @2x)" % len(files))
    for need in ("v122-01-today-light.png", "v122-02-today-dark.png", "v122-03-fullscreen-sheet-viewer.png", "v122-04-fullscreen-empty-fallback.png"):
        check(need in files, "필수 스크린샷 존재 — %s" % need)
    jpgs = [f for f in os.listdir(APP_DIR) if f.lower().endswith((".jpg", ".jpeg"))]
    check(not any("1000100045" in f for f in jpgs) and not any("1000100045" in f for f in os.listdir(SHOTS)), "실제 악보 이미지 · 저장소/스크린샷에 미포함(합성 이미지만 사용)")

    passed = sum(1 for ok, _ in RESULTS if ok)
    failed = len(RESULTS) - passed
    summary = ["찬양팀 다이어리 v1.2.2 검수 결과 — PASS %d / FAIL %d" % (passed, failed)]
    summary += [("PASS  " if ok else "FAIL  ") + m for ok, m in RESULTS]
    with open(os.path.join(EVID, "test-results.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(summary) + "\n")
    print("\n==== %d / %d PASS · %d FAIL ====" % (passed, len(RESULTS), failed))
    if failed:
        print("실패 목록:")
        for ok, m in RESULTS:
            if not ok:
                print("  - " + m)
    srv.shutdown()
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
