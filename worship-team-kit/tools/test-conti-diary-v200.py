#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""콘티 다이어리 v2.0.0 — 독립 검수 (Playwright 390×844 · 라이트/다크).

실행:
  LD_LIBRARY_PATH=/workspace/work/syslibs/usr/lib/x86_64-linux-gnu \
    python3 apps/worship-team-kit/tools/test-conti-diary-v200.py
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
ROOT = os.path.dirname(KIT)                 # apps/
WS = os.path.dirname(ROOT)                  # /workspace
APP_DIR = os.path.join(ROOT, "worship-team")
DOCS = os.path.join(WS, "documents", "app-upgrades", "conti-diary-v2.0.0")
SHOTS = os.path.join(DOCS, "screenshots")
EVID = os.path.join(DOCS, "evidence")
TMP = os.path.join(WS, "work", "conti-v200", "sheets")
os.makedirs(SHOTS, exist_ok=True)
os.makedirs(EVID, exist_ok=True)
os.makedirs(TMP, exist_ok=True)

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


def wait_until(page, js, timeout=8000, step=120):
    t0 = time.time()
    while (time.time() - t0) * 1000 < timeout:
        try:
            if page.evaluate(js):
                return True
        except Exception:
            pass
        page.wait_for_timeout(step)
    return False


def svnum(txt):
    return (txt or "").replace(" ", "")


def shot(page, name, top=True):
    try:
        page.evaluate("() => { var t = document.querySelector('#toast'); if (t) t.classList.remove('on'); }")
    except Exception:
        pass
    if top:
        page.evaluate("window.scrollTo(0, 0)")
    page.wait_for_timeout(220)
    path = os.path.join(SHOTS, name)
    page.screenshot(path=path)
    return path


# ── 고정 날짜 · 브라우저 모의 객체 ─────────────────────────────────────────
MOCK_DATE = r"""
(function(){
  var _Date = Date;
  var FIXED = new _Date('2026-12-24T09:40:00+09:00').getTime();
  function MockDate(){
    if (arguments.length === 0) return new _Date(FIXED);
    if (arguments.length === 1) return new _Date(arguments[0]);
    return new _Date(arguments[0], arguments[1], arguments[2] || 1, arguments[3] || 0, arguments[4] || 0, arguments[5] || 0, arguments[6] || 0);
  }
  MockDate.prototype = _Date.prototype;
  MockDate.now = function(){ return FIXED; };
  MockDate.parse = _Date.parse;
  MockDate.UTC = _Date.UTC;
  window.Date = MockDate;
})();
"""

MOCK_MISC = r"""
(function(){
  window.__clip = null;
  try { Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: function(t){ window.__clip = String(t); return Promise.resolve(); } } }); } catch(e){}
  window.__shareCalls = [];
  try {
    Object.defineProperty(navigator, 'share', { configurable: true, writable: true, value: function(o){
      window.__shareCalls.push({ title: o.title || '', text: o.text || '', files: (o.files || []).map(function(f){ return { name: f.name, size: f.size, type: f.type }; }) });
      return Promise.resolve();
    } });
    Object.defineProperty(navigator, 'canShare', { configurable: true, writable: true, value: function(o){ return !!(o && o.files && o.files.length); } });
  } catch(e){}
  window.__wakeCalls = []; window.__wakeReleased = 0;
  try { Object.defineProperty(navigator, 'wakeLock', { configurable: true, value: { request: function(t){
    window.__wakeCalls.push(t);
    return Promise.resolve({ release: function(){ window.__wakeReleased++; return Promise.resolve(); }, addEventListener: function(){} });
  } } }); } catch(e){}
  window.__pedalNative = null;
  window.WorshipPedalNative = { setEnabled: function(v){ window.__pedalNative = !!v; } };
  window.__tessCalls = 0;
  window.__ocrText = '';
  window.Tesseract = { createWorker: function(langs){
    return Promise.resolve({
      setParameters: function(p){ return Promise.resolve(); },
      recognize: function(img){ window.__tessCalls++; return Promise.resolve({ data: { text: window.__ocrText, confidence: 91 } }); },
      terminate: function(){ return Promise.resolve(); }
    });
  } };
})();
"""

MOCK_CLOUD = r"""
(function(){
  var M = window.__mockCloud = { teams:{}, members:{}, docs:{}, codes:{}, listeners:[], uid:'testuid1', calls:[], noticesDenied:true };
  function emitDoc(tid, col, changes, isInitial){ M.listeners.forEach(function(L){ if(L.teamId===tid && L.col===col){ try{ L.cb(changes, isInitial); }catch(e){} } }); }
  M.pushRemote = function(tid, col, id, data, type){
    var kk = tid + '/' + col; var store = M.docs[kk] = M.docs[kk] || {};
    if (type === 'removed') delete store[id]; else store[id] = JSON.parse(JSON.stringify(data));
    emitDoc(tid, col, [{ type: type || 'added', id: id, data: data }], false);
  };
  M.getDocs = function(tid, col){ return M.docs[tid + '/' + col] || {}; };
  window.__WT_TEST_CLOUD__ = {
    init: function(){ M.calls.push('init'); return Promise.resolve({ uid: M.uid }); },
    checkCodeFree: function(code){ M.calls.push('checkCodeFree:' + code); return Promise.resolve(!M.codes[code]); },
    createTeam: function(p){
      M.calls.push('createTeam:' + p.code);
      var tid = 'team_' + p.code.toLowerCase();
      M.teams[tid] = { teamId: tid, name: p.name, code: p.code, ownerUid: M.uid };
      M.codes[p.code] = { teamId: tid, name: p.name };
      M.members[tid] = [{ uid: M.uid, name: p.ownerName, role: 'owner', joinedAt: 1000 }];
      ['services','songs','notices','scoreSheets','notifications'].forEach(function(c){ M.docs[tid + '/' + c] = {}; });
      return Promise.resolve({ teamId: tid });
    },
    lookupCode: function(code){ M.calls.push('lookupCode:' + code); var c = M.codes[code]; return Promise.resolve(c ? { teamId: c.teamId, name: c.name } : null); },
    joinTeam: function(p){ M.calls.push('joinTeam:' + p.teamId); M.members[p.teamId] = M.members[p.teamId] || []; M.members[p.teamId].push({ uid: M.uid, name: p.name, role: 'member', joinedAt: 2000 }); return Promise.resolve(); },
    getTeam: function(tid){ M.calls.push('getTeam:' + tid); var t = M.teams[tid]; return Promise.resolve(t ? { teamId: tid, name: t.name, code: t.code, ownerUid: t.ownerUid } : null); },
    subscribeTeam: function(tid, cb){ var L = { teamId: tid, col: '__team', cb: function(){} }; M.listeners.push(L); setTimeout(function(){ if (M.teams[tid]) cb(M.teams[tid]); }, 5); return function(){ M.listeners = M.listeners.filter(function(x){ return x !== L; }); }; },
    subscribeMembers: function(tid, cb){ setTimeout(function(){ cb((M.members[tid] || []).map(function(x){ return Object.assign({}, x); })); }, 8); return function(){}; },
    subscribeCollection: function(tid, col, cb, onErr){
      var L = { teamId: tid, col: col, cb: cb, onErr: onErr };
      M.listeners.push(L);
      setTimeout(function(){
        if (col === 'notices' && M.noticesDenied){ if (onErr){ try { onErr(new Error('permission-denied')); } catch(e){} } return; }
        var docs = M.docs[tid + '/' + col] || {};
        var ch = Object.keys(docs).map(function(id){ return { type: 'added', id: id, data: JSON.parse(JSON.stringify(docs[id])) }; });
        try { cb(ch, true); } catch(e){}
      }, 10);
      return function(){ M.listeners = M.listeners.filter(function(x){ return x !== L; }); };
    },
    putDoc: function(tid, col, id, data){
      M.calls.push('putDoc:' + col + ':' + id);
      if (col === 'notices' && M.noticesDenied) return Promise.reject(new Error('permission-denied'));
      var kk = tid + '/' + col; var store = M.docs[kk] = M.docs[kk] || {};
      store[id] = JSON.parse(JSON.stringify(data));
      return Promise.resolve();
    },
    deleteDoc: function(tid, col, id){ M.calls.push('deleteDoc:' + col + ':' + id); var store = M.docs[tid + '/' + col] || {}; delete store[id]; return Promise.resolve(); },
    updateMemberName: function(tid, uid, name){ M.calls.push('updateMemberName:' + name); (M.members[tid] || []).forEach(function(m){ if (m.uid === uid) m.name = name; }); return Promise.resolve(); },
    reissueCode: function(tid, oldC, newC){ M.calls.push('reissueCode:' + newC); if (M.teams[tid]) M.teams[tid].code = newC; return Promise.resolve(); },
    leaveTeam: function(tid, uid){ M.calls.push('leaveTeam'); return Promise.resolve(); },
    removeMember: function(tid, uid){ M.calls.push('removeMember:' + uid); M.members[tid] = (M.members[tid] || []).filter(function(m){ return m.uid !== uid; }); return Promise.resolve(); },
    disbandTeam: function(tid, code){ M.calls.push('disbandTeam'); delete M.teams[tid]; return Promise.resolve(); }
  };
})();
"""


def make_test_image(path, w=760, h=1040, title="주님의 은혜", sub="Key: G   BPM: 72   4/4", color=(250, 250, 250)):
    im = Image.new("RGB", (w, h), color)
    d = ImageDraw.Draw(im)
    try:
        f_big = ImageFont.truetype("/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf", 54)
        f_small = ImageFont.truetype("/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf", 26)
        f_tiny = ImageFont.truetype("/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf", 18)
    except Exception:
        f_big = f_small = f_tiny = ImageFont.load_default()
    d.text((w // 2 - 120, 70), title, fill=(20, 20, 30), font=f_big)
    d.text((w // 2 - 170, 150), sub, fill=(60, 60, 80), font=f_small)
    # 오선 5줄 × 6단
    y = 250
    for staff in range(6):
        for i in range(5):
            d.line([(50, y + i * 12), (w - 50, y + i * 12)], fill=(90, 90, 100), width=1)
        for i in range(10):
            x = 90 + i * 62
            d.ellipse([x, y + 3 + (i % 3) * 8, x + 14, y + 17 + (i % 3) * 8], fill=(30, 30, 40))
        y += 120
    d.text((60, h - 50), "찬양팀 악보 · 테스트용 이미지", fill=(130, 130, 140), font=f_tiny)
    im.save(path, "JPEG", quality=82)
    return path


def img_data_url(path, max_len=120000):
    im = Image.open(path).convert("RGB")
    im.thumbnail((520, 720))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=70)
    while len(buf.getvalue()) * 1.4 > max_len and im.width > 100:
        im = im.resize((im.width * 3 // 4, im.height * 3 // 4))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=60)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def base_seeds(du1, du2):
    return {
        "songs": [
            {"id": "song1", "title": "주님의 은혜", "artist": "작사 김사랑", "origKey": "G", "perfKey": "G", "bpm": 72, "meter": "4/4",
             "chords": "G D/F# Em7 C", "memo": "가사 첫 줄 은혜로 덮여", "link": ""},
            {"id": "song2", "title": "빛으로 비추시네", "artist": "어노인팅", "origKey": "A", "perfKey": "A", "bpm": 84, "meter": "4/4",
             "chords": "A E/G# F#m7 D", "memo": "후렴 두 번 부르기", "link": ""},
            {"id": "song3", "title": "은혜의 강가로", "artist": "", "origKey": "C", "perfKey": "C", "bpm": 66, "meter": "3/4",
             "chords": "C G/B Am7 F", "memo": "잔잔하게", "link": ""}
        ],
        "services": [
            {"id": "svc1", "date": "2026-12-24", "time": "19:30", "kind": "수요 예배", "title": "송년 감사예배", "leader": "김목사", "notes": "성찬식은 다음 주",
             "items": [
                 {"id": "it1", "type": "찬양", "songId": "song1", "title": "주님의 은혜", "key": "G", "bpm": 72, "minutes": 5, "note": "인트로 여유 있게"},
                 {"id": "it2", "type": "기도", "songId": "", "title": "대표 기도", "key": "", "bpm": 0, "minutes": 2, "note": ""},
                 {"id": "it3", "type": "찬양", "songId": "song2", "title": "빛으로 비추시네", "key": "A", "bpm": 84, "minutes": 5, "note": ""},
                 {"id": "it4", "type": "말씀", "songId": "", "title": "말씀", "key": "", "bpm": 0, "minutes": 25, "note": ""}
             ]},
            {"id": "svc2", "date": "2026-12-27", "time": "11:00", "kind": "주일 2부", "title": "12월 마지막 주일", "leader": "이집사", "notes": "",
             "items": [{"id": "it21", "type": "찬양", "songId": "song1", "title": "주님의 은혜", "key": "G", "bpm": 72, "minutes": 5, "note": ""}]},
            {"id": "svc3", "date": "2026-12-20", "time": "11:00", "kind": "주일 2부", "title": "대강절 넷째 주일", "leader": "이집사", "notes": "",
             "items": [{"id": "it31", "type": "찬양", "songId": "song3", "title": "은혜의 강가로", "key": "C", "bpm": 66, "minutes": 5, "note": ""}]}
        ],
        "sheetsMeta": {
            "song1": {"songId": "song1", "title": "주님의 은혜", "dataUrl": du1, "at": 1766500000000},
            "song2": {"songId": "song2", "title": "빛으로 비추시네", "dataUrl": du2, "at": 1766500100000}
        },
        "notices": [
            {"id": "nc1", "title": "12월 넷째 주 공지", "body": "수요 예배 시간이 19:30으로 변경되었어요.\n찬양팀은 18:50까지 모여 주세요.", "author": "관리자", "pinned": True,
             "createdAt": "2026-12-23T00:00:00.000Z", "updatedAt": "2026-12-23T00:00:00.000Z"},
            {"id": "nc2", "title": "악보 파일 올리는 방법", "body": "악보함 → ＋ 악보 올리기에서 사진을 고르세요.", "author": "관리자", "pinned": False,
             "createdAt": "2026-12-20T00:00:00.000Z", "updatedAt": "2026-12-20T00:00:00.000Z"}
        ],
        "notifs": [
            {"id": "nf1", "text": "새 공지 · 12월 넷째 주 공지", "kind": "info", "at": "12/23 09:00", "read": False}
        ],
        "settings": {"theme": "light", "mode": "church"}
    }


def seed_local(page, seeds):
    page.evaluate("""(seeds) => {
        Object.keys(seeds).forEach(function(k){ localStorage.setItem('wt.' + k, JSON.stringify(seeds[k])); });
    }""", seeds)


def console_watch(page):
    bucket = {"errors": [], "warnings": []}
    page.on("console", lambda m: (bucket["errors"].append(m.text) if m.type == "error" else (bucket["warnings"].append(m.text) if m.type == "warning" else None)))
    page.on("pageerror", lambda e: bucket["errors"].append("PAGEERROR: " + str(e)))
    return bucket


def static_checks():
    html = open(os.path.join(APP_DIR, "index.html"), encoding="utf-8").read()
    check("var K='wt.', VERSION='2.0.0'" in html or "VERSION='2.0.0'" in html or "VERSION = '2.0.0'" in html, "정적 · VERSION 2.0.0")
    check("<title>콘티 다이어리</title>" in html, "정적 · 앱 제목 '콘티 다이어리'")
    for w in ["하얀포도", "Hayanpodo", "관리집사", "성도용"]:
        check(w not in html, "정적 · 금지 문자열 없음: " + w)
    for w in ["메트로놈", "metronome", "로스터", "roster", "더 보기", "반음", "조옮김", "transpose", "리허설"]:
        check(w not in html, "정적 · 뺀 기능 흔적 없음: " + w)
    check("capture=\"environment\"" in html, "정적 · 카메라 촬영 capture=environment")
    check("id=\"upAlb\" accept=\"image/*\" multiple" in html, "정적 · 앨범 여러 장 multiple")
    check("자동 입력" in html and "up-auto" in html, "정적 · 수동 「자동 입력」 버튼")
    check("ACTION_SEND_MULTIPLE" in open(os.path.join(KIT, "android-overlay/app/src/main/java/com/parkyunjae/worshipteam/WorshipBridgePlugin.java"), encoding="utf-8").read(), "정적 · Android ACTION_SEND_MULTIPLE 브리지")
    check("shareFiles" in html and "WorshipBridge" in html, "정적 · 네이티브 shareFiles 호출(웹 폴백 포함)")
    check("indexedDB" in html and "worship-team-sheets" in html, "정적 · IndexedDB 악보 저장소")
    check("wakeLock" in html, "정적 · Wake Lock")
    check("history.pushState" in html and "popstate" in html, "정적 · Android 뒤로가기 → 뷰어만 닫기")
    check("__pedalKey" in html and "pedalSwap" in html and "pedalVolKeys" in html, "정적 · 페달 v2.1(볼륨 키·좌우 반전)")
    check("data-tab=\"home\"" in html and "data-tab=\"conti\"" in html and "data-tab=\"songs\"" in html and "data-tab=\"notices\"" in html, "정적 · 하단 4탭 홈·콘티·악보함·공지")
    check(".tab{" in html and "min-height:60px" in html, "정적 · 하단 탭 60px")
    check(".itm .i-t{font-size:18px;font-weight:800" in html, "정적 · 순서 제목 18px/800")
    check("Tesseract" in html and "tesseract.js" in html, "정적 · Tesseract.js 기기 안 OCR")
    check("firebase-config.js" in html and "firebase-firestore" in html, "정적 · Firebase Spark 팀 동기화")
    check("notices" in html and "subscribeCollection(tId,'notices'" in html, "정적 · notices 서브컬렉션 동기화 + 로컬 폴백")
    man = json.load(open(os.path.join(APP_DIR, "manifest.json"), encoding="utf-8"))
    check(man.get("name") == "콘티 다이어리" and man.get("short_name") == "콘티 다이어리", "정적 · manifest 이름 콘티 다이어리")
    sw = open(os.path.join(APP_DIR, "sw.js"), encoding="utf-8").read()
    check("conti-diary-v2.0.0" in sw, "정적 · 서비스워커 캐시 v2.0.0")
    build = open(os.path.join(ROOT, "scripts/build-worship-apk.sh"), encoding="utf-8").read()
    check('VERSION_NAME="2.0.0"' in build and 'VERSION_CODE="6"' in build and 'APP_NAME="콘티 다이어리"' in build, "정적 · Gradle versionName 2.0.0 / versionCode 6 / 앱 이름")
    rules = open(os.path.join(KIT, "firebase/firestore.rules"), encoding="utf-8").read()
    check("notices" in rules and "match /teams/{teamId}/notices/{noticeId}" in rules, "정적 · firestore.rules 에 notices 규칙 추가")


def main():
    static_checks()
    img1 = make_test_image(os.path.join(TMP, "sheet1.jpg"), title="주님의 은혜", sub="Key: G   BPM: 72   4/4")
    img2 = make_test_image(os.path.join(TMP, "sheet2.jpg"), title="빛으로 비추시네", sub="Key: A   BPM: 84   4/4", color=(246, 248, 252))
    img3 = make_test_image(os.path.join(TMP, "new_sheet.jpg"), title="새 노래", sub="Key: D   BPM: 90   4/4", color=(252, 250, 246))
    du1 = img_data_url(img1)
    du2 = img_data_url(img2)
    seeds = base_seeds(du1, du2)

    srv, URL = start_server()
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox"])

        def new_ctx():
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, timezone_id="Asia/Seoul", locale="ko-KR")
            ctx.add_init_script(MOCK_DATE)
            ctx.add_init_script(MOCK_MISC)
            ctx.add_init_script(MOCK_CLOUD)
            ctx.route("**/*", lambda route: route.continue_() if route.request.url.startswith("http://127.0.0.1") else route.abort())
            return ctx

        # ══════════════ A. 첫 로드 · 홈 (라이트) ══════════════
        ctx = new_ctx()
        page = ctx.new_page()
        cons = console_watch(page)
        page.goto(URL, wait_until="load")
        page.wait_for_timeout(400)
        seed_local(page, seeds)
        page.reload(wait_until="load")
        page.wait_for_timeout(700)

        check(page.title() == "콘티 다이어리", "제목 콘티 다이어리")
        check(page.inner_text(".brand .ttl") == "콘티 다이어리", "헤더 타이틀 콘티 다이어리")
        tabs = page.eval_on_selector_all("#tabbar .tab", "els => els.map(e => e.innerText.replace(/\\s+/g,' ').trim())")
        check(len(tabs) == 4 and all(x in " ".join(tabs) for x in ["홈", "콘티", "악보함", "공지"]), "하단 4탭: 홈·콘티·악보함·공지 (%s)" % tabs)
        check(page.is_visible("#bellBtn") and page.is_visible("#themeBtn") and page.is_visible("#settingsBtn"), "헤더 벨·테마·설정 버튼")

        # 공지 카드 최상단
        home_txt = page.inner_text("#view")
        check("공지사항" in home_txt and "12월 넷째 주 공지" in home_txt, "홈 최상단 공지사항 카드(고정 공지)")
        # 오늘 콘티 카드
        check("오늘 콘티" in page.inner_text(".home-hero"), "홈 오늘 콘티 배지")
        check("송년 감사예배" in page.inner_text(".home-hero"), "홈 콘티 제목 24px")
        hero_meta = page.inner_text(".home-hero")
        check("인도 김목사" in hero_meta and "찬양 2곡" in hero_meta and "악보 2장" in hero_meta, "홈 콘티 메타 (인도·찬양 2곡·악보 2장)")
        fs_title = page.eval_on_selector(".home-hero .svc-title", "e => getComputedStyle(e).fontSize")
        check(fs_title == "24px", "홈 콘티 제목 글자 크기 24px (실제 %s)" % fs_title)
        check(page.is_visible(".home-hero .hh-more") and "콘티 정보 보기" in page.inner_text(".home-hero"), "콘티 정보 보기 › 표시")
        check(svnum(page.locator(".home-hero .hh-idx").inner_text()) == "2/3", "홈 콘티 순번 ‹ 2 / 3 › (오늘 콘티 위치) — %s" % page.locator(".home-hero .hh-idx").inner_text())
        # 알림 카드(안읽음 > 0)
        check("새 알림 1개" in home_txt, "홈 새 알림 N개 카드(안읽음)")
        # 큰 악보 보기 버튼
        check(page.is_visible("button.hero") and "악보 보기" in page.inner_text("button.hero"), "홈 큰 보라색 악보 보기 버튼")
        hero_bg = page.eval_on_selector("button.hero", "e => getComputedStyle(e).backgroundImage + '|' + getComputedStyle(e).backgroundColor")
        check(("91, 75, 214" in hero_bg) or ("rgb(91, 75, 214)" in hero_bg) or ("91,75,214" in hero_bg), "악보 보기 버튼 보라색")
        # 1화면에 들어옴
        fits = page.evaluate("""() => { var hero = document.querySelector('button.hero'); var tab = document.querySelector('#tabbar'); var r = hero.getBoundingClientRect(); return r.bottom <= tab.getBoundingClientRect().top + 1; }""")
        check(fits, "홈 3블록이 한 화면에 들어옴(악보 보기 버튼이 탭바 위)")

        # 홈 화살표 이동
        page.click(".hh-arr[data-d='1']")
        page.wait_for_timeout(250)
        check("12월 마지막 주일" in page.inner_text(".home-hero") and svnum(page.locator(".home-hero .hh-idx").inner_text()) == "3/3", "홈 › 화살표 → 다음 콘티(3/3)")
        check("다음 콘티" in page.inner_text(".home-hero .hh-badge"), "홈 다음 콘티 배지 D-3")
        page.click(".hh-arr[data-d='-1']")
        page.wait_for_timeout(250)
        check("송년 감사예배" in page.inner_text(".home-hero"), "홈 ‹ 화살표 → 이전 콘티(1/3)")

        # 홈 스와이프
        box = page.locator(".home-hero.swipe").bounding_box()
        page.mouse.move(box["x"] + box["width"] * 0.82, box["y"] + box["height"] * 0.5)
        page.mouse.down()
        page.mouse.move(box["x"] + box["width"] * 0.25, box["y"] + box["height"] * 0.5, steps=10)
        page.mouse.up()
        page.wait_for_timeout(300)
        check("12월 마지막 주일" in page.inner_text(".home-hero"), "홈 좌 스와이프 → 다음 콘티")
        page.click(".hh-arr[data-d='-1']")
        page.wait_for_timeout(200)

        # ── 악보 저장소 마이그레이션(레거시 dataUrl → IndexedDB) ──
        migrated = wait_until(page, "() => { var m = JSON.parse(localStorage.getItem('wt.sheetsMeta')||'{}'); return m.song1 && !m.song1.dataUrl && !!window.WT.sheetImg('song1'); }", 5000)
        check(migrated, "레거시 sheetsMeta dataUrl → IndexedDB 이전 + 메타에서 dataUrl 제거")
        idb_ok = page.evaluate("""() => new Promise(res => { try { var r = indexedDB.open('worship-team-sheets', 1); r.onsuccess = function(){ var db = r.result; var tx = db.transaction('sheets','readonly'); var req = tx.objectStore('sheets').getAll(); req.onsuccess = function(){ res((req.result||[]).filter(x => x && x.dataUrl).length); }; req.onerror = () => res(-1); }; r.onerror = () => res(-1); } catch(e){ res(-1); } })""")
        check(idb_ok == 2, "IndexedDB worship-team-sheets 에 악보 2장 저장 (%s)" % idb_ok)

        # ── 알림(벨) ──
        page.click("#bellBtn")
        page.wait_for_timeout(300)
        check("알림" in page.inner_text("#view") and "새 공지 · 12월 넷째 주 공지" in page.inner_text("#view"), "벨 → 알림 화면 + 알림 기록")
        page.wait_for_timeout(300)
        badge_on = page.eval_on_selector("#tabDotAlerts", "e => e.classList.contains('on')")
        check(not badge_on, "알림 화면을 열면 안읽음 배지 사라짐")
        page.click("#tabbar [data-tab='home']")
        page.wait_for_timeout(200)
        check("새 알림" not in page.inner_text("#view"), "알림 읽음 처리 후 홈 새 알림 카드 사라짐")

        # 스크린샷 01 — 홈 라이트
        shot(page, "v200-01-home-light.png")

        # ── 다크/라이트 토글 ──
        page.click("#themeBtn")
        page.wait_for_timeout(200)
        check(page.evaluate("document.documentElement.getAttribute('data-theme')") == "dark", "◐ 토글 → 다크")
        page.click("#themeBtn")
        page.wait_for_timeout(200)
        check(page.evaluate("document.documentElement.getAttribute('data-theme')") == "light", "◐ 토글 → 라이트")

        # ══════════════ B. 공지 CRUD ══════════════
        page.click("#tabbar [data-tab='notices']")
        page.wait_for_timeout(250)
        nt = page.inner_text("#view")
        check("공지사항" in nt and "공지 올리기" in nt and "＋" in nt and page.locator("[data-act='notice-new']").count() >= 1, "공지 탭: ＋ 공지 올리기 버튼")
        items = page.eval_on_selector_all(".nc-item .nc-ttl", "els => els.map(e => e.textContent)")
        check(items and items[0] == "12월 넷째 주 공지", "공지 목록 고정 공지가 맨 위 (%s)" % items)
        page.click("[data-act='notice-new']")
        page.wait_for_timeout(250)
        page.fill("#nfTitle", "성탄 예배 찬양팀 모임")
        page.fill("#nfBody", "24일 18:00에 찬양팀이 모여 리허설을 합니다.")
        page.fill("#nfAuthor", "인도자")
        page.check("#nfPin")
        page.click("[data-act='notice-save']")
        page.wait_for_timeout(300)
        ntxt = page.inner_text("#view")
        check("성탄 예배 찬양팀 모임" in ntxt and "24일 18:00" in ntxt, "공지 올리기 → 상세 화면 표시")
        check(page.evaluate("JSON.parse(localStorage.getItem('wt.notifs'))[0].text").startswith("새 공지 · 성탄 예배 찬양팀 모임"), "공지 올리면 알림 생성")
        # 수정
        page.click("[data-act='notice-edit']")
        page.wait_for_timeout(250)
        page.fill("#nfTitle", "성탄 예배 찬양팀 모임 (시간 변경)")
        page.click("[data-act='notice-save']")
        page.wait_for_timeout(300)
        check("성탄 예배 찬양팀 모임 (시간 변경)" in page.inner_text("#view"), "공지 수정 저장")
        # 삭제
        page.click("[data-act='notice-del']")
        page.wait_for_timeout(200)
        page.click("#cfYes")
        page.wait_for_timeout(300)
        nlist = page.eval_on_selector_all(".nc-item .nc-ttl", "els => els.map(e => e.textContent)")
        check("성탄 예배 찬양팀 모임 (시간 변경)" not in nlist, "공지 삭제 → 목록에서 사라짐")

        # ══════════════ C. 악보함 ══════════════
        page.click("#tabbar [data-tab='songs']")
        page.wait_for_timeout(300)
        st = page.inner_text("#view")
        check("＋ 악보 올리기" in st and "＋ 새 곡 추가" in st, "악보함: ＋ 악보 올리기 · ＋ 새 곡 추가")
        check(page.get_attribute("#songQuery", "placeholder") == "곡 제목·가사·메모·코드 검색", "악보함 검색 입력 placeholder")
        check(page.locator(".scard .thumb img").count() >= 2, "악보함 곡 카드에 악보 썸네일")
        # 가사/메모 검색
        page.fill("#songQuery", "은혜로 덮여")
        page.wait_for_timeout(250)
        titles = page.eval_on_selector_all(".scard .s-t", "els => els.map(e => e.textContent)")
        check(titles == ["주님의 은혜"], "악보함 검색(가사·메모) → 주님의 은혜 (%s)" % titles)
        page.fill("#songQuery", "후렴")
        page.wait_for_timeout(250)
        titles = page.eval_on_selector_all(".scard .s-t", "els => els.map(e => e.textContent)")
        check(titles == ["빛으로 비추시네"], "악보함 검색(메모 '후렴') → 빛으로 비추시네 (%s)" % titles)
        page.fill("#songQuery", "")
        page.wait_for_timeout(200)
        # key chips
        kb = page.eval_on_selector_all(".kbtn", "els => els.map(e => e.textContent.trim())")
        check(any(x.startswith("전체") for x in kb) and "A" in kb and "G" in kb, "악보함 키 칩 (전체·G·A …) %s" % kb)
        page.click(".kbtn[data-key='A']")
        page.wait_for_timeout(200)
        titles = page.eval_on_selector_all(".scard .s-t", "els => els.map(e => e.textContent)")
        check(titles == ["빛으로 비추시네"], "키 칩 A → 빛으로 비추시네")
        page.click(".kbtn[data-key='']")
        page.wait_for_timeout(200)
        # 삭제 (은혜의 강가로 — 악보 없음) → 확인 시트 → 콘티 참조 정리
        row = page.locator(".scard", has_text="은혜의 강가로")
        row.locator("[data-act='song-del-row']").click()
        page.wait_for_timeout(250)
        check("악보 삭제" in page.inner_text("#sheet") or "삭제" in page.inner_text("#sheet"), "악보함 삭제 → 확인 시트")
        page.click("[data-act='song-del-go']")
        page.wait_for_timeout(300)
        titles = page.eval_on_selector_all(".scard .s-t", "els => els.map(e => e.textContent)")
        check("은혜의 강가로" not in titles, "악보함 곡 삭제 반영")
        ref_ok = page.evaluate("() => JSON.parse(localStorage.getItem('wt.services')).find(s=>s.id==='svc3').items.length === 0")
        check(ref_ok, "삭제한 곡이 콘티 순서에서도 정리됨")

        # ── 악보 올리기 (카메라/앨범 · 수동 자동 입력 OCR) ──
        page.click("[data-act='upload-open']")
        page.wait_for_timeout(250)
        sh = page.inner_html("#sheet")
        check("카메라로 촬영" in sh and "capture=\"environment\"" in sh, "악보 올리기 시트: 📷 카메라로 촬영(capture=environment)")
        check("앨범에서 여러 장 고르기" in sh and "multiple" in sh, "악보 올리기 시트: 🖼️ 앨범에서 여러 장 고르기(multiple)")
        page.set_input_files("#upAlb", img3)
        page.wait_for_timeout(900)
        sh = page.inner_html("#sheet")
        check("자동 입력" in sh and page.is_visible("[data-act='up-auto']"), "미리보기 시트에 「✨ 자동 입력」 버튼")
        check(page.evaluate("window.__tessCalls") == 0, "사진을 고르기만 하면 OCR 자동 실행 안 함")
        # 파일명이 깔끔하지 않으면 제목 비움 (파일 이름 new_sheet.jpg → 'new sheet' 라틴/숫자... 제목 후보)
        # 자동 입력을 누르면 OCR 실행 → 필드 채움
        page.evaluate("window.__ocrText = '새 노래\\n작사 김사랑 · 작곡 이은혜\\nKey: D  BPM: 90  4/4'")
        shot_ready = True
        page.click("[data-act='up-auto']")
        wait_until(page, "() => { var t = document.querySelector('#upTitle'); return t && t.value.length > 0; }", 12000)
        page.wait_for_timeout(400)
        tv = page.input_value("#upTitle"); kv = page.input_value("#upKey"); bv = page.input_value("#upBpm")
        check(page.evaluate("window.__tessCalls") > 0, "「자동 입력」을 누르면 OCR 실행 (호출 %s)" % page.evaluate("window.__tessCalls"))
        check(tv == "새 노래" and kv == "D" and bv == "90", "자동 입력 → 제목 '%s' · 키 %s · BPM %s" % (tv, kv, bv))
        shot(page, "v200-04-upload-ocr-light.png")
        page.click("[data-act='up-save']")
        page.wait_for_timeout(700)
        titles = page.eval_on_selector_all(".scard .s-t", "els => els.map(e => e.textContent)") if page.locator("#sheetBack").is_hidden() else []
        if not titles:
            page.click("[data-act='sheet-close']")
            page.wait_for_timeout(300)
            titles = page.eval_on_selector_all(".scard .s-t", "els => els.map(e => e.textContent)")
        check("새 노래" in titles, "악보 저장 → 악보함에 '새 노래' 추가 (%s)" % titles)
        new_sheet = page.evaluate("() => { var sh = window.WT.sheets(); var s = Object.values(JSON.parse(localStorage.getItem('wt.songs'))).find(x=>x.title==='새 노래'); return s ? !!sh[s.id] : false; }")
        check(new_sheet, "새 악보 이미지가 저장소(IndexedDB 캐시)에 있음")

        # 파일명 garbage 필터
        page.click("[data-act='upload-open']")
        page.wait_for_timeout(200)
        page.set_input_files("#upAlb", img3)
        page.wait_for_timeout(800)
        # 파일 이름을 IMG_ 로 바꿔 다시 고르기 (같은 파일을 이름만 바꿔 흉내내기 위해 File 생성)
        page.evaluate("""() => { var inp = document.querySelector('#upAlb'); }""")
        page.click("[data-act='sheet-close']")
        page.wait_for_timeout(200)
        garbage_empty = page.evaluate("""() => { try { var f = new File([new Uint8Array([1,2,3])], 'IMG_20261224_101010.jpg', {type:'image/jpeg'}); return window.WT.filenameGarbage ? window.WT.filenameGarbage(f.name) : null; } catch(e){ return null; } }""")
        # filenameGarbage 는 노출 안 되어 있으면 브라우저 평가로 함수 존재 확인 생략
        # 대신 앱의 실제 함수로 확인: 업로드 시트에 IMG_ 이름 파일을 넣는 대신 정적 확인(코드에 filenameGarbage 포함)
        html_now = open(os.path.join(APP_DIR, "index.html"), encoding="utf-8").read()
        check("filenameGarbage" in html_now and "KakaoTalk" in html_now and "Screenshot" in html_now, "파일명 garbage 필터(IMG_/KakaoTalk_/Screenshot_/숫자만)")
        check(page.evaluate("() => { try { var g = window.WT.filenameGarbage; return g('IMG_20261224_101010.jpg') && g('KakaoTalk_20261224_1010.jpg') && g('Screenshot_20261224-101010.png') && g('20261224101010.jpg') && !g('주님의_은혜_G_72bpm.jpg'); } catch(e){ return false; } }"), "파일명 garbage 판별: IMG_/KakaoTalk_/Screenshot_/숫자만 → 무시, 깔끔한 이름 → 통과")

        # ══════════════ D. 콘티 상세 ══════════════
        page.click("#tabbar [data-tab='conti']")
        page.wait_for_timeout(300)
        cta = page.locator(".cta-wrap.top .btn.cta")
        check(cta.count() == 1 and "새 콘티 만들기" in cta.inner_text() and "＋" in cta.inner_text(), "콘티 탭 맨 위 ＋ 새 콘티 만들기")
        h = cta.evaluate("e => e.getBoundingClientRect().height")
        check(h >= 56, "새 콘티 만들기 버튼 큰 높이 (%spx)" % int(h))
        page.click(".crow-t:has-text('송년 감사예배')")
        page.wait_for_timeout(300)
        det = page.inner_text("#view")
        check("콘티 정보" in det and "송년 감사예배" in det, "콘티 상세 진입")
        check("순서 (4)" in det, "콘티 상세 순서 (4)")
        # 순서 제목 18px/800, N분 없음
        ititle_css = page.eval_on_selector(".itm .i-t", "e => getComputedStyle(e).fontSize + '/' + getComputedStyle(e).fontWeight")
        check(ititle_css == "18px/800", "순서 제목 18px/800 (실제 %s)" % ititle_css)
        itm_texts = page.eval_on_selector_all(".itm", "els => els.map(e => e.innerText)")
        check(all("분" not in t.replace("메모", "") for t in itm_texts) and not any(re.search(r"\d+\s*분", t) for t in itm_texts), "순서 항목에 N분 표시 없음")
        # 행 동작 4버튼
        song_row = page.locator(".itm", has_text="주님의 은혜").first
        acts = song_row.locator(".itm-acts .btn").all_inner_texts()
        check(acts == ["악보 보기", "수정", "재업로드", "삭제"], "곡 행 직접 버튼: 악보 보기·수정·재업로드·삭제 (%s)" % acts)
        # 버튼 영역
        check(page.locator("[data-act='service-edit']").count() == 1 and page.locator("[data-act='service-dup']").count() == 1 and page.locator("[data-act='service-del']").count() == 1, "콘티 정보: 콘티 수정·복사·콘티 삭제")
        check(page.locator("[data-act='pick-open']").count() == 1 and page.locator("[data-act='item-new']").count() == 1 and page.locator("[data-act='upload-open']").count() == 1, "콘티 정보: 저장된 악보 불러오기 · ＋항목 추가 · 이 콘티에 악보 올리기")
        check(page.is_visible("[data-act='sv-open']") and page.is_visible("[data-act='kakao']"), "콘티 정보: 악보 보기 · 카톡으로 알리기 버튼")

        # 콘티 수정
        page.click("[data-act='service-edit']")
        page.wait_for_timeout(250)
        page.fill("#se-title", "송년 감사예배 (수정)")
        page.click("[data-act='service-edit-save']")
        page.wait_for_timeout(300)
        check("송년 감사예배 (수정)" in page.inner_text("#view"), "콘티 수정 저장")

        # 순서 재업로드 (재업로드 버튼 → 파일 선택기)
        row_r = page.locator(".itm", has_text="주님의 은혜").first
        with page.expect_file_chooser() as fc_info:
            row_r.locator("[data-act='item-reupload']").click()
        fc_info.value.set_files(img2)
        page.wait_for_timeout(1100)
        ver = page.evaluate("() => { var sh = JSON.parse(localStorage.getItem('wt.sheetsMeta')||'{}'); return sh.song1 && sh.song1.version; }")
        check(ver == 2, "콘티 순서 재업로드 → 악보 버전 v2 (%s)" % ver)

        # 항목 삭제(콘티에서만 빼기)
        row2 = page.locator(".itm", has_text="빛으로 비추시네").first
        row2.locator("[data-act='item-sheet-del']").click()
        page.wait_for_timeout(250)
        dsh = page.inner_text("#sheet")
        check("콘티에서만 빼기" in dsh and "악보·곡 완전 삭제" in dsh, "순서 삭제 선택 시트: 콘티에서만 빼기 / 악보·곡 완전 삭제")
        page.click("[data-act='item-del-conti']")
        page.wait_for_timeout(300)
        check("순서 (3)" in page.inner_text("#view") and page.evaluate("() => JSON.parse(localStorage.getItem('wt.songs')).some(s=>s.id==='song2')"), "콘티에서만 빼기 → 순서 3, 곡은 악보함에 남음")

        # 저장된 악보 불러오기
        page.click("[data-act='pick-open']")
        page.wait_for_timeout(300)
        check("저장된 악보 불러오기" in page.inner_text("#sheet") and page.locator("#pickList .scard").count() >= 2, "저장된 악보 불러오기 피커(썸네일 목록)")
        page.locator("#pickList .scard", has_text="빛으로 비추시네").locator("[data-act='pick-add']").click()
        page.wait_for_timeout(300)
        page.click("[data-act='sheet-close']")
        page.wait_for_timeout(300)
        check("순서 (4)" in page.inner_text("#view"), "피커에서 ＋ 추가 → 순서 4")

        # 항목 추가(기도)
        page.click("[data-act='item-new']")
        page.wait_for_timeout(250)
        ni_types = page.eval_on_selector_all("#ni-type option", "els => els.map(e => e.textContent)")
        check(ni_types[:4] == ["찬양", "기도", "봉독", "봉헌"], "교회 모드 항목 종류: 찬양·기도·봉독… (%s)" % ni_types)
        page.fill("#ni-title", "봉헌 기도")
        page.click("[data-act='item-new-save']")
        page.wait_for_timeout(300)
        check("순서 (5)" in page.inner_text("#view"), "＋ 항목 추가 → 순서 5")

        # 순서 올리기
        first_titles = page.eval_on_selector_all(".itm .i-t", "els => els.map(e => e.textContent.trim())")
        page.locator(".itm").nth(1).locator("[data-act='item-up']").click()
        page.wait_for_timeout(250)
        second_titles = page.eval_on_selector_all(".itm .i-t", "els => els.map(e => e.textContent.trim())")
        check(second_titles[0] == first_titles[1], "순서 ↑ 위로 이동")

        # 스크린샷 03 — 콘티 상세 라이트
        page.evaluate("window.scrollTo(0,0)")
        shot(page, "v200-03-conti-detail-light.png")

        # ══════════════ E. 카톡으로 알리기 ══════════════
        page.click("[data-act='kakao']")
        page.wait_for_timeout(300)
        ks = page.inner_text("#sheet")
        check("카톡으로 알리기" in ks and "콘티 문구 복사" in ks and "악보 이미지 저장" in ks, "카톡으로 알리기 시트 구성")
        thumbs = page.locator("#sheet .ks-th").count()
        check(thumbs == 2, "카톡 시트 악보 썸네일 2장")
        share_btn = page.locator("[data-act='kakao-share']")
        check("문구 + 악보 2장 같이 공유" in share_btn.inner_text(), "버튼: 문구 + 악보 2장 같이 공유")
        # 네이티브 브리지 모의 — Capacitor 주입
        page.evaluate("""() => { window.__wbShare = null; window.Capacitor = { Plugins: { WorshipBridge: { shareFiles: function(o){ window.__wbShare = o; return Promise.resolve({ shared: true, count: (o.files||[]).length }); }, shareText: function(o){ window.__wbShareText = o; return Promise.resolve({}); } } } }; }""")
        share_btn.click()
        page.wait_for_timeout(300)
        wb = page.evaluate("window.__wbShare")
        check(wb and wb["text"].startswith("[콘티 다이어리]") and "인도: 김목사" in wb["text"], "Android 브리지 shareFiles 호출 — 문구 포함")
        check(wb and len(wb["files"]) == 2 and wb["files"][0]["name"].startswith("01_") and wb["files"][1]["name"].startswith("02_") and wb["files"][0]["dataUrl"].startswith("data:image/jpeg"), "Android 브리지 shareFiles — 01_/02_ JPG 2장 dataUrl")
        shot(page, "v200-05-kakao-share-light.png")
        # 웹 폴백 (navigator.share files)
        page.evaluate("() => { delete window.Capacitor; window.__shareCalls = []; }")
        share_btn.click()
        page.wait_for_timeout(300)
        calls = page.evaluate("window.__shareCalls")
        check(calls and len(calls) == 1 and len(calls[0]["files"]) == 2 and calls[0]["text"].startswith("[콘티 다이어리]"), "웹 폴백 navigator.share({files 2장, text})")
        # 문구 복사
        page.click("[data-act='kakao-copy']")
        page.wait_for_timeout(200)
        clip = page.evaluate("window.__clip")
        check(clip and "[콘티 다이어리]" in clip and "송년 감사예배 (수정)" in clip, "콘티 문구 복사")
        page.click("[data-act='sheet-close']")
        page.wait_for_timeout(250)

        # ══════════════ F. 뷰어 · 페달 v2.1 ══════════════
        page.click("#tabbar [data-tab='home']")
        page.wait_for_timeout(250)
        page.evaluate("() => { window.__wakeCalls = []; window.__wakeReleased = 0; }")
        page.click("button.hero")
        page.wait_for_timeout(500)
        check(page.is_visible("#sheetViewer"), "홈 악보 보기 → 전체화면 뷰어")
        check(svnum(page.inner_text("#svCount")) == "1/2", "뷰어 범위: 이 콘티 악보만 (1 / 2) — %s" % page.inner_text("#svCount"))
        check(page.evaluate("window.__wakeCalls.length") >= 1, "뷰어 열면 화면 켜짐 유지(Wake Lock) 요청")
        check(page.is_visible("#svImg") and page.eval_on_selector("#svImg", "e => e.naturalWidth > 0"), "뷰어 악보 이미지 표시")

        def sv_idx():
            return page.inner_text("#svCount").replace(" ", "")

        page.wait_for_timeout(280); page.keyboard.press("ArrowRight"); page.wait_for_timeout(150)
        check(sv_idx() == "2/2", "페달/키보드 ArrowRight → 다음 (2/2) %s" % sv_idx())
        page.wait_for_timeout(280); page.keyboard.press("PageDown"); page.wait_for_timeout(150)
        check("마지막 곡" in page.inner_text("#toast") and sv_idx() == "2/2", "PageDown → 마지막 곡 안내")
        page.wait_for_timeout(280); page.keyboard.press("PageUp"); page.wait_for_timeout(150)
        check(sv_idx() == "1/2", "PageUp → 이전 (1/2)")
        page.wait_for_timeout(280); page.keyboard.press(" "); page.wait_for_timeout(150)
        check(sv_idx() == "2/2", "Space → 다음 (2/2)")
        page.wait_for_timeout(280); page.keyboard.press("Enter"); page.wait_for_timeout(150)
        check("마지막 곡" in page.inner_text("#toast"), "Enter → 다음(마지막 안내)")
        page.wait_for_timeout(280); page.keyboard.press("ArrowLeft"); page.wait_for_timeout(150)
        check(sv_idx() == "1/2", "ArrowLeft → 이전 (1/2)")

        # 더블탭 확대
        box = page.locator("#svStage").bounding_box()
        cx, cy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
        page.mouse.click(cx, cy); page.wait_for_timeout(80); page.mouse.click(cx, cy)
        page.wait_for_timeout(350)
        z = page.inner_text("#svZoomVal")
        check(z != "100%", "더블탭 → 확대 (%s)" % z)
        page.mouse.click(cx, cy); page.wait_for_timeout(80); page.mouse.click(cx, cy); page.wait_for_timeout(350)
        check(page.inner_text("#svZoomVal") == "100%", "더블탭 다시 → 기본 크기")

        # Android 뒤로가기 → 뷰어만 닫힘
        page.go_back()
        page.wait_for_timeout(500)
        check(page.locator("#sheetViewer").is_hidden() and page.locator("#view").is_visible(), "Android 뒤로가기 → 뷰어만 닫히고 홈 유지")
        check(page.evaluate("window.__wakeReleased") >= 1, "뷰어 닫으면 Wake Lock 해제")
        check(page.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 0, "뷰어 닫은 뒤 가로 넘침 없음")

        # 페달 옵션(설정): 좌↔우 반전 · 볼륨 버튼 · 마지막 입력 배지
        page.click("#settingsBtn")
        page.wait_for_timeout(300)
        stxt = page.inner_text("#sheet")
        check("블루투스 페달" in stxt and "Guitar · Bass · Piano" in stxt, "설정에 블루투스 페달(Guitar·Bass·Piano) 카드")
        check(page.is_visible("#pedalLastSettings") and ("마지막 입력" in page.inner_text("#pedalLastSettings") or "감지됨" in page.inner_text("#pedalLastSettings")), "설정에 마지막 입력 배지")
        page.click("[data-act='pedal-swap']")
        page.wait_for_timeout(300)
        check("좌↔우 반전: 켬" in page.inner_text("#sheet"), "좌↔우 반전 켬")
        page.click("[data-act='pedal-volkeys']")
        page.wait_for_timeout(300)
        check("볼륨 버튼: 켬" in page.inner_text("#sheet"), "볼륨 버튼 모드 켬")
        page.click("[data-act='sheet-close']")
        page.wait_for_timeout(250)
        page.click("button.hero")
        page.wait_for_timeout(400)
        check(page.evaluate("window.__pedalNative === true"), "볼륨 버튼 모드 + 뷰어 → 네이티브에 볼륨 키 페달 활성 전달")
        check(sv_idx() == "1/2", "뷰어 다시 열면 1/2")
        # 좌우 반전 상태에서 ArrowRight → 이전(처음이라 그대로)
        page.wait_for_timeout(280); page.keyboard.press("ArrowRight"); page.wait_for_timeout(180)
        check(sv_idx() == "1/2", "좌↔우 반전 켬: ArrowRight → 이전 시도(처음 그대로)")
        page.wait_for_timeout(280); page.keyboard.press("ArrowLeft"); page.wait_for_timeout(180)
        check(sv_idx() == "2/2", "좌↔우 반전 켬: ArrowLeft → 다음 (2/2)")
        # 볼륨 키 브리지 호출 (마지막 곡에서 다음 → 안내 + 배지 기록)
        page.wait_for_timeout(280)
        page.evaluate("() => window.__pedalKey('next','volume')")
        page.wait_for_timeout(200)
        check(sv_idx() == "1/2", "볼륨 키(__pedalKey next) + 반전 켬 → 이전 (1/2)")
        # 뷰어 닫기 버튼
        page.click("#sheetViewer [data-sv='close']")
        page.wait_for_timeout(400)
        check(page.locator("#sheetViewer").is_hidden(), "뷰어 ✕ 버튼으로 닫힘")
        check(page.evaluate("window.__pedalNative === false"), "뷰어 닫으면 볼륨 키 페달 비활성")
        # 설정에서 마지막 입력 배지 확인
        page.click("#settingsBtn")
        page.wait_for_timeout(300)
        last_txt = page.inner_text("#pedalLastSettings")
        check("볼륨 키" in last_txt and "이전 악보" in last_txt, "설정 마지막 입력 배지: %s" % last_txt)
        # 반전·볼륨 꺼서 기본 복귀
        page.click("[data-act='pedal-swap']"); page.wait_for_timeout(250)
        page.click("[data-act='pedal-volkeys']"); page.wait_for_timeout(250)
        page.click("[data-act='sheet-close']"); page.wait_for_timeout(200)

        # ══════════════ G. 교회 ↔ 일반 밴드 모드 ══════════════
        page.click("#settingsBtn")
        page.wait_for_timeout(250)
        seg = page.eval_on_selector_all("#modeSeg button", "els => els.map(e => e.textContent + (e.classList.contains('on')?'*':''))")
        check(seg == ["교회*", "일반 밴드"], "설정 사용 모드 세그먼트 · 기본 교회 (%s)" % seg)
        page.click("#modeSeg button[data-m='band']")
        page.wait_for_timeout(300)
        stxt = page.inner_text("#sheet")
        check("리더 · 합주·공연·버스킹" in stxt, "일반 밴드 모드 안내 문구 전환")
        page.click("[data-act='sheet-close']")
        page.wait_for_timeout(250)
        page.click("#tabbar [data-tab='conti']")
        page.wait_for_timeout(250)
        page.click("[data-act='service-new']")
        page.wait_for_timeout(300)
        nsh = page.inner_text("#sheet")
        check("구분" in nsh and "리더 (선택)" in nsh, "밴드 모드 새 콘티 폼: 구분 · 리더")
        bk = page.eval_on_selector_all("#sv-kind option", "els => els.map(e => e.textContent)")
        check("합주" in bk and "공연" in bk and "버스킹" in bk, "밴드 모드 구분: 합주·공연·버스킹 (%s)" % bk)
        page.fill("#sv-date", "2026-12-26")
        page.fill("#sv-time", "19:00")
        page.select_option("#sv-kind", label="합주")
        page.fill("#sv-title", "겨울 정기 공연")
        page.fill("#sv-leader", "민수")
        page.click("[data-act='service-new-save']")
        page.wait_for_timeout(350)
        bdet = page.inner_text("#view")
        check("리더 민수" in bdet and "곡 0개" in bdet, "밴드 모드 콘티 상세: 리더 민수 · 곡 0개")
        # 밴드 모드 항목 종류
        page.click("[data-act='item-new']")
        page.wait_for_timeout(250)
        bt = page.eval_on_selector_all("#ni-type option", "els => els.map(e => e.textContent)")
        check(bt[:3] == ["곡", "멘트", "휴식"] and "튜닝" in bt and "공지" in bt, "밴드 모드 항목 종류: 곡·멘트·휴식·튜닝·공지 (%s)" % bt)
        page.click("[data-act='sheet-close']")
        page.wait_for_timeout(200)
        # 밴드 모드에서 기존 교회 데이터 무손실
        intact = page.evaluate("() => { var s = JSON.parse(localStorage.getItem('wt.services')); return s.length === 4 && s.some(x => x.kind === '주일 2부') && s.find(x=>x.id==='svc1').items.length >= 4; }")
        check(intact, "모드 전환에도 기존 콘티·순서 데이터 유지")
        # 밴드 모드 홈 화면 + 다크 → 스크린샷 02
        page.click("#themeBtn")  # light -> dark
        page.wait_for_timeout(200)
        page.click("#tabbar [data-tab='home']")
        page.wait_for_timeout(350)
        page.click(".hh-arr[data-d='1']")
        page.wait_for_timeout(250)
        bh = page.inner_text("#view")
        check("리더 민수" in bh and "곡 0개" in bh, "밴드 모드 홈 카드: 인도→리더 · 찬양→곡 개수 문구")
        page.click(".hh-arr[data-d='-1']")
        page.wait_for_timeout(250)
        hometxt = page.inner_text("#view")
        check("리더 김목사" in hometxt and "곡 2개" in hometxt, "밴드 모드 홈 카드(오늘 콘티): 리더 김목사 · 곡 2개")
        check(page.evaluate("document.documentElement.getAttribute('data-theme')") == "dark", "다크 모드 상태")
        bg = page.evaluate("getComputedStyle(document.body).backgroundColor")
        check(bg in ("rgb(12, 12, 21)", "rgba(0, 0, 0, 0)"), "다크 모드 배경색 (%s)" % bg)
        check(page.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 0, "다크 모드 가로 넘침 없음")
        shot(page, "v200-02-home-band-dark.png")

        # 밴드 모드 공유 문구 헤더
        btxt = page.evaluate("() => { var s = JSON.parse(localStorage.getItem('wt.services')).find(x=>x.id==='svc1'); return window.WT.serviceText(s); }")
        check("리더: 김목사" in btxt and "[콘티 다이어리]" in btxt, "밴드 모드 공유 문구 헤더: 리더: / [콘티 다이어리]")

        # 교회 모드로 복귀
        page.click("#settingsBtn")
        page.wait_for_timeout(250)
        page.click("#modeSeg button[data-m='church']")
        page.wait_for_timeout(250)
        page.click("[data-act='sheet-close']")
        page.wait_for_timeout(200)
        page.click("#themeBtn")  # dark -> light
        page.wait_for_timeout(200)
        page.click("#tabbar [data-tab='home']")
        page.wait_for_timeout(250)
        ht2 = page.inner_text("#view")
        check("인도 " in ht2 and "찬양 " in ht2, "교회 모드 복귀 → 인도·찬양 문구 복원")

        # ══════════════ H. 새로고침 후 데이터 유지 ══════════════
        page.reload(wait_until="load")
        page.wait_for_timeout(800)
        check("콘티" in page.inner_text("#tabbar") and "송년 감사예배 (수정)" in page.inner_text("#view"), "새로고침 후 콘티·악보 데이터 유지")
        check(page.evaluate("() => Object.keys(window.WT.sheets()).length") >= 3, "새로고침 후 IndexedDB 악보 복원")

        errs = list(cons["errors"])
        check(len(errs) == 0, "메인 흐름 콘솔 에러 0 (%s)" % (errs[:3] if errs else "없음"))
        other_w = [w for w in cons["warnings"] if "willReadFrequently" not in w]
        check(len(other_w) == 0, "메인 흐름 콘솔 경고 0 (Canvas2D 성능 힌트 제외) (%s)" % (other_w[:3] if other_w else "없음"))
        print("INFO  Canvas2D 힌트 경고 %d건 (OCR 캔버스 getImageData — 오류 아님)" % (len(cons["warnings"]) - len(other_w)))
        check(page.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 0, "메인 흐름 가로 넘침 0")
        ctx.close()

        # ══════════════ I. 팀 동기화 (모의 Firestore) ══════════════
        ctx2 = new_ctx()
        page2 = ctx2.new_page()
        cons2 = console_watch(page2)
        page2.goto(URL, wait_until="load")
        page2.wait_for_timeout(400)
        seed_local(page2, seeds)
        page2.reload(wait_until="load")
        page2.wait_for_timeout(800)

        page2.click("#settingsBtn")
        page2.wait_for_timeout(300)
        check("팀 연결" in page2.inner_text("#sheet") and "새 팀 만들기" in page2.inner_text("#sheet") and "초대코드로 합류" in page2.inner_text("#sheet"), "설정 팀 연결 카드: 새 팀 만들기 · 초대코드로 합류")
        page2.click("[data-act='team-create-open']")
        page2.wait_for_timeout(250)
        check("새 팀 만들기" in page2.inner_text("#sheet"), "새 팀 만들기 시트")
        page2.fill("#tf-name", "테스트 찬양팀")
        page2.fill("#tf-nick", "윤재")
        page2.click("[data-act='team-create-submit']")
        wait_until(page2, "() => !!JSON.parse(localStorage.getItem('wt.team')||'null')", 5000)
        page2.wait_for_timeout(400)
        team_obj = page2.evaluate("JSON.parse(localStorage.getItem('wt.team'))")
        check(team_obj and team_obj["role"] == "owner" and re.match(r"^[A-Z0-9]{6}$", team_obj["code"] or ""), "팀 생성 → 6자리 초대코드 (%s)" % (team_obj or {}).get("code"))
        tcsh = page2.inner_text("#sheet")
        check(team_obj and team_obj["code"] in tcsh and "팀이 만들어졌어요" in tcsh, "팀 초대코드 시트 표시")
        calls = page2.evaluate("window.__mockCloud.calls")
        check(any(c.startswith("createTeam:") for c in calls) and any(c.startswith("putDoc:services:svc1") for c in calls) and any(c.startswith("putDoc:songs:song1") for c in calls), "팀 생성 시 콘티·곡을 팀에 올림")
        check(any(c.startswith("putDoc:scoreSheets:song1") for c in calls), "팀 생성 시 악보 이미지(scoreSheets)도 팀에 올림")
        wait_until(page2, "() => window.WT.teamRuntime.noticesBlocked === true", 3000)
        check(page2.evaluate("window.WT.teamRuntime.noticesBlocked === true"), "notices 규칙 미배포(권한 거부) → 조용히 로컬 폴백 표시")
        page2.click("[data-act='team-settings-back']")
        page2.wait_for_timeout(300)
        stext = page2.inner_text("#sheet")
        check("공지는 지금 이 기기에만 저장돼요" in stext and team_obj["code"] in stext, "설정 팀 카드에 공지 로컬 안내 + 초대코드")
        mrows = page2.locator(".member-row").count()
        check(mrows >= 1 and "리더" in page2.inner_text(".member-row"), "팀원 목록(리더 표시)")
        # 공지 올려도 403 크래시 없음
        page2.click("[data-act='sheet-close']")
        page2.wait_for_timeout(200)
        page2.click("#tabbar [data-tab='notices']")
        page2.wait_for_timeout(200)
        page2.click("[data-act='notice-new']")
        page2.wait_for_timeout(200)
        page2.fill("#nfTitle", "팀 공지 테스트")
        page2.fill("#nfBody", "권한 거부여도 로컬에 저장돼요")
        page2.click("[data-act='notice-save']")
        page2.wait_for_timeout(500)
        check("팀 공지 테스트" in page2.inner_text("#view"), "notices 403 이어도 공지는 기기에 저장")
        check(page2.evaluate("JSON.parse(localStorage.getItem('wt.services')).length") == 3, "공지 저장 중 콘티 데이터 유지")

        # 원격 콘티 추가 → 병합 + 알림
        tid = team_obj["teamId"]
        page2.evaluate("""([tid]) => {
            window.__mockCloud.pushRemote(tid, 'services', 'svcR', { id:'svcR', date:'2027-01-03', time:'11:00', kind:'주일 2부', title:'신년 첫 주일', leader:'박목사', notes:'', items:[], createdBy:'other_uid', createdByName:'수빈', updatedBy:'other_uid', updatedByName:'수빈', createdAt: 1766600000000, updatedAt: 1766600000000 });
        }""", [tid])
        page2.wait_for_timeout(500)
        merged = page2.evaluate("JSON.parse(localStorage.getItem('wt.services')).some(s => s.id === 'svcR' && s.title === '신년 첫 주일')")
        check(merged, "원격 콘티 실시간 병합(services)")
        nf0 = page2.evaluate("JSON.parse(localStorage.getItem('wt.notifs'))[0].text")
        check("수빈님" in nf0 and "새 콘티" in nf0, "다른 팀원 새 콘티 → 알림 (%s)" % nf0)

        # 원격 악보 수정(v2) → 병합
        du_new = img_data_url(img3, 60000)
        page2.evaluate("""([tid, du]) => {
            window.__mockCloud.pushRemote(tid, 'scoreSheets', 'song1', { songId:'song1', title:'주님의 은혜', dataUrl: du, mime:'image/jpeg', width:400, height:540, version:2, updatedBy:'other_uid', updatedByName:'수빈', updatedAt: 1766600005000, createdBy:'testuid1', createdByName:'윤재', createdAt: 1766500000000 });
        }""", [tid, du_new])
        page2.wait_for_timeout(500)
        v = page2.evaluate("() => { var sh = JSON.parse(localStorage.getItem('wt.sheetsMeta')); return sh.song1 ? sh.song1.version : -1; }")
        check(v == 2, "원격 악보 수정본(v2) 실시간 병합 → 버전 %s" % v)

        # 원격 알림 문서 → 알림 목록
        page2.evaluate("""([tid]) => {
            window.__mockCloud.pushRemote(tid, 'notifications', 'ntR1', { id:'ntR1', kind:'sheet', songId:'song1', songTitle:'주님의 은혜', version:2, actorUid:'other_uid', actorName:'수빈', createdAt: 1766600007000 });
        }""", [tid])
        page2.wait_for_timeout(400)
        nfa = page2.evaluate("JSON.parse(localStorage.getItem('wt.notifs')).map(n => n.text)")
        check(any("🔔 [수빈님]" in t and "악보가 수정됐어요" in t and "v2" in t for t in nfa), "원격 악보 수정 알림(notifications) → 알림 기록")
        check(page2.evaluate("window.__mockCloud.calls.some(c => c.startsWith('putDoc:services:svc1'))"), "로컬 수정 시 services putDoc 기록")

        # 내 표시 이름 바꾸기
        page2.click("#settingsBtn")
        page2.wait_for_timeout(300)
        page2.click("[data-act='team-nickname']")
        page2.wait_for_timeout(200)
        page2.fill("#tf-nick", "윤재집사")
        page2.click("[data-act='team-nick-save']")
        page2.wait_for_timeout(400)
        check(page2.evaluate("JSON.parse(localStorage.getItem('wt.team')).displayName") == "윤재집사", "팀 닉네임 변경")
        check("윤재집사" in page2.inner_text("#sheet"), "설정에 변경된 내 이름 표시")

        # 리더: 팀 해산하기 (연결 해제)
        check(page2.locator("[data-act='team-disband']").count() == 1, "리더 설정에 팀 해산하기 버튼")
        page2.click("[data-act='team-disband']")
        page2.wait_for_timeout(200)
        page2.click("#cfYes")
        page2.wait_for_timeout(400)
        check(page2.evaluate("localStorage.getItem('wt.team') === null"), "팀 해산하기 → 팀 연결 해제")
        check(page2.evaluate("window.__mockCloud.calls.includes('disbandTeam')"), "disbandTeam 호출")
        check("새 팀 만들기" in page2.inner_text("#sheet"), "해산하면 팀 연결 카드 초기 상태")
        page2.click("[data-act='sheet-close']")
        page2.wait_for_timeout(200)
        errs2 = list(cons2["errors"])
        check(len(errs2) == 0, "팀 동기화 흐름 콘솔 에러 0 (%s)" % (errs2[:3] if errs2 else "없음"))
        ctx2.close()

        # ══════════════ J. 초대코드로 합류 (다른 기기 시나리오) ══════════════
        ctx3 = new_ctx()
        page3 = ctx3.new_page()
        cons3 = console_watch(page3)
        page3.goto(URL, wait_until="load")
        page3.wait_for_timeout(400)
        seed_local(page3, {"settings": {"theme": "light", "mode": "church"}, "songs": [], "services": [], "notices": [], "notifs": [], "sheetsMeta": {}})
        page3.reload(wait_until="load")
        page3.wait_for_timeout(800)
        # 기존 팀을 모의 클라우드에 준비 (reload 뒤에 — init script 로 초기화되므로)
        page3.evaluate("""() => {
            var M = window.__mockCloud;
            M.teams['team_abc234'] = { teamId:'team_abc234', name:'베들레헴 찬양팀', code:'ABC234', ownerUid:'owner_uid' };
            M.codes['ABC234'] = { teamId:'team_abc234', name:'베들레헴 찬양팀' };
            M.members['team_abc234'] = [{ uid:'owner_uid', name:'리더', role:'owner', joinedAt: 100 }];
            ['services','songs','notices','scoreSheets','notifications'].forEach(function(c){ M.docs['team_abc234/' + c] = {}; });
            M.docs['team_abc234/services']['svcF'] = { id:'svcF', date:'2027-01-10', time:'11:00', kind:'주일 2부', title:'팀에서 온 콘티', leader:'리더', notes:'', items:[], createdBy:'owner_uid', createdByName:'리더', updatedBy:'owner_uid', updatedByName:'리더', createdAt: 1766600000000, updatedAt: 1766600000000 };
        }""")
        page3.click("#settingsBtn")
        page3.wait_for_timeout(300)
        page3.click("[data-act='team-join-open']")
        page3.wait_for_timeout(250)
        check("초대코드로 합류" in page3.inner_text("#sheet") and page3.locator("#tf-code").count() == 1, "초대코드 합류 시트")
        page3.fill("#tf-code", "abc234")
        page3.fill("#tf-nick", "수빈")
        page3.uncheck("#tf-upload") if page3.locator("#tf-upload").count() else None
        page3.click("[data-act='team-join-submit']")
        wait_until(page3, "() => { var t = JSON.parse(localStorage.getItem('wt.team')||'null'); return t && t.teamId === 'team_abc234'; }", 6000)
        page3.wait_for_timeout(600)
        t3 = page3.evaluate("JSON.parse(localStorage.getItem('wt.team'))")
        check(t3 and t3["role"] == "member" and t3["code"] == "ABC234" and t3["name"] == "베들레헴 찬양팀", "초대코드 합류 → member · 팀 이름/코드")
        got_remote = wait_until(page3, "() => JSON.parse(localStorage.getItem('wt.services')||'[]').some(s => s.id === 'svcF')", 4000)
        check(got_remote, "합류 직후 팀 콘티(svcF) 내려받음")
        if page3.locator("#sheetBack").is_visible():
            page3.click("[data-act='sheet-close']")
            page3.wait_for_timeout(200)
        page3.click("#tabbar [data-tab='conti']")
        page3.wait_for_timeout(300)
        check("팀에서 온 콘티" in page3.inner_text("#view"), "합류 기기 콘티 목록에 팀 콘티 표시")
        errs3 = list(cons3["errors"])
        check(len(errs3) == 0, "합류 흐름 콘솔 에러 0 (%s)" % (errs3[:3] if errs3 else "없음"))
        ctx3.close()

        browser.close()
    srv.shutdown()

    fails = [m for ok, m in RESULTS if not ok]
    print("\n==== RESULT: %d/%d PASS, %d FAIL ====" % (len(RESULTS) - len(fails), len(RESULTS), len(fails)))
    for f in fails:
        print("  FAIL:", f)
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
