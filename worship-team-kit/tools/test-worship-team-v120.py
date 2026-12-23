#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""찬양팀 다이어리 v1.2.0 — 악보 이미지 OCR 자동 입력 + 팀 공유 악보(수정본)·수정 알림 검수.

실행:
  LD_LIBRARY_PATH=/workspace/work/syslibs/usr/lib/x86_64-linux-gnu \\
    python3 apps/worship-team-kit/tools/test-worship-team-v120.py

검수 항목
  1) 로컬 모드(혼자 쓰기) — Tesseract.js(kor+eng) 실전 OCR
     · 합성 악보 1: 빛으로 비추시네 / Key: A / ♩=74 / 4/4 → 자동 입력·저장·IndexedDB 유지·새로고침 후 유지
     · 합성 악보 2: 주의 은혜라 / G Key / BPM 68 / 3/4 → 수정 화면에서 교체 + 덮어쓰기 확인 → 악보 v2
     · 파일명 폴백: blank 이미지 + '빛으로 비추시네_G_72bpm.jpg' → 파일명에서 제목·원키·BPM, 박자는 직접 확인 필요 + 빠른 선택
     · 실제 악보 4(사용자 제공 이미지 · 로컬 경로만 참조, 저장소 커밋 금지): 천사 찬송하기를 →
       원키 F(코드 추정) · 아티스트 · #새찬송가 126장 · 송폼 A–B · BPM/박자 직접 확인 필요
     · 390px 라이트/다크 스크린샷 · 콘솔/페이지 에러 0 · 금지어 0
  2) 실제 Firebase(Spark 무료) 팀 공유 2세션
     · 리더가 악보 업로드(v1) → 팀원 실시간 수신·같은 이미지
     · 팀원이 수정본 악보 업로드(v2) → 리더에게 실시간 반영 + 🔔 [수빈님] … 악보가 수정됐어요 (v2) 토스트·배너
     · 곡 카드 '수정됨'·'악보 v2' 배지 · 악보 보기 · 카톡 알리기 문구에 수정본 안내
     · 리더가 v3 → 팀원에게 알림·모두 읽음 · 기존 v1.1.0 팀 공유(곡 실시간 동기화·팀 설정 카드) 회귀
  3) 정적 점검 — 버전 1.2.0 · 서비스워커 캐시 · privacy · 금지어 · 규칙 파일 · 실제 이미지 미커밋
"""
import json
import os
import re
import sys
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
ROOT = os.path.dirname(KIT)                  # apps/
WS = os.path.dirname(ROOT)                   # /workspace
APP_DIR = os.path.join(ROOT, "worship-team")
DOCS = os.path.join(WS, "documents", "app-upgrades", "worship-team-v1.2.0")
SHOTS = os.path.join(DOCS, "screenshots")
EVID = os.path.join(DOCS, "evidence")
SHEET_DIR = os.path.join(WS, "tmp", "worship-v120", "sheets")
ACTUAL_IMG = os.path.join(WS, "attachments", "2026-12-23", "1000100045-3bb2a1b32583417fb371bc9236d28e08.jpg")
os.makedirs(SHOTS, exist_ok=True)
os.makedirs(EVID, exist_ok=True)
os.makedirs(SHEET_DIR, exist_ok=True)

RESULTS = []
BASE_URL = None
SKIP_TEAM = os.environ.get("V120_SKIP_TEAM") == "1"
ALLOWED_OCR_HOSTS = ("cdn.jsdelivr.net", "tessdata.projectnaptha.com", "unpkg.com")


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


def shot(page, name):
    path = os.path.join(SHOTS, name)
    page.screenshot(path=path)
    return path


def ls(page, key):
    return page.evaluate("(k) => { try { return JSON.parse(localStorage.getItem('wt.' + k)); } catch(e){ return null; } }", key)


def wait_until(page, js, timeout=15000, step=250):
    t0 = time.time()
    while (time.time() - t0) * 1000 < timeout:
        try:
            if page.evaluate(js):
                return True
        except Exception:
            pass
        page.wait_for_timeout(step)
    return False


def settle(page):
    try:
        wait_until(page, "(function(){var t=document.getElementById('toast'); return !t || t.hidden;})()", 4000, 120)
    except Exception:
        pass
    page.evaluate("window.scrollTo(0,0)")
    page.wait_for_timeout(200)


def wait_ocr(page, timeout=120000):
    ok = wait_until(page, "(function(){var e=document.querySelector('#sheetOcrStatus'); if(!e) return false; var t=e.innerText; return t.indexOf('자동 입력 완료')>=0 || t.indexOf('인식된 항목이 적어요')>=0;})()", timeout, 300)
    st = page.inner_text("#sheetOcrStatus") if page.locator("#sheetOcrStatus").count() else ""
    return ok, st.strip()


def field(page, sel):
    return page.input_value(sel)


def badges(page):
    return " | ".join(page.locator(".so-tags .so-badge").all_inner_texts()) if page.locator(".so-tags .so-badge").count() else ""


def prepare_test_images():
    """합성 한국어 악보 3장을 만든다(실제 이미지는 attachments/ 로컬 경로만 참조)."""
    from PIL import Image, ImageDraw, ImageFont
    title_font = "/usr/share/fonts/pickle-hwp/NotoSerifCJKkr-Regular.ttf"
    reg_font = "/workspace/work/shorts-bethlehem/fonts/NanumGothic-Regular.ttf"
    bold_font = "/workspace/work/fonts_hp/NanumGothic-Bold.ttf"
    if not os.path.exists(title_font):
        title_font = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"
    p1 = os.path.join(SHEET_DIR, "case1-bichim.png")
    p2 = os.path.join(SHEET_DIR, "case2-juui.png")
    p3 = os.path.join(SHEET_DIR, "빛으로 비추시네_G_72bpm.jpg")

    def base(title, meta_lines, chords, lyric):
        im = Image.new("RGB", (1080, 1400), "white")
        d = ImageDraw.Draw(im)
        ft = ImageFont.truetype(title_font, 68)
        fm = ImageFont.truetype(reg_font, 36)
        fc = ImageFont.truetype(bold_font, 30)
        fl = ImageFont.truetype(reg_font, 32)
        bb = d.textbbox((0, 0), title, font=ft)
        d.text(((1080 - (bb[2] - bb[0])) // 2, 40), title, font=ft, fill="black")
        return im, d, fm, fc, fl

    # case 1 — 빛으로 비추시네 / Key: A / ♩=74 / 4/4
    im, d, fm, fc, fl = base("빛으로 비추시네", None, None, None)
    m1, m2, m3 = "Key: A", "= 74", "4/4"
    w1 = d.textbbox((0, 0), m1, font=fm)[2]
    w2 = d.textbbox((0, 0), m2, font=fm)[2]
    w3 = d.textbbox((0, 0), m3, font=fm)[2]
    x = (1080 - (w1 + 40 + 46 + w2 + 60 + w3)) // 2
    y = 150
    d.text((x, y), m1, font=fm, fill="#222222")
    x += w1 + 40
    d.ellipse([x, y + 24, x + 22, y + 40], fill="#222222")
    d.rectangle([x + 20, y - 4, x + 24, y + 36], fill="#222222")
    x += 46
    d.text((x, y - 6), m2, font=fm, fill="#222222")
    x += w2 + 60
    d.text((x, y), m3, font=fm, fill="#222222")
    d.text((70, 250), "A    E    F#m    D", font=fc, fill="#1f3fa0")
    for i in range(5):
        d.line([(60, 315 + i * 14), (1020, 315 + i * 14)], fill="#555555", width=2)
    yy = 400
    for line in ["1. 빛으로 비추시네 주의 사랑 안에서", "2. 주의 빛으로 나를 이끄소서"]:
        d.text((90, yy), line, font=fl, fill="#111111")
        yy += 60
        for i in range(5):
            d.line([(60, yy - 40 + i * 10), (1020, yy - 40 + i * 10)], fill="#888888", width=1)
        yy += 62
    im.save(p1)

    # case 2 — 주의 은혜라 / G Key / BPM 68 / 3/4
    im, d, fm, fc, fl = base("주의 은혜라", None, None, None)
    meta = "G Key      BPM 68      3/4"
    bb = d.textbbox((0, 0), meta, font=fm)
    d.text(((1080 - (bb[2] - bb[0])) // 2, 150), meta, font=fm, fill="#222222")
    d.text((70, 250), "G    D    Em    C", font=fc, fill="#1f3fa0")
    for i in range(5):
        d.line([(60, 315 + i * 14), (1020, 315 + i * 14)], fill="#555555", width=2)
    yy = 400
    for line in ["1. 주의 은혜라 나를 붙드시니", "2. 주의 사랑이 영원하도다"]:
        d.text((90, yy), line, font=fl, fill="#111111")
        yy += 60
        for i in range(5):
            d.line([(60, yy - 40 + i * 10), (1020, yy - 40 + i * 10)], fill="#888888", width=1)
        yy += 62
    im.save(p2)

    # case 3 — 글자 없는 이미지 + 파일명 폴백 빛으로 비추시네_G_72bpm.jpg
    im = Image.new("RGB", (900, 1200), "white")
    d = ImageDraw.Draw(im)
    d.rectangle([80, 80, 820, 1120], outline=(246, 246, 246), width=2)
    im.save(p3)
    return p1, p2, p3


SHARE_STUB = r"""
(function(){
  window.__shared = [];
  try {
    Object.defineProperty(navigator, 'share', {
      value: function(data){ window.__shared.push({ title: data && data.title, text: data && data.text }); return Promise.resolve(); },
      configurable: true
    });
  } catch(e){}
})();
"""

TOAST_LOG = r"""
(function(){
  window.__toastLog = [];
  var bind = function(){
    var t = document.getElementById('toast'); if (!t) return;
    new MutationObserver(function(){ if (t.textContent) window.__toastLog.push(t.textContent); }).observe(t, { childList: true, characterData: true, subtree: true });
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', bind); else bind();
})();
"""

SEED_JS = r"""
(function(){
  var now = Date.now();
  localStorage.setItem('wt.songs', JSON.stringify([{ id:'sg_seed1', title:'빛으로 비추시네', artist:'어노인팅', origKey:'G', perfKey:'D', bpm:72, meter:'4/4', chords:'V1  G  D/F#  Em  C', memo:'2절 후 브릿지', link:'', createdAt: now, updatedAt: now }]));
  localStorage.setItem('wt.services', JSON.stringify([{ id:'sv_seed1', date:'2026-12-27', time:'11:00', kind:'주일 2부', title:'송년 주일', leader:'지훈', notes:'', items:[{ id:'it_seed1', type:'찬양', songId:'sg_seed1', title:'빛으로 비추시네', key:'D', bpm:72, minutes:5, note:'' }], rehearsal:{ at:'', memo:'', checks:{}, good:'', improve:'' }, createdAt: now, updatedAt: now }]));
})();
"""


def new_page(b, block_firebase=False, viewport=None):
    ctx = b.new_context(viewport=viewport or {"width": 390, "height": 844}, device_scale_factor=2, locale="ko-KR")
    if block_firebase:
        ctx.route("**/firebase-config.js", lambda route: route.fulfill(status=404, body=""))
    page = ctx.new_page()
    page.add_init_script(SHARE_STUB)
    page.add_init_script(TOAST_LOG)
    return ctx, page


def open_settings(page):
    page.click('.tab[data-tab="settings"]')
    page.wait_for_timeout(200)


def wait_ready(page):
    open_settings(page)
    return wait_until(page, "document.querySelector('#teamCard') && /무료 모드|연결 오류|Firebase 설정 대기/.test(document.querySelector('#teamCard').innerText)", 25000)


def set_theme(page, want):
    for _ in range(4):
        cur = page.evaluate("document.documentElement.getAttribute('data-theme')")
        if cur == want:
            return True
        page.click("#themeBtn")
        page.wait_for_timeout(150)
    return page.evaluate("document.documentElement.getAttribute('data-theme')") == want


def sheet_get(page, song_id):
    return page.evaluate("async (id) => { const r = await window.__worshipSheetGet(id); return r ? { v: r.version, scope: r.scope, len: r.dataUrl.length, mime: r.mime, w: r.width, h: r.height, who: r.updatedByName } : null; }", song_id)


def main():
    global BASE_URL
    srv, BASE_URL = start_server()
    CASE1, CASE2, CASE3 = prepare_test_images()
    actual_result = {}

    with sync_playwright() as p:
        b = p.chromium.launch()

        # ══════════════════ A) 로컬 모드 — OCR 자동 입력 ══════════════════
        print("\n[A] 로컬 모드 — 악보 사진 OCR 자동 입력")
        ctx0, page0 = new_page(b, block_firebase=True)
        errs0, cons0, ext0 = [], [], []
        page0.on("pageerror", lambda e: errs0.append(str(e)))
        page0.on("console", lambda m: cons0.append(m.text) if m.type == "error" else None)
        page0.on("request", lambda r: ext0.append(r.url) if not (r.url.startswith(BASE_URL) or r.url.startswith("data:") or r.url.startswith("blob:")) else None)
        page0.goto(BASE_URL)
        page0.wait_for_timeout(500)

        page0.click('.tab[data-tab="songs"]')
        page0.click('.vhead [data-act="song-new"]')
        page0.wait_for_timeout(280)
        check(page0.locator("#sheetOcrBox").count() == 1, "곡 추가 폼 상단 · 악보 사진 올리기(자동 입력) 영역 표시")
        check("악보 이미지는 이 기기에만 저장돼요" in page0.inner_text("#sheetOcrBox") and "곡 정보만 팀과 공유" in page0.inner_text("#sheetOcrBox"), "로컬 모드 안내 문구 — 악보 이미지는 이 기기에만 저장 · 곡 정보만 팀과 공유")

        # ── 케이스 1: 합성 악보 1 ──
        page0.set_input_files("#sheetFileInput", CASE1)
        analyzing_seen = False
        t0 = time.time()
        while time.time() - t0 < 2.5:
            if page0.locator("#sheetOcrStatus").count() and "이미지 분석 중" in page0.inner_text("#sheetOcrStatus"):
                analyzing_seen = True
                break
            page0.wait_for_timeout(80)
        check(analyzing_seen, "업로드 즉시 진행 표시 '이미지 분석 중…'")
        ok, st1 = wait_ocr(page0, 120000)
        check(ok and "자동 입력 완료! 틀린 곳만 확인해 주세요" in st1, "케이스 1(빛으로 비추시네) · 상태 '자동 입력 완료! 틀린 곳만 확인해 주세요' (%s)" % st1)
        t1 = page0.input_value('[data-bind="song.title"]')
        k1 = page0.input_value('[data-change="song.origKey"]')
        b1 = page0.input_value('[data-change="song.bpm"]')
        m1 = page0.input_value('[data-change="song.meter"]')
        check(t1 == "빛으로 비추시네", "케이스 1 · 곡 제목 OCR = 빛으로 비추시네 (%s)" % t1)
        check(k1 == "A", "케이스 1 · 원키 OCR = A (%s)" % k1)
        check(b1 == "74", "케이스 1 · BPM OCR ♩=74 (%s)" % b1)
        check(m1 == "4/4", "케이스 1 · 박자 OCR = 4/4 (%s)" % m1)
        bd1 = badges(page0)
        check("자동 인식" in bd1 and page0.locator('.so-tags .so-badge[data-sheet-badge="title"]').count() == 1, "케이스 1 · 인라인 배지 '자동 인식' 표시")
        check(page0.locator(".so-thumb").count() == 1, "케이스 1 · 썸네일 미리보기 표시")
        settle(page0)
        shot(page0, "v120-01-ocr-form-light.png")
        set_theme(page0, "dark")
        settle(page0)
        shot(page0, "v120-02-ocr-form-dark.png")
        set_theme(page0, "light")
        settle(page0)

        page0.click('[data-act="song-save"]')
        ok = wait_until(page0, "document.querySelector('#sheetCard') && !!document.querySelector('#sheetCard img')", 8000)
        check(ok, "케이스 1 · 곡 저장 → 상세 화면 악보 카드에 이미지 표시")
        s1 = [s for s in (ls(page0, "songs") or []) if s.get("title") == "빛으로 비추시네"][0]
        sid1 = s1["id"]
        rec1 = sheet_get(page0, sid1)
        check(rec1 and rec1["v"] == 1 and rec1["scope"] == "local" and rec1["len"] <= 700000 and rec1["mime"] == "image/jpeg", "케이스 1 · IndexedDB 저장(로컬·v1·%s자 ≤ 700,000)" % (rec1 or {}).get("len"))
        settle(page0)
        shot(page0, "v120-03-song-sheet-card-light.png")
        set_theme(page0, "dark")
        settle(page0)
        shot(page0, "v120-04-song-sheet-card-dark.png")
        set_theme(page0, "light")
        settle(page0)

        # 확대 보기
        page0.click('#sheetCard [data-act="sheet-zoom"]')
        page0.wait_for_timeout(250)
        check(page0.locator("#sheetBack").is_visible() and page0.locator(".sheet .zoom-img").count() == 1, "악보 확대 보기 시트 표시")
        page0.click('.sheet [data-act="sheet-close"]')
        page0.wait_for_timeout(200)

        # 새로고침 후 유지 (IndexedDB)
        page0.reload()
        page0.wait_for_timeout(900)
        page0.click('.tab[data-tab="songs"]')
        page0.wait_for_timeout(350)
        page0.click('.song-card[data-id="%s"]' % sid1)
        page0.wait_for_timeout(400)
        img_after = page0.locator("#sheetCard img").count() and page0.get_attribute("#sheetCard img", "src") or ""
        check(len(img_after) > 1000 and "v1" in page0.inner_text("#sheetCard") and "이 기기에만 저장" in page0.inner_text("#sheetCard"), "새로고침 후에도 IndexedDB 악보 이미지·v1 유지")

        # ── 케이스 2: 수정 화면에서 교체 + 덮어쓰기 확인 + v2 ──
        page0.click('[data-act="song-edit"]')
        page0.wait_for_timeout(300)
        check("현재 악보 · v1" in page0.inner_text("#sheetOcrBox"), "수정 폼 · 현재 악보 v1 미리보기 표시")
        page0.set_input_files("#sheetFileInput", CASE2)
        ok, st2 = wait_ocr(page0, 120000)
        check(ok and "자동 입력 완료" in st2, "케이스 2(주의 은혜라) · OCR 완료 (%s)" % st2)
        check(page0.input_value('[data-bind="song.title"]') == "빛으로 비추시네", "케이스 2 · 기존 제목은 자동으로 덮어쓰지 않음")
        check(page0.locator('[data-act="sheet-overwrite"]').count() == 1, "케이스 2 · 기존 값이 있는 칸 — '자동 인식값으로 덮어쓰기' 버튼 표시")
        page0.click('[data-act="sheet-overwrite"]')
        page0.wait_for_timeout(250)
        check("자동 인식값으로 덮어쓸까요?" in page0.inner_text("#sheet"), "케이스 2 · '자동 인식값으로 덮어쓸까요?' 확인 시트 표시")
        page0.click('[data-act="sheet-overwrite-ok"]')
        page0.wait_for_timeout(300)
        t2 = page0.input_value('[data-bind="song.title"]')
        k2 = page0.input_value('[data-change="song.origKey"]')
        b2 = page0.input_value('[data-change="song.bpm"]')
        m2 = page0.input_value('[data-change="song.meter"]')
        check(t2 == "주의 은혜라" and k2 == "G" and b2 == "68" and m2 == "3/4", "케이스 2 · 덮어쓰기 후 제목·원키·BPM·박자 (%s/%s/%s/%s)" % (t2, k2, b2, m2))
        page0.click('[data-act="song-save"]')
        ok = wait_until(page0, "(function(){var m=window.__worshipSheetMeta(); return m && m['%s'] && m['%s'].version===2;})()" % (sid1, sid1), 8000)
        check(ok, "케이스 2 · 악보 교체 저장 → 로컬 악보 v2")
        rec2 = sheet_get(page0, sid1)
        check(rec2 and rec2["v"] == 2, "케이스 2 · IndexedDB 레코드 version 2")
        s_after = [s for s in (ls(page0, "songs") or []) if s["id"] == sid1][0]
        check(s_after["title"] == "주의 은혜라" and s_after["origKey"] == "G" and s_after["bpm"] == 68 and s_after["meter"] == "3/4", "케이스 2 · 곡 정보도 수정본으로 저장")
        page0.wait_for_timeout(300)
        check("v2" in page0.inner_text("#sheetCard"), "케이스 2 · 상세 악보 카드 v2 표시")

        # ── 케이스 3: 파일명 폴백 ──
        page0.click('[data-act="song-back"]')
        page0.wait_for_timeout(250)
        page0.click('.vhead [data-act="song-new"]')
        page0.wait_for_timeout(250)
        page0.set_input_files("#sheetFileInput", CASE3)
        ok, st3 = wait_ocr(page0, 120000)
        check(ok and "인식된 항목이 적어요. 아래에서 직접 입력해 주세요" in st3, "케이스 3(파일명 폴백) · 저화질 안내 문구 (%s)" % st3)
        t3 = page0.input_value('[data-bind="song.title"]')
        k3 = page0.input_value('[data-change="song.origKey"]')
        b3 = page0.input_value('[data-change="song.bpm"]')
        bd3 = badges(page0)
        check(t3 == "빛으로 비추시네" and k3 == "G" and b3 == "72", "케이스 3 · 파일명에서 제목·원키·BPM 제안 (%s/%s/%s)" % (t3, k3, b3))
        check("박자 직접 확인 필요" in bd3 and page0.locator('.so-quick [data-act="sheet-meter"]').count() == 5, "케이스 3 · 박자는 '직접 확인 필요' + 빠른 선택 버튼 5종")
        settle(page0)
        shot(page0, "v120-05-filename-fallback-light.png")
        page0.click('.so-quick [data-act="sheet-meter"][data-meter="4/4"]')
        page0.wait_for_timeout(250)
        check(page0.input_value('[data-change="song.meter"]') == "4/4", "케이스 3 · 박자 빠른 선택 버튼으로 4/4 선택")
        page0.click('[data-act="song-save"]')
        page0.wait_for_timeout(600)
        songs3 = ls(page0, "songs") or []
        s3 = [s for s in songs3 if s.get("title") == "빛으로 비추시네"][0] if songs3 else None
        check(bool(s3) and s3["origKey"] == "G" and s3["bpm"] == 72 and s3["meter"] == "4/4", "케이스 3 · 곡 저장 (파일명 값 + 선택한 박자)")
        rec3 = sheet_get(page0, s3["id"]) if s3 else None
        check(bool(rec3) and rec3["v"] == 1, "케이스 3 · 악보 이미지 IndexedDB 저장")

        # ── 케이스 4: 실제 사용자 악보 이미지 (로컬 참조만) ──
        if os.path.exists(ACTUAL_IMG):
            print("\n[실제 악보] 천사 찬송하기를 — OCR 실전")
            page0.click('[data-act="song-back"]')
            page0.wait_for_timeout(250)
            page0.click('.vhead [data-act="song-new"]')
            page0.wait_for_timeout(250)
            page0.set_input_files("#sheetFileInput", ACTUAL_IMG)
            ok4, st4 = wait_ocr(page0, 180000)
            t4 = page0.input_value('[data-bind="song.title"]')
            a4 = page0.input_value('[data-bind="song.artist"]')
            k4 = page0.input_value('[data-change="song.origKey"]')
            b4 = page0.input_value('[data-change="song.bpm"]')
            m4 = page0.input_value('[data-change="song.meter"]')
            memo4 = page0.input_value('[data-bind="song.memo"]')
            bd4 = badges(page0)
            actual_result = {"status": st4, "title": t4, "artist": a4, "origKey": k4, "bpm": b4, "meterField": m4, "memo": memo4, "badges": bd4}
            check(ok4 and "자동 입력 완료" in st4, "실제 악보 4 · OCR 완료 (%s)" % st4)
            check(bool(t4) and ("천사" in t4) and ("찬송" in t4), "실제 악보 4 · 곡 제목 인식 (%s)" % t4)
            check(k4 == "F" and "F (코드 추정)" in bd4, "실제 악보 4 · Key 라벨 없음 → 코드 휴리스틱 원키 F (코드 추정) (%s / %s)" % (k4, bd4))
            check("Wesley" in a4 and "Medelssohn" in a4, "실제 악보 4 · 우상단 작사/작곡 OCR → 아티스트 (%s)" % a4)
            check(b4 == "" and "BPM 직접 확인 필요" in bd4, "실제 악보 4 · BPM 인쇄 없음 → 빈 칸 + 직접 확인 필요 (%r)" % b4)
            check("박자 직접 확인 필요" in bd4 and page0.locator('.so-quick [data-act="sheet-meter"]').count() == 5, "실제 악보 4 · 박자 미검출 → 직접 확인 필요 + 선택 버튼")
            check("새찬송가 126장" in memo4 and "126" in memo4, "실제 악보 4 · [새찬송가 126장] → 메모 #새찬송가 126장 (%s)" % memo4)
            check("이억수" in memo4, "실제 악보 4 · 사보/화음 이억수 → 메모 반영")
            check("송폼 A–B" in memo4, "실제 악보 4 · 파란 섹션 A/B → 송폼 A–B 힌트")
            page0.click('[data-act="song-save"]')
            page0.wait_for_timeout(700)
            cand4 = [s for s in (ls(page0, "songs") or []) if s.get("artist") and "Wesley" in s.get("artist", "")]
            s4 = cand4[0] if cand4 else None
            rec4 = sheet_get(page0, s4["id"]) if s4 else None
            check(bool(s4) and s4["origKey"] == "F" and s4["bpm"] == 0, "실제 악보 4 · 곡 저장 (원키 F · BPM 미입력 = 지어내지 않음)")
            check(bool(rec4) and rec4["len"] <= 700000, "실제 악보 4 · 압축 저장 ≤ 700,000자 (%s자)" % (rec4 or {}).get("len"))
            actual_result["saved_bpm"] = s4["bpm"] if s4 else None
            actual_result["stored_len"] = rec4["len"] if rec4 else None
        else:
            check(True, "실제 악보 이미지 없음 — 로컬 경로 미존재로 케이스 4 건너뜀")

        page0.wait_for_timeout(300)
        ext_bad = [u for u in ext0 if not any(h in u for h in ALLOWED_OCR_HOSTS)]
        check(len(ext_bad) == 0, "로컬 모드 · 허용된 OCR CDN 외 외부 요청 0 (허용 외 %d건: %s)" % (len(ext_bad), ext_bad[:1]))
        page0_console = [c for c in cons0 if "Failed to load resource" not in c]
        check(len(page0_console) == 0, "로컬 모드 · 콘솔 에러 0 (네트워크 리소스 제외) (%s)" % page0_console[:1])
        check(len(errs0) == 0, "로컬 모드 · 페이지 에러 0 (%s)" % errs0[:1])
        check(page0.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"), "390px 가로 오버플로 0 (악보 OCR 화면)")
        ctx0.close()

        if not SKIP_TEAM:
            # ══════════════════ B) 실제 Firebase 팀 공유 2세션 ══════════════════
            print("\n[B] 팀 공유 — 팀원이 수정본 악보 업로드 → 실시간 동기화 + 수정 알림")
            ctxL, pageL = new_page(b)
            errsL, conL = [], []
            pageL.on("pageerror", lambda e: errsL.append(str(e)))
            pageL.on("console", lambda m: conL.append(m.text) if m.type == "error" else None)
            pageL.goto(BASE_URL)
            pageL.wait_for_timeout(500)
            pageL.evaluate(SEED_JS)
            pageL.reload()
            pageL.wait_for_timeout(500)
            check(wait_ready(pageL), "리더 · Firebase 연결 준비")
            pageL.click('[data-act="team-create-open"]')
            pageL.wait_for_selector("#teamNameInput")
            pageL.fill("#teamNameInput", "베들레헴 찬양팀")
            pageL.fill("#teamNickInput", "지훈")
            pageL.click('[data-act="team-create-submit"]')
            ok = wait_until(pageL, "!!document.querySelector('#teamCodeBig')", 25000)
            check(ok, "리더 · 팀 생성 → 초대코드 시트")
            code = pageL.inner_text("#teamCodeBig").strip() if ok else ""
            check(bool(re.match(r"^[A-Z0-9]{6}$", code)), "리더 · 6자리 초대코드 (%s)" % code)
            pageL.click('.sheet [data-act="sheet-close"]')
            pageL.wait_for_timeout(300)

            ctxM, pageM = new_page(b)
            errsM, conM = [], []
            pageM.on("pageerror", lambda e: errsM.append(str(e)))
            pageM.on("console", lambda m: conM.append(m.text) if m.type == "error" else None)
            pageM.goto(BASE_URL)
            pageM.wait_for_timeout(500)
            check(wait_ready(pageM), "팀원 · Firebase 연결 준비")
            pageM.click('[data-act="team-join-open"]')
            pageM.wait_for_selector("#teamCodeInput")
            pageM.fill("#teamCodeInput", code)
            pageM.fill("#teamNickInput", "수빈")
            pageM.click('[data-act="team-join-submit"]')
            ok = wait_until(pageM, "(function(){var t=(document.querySelector('#teamCard')||{}).innerText||''; return t.indexOf('베들레헴 찬양팀')>=0 && t.indexOf('팀원 2명')>=0;})()", 25000)
            check(ok, "팀원 · 초대코드로 합류 완료 (팀원 2명)")
            ok = wait_until(pageM, "(function(){try{var s=JSON.parse(localStorage.getItem('wt.songs'))||[]; return s.some(function(x){return x.id==='sg_seed1';});}catch(e){return false;}})()", 15000)
            check(ok, "팀원 · 리더의 곡 실시간 수신 (v1.1.0 회귀)")
            ok = wait_until(pageL, "(function(){try{var a=JSON.parse(localStorage.getItem('wt.songs'))||[]; return a.length===1 && !!a[0].createdBy;}catch(e){return false;}})()", 12000)
            check(ok, "리더 · 기존 곡 팀에 업로드(작성자 도장)")

            # 리더: 곡 수정 화면에서 악보 OCR 올리기 → 저장 → 팀 공유 v1
            pageL.click('.tab[data-tab="songs"]')
            pageL.wait_for_timeout(300)
            pageL.click('.song-card[data-id="sg_seed1"]')
            pageL.wait_for_timeout(300)
            check("악보 올리기" in pageL.inner_text("#sheetCard"), "리더 · 악보 없는 곡 상세에 '악보 올리기' 버튼")
            pageL.click('[data-act="song-edit"]')
            pageL.wait_for_timeout(300)
            check("팀원끼리만 비공개 공유돼요" in pageL.inner_text("#sheetOcrBox"), "팀 모드 · 비공개 공유·저작권 안내 문구 표시")
            pageL.set_input_files("#sheetFileInput", CASE1)
            ok, stL = wait_ocr(pageL, 120000)
            check(ok and "자동 입력 완료" in stL, "리더 · 수정 화면 악보 OCR 완료 (%s)" % stL)
            pageL.click('[data-act="song-save"]')
            ok = wait_until(pageL, "(function(){var m=window.__worshipSheetMeta(); return m && m.sg_seed1 && m.sg_seed1.version===1 && m.sg_seed1.scope==='team' && window.__worshipSheetImg('sg_seed1').length>1000;})()", 20000)
            check(ok, "리더 · 악보 저장 → 팀 공유 scoreSheets v1")
            pageL.wait_for_timeout(500)
            check("팀 공유 악보 · v1" in pageL.inner_text("#sheetCard") and "지훈" in pageL.inner_text("#sheetCard"), "리더 · 상세 악보 카드 '팀 공유 악보 · v1' · 지훈")
            img_v1 = pageL.evaluate("window.__worshipSheetImg('sg_seed1').length")

            # 팀원: 실시간 수신한 v1 악보 확인
            ok = wait_until(pageM, "(function(){var m=window.__worshipSheetMeta(); return m && m.sg_seed1 && m.sg_seed1.version===1 && m.sg_seed1.scope==='team' && window.__worshipSheetImg('sg_seed1').length>1000;})()", 25000)
            check(ok, "팀원 · 리더가 올린 악보 v1 실시간 수신(IndexedDB 캐시)")
            recM1 = sheet_get(pageM, "sg_seed1")
            check(bool(recM1) and recM1["v"] == 1 and recM1["len"] <= 700000 and recM1["scope"] == "team", "팀원 · 같은 수정본 악보 저장(v1·%s자 ≤ 700,000)" % (recM1 or {}).get("len"))
            pageM.click('.tab[data-tab="songs"]')
            pageM.wait_for_timeout(300)
            pageM.click('.song-card[data-id="sg_seed1"]')
            pageM.wait_for_timeout(400)
            check(pageM.locator("#sheetCard img").count() == 1 and "팀 공유 악보 · v1" in pageM.inner_text("#sheetCard"), "팀원 · 곡 상세 악보 카드 이미지·v1 표시")
            check("팀원끼리만 비공개 공유돼요" in pageM.inner_text("#sheetCard"), "팀원 · 악보 카드에 '팀원끼리만 비공개 공유돼요' 안내")

            # 팀원(수빈): 상세 화면에서 수정본 악보 올리기 → v2
            check(pageM.locator('[data-act="sheet-replace"]').count() == 1 and "수정본 악보 올리기" in pageM.inner_text("#sheetCard"), "팀원 · '수정본 악보 올리기' 버튼 표시")
            pageM.set_input_files("#sheetDetailInput", CASE2)
            ok = wait_until(pageM, "(function(){var m=window.__worshipSheetMeta(); return m && m.sg_seed1 && m.sg_seed1.version===2;})()", 15000)
            check(ok, "팀원(수빈) · 수정본 악보 업로드 → v2")
            pageM.wait_for_timeout(500)
            check("팀 공유 악보 · v2" in pageM.inner_text("#sheetCard") and "수빈" in pageM.inner_text("#sheetCard"), "팀원 · 자기 화면 악보 카드 v2·수빈")
            img_v2_member = pageM.evaluate("window.__worshipSheetImg('sg_seed1').length")
            check(img_v2_member != img_v1, "수정본 이미지가 v1과 다름 (%s → %s자)" % (img_v1, img_v2_member))
            toast_log_m = pageM.evaluate("window.__toastLog || []")
            check(any("v2" in t and "악보" in t for t in toast_log_m), "팀원 · 업로드 완료 토스트 ('악보를 팀에 올렸어요 (v2)')")

            # 리더: 실시간 v2 이미지 + 알림(토스트·배너·배지)
            ok = wait_until(pageL, "(function(){var m=window.__worshipSheetMeta(); return m && m.sg_seed1 && m.sg_seed1.version===2 && window.__worshipSheetImg('sg_seed1').length>1000;})()", 20000)
            check(ok, "리더 · 팀원이 올린 수정본 악보 v2 실시간 동기화")
            check(pageL.evaluate("window.__worshipSheetImg('sg_seed1').length") == img_v2_member, "리더 · 팀원과 같은 수정본 이미지 수신")
            ok = wait_until(pageL, "(function(){try{var n=JSON.parse(localStorage.getItem('wt.notifs'))||[]; return n.some(function(x){return x.kind==='sheet' && x.songId==='sg_seed1' && x.author==='수빈' && x.version===2;});}catch(e){return false;}})()", 15000)
            check(ok, "리더 · 악보 수정 알림 수신(작성자 수빈·v2)")
            nL = [x for x in (ls(pageL, "notifs") or []) if x.get("kind") == "sheet" and x.get("songId") == "sg_seed1"]
            check(bool(nL) and nL[0].get("author") == "수빈" and nL[0].get("version") == 2 and nL[0].get("read") is False, "리더 · 알림 내용 = [수빈님] 「빛으로 비추시네」 악보가 수정됐어요 (v2) · 읽지 않음")
            tlog = pageL.evaluate("window.__toastLog || []")
            check(any("[수빈님]" in t and "빛으로 비추시네" in t and "악보가 수정됐어요 (v2)" in t for t in tlog), "리더 · 토스트 '🔔 [수빈님] 「빛으로 비추시네」 악보가 수정됐어요 (v2)'")

            pageL.click('.tab[data-tab="today"]')
            pageL.wait_for_timeout(400)
            banners = "\n".join(pageL.locator(".notif-banner").all_inner_texts()) if pageL.locator(".notif-banner").count() else ""
            check("[수빈님] 「빛으로 비추시네」 악보가 수정됐어요 (v2)" in banners, "리더 · 오늘 탭 배너 '🔔 [수빈님] 「빛으로 비추시네」 악보가 수정됐어요 (v2)'")
            check(pageL.locator('.notif-banner [data-act="notif-sheet-open"]').count() == 1 and pageL.locator('.notif-banner [data-act="notif-dismiss"]').count() == 1, "리더 · 배너에 '악보 보기' / '모두 읽음' 버튼")
            check(pageL.evaluate("document.querySelector('#tabDotSongs').hidden") is False, "리더 · 곡 탭 알림 점(빨간 점) 표시")
            shot(pageL, "v120-06-team-sheet-notif-light.png")

            pageL.click('.tab[data-tab="songs"]')
            pageL.wait_for_timeout(350)
            card_txt = pageL.inner_text('.song-card[data-id="sg_seed1"]')
            check("수정됨" in card_txt and "악보 v2" in card_txt, "리더 · 곡 카드에 '수정됨' + '악보 v2' 배지")
            pageL.click('.song-card[data-id="sg_seed1"]')
            pageL.wait_for_timeout(400)
            check("팀 공유 악보 · v2" in pageL.inner_text("#sheetCard") and "수빈" in pageL.inner_text("#sheetCard"), "리더 · 곡 상세 악보 카드 v2·수빈 표시")
            # 카톡 알리기 문구 — 곡 공유
            pageL.click('[data-act="share-song"]')
            pageL.wait_for_timeout(300)
            shared = pageL.evaluate("window.__shared") or []
            song_share = shared[-1]["text"] if shared else ""
            check("악보 · v2" in song_share and "수정본" in song_share and "수빈" in song_share, "카톡 공유 문구(곡)에 '악보 · v2 … 수정본' 안내 반영")
            # 카톡 알리기 문구 — 콘티 팀 알림
            pageL.click('.tab[data-tab="conti"]')
            pageL.wait_for_timeout(350)
            pageL.click('.sv-row[data-id="sv_seed1"]')
            pageL.wait_for_timeout(400)
            pageL.click('[data-act="team-notify-conti"]')
            pageL.wait_for_timeout(350)
            shared2 = pageL.evaluate("window.__shared") or []
            conti_share = shared2[-1]["text"] if shared2 else ""
            check("악보 수정본 안내" in conti_share and "빛으로 비추시네" in conti_share and "v2" in conti_share, "카톡 알리기 문구(콘티)에 악보 수정본 v2 안내 반영")

            # 악보 보기 → 상세 열림 + 읽음 처리
            pageL.click('.tab[data-tab="today"]')
            pageL.wait_for_timeout(350)
            pageL.click('.notif-banner [data-act="notif-sheet-open"]')
            pageL.wait_for_timeout(400)
            check(pageL.get_attribute("#view", "data-tab") == "songs" and pageL.locator("#sheetCard img").count() == 1, "리더 · 배너 '악보 보기' → 해당 곡 악보 상세 열림")
            nL2 = [x for x in (ls(pageL, "notifs") or []) if x.get("kind") == "sheet" and x.get("songId") == "sg_seed1"]
            check(all(x.get("read") for x in nL2), "리더 · '악보 보기' 후 알림 읽음 처리")
            pageL.click('[data-act="song-back"]')
            pageL.wait_for_timeout(300)
            check(pageL.get_attribute("#view", "data-tab") == "songs" and pageL.locator('.song-card[data-id="sg_seed1"]').count() == 1, "리더 · 곡 목록으로 돌아오기")
            card_txt2 = pageL.inner_text('.song-card[data-id="sg_seed1"]')
            check("수정됨" not in card_txt2 and "악보 v2" in card_txt2, "리더 · 읽은 뒤 '수정됨' 배지 사라지고 '악보 v2' 유지")
            check(pageL.evaluate("document.querySelector('#tabDotSongs').hidden") is True, "리더 · 읽은 뒤 곡 탭 알림 점 사라짐")

            # 리더: v3 수정본 → 팀원 알림
            pageL.click('.song-card[data-id="sg_seed1"]')
            pageL.wait_for_timeout(350)
            pageL.set_input_files("#sheetDetailInput", CASE1)
            ok = wait_until(pageL, "(function(){var m=window.__worshipSheetMeta(); return m && m.sg_seed1 && m.sg_seed1.version===3;})()", 15000)
            check(ok, "리더 · 수정본 악보 v3 업로드")
            ok = wait_until(pageM, "(function(){try{var n=JSON.parse(localStorage.getItem('wt.notifs'))||[]; return n.some(function(x){return x.kind==='sheet' && x.songId==='sg_seed1' && x.author==='지훈' && x.version===3 && !x.read;});}catch(e){return false;}})()", 20000)
            check(ok, "팀원 · [지훈님] 악보가 수정됐어요 (v3) 알림 수신")
            ok = wait_until(pageM, "(function(){var m=window.__worshipSheetMeta(); return m && m.sg_seed1 && m.sg_seed1.version===3;})()", 15000)
            check(ok, "팀원 · 악보 v3 실시간 동기화")
            pageM.click('.tab[data-tab="today"]')
            pageM.wait_for_timeout(400)
            bannersM = "\n".join(pageM.locator(".notif-banner").all_inner_texts()) if pageM.locator(".notif-banner").count() else ""
            check("[지훈님] 「빛으로 비추시네」 악보가 수정됐어요 (v3)" in bannersM, "팀원 · 오늘 탭 배너 v3 알림 표시")
            set_theme(pageM, "dark")
            pageM.wait_for_timeout(250)
            shot(pageM, "v120-07-team-sheet-notif-dark.png")
            pageM.click('.notif-banner [data-act="notif-dismiss"]')
            pageM.wait_for_timeout(300)
            check(pageM.locator(".notif-banner").count() == 0 and pageM.evaluate("document.querySelector('#tabDotSongs').hidden") is True, "팀원 · '모두 읽음' → 배너·곡 탭 점 사라짐")

            # v1.1.0 회귀 — 팀원이 새 곡 추가 → 리더 실시간 수신
            pageM.click('.tab[data-tab="songs"]')
            pageM.wait_for_timeout(300)
            pageM.click('.vhead [data-act="song-new"]')
            pageM.wait_for_timeout(250)
            pageM.fill('[data-bind="song.title"]', "새 노래")
            pageM.click('[data-act="song-save"]')
            pageM.wait_for_timeout(400)
            ok = wait_until(pageL, "(function(){try{return (JSON.parse(localStorage.getItem('wt.songs'))||[]).some(function(x){return x.title==='새 노래';});}catch(e){return false;}})()", 15000)
            check(ok, "v1.1.0 회귀 · 팀원이 추가한 곡 리더에게 실시간 반영")

            # 정리 — 리더 팀 해산
            pageL.click('.tab[data-tab="settings"]')
            pageL.wait_for_timeout(350)
            tcL = pageL.inner_text("#teamCard")
            check("베들레헴 찬양팀" in tcL and code in tcL and "수빈" in tcL, "v1.1.0 회귀 · 팀 설정 카드(팀 이름·초대코드·팀원)")
            pageL.click('[data-act="team-disband"]')
            pageL.wait_for_selector("#sheet .confirm-text")
            pageL.click('[data-act="confirm-ok"]')
            pageL.wait_for_selector("#sheet .confirm-text")
            pageL.click('[data-act="confirm-ok"]')
            ok = wait_until(pageL, "/무료 모드|Firebase 설정 대기/.test(document.querySelector('#teamCard').innerText)", 25000)
            check(ok, "리더 · 팀 해산 완료(scoreSheets·notifications 포함 삭제 경로) → 빈 팀 공유 카드")
            check(len(ls(pageL, "services") or []) >= 1, "리더 · 해산 후에도 기기 기록 유지")

            # 에러 점검
            con_bad_L = [c for c in conL if "Failed to load resource" not in c]
            con_bad_M = [c for c in conM if "Failed to load resource" not in c]
            check(len(errsL) == 0 and len(errsM) == 0, "팀 세션 · 페이지 에러 0 (%s / %s)" % (errsL[:1], errsM[:1]))
            check(len(con_bad_L) == 0 and len(con_bad_M) == 0, "팀 세션 · 콘솔 에러 0 (네트워크 리소스 제외) (%s / %s)" % (con_bad_L[:1], con_bad_M[:1]))
            ctxL.close(); ctxM.close()
            b.close()


    # ══════════════════ C) 정적 점검 ══════════════════
    print("\n[C] 정적 점검 — 버전 · 서비스워커 · privacy · 규칙 · 금지어")
    html = open(os.path.join(APP_DIR, "index.html"), encoding="utf-8").read()
    privacy = open(os.path.join(APP_DIR, "privacy.html"), encoding="utf-8").read()
    swjs = open(os.path.join(APP_DIR, "sw.js"), encoding="utf-8").read()
    manifest = open(os.path.join(APP_DIR, "manifest.json"), encoding="utf-8").read()
    cfgjs = open(os.path.join(APP_DIR, "firebase-config.js"), encoding="utf-8").read()
    rules = open(os.path.join(KIT, "firebase", "firestore.rules"), encoding="utf-8").read()
    banned = ["하얀포도", "Hayanpodo", "성도용", "관리집사", "오늘근무", "박윤재"]
    hits = []
    for fn, txt in (("index.html", html), ("privacy.html", privacy), ("sw.js", swjs), ("manifest.json", manifest), ("firebase-config.js", cfgjs), ("firestore.rules", rules)):
        for w in banned:
            if w in txt:
                hits.append((fn, w))
    check(not hits, "금지어·실명 0건 (%s)" % (hits[:3] or ""))
    check("VERSION = '1.2.0'" in html and "worship-team-v1.2.0" in swjs, "버전 v1.2.0 표기 (앱·서비스워커 캐시 키)")
    check("indexedDB" in html and "SHEET_IDB_NAME" in html, "앱 · 악보 이미지 IndexedDB 저장 코드")
    check("Tesseract" in html and "cdn.jsdelivr.net/npm/tesseract.js" in html and "createWorker('kor+eng'" in html, "앱 · Tesseract.js(kor+eng) 업로드 시점 동적 로드")
    check("scoreSheets" in html and "'notifications'" in html, "앱 · 팀 공유 악보(scoreSheets)·알림(notifications) 동기화 코드")
    check("악보 이미지는 이 기기에만 저장돼요" in html and "팀원끼리만 비공개 공유돼요" in html, "UI 안내 문구 2종(로컬/팀)")
    check("악보가 수정됐어요" in html and "v' + toInt(n.version, 1)" in html, "악보 수정 알림 문구(버전 포함)")
    rules_code = "\n".join(re.sub(r"//.*$", "", ln) for ln in rules.splitlines())
    check("allow read, write: if true" not in rules_code and "allow read, write: if true" not in html, "'allow read, write: if true' 0건(규칙 본문 기준)")
    check("match /teams/{teamId}/scoreSheets/{songId}" in rules and "match /teams/{teamId}/notifications/{notifId}" in rules, "규칙 · scoreSheets·notifications 경로 규칙 존재")
    check("dataUrl.size() <= 900000" in rules and "validScoreSheet(songId)" in rules and "actorUid == request.auth.uid" in rules, "규칙 · 악보 크기 상한(900,000자)·발신자(uid) 검증")
    check("isMember(teamId)" in rules and "isOwner(teamId)" in rules, "규칙 · 팀원(isMember)·리더(isOwner) 검증 유지")
    check("v1.2.0" in privacy and "IndexedDB" in privacy and "Tesseract" in privacy and "scoreSheets" in privacy and "notifications" in privacy, "개인정보처리방침 v1.2.0 — 악보 IndexedDB·OCR·팀 공유 악보·알림 안내")
    check(all(k in privacy for k in ("Firebase", "익명", "Firestore", "푸시 토큰", "FCM", "팀에서 나가기", "팀 해산하기")), "개인정보처리방침 · 기존 항목(Firebase·익명·Firestore·FCM·나가기·해산) 유지")
    check("악보" in manifest and "자동" in manifest, "manifest 설명에 악보 자동 입력 반영")
    check("'worship-team-diary'" in cfgjs and "YOUR_API_KEY" not in cfgjs, "firebase-config.js · 실제 프로젝트(worship-team-diary) 설정 유지")
    jpgs = [f for f in os.listdir(APP_DIR) if f.lower().endswith((".jpg", ".jpeg"))]
    check(not any("1000100045" in f for f in jpgs) and not any("1000100045" in f for f in os.listdir(SHOTS)), "실제 악보 이미지 · 저장소/스크린샷에 미포함(로컬 참조만)")

    # 결과 저장
    passed = sum(1 for ok, _ in RESULTS if ok)
    failed = len(RESULTS) - passed
    summary = ["찬양팀 다이어리 v1.2.0 검수 결과 — PASS %d / FAIL %d" % (passed, failed)]
    summary += [("PASS  " if ok else "FAIL  ") + m for ok, m in RESULTS]
    with open(os.path.join(EVID, "test-results.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(summary) + "\n")
    if actual_result:
        with open(os.path.join(EVID, "ocr-actual-image.txt"), "w", encoding="utf-8") as f:
            f.write("실제 사용자 악보 이미지 OCR 결과 (로컬 attachments/ 참조 · 이미지 자체는 저장소 미포함)\n")
            f.write("원본: attachments/2026-12-23/1000100045-3bb2a1b32583417fb371bc9236d28e08.jpg (1080×1463)\n")
            f.write(json.dumps(actual_result, ensure_ascii=False, indent=2) + "\n")
    print("\n==== %d / %d PASS · %d FAIL ====" % (passed, len(RESULTS), failed))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
