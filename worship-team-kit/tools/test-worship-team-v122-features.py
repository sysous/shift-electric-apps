#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""찬양팀 다이어리 v1.2.2 — OCR 다중 패스 · 자동 입력 버튼 · 대기열 · 저장된 악보 불러오기 · 페달 · 팀/알림 · 탭 개편 검수.

실행:
  LD_LIBRARY_PATH=/workspace/work/syslibs/usr/lib/x86_64-linux-gnu \
    python3 apps/worship-team-kit/tools/test-worship-team-v122-features.py
"""
import json
import os
import re
import sys
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from PIL import Image
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
ROOT = os.path.dirname(KIT)
WS = os.path.dirname(ROOT)
APP_DIR = os.path.join(ROOT, "worship-team")
DOCS = os.path.join(WS, "documents", "app-upgrades", "worship-team-v1.2.2")
SHOTS = os.path.join(DOCS, "screenshots")
EVID = os.path.join(DOCS, "evidence")
TMP = os.path.join(WS, "tmp", "worship-v122", "sheets")
os.makedirs(SHOTS, exist_ok=True)
os.makedirs(EVID, exist_ok=True)
os.makedirs(TMP, exist_ok=True)

ACTUAL_IMG = os.path.join(WS, "attachments", "2026-12-23", "1000100045-3bb2a1b32583417fb371bc9236d28e08.jpg")
RESULTS = []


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
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, "http://127.0.0.1:%d/worship-team/" % port


def shot(page, name, top=True):
    page.evaluate("() => { var t = document.querySelector('#toast'); if (t) t.hidden = true; }")
    if top:
        page.evaluate("window.scrollTo(0, 0)")
    page.wait_for_timeout(140)
    path = os.path.join(SHOTS, name)
    page.screenshot(path=path)
    im = Image.open(path)
    return im.size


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


def make_synthetic():
    from PIL import ImageDraw, ImageFont
    title_font = "/usr/share/fonts/pickle-hwp/NotoSerifCJKkr-Regular.ttf"
    reg_font = "/workspace/work/shorts-bethlehem/fonts/NanumGothic-Regular.ttf"
    bold_font = "/workspace/work/fonts_hp/NanumGothic-Bold.ttf"
    paths = []
    specs = [
        ("case1-bichim.png", "빛으로 비추시네", "Key: A      = 74      4/4", "A    E    F#m    D", ["1. 빛으로 비추시네 주의 사랑 안에서", "2. 주의 빛으로 나를 이끄소서"]),
        ("case2-juui.png", "주의 은혜라", "G Key      BPM 68      3/4", "G    D    Em    C", ["1. 주의 은혜라 나를 붙드시니", "2. 주의 사랑이 영원하도다"]),
    ]
    for fn, title, meta, chords, lines in specs:
        im = Image.new("RGB", (1080, 1400), "white")
        d = ImageDraw.Draw(im)
        ft = ImageFont.truetype(title_font, 68)
        fm = ImageFont.truetype(reg_font, 36)
        fc = ImageFont.truetype(bold_font, 30)
        fl = ImageFont.truetype(reg_font, 32)
        bb = d.textbbox((0, 0), title, font=ft)
        d.text(((1080 - (bb[2] - bb[0])) // 2, 40), title, font=ft, fill="black")
        bb = d.textbbox((0, 0), meta, font=fm)
        d.text(((1080 - (bb[2] - bb[0])) // 2, 150), meta, font=fm, fill="#222222")
        d.text((70, 250), chords, font=fc, fill="#1f3fa0")
        for i in range(5):
            d.line([(60, 315 + i * 14), (1020, 315 + i * 14)], fill="#555555", width=2)
        yy = 400
        for line in lines:
            d.text((90, yy), line, font=fl, fill="#111111")
            yy += 60
            for i in range(5):
                d.line([(60, yy - 40 + i * 10), (1020, yy - 40 + i * 10)], fill="#888888", width=1)
            yy += 62
        p = os.path.join(TMP, fn)
        im.save(p)
        paths.append(p)
    return paths


SEED = r"""
(function(){
  var now = Date.now();
  localStorage.setItem('wt.songs', JSON.stringify([
    { id:'sg1', title:'빛으로 비추시네', artist:'어노인팅', origKey:'G', perfKey:'D', bpm:72, meter:'4/4', chords:'V1  G  D/F#  Em  C', memo:'', link:'', createdAt:now, updatedAt:now },
    { id:'sg2', title:'주의 은혜라', artist:'', origKey:'A', perfKey:'A', bpm:68, meter:'3/4', chords:'G D Em C', memo:'', link:'', createdAt:now, updatedAt:now },
    { id:'sg3', title:'은혜의 강가로', artist:'', origKey:'C', perfKey:'C', bpm:66, meter:'4/4', chords:'C G Am F', memo:'', link:'', createdAt:now, updatedAt:now }
  ]));
  localStorage.setItem('wt.services', JSON.stringify([
    { id:'sv1', date:'2026-12-27', time:'11:00', kind:'주일 2부', title:'송년 주일', leader:'지훈', notes:'', items:[], rehearsal:{at:'',memo:'',checks:{},good:'',improve:''}, createdAt:now, updatedAt:now }
  ]));
})();
"""


def main():
    srv, url = start_server()
    case1, case2 = make_synthetic()
    out = {}
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox"])
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="ko-KR")
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append("PAGEERROR: " + str(e)))
        page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" and "Failed to load resource" not in m.text else None)
        page.add_init_script(SEED)
        page.goto(url, wait_until="load")
        page.wait_for_timeout(900)

        # ── A) 정적 점검 ─────────────────────────────────────────────
        html = open(os.path.join(APP_DIR, "index.html"), encoding="utf-8").read()
        swjs = open(os.path.join(APP_DIR, "sw.js"), encoding="utf-8").read()
        privacy = open(os.path.join(APP_DIR, "privacy.html"), encoding="utf-8").read()
        manifest = json.load(open(os.path.join(APP_DIR, "manifest.json"), encoding="utf-8"))
        buildsh = open(os.path.join(ROOT, "scripts", "build-worship-apk.sh"), encoding="utf-8").read()
        mainact = open(os.path.join(KIT, "android-overlay", "app", "src", "main", "java", "com", "parkyunjae", "worshipteam", "MainActivity.java"), encoding="utf-8").read()
        check("VERSION = '1.2.2'" in html and "worship-team-v1.2.2" in swjs, "버전 1.2.2 · 서비스워커 캐시 worship-team-v1.2.2")
        check('VERSION_NAME="1.2.2"' in buildsh and 'VERSION_CODE="5"' in buildsh, "빌드 스크립트 versionName 1.2.2 · versionCode 5")
        check("다중 패스 악보 OCR 전처리" in html and "sheetOcrOtsu" in html and "sheetOcrSauvola" in html and "sheetOcrAnalyzeLayout" in html, "다중 패스 OCR 전처리 코드(Otsu·Sauvola·레이아웃 분석) 존재")
        check("sheetOcrTrimRect" in html and "max - mn > 45" in html or "mx - mn > 45" in html, "색 채널 정리(색표시 제거)·어두운 테두리 자동 크롭 코드 존재")
        check("getChordWorker" in html and "parts.bodyEng" in html and "bodyChords" in html, "코드 전용 eng 패스(bodyEng)·코드 우선 추출 코드 존재")
        check('id="sheetFileInput" accept="image/jpeg,image/png,image/webp" multiple' in html, "악보 사진 input multiple (여러 장 선택)")
        check("악보 대기열" in html and "sheetQueueHtml" in html and "등록 완료!" in html, "악보 대기열(1 / N · 이전 · 건너뛰기 · 등록 완료 토스트) 구현")
        check("「자동 입력」을 누르면" in html and "'>자동 입력</button>'" in html, "「자동 입력」 버튼 라벨·헬퍼 문구 (수정 아님)")
        check("저장된 악보 불러오기" in html and "openSavedScoresPicker" in html and "picker-key" in html, "콘티 「저장된 악보 불러오기」 피커(검색·키 필터·다중 선택·1탭 추가)")
        check("MediaTrackNext" in html and "MediaTrackPrevious" in html and "Backspace" in html and "svPedalDebounce = 220" in html, "페달 키 매핑(방향키·PageUp/Down·Space·Enter·Backspace·Media) + 220ms 디바운스")
        check("블루투스 페달 연동" in html and "Guitar · Bass · Piano" in html and "pedal-swap" in html and "pedal-volkeys" in html, "페달 옵션 시트(Guitar·Bass·Piano · 좌↔우 반전 · 볼륨 키 모드 · 마지막 입력)")
        check("WorshipPedalNative" in html and "KEYCODE_VOLUME_DOWN" in mainact and "volPedalEnabled" in mainact and "addJavascriptInterface" in mainact, "Android MainActivity 볼륨 키 모드 브리지(__pedalKey + WorshipPedalNative)")
        check("window.addEventListener('keydown', function(e){" in html and "}, true);" in html, "뷰어 키보드 리스너 window capture")
        check('data-tab="team"' in html and "renderTeamTab" in html and "팀/알림" in html, "팀/알림 탭 + 4개 핵심 탭(홈·콘티·악보함·팀/알림) + 더 보기")
        check("openSongViewer" in html and 'data-act="song-full"' in html, "악보함 곡 카드 1탭 전체화면(song-full)")
        check("contiSheetsCard" in html and "콘티별 악보 보기" in html and 'class="btn btn-primary sm cs-view" data-act="sv-open" data-id=' in html, "홈 「콘티별 악보 보기」 — 콘티별 행 + 그 콘티만 여는 악보 보기(sv-open data-id)")
        check("contiViewerCta" in html and "이 콘티 악보 전체화면" in html, "콘티 상세 「악보 보기」 항목(contiViewerCta · sv-open data-id)")
        check('data-act="item-edit"' in html and 'data-act="item-reupload"' in html and 'data-act="item-del-conti"' in html and 'data-act="item-del-song"' in html and "handleContiSheetInput" in html, "콘티 행 수정/재업로드/삭제(콘티에서만 빼기·곡·악보까지 삭제)")
        check("v1.2.2" in privacy and "「자동 입력」" in privacy, "개인정보처리방침 v1.2.2 — 「자동 입력」 누를 때만 OCR 안내")
        check("「자동 입력」" in manifest.get("description", ""), "manifest 설명 — 「자동 입력」 반영")
        check(all(x not in html for x in ("박윤재", "이경민", "양산부산대학교병원", "speed0447@naver.com")), "금지어(실명·병원·이메일) 0건")

        # ── B) 홈 + 탭 구조 ─────────────────────────────────────────
        check(page.locator(".tabbar .tab").count() == 5, "하단 탭 5개(홈·콘티·악보함·팀/알림·더 보기)")
        labels = [t.strip() for t in page.locator(".tabbar .tab").all_inner_texts()]
        check(labels == ["홈", "콘티", "악보함", "팀/알림", "더 보기"], "하단 탭 라벨 = %s" % labels)
        check(page.locator("#scoreCta .score-cta-main").count() == 1 and "악보 보기" in page.inner_text("#scoreCta"), "홈(악보 보기) — 큰 악보 보기 카드")
        sz = shot(page, "v122-13-home-light.png")
        check(sz == (780, 1688), "스크린샷 v122-01-home-light.png = %s" % (sz,))
        page.click("#themeBtn"); page.wait_for_timeout(200)
        page.click("#themeBtn"); page.wait_for_timeout(200)
        shot(page, "v122-14-home-dark.png")
        page.click("#themeBtn"); page.wait_for_timeout(200)
        page.click("#themeBtn"); page.wait_for_timeout(200)

        # 더 보기 메뉴
        page.click(".tab-more"); page.wait_for_timeout(280)
        mi = [t.strip().replace("\n", " ") for t in page.locator(".more-item").all_inner_texts()]
        check(page.locator(".more-item").count() == 4 and any("리허설" in x for x in mi) and any("로스터" in x for x in mi) and any("설정" in x for x in mi), "더 보기 메뉴 — 리허설·로스터·설정·테마")
        shot(page, "v122-23-more-menu.png")
        page.click('.more-item[data-tab="rehearsal"]'); page.wait_for_timeout(300)
        check(page.get_attribute("#view", "data-tab") == "rehearsal" and page.locator("#sheetBack").is_hidden(), "더 보기 → 리허설 탭 이동 · 시트 닫힘")
        page.click('.tabbar .tab[data-tab="today"]'); page.wait_for_timeout(250)

        # 팀/알림 탭
        page.evaluate("window.__worshipOpenTab('team')"); page.wait_for_timeout(350)
        check(page.get_attribute("#view", "data-tab") == "team" and page.locator("#teamCard").count() == 1 and page.locator("#teamNotifCard").count() == 1 and "팀 · 알림" in page.inner_text(".vtitle"), "팀/알림 탭 — 팀 공유 카드 + 알림 카드")
        # 알림 렌더(시드)
        page.evaluate("""() => { localStorage.setItem('wt.notifs', JSON.stringify([{ id:'n1', kind:'sheet', songId:'sg1', songTitle:'빛으로 비추시네', author:'수빈', version:2, at: Date.now(), read:false }])); }""")
        page.evaluate("window.__worshipOpenTab('team')"); page.wait_for_timeout(250)
        # notifyList 는 team.notify.inapp 조건과 무관하게 표시됨
        check(page.locator("#teamNotifCard .team-notif-item").count() == 1 and "새 알림" in page.inner_text("#teamNotifCard"), "알림 카드 — 시드 알림 표시(새 알림 배지)")
        shot(page, "v122-22-team-notif-tab.png")
        page.evaluate("localStorage.removeItem('wt.notifs')")

        # ── C) 단일 악보: 미리보기만 → 「자동 입력」 → OCR 개선 결과 ─────────
        page.evaluate("window.__worshipOpenTab('songs')"); page.wait_for_timeout(300)
        page.click('.vhead [data-act="song-new"]'); page.wait_for_timeout(300)
        page.set_input_files("#sheetFileInput", ACTUAL_IMG)
        page.wait_for_timeout(1800)
        st0 = page.inner_text("#sheetOcrStatus")
        btn0 = page.inner_text("#sheetOcrRunBtn")
        f0 = page.evaluate("""() => ({title: document.querySelector('[data-bind="song.title"]').value, artist: document.querySelector('[data-bind="song.artist"]').value, key: document.querySelector('[data-change="song.origKey"]').value, memo: document.querySelector('[data-bind="song.memo"]').value, ocr: typeof window.__lastSheetOcr})""")
        check(btn0.strip() == "자동 입력", "악보 사진 올린 뒤 버튼 라벨 = 「자동 입력」 (%r)" % btn0)
        check("악보 사진이 준비됐어요" in st0 and "「자동 입력」을 누르면" in st0, "업로드 직후 안내 = 미리보기만 (%s)" % st0)
        check(f0["title"] == "" and f0["artist"] == "" and f0["key"] == "" and f0["memo"] == "" and f0["ocr"] == "undefined", "업로드만으로는 OCR·폼 자동 채움 없음 (필드 그대로 비어 있음)")
        check(page.locator("#sheetOcrRunBtn").count() == 1 and not page.locator("#sheetOcrRunBtn").is_disabled(), "「자동 입력」 버튼 활성화")
        shot(page, "v122-15-song-form-ready-light.png")
        page.click("#sheetOcrRunBtn")
        stages = set()
        t0 = time.time()
        while time.time() - t0 < 120:
            s1 = page.inner_text("#sheetOcrStatus")
            stages.add(s1.strip())
            if "자동 입력 완료" in s1 or "인식된 항목이" in s1:
                break
            page.wait_for_timeout(250)
        elapsed = round(time.time() - t0, 1)
        res = page.evaluate("""() => ({title: document.querySelector('[data-bind="song.title"]').value, artist: document.querySelector('[data-bind="song.artist"]').value, key: document.querySelector('[data-change="song.origKey"]').value, bpm: document.querySelector('[data-change="song.bpm"]').value, meter: document.querySelector('[data-change="song.meter"]').value, memo: document.querySelector('[data-bind="song.memo"]').value, badges: Array.from(document.querySelectorAll('.so-tags .so-badge')).map(e=>e.innerText), ocr: window.__lastSheetOcr, layout: window.__lastSheetOcrLayout, dbg: window.__lastSheetOcrDebug})""")
        out["actual_ocr"] = res
        check("제목·정보 영역 보정 중…" in stages and "글자 인식 중…" in stages, "진행 표시 — 제목·정보 영역 보정 중… → 글자 인식 중… (%s초)" % elapsed)
        check(res["title"] == "천사 찬송하기를", "실제 찬송가 사진 · 제목 BEFORE '천사찬송아기를' → AFTER %r" % res["title"])
        check(res["key"] == "F" and any("F (코드 추정)" in b for b in res["badges"]), "실제 사진 · 원키 F (악보 코드 추정) (%s / %s)" % (res["key"], res["badges"]))
        check("Wesley" in res["artist"] and "Medelssohn" in res["artist"], "실제 사진 · 작사/작곡 아티스트 (%s)" % res["artist"])
        check("새찬송가 126장" in res["memo"] and "이억수" in res["memo"] and "송폼 A–B" in res["memo"], "실제 사진 · 찬송가 126장 · 사보/화음 이억수 · 송폼 A–B (%s)" % res["memo"])
        check(res["bpm"] == "" and any("BPM 직접 확인 필요" in b for b in res["badges"]), "인쇄 안 된 BPM 은 지어내지 않음(직접 확인 필요)")
        check(res["layout"] and res["layout"]["staffCount"] == 5 and res["layout"]["chordBands"] == 5 and res["layout"]["titleRect"] and res["layout"]["creditRect"], "레이아웃 분석 — 오선 5개 · 코드 띠 5개 · 제목/크레딧 영역 분리")
        cands = (res["dbg"] or {}).get("titleCands", [])
        check(len(cands) == 4 and any(c["text"] == "천사 찬송하기를" for c in cands), "제목 4종 다수결 후보 %s" % [c["text"] for c in cands])
        shot(page, "v122-16-song-form-ocr-light.png")
        # 다크 모드 스크린샷 (data-theme 이 dark 가 될 때까지 테마 버튼)
        for _ in range(4):
            if page.evaluate("document.documentElement.getAttribute('data-theme')") == "dark": break
            page.click("#themeBtn"); page.wait_for_timeout(180)
        check(page.evaluate("document.documentElement.getAttribute('data-theme')") == "dark", "다크 모드 전환 (data-theme=dark)")
        shot(page, "v122-17-song-form-ready-dark.png")
        for _ in range(4):
            if page.evaluate("document.documentElement.getAttribute('data-theme')") == "light": break
            page.click("#themeBtn"); page.wait_for_timeout(180)
        check(page.evaluate("document.documentElement.getAttribute('data-theme')") == "light", "라이트 모드 복귀")
        # 저장
        page.click('[data-act="song-save"]'); page.wait_for_timeout(900)
        songs = page.evaluate("JSON.parse(localStorage.getItem('wt.songs')||'[]')")
        saved = [s for s in songs if s["title"] == "천사 찬송하기를"]
        check(len(saved) == 1 and saved[0]["origKey"] == "F" and saved[0]["bpm"] == 0, "실제 사진 곡 저장 — 제목/원키 F/BPM 미입력")

        # ── D) 여러 장 대기열 ────────────────────────────────────────
        page.evaluate("window.__lastSheetOcr = undefined; window.__lastSheetOcrLayout = null;")
        page.evaluate("window.__worshipOpenTab('today')"); page.wait_for_timeout(200)
        page.evaluate("window.__worshipOpenTab('songs')"); page.wait_for_timeout(300)
        page.click('.vhead [data-act="song-new"]'); page.wait_for_timeout(300)
        n_before = len(page.evaluate("JSON.parse(localStorage.getItem('wt.songs')||'[]')"))
        page.set_input_files("#sheetFileInput", [case1, case2])
        page.wait_for_timeout(2600)
        check(page.locator("#sheetQueueStrip").count() == 1 and page.inner_text("#sqCount").strip() == "1 / 2", "여러 장 선택 → 대기열 스트립 「악보 대기열 1 / 2」")
        check(page.locator(".sq-item").count() == 2 and page.locator(".sq-item.active .sq-state").inner_text().strip() == "확인 중", "대기열 칩 2개 · 1번 확인 중")
        q1 = page.evaluate("""() => ({title: document.querySelector('[data-bind="song.title"]').value, status: document.querySelector('#sheetOcrStatus').innerText, ocr: typeof window.__lastSheetOcr})""")
        check(q1["title"] == "" and "악보 사진이 준비됐어요" in q1["status"] and q1["ocr"] == "undefined", "1번 악보 — 업로드만으로 OCR 안 함(미리보기만)")
        shot(page, "v122-18-batch-queue-1of2.png")
        page.click("#sheetOcrRunBtn")
        t0 = time.time()
        while time.time() - t0 < 90:
            if "자동 입력 완료" in page.inner_text("#sheetOcrStatus") or "인식된 항목이" in page.inner_text("#sheetOcrStatus"):
                break
            page.wait_for_timeout(250)
        t1 = page.evaluate("""() => ({title: document.querySelector('[data-bind="song.title"]').value, key: document.querySelector('[data-change="song.origKey"]').value, bpm: document.querySelector('[data-change="song.bpm"]').value, meter: document.querySelector('[data-change="song.meter"]').value})""")
        check(t1["title"] == "빛으로 비추시네" and t1["key"] == "A" and t1["bpm"] == "74" and t1["meter"] == "4/4", "대기열 1/2 「자동 입력」 → 빛으로 비추시네 / A / 74 / 4/4 (%s)" % t1)
        page.click('[data-act="song-save"]')
        ok_adv = wait_until(page, "(document.querySelector('#sqCount') && document.querySelector('#sqCount').innerText.trim() === '2 / 2')", 8000, 200)
        q2 = page.evaluate("""() => ({title: document.querySelector('[data-bind="song.title"]') ? document.querySelector('[data-bind="song.title"]').value : null, status: document.querySelector('#sheetOcrStatus') ? document.querySelector('#sheetOcrStatus').innerText : '', ocr: typeof window.__lastSheetOcr})""")
        check(ok_adv and q2["title"] == "" and "악보 사진이 준비됐어요" in q2["status"], "저장 → 자동으로 2 / 2 이동 · 폼 비우고 미리보기만(자동 입력 대기)")
        states = [x.strip() for x in page.locator(".sq-state").all_inner_texts()]
        check(states == ["저장됨", "확인 중"], "대기열 상태 — 1번 저장됨 · 2번 확인 중 (%s)" % states)
        shot(page, "v122-19-batch-queue-2of2.png")
        page.click("#sheetOcrRunBtn")
        t0 = time.time()
        while time.time() - t0 < 90:
            if "자동 입력 완료" in page.inner_text("#sheetOcrStatus") or "인식된 항목이" in page.inner_text("#sheetOcrStatus"):
                break
            page.wait_for_timeout(250)
        t2 = page.evaluate("""() => ({title: document.querySelector('[data-bind="song.title"]').value, key: document.querySelector('[data-change="song.origKey"]').value, bpm: document.querySelector('[data-change="song.bpm"]').value, meter: document.querySelector('[data-change="song.meter"]').value})""")
        check(t2["title"] == "주의 은혜라" and t2["key"] == "G" and t2["bpm"] == "68" and t2["meter"] == "3/4", "대기열 2/2 「자동 입력」 → 주의 은혜라 / G / 68 / 3/4 (1번 데이터 안 섞임) (%s)" % t2)
        page.click('[data-act="song-save"]'); page.wait_for_timeout(1400)
        toast_txt = page.inner_text("#toast")
        n_after = len(page.evaluate("JSON.parse(localStorage.getItem('wt.songs')||'[]')"))
        check(toast_txt.strip() == "2곡 중 2곡 등록 완료!", "마지막 저장 → 완료 토스트 %r" % toast_txt)
        check(n_after == n_before + 2 and page.locator("#sheetQueueStrip").count() == 0, "곡 %d→%d개 · 대기열 정리" % (n_before, n_after))
        # 건너뛰기 + 이전
        page.click('.vhead [data-act="song-new"]'); page.wait_for_timeout(300)
        page.set_input_files("#sheetFileInput", [case2, case1]); page.wait_for_timeout(2500)
        page.click('[data-act="sheet-q-skip"]'); page.wait_for_timeout(500)
        sk = page.inner_text("#sqCount").strip()
        st_after_skip = [x.strip() for x in page.locator(".sq-state").all_inner_texts()]
        page.click('[data-act="sheet-q-prev"]'); page.wait_for_timeout(500)
        prev_cnt = page.inner_text("#sqCount").strip()
        check(sk == "2 / 2" and st_after_skip == ["건너뜀", "확인 중"] and prev_cnt == "1 / 2", "건너뛰기 → 2/2 · 이전 → 1/2 (건너뜀 재선택)")
        page.click('[data-act="sheet-q-skip"]'); page.wait_for_timeout(400)
        page.click('[data-act="sheet-q-skip"]'); page.wait_for_timeout(500)
        check(page.inner_text("#toast").strip() == "2곡 중 0곡 등록 완료!", "모두 건너뛰면 완료 토스트 %r" % page.inner_text("#toast"))

        # ── E) 저장된 악보 불러오기 피커 ─────────────────────────────
        page.click('.tabbar .tab[data-tab="conti"]'); page.wait_for_timeout(300)
        page.click('.sv-row[data-act="conti-open"]'); page.wait_for_timeout(300)
        check(page.locator(".saved-scores-btn").count() == 1 and "저장된 악보 불러오기" in page.inner_text(".saved-scores-btn"), "콘티에 「저장된 악보 불러오기」 버튼")
        page.click(".saved-scores-btn"); page.wait_for_timeout(400)
        nrows = page.locator(".picker-row").count()
        check(page.locator("#savedPickerList").count() == 1 and nrows >= 5, "피커 시트 열림 · 저장된 곡 %d개 표시" % nrows)
        thumbs = page.locator(".picker-thumb img").count()
        check(thumbs >= 3 and "악보 있음" in page.inner_text("#savedPickerList"), "악보가 있는 곡 — 썸네일·'악보 있음' 배지 (%d개)" % thumbs)
        shot(page, "v122-20-saved-scores-picker.png")
        page.fill("#savedPickerSearch", "천사"); page.wait_for_timeout(250)
        check(page.locator(".picker-row").count() == 1 and "천사 찬송하기를" in page.inner_text("#savedPickerList"), "피커 검색 — '천사' → 1곡")
        page.fill("#savedPickerSearch", ""); page.wait_for_timeout(250)
        keys = page.locator('[data-act="picker-key"]').all_inner_texts()
        page.click('[data-act="picker-key"][data-key="F"]'); page.wait_for_timeout(250)
        check(page.locator(".picker-row").count() == 1 and "천사 찬송하기를" in page.inner_text("#savedPickerList"), "피커 키 필터 F → 천사 찬송하기를")
        page.locator(".picker-row").first.click(); page.wait_for_timeout(200)  # 천사 찬송하기를 선택
        page.click('[data-act="picker-key"][data-key="all"]'); page.wait_for_timeout(250)
        page.locator(".picker-row", has_text="빛으로 비추시네").first.click(); page.wait_for_timeout(200)
        check("(2곡)" in page.inner_text("#pickerAddSel"), "다중 선택 2곡(천사 찬송하기를·빛으로 비추시네) → 추가 버튼 (%s)" % page.inner_text("#pickerAddSel"))
        page.click("#pickerAddSel"); page.wait_for_timeout(600)
        cnt_items = page.locator(".setlist .sl-item").count()
        check(cnt_items == 2 and page.locator("#sheetBack").is_hidden(), "선택한 2곡 콘티에 추가 · 시트 닫힘 (%d개)" % cnt_items)
        page.click(".saved-scores-btn"); page.wait_for_timeout(350)
        page.locator(".picker-one").nth(2).click(); page.wait_for_timeout(500)
        check(page.locator("#savedPickerList").count() == 1 and page.locator(".setlist .sl-item").count() == 3, "1탭 「+ 추가」 → 3곡째 추가 · 피커 유지")
        page.click('#sheet [data-act="sheet-close"]'); page.wait_for_timeout(250)
        sv = page.evaluate("JSON.parse(localStorage.getItem('wt.services')||'[]').filter(s=>s.id==='sv1')[0]")
        check(len(sv["items"]) == 3 and all(it["type"] == "찬양" and it["songId"] for it in sv["items"]), "콘티 items 3곡 저장(곡 연결)")

        # ── F) 악보함 카드 1탭 전체화면 ────────────────────────────
        page.click('.tabbar .tab[data-tab="songs"]'); page.wait_for_timeout(400)
        shot(page, "v122-24-songs-tab-light.png")
        fullbtn = page.locator('[data-act="song-full"]').filter(has=page.locator("xpath=..")).first
        # 천사 찬송하기를 카드의 악보 크게 보기 버튼 클릭
        page.locator('[data-act="song-full"]').last.click()
        page.wait_for_timeout(500)
        eyebrow = page.inner_text(".sv-eyebrow") if page.locator(".sv-eyebrow").count() else ""
        check(page.locator("#sheetViewer").is_visible() and "악보함 ·" in eyebrow, "악보함 곡 카드 「악보 크게 보기」 → 단일 곡 전체화면 (%s)" % eyebrow)
        check(page.locator("#svImg").count() == 1 and page.locator("#svEmptySheet").count() == 0, "악보 이미지 전체화면 표시")
        page.keyboard.press("Escape"); page.wait_for_timeout(300)
        check(not page.locator("#sheetViewer").is_visible(), "Escape → 단일 곡 뷰어 닫힘")

        # ── G) 블루투스 페달 (Guitar·Bass·Piano) ───────────────────
        page.click('.tabbar .tab[data-tab="today"]'); page.wait_for_timeout(300)
        page.click("#scoreCta .score-cta-main"); page.wait_for_timeout(500)
        check(page.locator("#sheetViewer").is_visible(), "홈 「악보 보기」 → 오늘/다음 콘티 전체화면 열림")
        check(page.evaluate("document.activeElement && document.activeElement.id") == "sheetViewer", "뷰어 열면 포커스가 #sheetViewer 로 이동(버튼 포커스 탈취 방지)")
        total = page.evaluate("window.__worshipPedalState ? 1 : 0")
        # 현재 3곡(피커로 추가한 순서: 곡 라이브러리 정렬 첫 2곡 + 3번째)
        check("§" if False else page.inner_text("#svCount").replace(" ", "").replace("\n", "").startswith("1/3"), "콘티 3곡 뷰어 1/3")
        def idx():
            return page.evaluate("(function(){var v=window.__worshipViewerState?window.__worshipViewerState():null; return v?v.idx:-1;})()")
        seq = []
        page.keyboard.press("ArrowRight"); page.wait_for_timeout(270); seq.append(("ArrowRight", idx()))
        page.keyboard.press("PageDown"); page.wait_for_timeout(270); seq.append(("PageDown", idx()))
        page.keyboard.press("ArrowLeft"); page.wait_for_timeout(270); seq.append(("ArrowLeft", idx()))
        page.keyboard.press("PageUp"); page.wait_for_timeout(270); seq.append(("PageUp", idx()))
        check(seq == [("ArrowRight", 1), ("PageDown", 2), ("ArrowLeft", 1), ("PageUp", 0)], "페달 기본: ArrowRight→2 · PageDown→3 · ArrowLeft→2 · PageUp→1 %s" % seq)
        page.keyboard.press("Space"); page.wait_for_timeout(270); i_space = idx()
        page.keyboard.press("Enter"); page.wait_for_timeout(270); i_enter = idx()
        page.keyboard.press("Backspace"); page.wait_for_timeout(270); i_back = idx()
        page.keyboard.press("ArrowUp"); page.wait_for_timeout(270); i_up = idx()
        page.keyboard.press("ArrowDown"); page.wait_for_timeout(270); i_down = idx()
        check((i_space, i_enter, i_back, i_up, i_down) == (1, 2, 1, 0, 1), "Space→2 · Enter→3 · Backspace→2 · ArrowUp→1 · ArrowDown→2 (%s)" % ((i_space, i_enter, i_back, i_up, i_down),))
        # MediaTrackNext / Prev via dispatched KeyboardEvent
        page.evaluate("window.dispatchEvent(new KeyboardEvent('keydown', {key:'MediaTrackNext', bubbles:true, cancelable:true}))"); page.wait_for_timeout(270)
        i_mn = idx()
        page.evaluate("window.dispatchEvent(new KeyboardEvent('keydown', {key:'MediaTrackPrevious', bubbles:true, cancelable:true}))"); page.wait_for_timeout(270)
        i_mp = idx()
        check((i_mn, i_mp) == (2, 1), "MediaTrackNext→3 · MediaTrackPrevious→2 (%s)" % ((i_mn, i_mp),))
        # debounce: 두 번 연속(50ms) ArrowRight → 한 칸만
        page.evaluate("""() => { window.dispatchEvent(new KeyboardEvent('keydown', {key:'ArrowRight', bubbles:true, cancelable:true})); setTimeout(function(){ window.dispatchEvent(new KeyboardEvent('keydown', {key:'ArrowRight', bubbles:true, cancelable:true})); }, 50); }""")
        page.wait_for_timeout(450)
        i_deb = idx()
        check(i_deb == 2, "220ms 디바운스 — 50ms 간격 두 번 → 한 칸만 이동 (%d)" % i_deb)
        # 페달 옵션 시트
        page.click('[data-act="sv-pedal-opts"]'); page.wait_for_timeout(350)
        head = page.inner_text("#sheet h2")
        guide = page.inner_text("#sheet")
        check("블루투스 페달 연동" in head and "Guitar · Bass · Piano" in head, "페달 옵션 시트 제목 = 블루투스 페달 연동 (Guitar · Bass · Piano)")
        check("Guitar / Bass / Piano" in guide and "◀ 이전 / ▶ 다음" in guide, "페달 1줄 안내 문구")
        shot(page, "v122-21-pedal-options.png")
        # 마지막 입력 pill (시트 열린 상태에서 PageUp/ArrowLeft)
        page.keyboard.press("PageUp"); page.wait_for_timeout(270)
        pill1 = page.inner_text("#pedalLast")
        page.keyboard.press("ArrowLeft"); page.wait_for_timeout(270)
        pill2 = page.inner_text("#pedalLast")
        check(pill1.strip() == "감지됨: PageUp → 이전 악보" and pill2.strip() == "감지됨: ArrowLeft → 이전 악보", "마지막 입력 상태 필 (~%s / %s)" % (pill1, pill2))
        # 좌↔우 반전 — 기준 위치를 2번(idx 1)으로 옮겨 놓고 확인
        page.click('#sheet [data-act="sheet-close"]'); page.wait_for_timeout(220)
        page.click('#svStrip .sv-jchip[data-idx="1"]'); page.wait_for_timeout(300)
        page.click('[data-act="sv-pedal-opts"]'); page.wait_for_timeout(300)
        page.click('[data-act="pedal-swap"]'); page.wait_for_timeout(300)
        check(page.evaluate("window.__worshipPedalState()")["swap"] is True and "켬" in page.inner_text('[data-act="pedal-swap"]'), "좌↔우 반전 켬 (저장)")
        page.click('#sheet [data-act="sheet-close"]'); page.wait_for_timeout(250)
        i0 = idx()
        page.keyboard.press("ArrowRight"); page.wait_for_timeout(300)
        i_sw = idx()
        check(i0 == 1 and i_sw == i0 - 1, "반전 상태에서 ArrowRight → 이전으로 이동 (%d→%d)" % (i0, i_sw))
        # 반전 끄고 볼륨 키 모드 켜기 + 브리지 호출
        page.click('[data-act="sv-pedal-opts"]'); page.wait_for_timeout(300)
        page.click('[data-act="pedal-swap"]'); page.wait_for_timeout(250)
        page.click('[data-act="pedal-volkeys"]'); page.wait_for_timeout(250)
        check(page.evaluate("window.__worshipPedalState()")["volKeys"] is True, "볼륨 키 모드 켬")
        page.click('#sheet [data-act="sheet-close"]'); page.wait_for_timeout(250)
        iv0 = idx()
        page.evaluate("window.__pedalKey('next','volume')"); page.wait_for_timeout(300)
        iv1 = idx()
        page.evaluate("window.__pedalKey('prev','volume')"); page.wait_for_timeout(300)
        iv2 = idx()
        check((iv1, iv2) == (iv0 + 1, iv0), "Android 볼륨 키 브리지 __pedalKey('next'/'prev') → 다음/이전 (%s)" % ((iv0, iv1, iv2),))
        # 조작 막대 숨김 상태에서도 페달 동작 (악보 있는 1번 곡에서)
        page.click('#svStrip .sv-jchip[data-idx="0"]'); page.wait_for_timeout(320)
        page.click('[data-act="sv-toggle-ui"]'); page.wait_for_timeout(300)
        hidden_chrome = page.evaluate("window.__worshipViewerState().chrome") is False
        i_h0 = idx()
        page.keyboard.press("ArrowRight"); page.wait_for_timeout(320)
        i_h1 = idx()
        check(hidden_chrome and i_h1 == i_h0 + 1, "조작 막대 숨김 상태에서도 페달 다음 이동 (chrome=%s · %d→%d)" % (hidden_chrome, i_h0, i_h1))
        page.keyboard.press("Escape"); page.wait_for_timeout(300)
        # 볼륨 키 모드 끄고 정리(다음 세션 테스트를 위해)
        page.evaluate("localStorage.removeItem('wt.pedalVolKeys'); localStorage.removeItem('wt.pedalSwap');")

        # ── G2) 홈 「콘티별 악보 보기」 · 첫 화면 콘티 보기 → 콘티 상세 ─────────
        page.click('.tabbar .tab[data-tab="today"]'); page.wait_for_timeout(350)
        check("콘티 보기" in page.inner_text(".hero-actions") and page.locator('.hero-actions [data-act="conti-open"]').count() == 1, "첫 화면 히어로 「콘티 보기 →」 버튼")
        check(page.locator("#contiSheetsCard").count() == 1 and "콘티별 악보 보기" in page.inner_text("#contiSheetsCard"), "홈 아래 「콘티별 악보 보기」 섹션")
        row_sv1 = page.locator('.cs-row[data-conti-id="sv1"]')
        check(row_sv1.count() == 1 and "찬양 3곡" in row_sv1.inner_text() and "악보 1/3" in row_sv1.inner_text(), "콘티별 행 — 주일 2부 · 찬양 3곡 · 악보 1/3 (%s)" % row_sv1.inner_text().replace("\n", " | "))
        check(page.locator('.cs-row[data-conti-id="sv1"] .cs-view[data-act="sv-open"]').count() == 1, "콘티별 행에 그 콘티 한정 「악보 보기」 버튼(sv-open data-id=sv1)")
        shot(page, "v122-25-home-conti-sheets.png")
        # 콘티별 악보 보기 → 그 콘티만 (전체 저장곡 아님)
        row_sv1.locator(".cs-view").click(); page.wait_for_timeout(450)
        vc1 = page.inner_text("#svCount").replace(" ", "").replace("\n", "")
        vt1 = page.inner_text("#svSongTitle").strip() if page.locator("#svSongTitle").count() else ""
        check(page.locator("#sheetViewer").is_visible() and vc1.endswith("/3") and vt1 in ("천사 찬송하기를", "빛으로 비추시네", "은혜의 강가로"), "홈 콘티별 「악보 보기」 → 그 콘티 3곡만 (%s %s · 저장곡 전체 아님)" % (vc1, vt1))
        page.keyboard.press("Escape"); page.wait_for_timeout(300)
        # 히어로 「콘티 보기」 → 콘티 상세
        page.click('.hero-actions [data-act="conti-open"]'); page.wait_for_timeout(400)
        check(page.get_attribute("#view", "data-tab") == "conti" and page.locator("#contiViewerCta").count() == 1 and "악보 보기" in page.inner_text("#contiViewerCta"), "첫 화면 「콘티 보기」 → 콘티 상세 + 「악보 보기」 항목 표시")
        check("주일 2부" in page.inner_text(".vtitle") and "악보 1 / 3곡" in page.inner_text("#contiViewerCta"), "콘티 상세 — 이 콘티 악보 1/3곡 스코프 표시")
        shot(page, "v122-26-conti-detail-sheet-actions.png")
        # 콘티 상세의 악보 보기
        page.click("#contiViewerCta .conti-score-btn"); page.wait_for_timeout(450)
        vc2 = page.inner_text("#svCount").replace(" ", "").replace("\n", "")
        check(page.locator("#sheetViewer").is_visible() and vc2.endswith("/3") and "주일 2부" in page.inner_text(".sv-eyebrow"), "콘티 상세 「악보 보기」 → 이 콘티 3곡 전체화면 (%s)" % vc2)
        page.keyboard.press("Escape"); page.wait_for_timeout(300)
        # 행별 수정 / 재업로드 / 삭제 버튼
        check(page.locator(".setlist .sl-item .sl-actions").count() == 3 and page.locator('[data-act="item-edit"]').count() == 3 and page.locator('[data-act="item-reupload"]').count() == 3 and page.locator('[data-act="item-del"]').count() == 3, "등록된 찬양 3곡 각 행에 수정·재업로드·삭제 버튼")
        acts = page.locator(".sl-item").first.locator(".sl-act").all_inner_texts()
        check([a.strip() for a in acts] == ["수정", "재업로드", "삭제"], "행 버튼 라벨 = 수정 · 재업로드 · 삭제 (%s)" % acts)
        check("악보 v1" in page.locator(".sl-item").nth(0).inner_text() and "악보 없음" in page.locator(".sl-item").nth(1).inner_text(), "행마다 악보 상태 배지(악보 v1 / 악보 없음)")
        # 수정 → 곡 편집 폼
        page.locator(".sl-item").nth(1).locator('[data-act="item-edit"]').click(); page.wait_for_timeout(400)
        check(page.get_attribute("#view", "data-tab") == "songs" and page.input_value('[data-bind="song.title"]') == "빛으로 비추시네" and "곡 정보 수정" in page.inner_text(".form-card"), "콘티 행 「수정」 → 그 곡 편집 폼으로 이동(빛으로 비추시네)")
        page.click('.tabbar .tab[data-tab="conti"]'); page.wait_for_timeout(350)
        if page.locator('.sv-row[data-act="conti-open"]').count():
            page.click('.sv-row[data-act="conti-open"]'); page.wait_for_timeout(300)
        check(page.locator("#contiViewerCta").count() == 1, "콘티 탭 복귀 시 보던 콘티 상세 유지")
        # 재업로드 → 그 곡 악보 바로 교체
        page.locator(".sl-item").nth(1).locator('[data-act="item-reupload"]').click(); page.wait_for_timeout(250)
        page.set_input_files("#contiSheetInput", case1)
        ok_reup = wait_until(page, "(document.querySelector('#toast') && document.querySelector('#toast').innerText.indexOf('재업로드했어요') >= 0)", 15000, 200)
        page.wait_for_timeout(400)
        row1_txt = page.locator(".sl-item").nth(1).inner_text()
        meta = page.evaluate("window.__worshipSheetMeta()")
        check(ok_reup and "악보 v1" in row1_txt and "악보 2 / 3곡" in page.inner_text("#contiViewerCta"), "행 「재업로드」 → 빛으로 비추시네 악보 v1 교체 · 콘티 악보 2/3 (%s)" % row1_txt.replace("\n", " | "))
        check(any(v.get("title") == "빛으로 비추시네" for v in meta.values()) if meta else False, "재업로드 악보가 해당 곡에 저장됨")
        # 삭제 → 확인 시트: 콘티에서만 빼기 / 곡·악보까지 삭제
        page.locator(".sl-item").nth(2).locator('[data-act="item-del"]').click(); page.wait_for_timeout(350)
        sheet_txt = page.inner_text("#sheet")
        check("콘티에서만 빼기" in sheet_txt and "곡·악보까지 삭제" in sheet_txt and "취소" in sheet_txt, "행 「삭제」 → 확인 시트(콘티에서만 빼기 / 곡·악보까지 삭제 / 취소)")
        shot(page, "v122-27-conti-item-delete-sheet.png")
        songs_before = len(page.evaluate("JSON.parse(localStorage.getItem('wt.songs')||'[]')"))
        page.click('[data-act="item-del-conti"]'); page.wait_for_timeout(400)
        sv_after = page.evaluate("JSON.parse(localStorage.getItem('wt.services')||'[]').filter(s=>s.id==='sv1')[0]")
        songs_after = page.evaluate("JSON.parse(localStorage.getItem('wt.songs')||'[]')")
        check(len(sv_after["items"]) == 2 and len(songs_after) == songs_before and page.locator("#sheetBack").is_hidden(), "「콘티에서만 빼기」 → 순서만 2개 · 곡·악보함 유지(%d곡)" % len(songs_after))
        # 두 번째 행(빛으로 비추시네 — 방금 재업로드한 곡)을 곡·악보까지 삭제
        page.locator(".sl-item").nth(1).locator('[data-act="item-del"]').click(); page.wait_for_timeout(350)
        del_sg = page.locator('[data-act="item-del-song"]').get_attribute("data-song")
        page.click('[data-act="item-del-song"]'); page.wait_for_timeout(600)
        sv_after2 = page.evaluate("JSON.parse(localStorage.getItem('wt.services')||'[]').filter(s=>s.id==='sv1')[0]")
        songs_after2 = page.evaluate("JSON.parse(localStorage.getItem('wt.songs')||'[]')")
        meta2 = page.evaluate("window.__worshipSheetMeta()")
        check(len(sv_after2["items"]) == 1 and len(songs_after2) == songs_before - 1 and del_sg not in meta2 and all(x["id"] != del_sg for x in songs_after2), "「곡·악보까지 삭제」 → 순서 1개 · 곡 %d→%d · 그 곡(%s) 악보 메타 삭제" % (songs_before, len(songs_after2), del_sg))
        # 남은 1곡은 천사 찬송하기를(악보 있음) — 콘티 상세 악보 보기 1/1
        check("악보 1 / 1곡" in page.inner_text("#contiViewerCta"), "삭제 반영 후 콘티 상세 악보 1/1곡 갱신")

        # ── H) 에러·오버플로 ────────────────────────────────────────
        page.wait_for_timeout(200)
        check(len(errs) == 0, "콘솔/페이지 에러 0 (%s)" % errs[:2])
        check(page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"), "390px 가로 오버플로 0")
        b.close()
    srv.shutdown()

    passed = sum(1 for ok, _ in RESULTS if ok)
    failed = len(RESULTS) - passed
    summary = ["찬양팀 다이어리 v1.2.2 기능 검수 결과 — PASS %d / FAIL %d" % (passed, failed)]
    summary += [("PASS  " if ok else "FAIL  ") + m for ok, m in RESULTS]
    summary += ["", "실제 찬송가 사진 OCR 결과(로컬 attachments 참조, 저장소 커밋 안 함):", "  BEFORE(v1.2.1): '천사찬송아기를' (제목) · 자동 입력 완료 · 배지 자동 인식", "  AFTER(v1.2.2): %r" % (out.get("actual_ocr", {}).get("title")), "  artist=%r key=%r memo=%r" % (out.get("actual_ocr", {}).get("artist"), out.get("actual_ocr", {}).get("key"), out.get("actual_ocr", {}).get("memo"))]
    open(os.path.join(EVID, "test-features-results.txt"), "w", encoding="utf-8").write("\n".join(summary) + "\n")
    open(os.path.join(EVID, "actual-photo-ocr-result.json"), "w", encoding="utf-8").write(json.dumps(out.get("actual_ocr", {}), ensure_ascii=False, indent=1))
    print("\n==== %d / %d PASS · %d FAIL ====" % (passed, len(RESULTS), failed))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
