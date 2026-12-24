#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""콘티 다이어리 v2.0.1 — 클로드 교차검수 C1~C5 + 추가 버그 회귀 검증 (Playwright 390×844).

실행:
  LD_LIBRARY_PATH=/workspace/work/syslibs/usr/lib/x86_64-linux-gnu \
    python3 apps/worship-team-kit/tools/test-conti-diary-v201.py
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
DOCS = os.path.join(WS, "documents", "app-upgrades", "conti-diary-v2.0.1")
SHOTS = os.path.join(DOCS, "screenshots")
EVID = os.path.join(DOCS, "evidence")
TMP = os.path.join(WS, "work", "conti-v201", "sheets")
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


def shot(page, name):
    try:
        page.evaluate("() => { var t = document.querySelector('#toast'); if (t) t.classList.remove('on'); }")
    except Exception:
        pass
    page.wait_for_timeout(200)
    path = os.path.join(SHOTS, name)
    page.screenshot(path=path)
    return path


MOCK_DATE = r"""
(function(){
  var _Date = Date;
  var FIXED = new _Date('2026-12-25T09:40:00+09:00').getTime();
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
  var M = window.__mockCloud = { teams:{}, members:{}, docs:{}, codes:{}, listeners:[], teamListeners:[], uid:'testuid1', calls:[], noticesDenied:false,
    failPut:{}, holdPut:{}, held:[], lastPut:{}, failDelete:{} };
  function clone(x){ return JSON.parse(JSON.stringify(x)); }
  function emitDoc(tid, col, changes, isInitial){ M.listeners.forEach(function(L){ if(L.teamId===tid && L.col===col){ try{ L.cb(changes, isInitial); }catch(e){} } }); }
  function emitTeam(tid, doc){ M.teamListeners.forEach(function(L){ if(L.teamId===tid){ try{ L.cb(doc ? clone(doc) : null); }catch(e){} } }); }
  M.pushRemote = function(tid, col, id, data, type){
    var kk = tid + '/' + col; var store = M.docs[kk] = M.docs[kk] || {};
    if (type === 'removed') delete store[id]; else store[id] = clone(data);
    emitDoc(tid, col, [{ type: type || 'added', id: id, data: data }], false);
  };
  M.pushTeam = function(tid, patch){ if(!M.teams[tid])return; Object.assign(M.teams[tid], patch); emitTeam(tid, M.teams[tid]); };
  M.getDocs = function(tid, col){ return M.docs[tid + '/' + col] || {}; };
  M.releaseHeld = function(){ var h = M.held.splice(0); h.forEach(function(r){ r(); }); };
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
    getTeam: function(tid){ M.calls.push('getTeam:' + tid); var t = M.teams[tid]; return Promise.resolve(t ? clone(t) : null); },
    subscribeTeam: function(tid, cb){
      var L = { teamId: tid, cb: cb }; M.teamListeners.push(L);
      setTimeout(function(){ if (M.teams[tid]) cb(clone(M.teams[tid])); else cb(null); }, 5);
      return function(){ M.teamListeners = M.teamListeners.filter(function(x){ return x !== L; }); };
    },
    subscribeMembers: function(tid, cb){ setTimeout(function(){ cb((M.members[tid] || []).map(function(x){ return Object.assign({}, x); })); }, 8); return function(){}; },
    subscribeCollection: function(tid, col, cb, onErr){
      var L = { teamId: tid, col: col, cb: cb, onErr: onErr };
      M.listeners.push(L);
      setTimeout(function(){
        if (col === 'notices' && M.noticesDenied){ if (onErr){ try { onErr(new Error('permission-denied')); } catch(e){} } return; }
        var docs = M.docs[tid + '/' + col] || {};
        var ch = Object.keys(docs).map(function(id){ return { type: 'added', id: id, data: clone(docs[id]) }; });
        try { cb(ch, true); } catch(e){}
      }, 10);
      return function(){ M.listeners = M.listeners.filter(function(x){ return x !== L; }); };
    },
    getDoc: function(tid, col, id){ M.calls.push('getDoc:' + col + ':' + id); var store = M.docs[tid + '/' + col] || {}; return Promise.resolve(store[id] ? clone(store[id]) : null); },
    putDoc: function(tid, col, id, data){
      M.calls.push('putDoc:' + col + ':' + id);
      M.lastPut[col + '/' + id] = clone(data);
      if ((M.failPut[col] || 0) > 0){ M.failPut[col]--; return Promise.reject(new Error('mock-fail')); }
      var kk = tid + '/' + col; var store = M.docs[kk] = M.docs[kk] || {};
      store[id] = clone(data);
      if (M.holdPut[col]){ return new Promise(function(res){ M.held.push(function(){ res(); }); }); }
      return Promise.resolve();
    },
    deleteDoc: function(tid, col, id){
      M.calls.push('deleteDoc:' + col + ':' + id);
      if ((M.failDelete[col] || 0) > 0){ M.failDelete[col]--; return Promise.reject(new Error('mock-fail')); }
      var store = M.docs[tid + '/' + col] || {}; delete store[id]; return Promise.resolve();
    },
    updateMemberName: function(tid, uid, name){ M.calls.push('updateMemberName:' + name); (M.members[tid] || []).forEach(function(m){ if (m.uid === uid) m.name = name; }); return Promise.resolve(); },
    reissueCode: function(tid, oldC, newC){ M.calls.push('reissueCode:' + newC); if (M.teams[tid]) M.teams[tid].code = newC; return Promise.resolve(); },
    leaveTeam: function(tid, uid){ M.calls.push('leaveTeam'); return Promise.resolve(); },
    removeMember: function(tid, uid){ M.calls.push('removeMember:' + uid); M.members[tid] = (M.members[tid] || []).filter(function(m){ return m.uid !== uid; }); return Promise.resolve(); },
    setTeamClosing: function(tid){ M.calls.push('setTeamClosing'); if (M.teams[tid]){ M.teams[tid].closing = true; emitTeam(tid, M.teams[tid]); } return Promise.resolve(); },
    disbandTeam: function(tid, code){
      M.calls.push('disbandTeam');
      if (!(M.teams[tid] && M.teams[tid].closing)) M.calls.push('disbandWithoutClosing');
      delete M.teams[tid]; emitTeam(tid, null); return Promise.resolve();
    }
  };
})();
"""


def make_test_image(path, w=760, h=1040, title="주님의 은혜", sub="Key: G   BPM: 72   4/4", color=(250, 250, 250)):
    im = Image.new("RGB", (w, h), color)
    d = ImageDraw.Draw(im)
    try:
        f_big = ImageFont.truetype("/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf", 54)
        f_small = ImageFont.truetype("/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf", 26)
    except Exception:
        f_big = f_small = ImageFont.load_default()
    d.text((w // 2 - 120, 70), title, fill=(20, 20, 30), font=f_big)
    d.text((w // 2 - 170, 150), sub, fill=(60, 60, 80), font=f_small)
    y = 250
    for staff in range(6):
        for i in range(5):
            d.line([(50, y + i * 12), (w - 50, y + i * 12)], fill=(90, 90, 100), width=1)
        y += 120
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
            {"id": "song1", "title": "주님의 은혜", "artist": "", "origKey": "G", "perfKey": "G", "bpm": 72, "meter": "4/4", "chords": "", "memo": "", "link": ""},
            {"id": "song2", "title": "빛으로 비추시네", "artist": "", "origKey": "A", "perfKey": "A", "bpm": 84, "meter": "4/4", "chords": "", "memo": "", "link": ""},
        ],
        "services": [
            {"id": "svc1", "date": "2026-12-27", "time": "11:00", "kind": "주일 2부", "title": "송년 감사예배", "leader": "김목사", "notes": "",
             "items": [
                 {"id": "it1", "type": "찬양", "songId": "song1", "title": "주님의 은혜", "key": "Bb", "bpm": 72, "minutes": 5, "note": ""},
                 {"id": "it2", "type": "찬양", "songId": "song2", "title": "빛으로 비추시네", "key": "Ebm", "bpm": 84, "minutes": 5, "note": ""},
                 {"id": "it3", "type": "특송", "songId": "", "title": "특송 하나", "key": "Bb", "bpm": 0, "minutes": 3, "note": ""},
                 {"id": "it4", "type": "특송", "songId": "", "title": "특송 둘", "key": "Ebm", "bpm": 0, "minutes": 3, "note": ""},
             ]},
            {"id": "svcD", "date": "2027-01-03", "time": "11:00", "kind": "주일 2부", "title": "삭제할 콘티", "leader": "", "notes": "", "items": []},
        ],
        "sheetsMeta": {
            "song1": {"songId": "song1", "title": "주님의 은혜", "dataUrl": du1, "at": 1766500000000},
            "song2": {"songId": "song2", "title": "빛으로 비추시네", "dataUrl": du2, "at": 1766500100000},
        },
        "notices": [
            {"id": "nc1", "title": "12월 넷째 주 공지", "body": "수요 예배 시간이 19:30으로 변경되었어요.", "author": "관리자", "pinned": True,
             "createdAt": "2026-12-23T00:00:00.000Z", "updatedAt": "2026-12-23T00:00:00.000Z"},
        ],
        "notifs": [],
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
    check("VERSION='2.0.1'" in html, "정적 · VERSION 2.0.1")
    check("<title>콘티 다이어리</title>" in html, "정적 · 앱 제목 '콘티 다이어리'")
    for w in ["하얀포도", "Hayanpodo", "관리집사", "성도용"]:
        check(w not in html, "정적 · 금지 문자열 없음: " + w)
    for w in ["메트로놈", "metronome", "로스터", "roster", "더 보기", "반음", "조옮김", "transpose", "리허설"]:
        check(w not in html, "정적 · 뺀 기능 흔적 없음: " + w)
    man = json.load(open(os.path.join(APP_DIR, "manifest.json"), encoding="utf-8"))
    check(man.get("name") == "콘티 다이어리", "정적 · manifest 이름 콘티 다이어리")
    sw = open(os.path.join(APP_DIR, "sw.js"), encoding="utf-8").read()
    check("conti-diary-v2.0.1" in sw, "정적 · 서비스워커 캐시 v2.0.1")
    build = open(os.path.join(ROOT, "scripts", "build-worship-apk.sh"), encoding="utf-8").read()
    check('VERSION_NAME="2.0.1"' in build and 'VERSION_CODE="7"' in build and 'APP_NAME="콘티 다이어리"' in build, "정적 · Gradle versionName 2.0.1 / versionCode 7 / 앱 이름")
    pkg = json.load(open(os.path.join(KIT, "package.json"), encoding="utf-8"))
    check(pkg.get("version") == "2.0.1", "정적 · package.json version 2.0.1")
    # C5 static
    check("SAFE_IMG_RE=/^data:image\\/(jpeg|png|webp);base64,[A-Za-z0-9+/=]+$/" in html, "정적 · C5 dataUrl 허용 정규식(따옴표 불가)")
    check("src=\"'+rec.dataUrl+'\"" not in html and "src=\"'+s.dataUrl+'\"" not in html and "src=\"'+u.dataUrl+'\"" not in html, "정적 · C5 img src dataUrl 직접 삽입 없음 (전부 esc+검증)")
    check("isSafeSheetUrl(rec.dataUrl)" in html and "isSafeSheetUrl(data.dataUrl)" in html, "정적 · C5 원격 악보·렌더 검증 경로")
    rules = open(os.path.join(KIT, "firebase", "firestore.rules"), encoding="utf-8").read()
    check("'closing'" in rules and "return ['app', 'v', 'name', 'ownerUid', 'code', 'createdAt', 'updatedAt', 'closing'];" in rules, "정적 · rules teamFields 에 closing 추가")
    check("request.resource.data.get('closing', false) is bool" in rules, "정적 · rules closing 타입(bool) 검증")
    check("matches('^data:image/(jpeg|png|webp);base64,[A-Za-z0-9+/=]+$')" in rules and "base64,.*')" not in rules, "정적 · rules dataUrl 정규식 강화(base64,[A-Za-z0-9+/=]+$)")
    # additional bug static
    check(".trim().toUpperCase()" not in html, "정적 · 키 입력 toUpperCase() 제거")
    check("function normKeyText" in html and "it.key=normKeyText($('#ie-key').value||'')" in html, "정적 · saveItemEdit 키는 normKeyText(Bb/Ebm 보존)")
    check("pinch.sc*(d/pinch.d)" in html and "pinch.sc*Math.max(1,d/pinch.d)" not in html, "정적 · 핀치 축소 공식 수정")
    check("navigator.serviceWorker.register('./sw.js')" in html and "location.protocol==='https:'||host==='localhost'||host==='127.0.0.1'" in html, "정적 · serviceWorker.register + https/localhost 가드")
    check("it.minutes+'분'" not in html and "minutes+'분" not in html, "정적 · serviceText 숨긴 N분 문구 제거")
    # C1~C4 static
    check("tombstones" in html and "function addTombstone" in html and "CLOUD.adapter.deleteDoc(team.teamId,col,id)" in html, "정적 · C1 tombstone 기반 삭제")
    check("/* 1) 사용자가 명시적으로 삭제한 id(tombstone)만 원격에서 지운다" in html, "정적 · C1 pushTeamDiff 목록 차이 deleteDoc 제거")
    check("clearAllTombstones();applyImport();" in html and "stopTeamSync();saveTeam(null);clearAllTombstones();applyImport();" in html, "정적 · C1 백업 가져오기 팀 연결 해제 확인")
    check("resetTeam=!!team" in html and "stopTeamSync();}catch(e){}saveTeam(null);}clearAllTombstones();" in html, "정적 · C1 초기화 시 stopTeamSync + 로컬 팀 해제")
    check("if(tdoc&&tdoc.closing===true)" in html and "function handleTeamClosedByRemote" in html, "정적 · C2 closing:true 감지 → 연결만 해제")
    check("CLOUD.adapter.setTeamClosing?CLOUD.adapter.setTeamClosing(tId):Promise.resolve()" in html, "정적 · C2 해산 전 closing 기록")
    check("window.addEventListener('online'" in html and "window.addEventListener('offline'" in html, "정적 · C3 online 재연결 리스너")
    check("if(!p||coreRecordJson(col,p)!==coreRecordJson(col,rec)){" in html and "if(!team)return false;" in html and "Math.max(now,((p&&p.updatedAt)||0)+1)" in html, "정적 · C3 오프라인 stampLocalChanges(시계 보정)")
    check("scope:'local-pending'" in html and "function uploadSheetToTeam" in html and "CLOUD.adapter.getDoc?CLOUD.adapter.getDoc(teamId,'scoreSheets',songId)" in html, "정적 · C4 local-pending + 서버 version 조회")
    check("up.done++;up.q.shift();render();upRender();" in html, "정적 · C4 upSave 로컬 먼저 저장·화면 먼저 넘김")
    check("capture=\"environment\"" in html and "id=\"upAlb\" accept=\"image/*\" multiple" in html, "정적 · 카메라 capture · 앨범 multiple 유지")
    check("data-tab=\"home\"" in html and "data-tab=\"conti\"" in html and "data-tab=\"songs\"" in html and "data-tab=\"notices\"" in html, "정적 · 하단 4탭 홈·콘티·악보함·공지")


def new_ctx(browser, MOCK_CLOUD_JS, setup_js=""):
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, timezone_id="Asia/Seoul", locale="ko-KR")
    ctx.add_init_script(MOCK_DATE)
    ctx.add_init_script(MOCK_MISC)
    ctx.add_init_script(MOCK_CLOUD_JS)
    if setup_js:
        ctx.add_init_script(setup_js)
    ctx.route("**/*", lambda route: route.continue_() if route.request.url.startswith("http://127.0.0.1") else route.abort())
    return ctx


def init_cloud_state(uid, teams, members, codes, docs):
    payload = {"uid": uid, "teams": teams, "members": members, "codes": codes, "docs": docs}
    return "(function(){var S=%s;var M=window.__mockCloud;M.uid=S.uid;M.teams=S.teams;M.members=S.members;M.codes=S.codes;Object.keys(S.docs).forEach(function(k){M.docs[k]=S.docs[k];});})();" % json.dumps(payload, ensure_ascii=False)


def main():
    static_checks()
    img1 = make_test_image(os.path.join(TMP, "sheet1.jpg"), title="주님의 은혜", sub="Key: G   BPM: 72   4/4")
    img2 = make_test_image(os.path.join(TMP, "sheet2.jpg"), title="빛으로 비추시네", sub="Key: A   BPM: 84   4/4", color=(246, 248, 252))
    img3 = make_test_image(os.path.join(TMP, "new_sheet.jpg"), title="새 노래", sub="Key: D   BPM: 90   4/4", color=(252, 250, 246))
    du1 = img_data_url(img1)
    du2 = img_data_url(img2)
    du3 = img_data_url(img3, 60000)
    seeds = base_seeds(du1, du2)

    srv, URL = start_server()
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox"])

        # ══════════════ A. 로드 · serviceWorker · 추가 버그(키·핀치·5분) ══════════════
        ctx = new_ctx(browser, MOCK_CLOUD)
        page = ctx.new_page()
        cons = console_watch(page)
        page.goto(URL, wait_until="load")
        page.wait_for_timeout(400)
        seed_local(page, seeds)
        page.reload(wait_until="load")
        page.wait_for_timeout(900)

        check(page.title() == "콘티 다이어리", "제목 콘티 다이어리")
        check(page.evaluate("window.WT.VERSION") == "2.0.1", "WT.VERSION 2.0.1")
        tabs = page.eval_on_selector_all("#tabbar .tab", "els => els.map(e => e.innerText.replace(/\\s+/g,' ').trim())")
        check(len(tabs) == 4 and all(x in " ".join(tabs) for x in ["홈", "콘티", "악보함", "공지"]), "하단 4탭: 홈·콘티·악보함·공지")
        # serviceWorker 등록 (http://127.0.0.1 은 localhost 가드 대상)
        sw_ok = False
        try:
            sw_ok = page.evaluate("""() => new Promise(res => {
                if (!('serviceWorker' in navigator)) return res(false);
                navigator.serviceWorker.getRegistrations().then(function(rs){
                    if (rs && rs.length) return res(rs.some(function(r){ return /worship-team\\/sw\\.js/.test(r.active ? r.active.scriptURL : (r.installing ? r.installing.scriptURL : (r.waiting ? r.waiting.scriptURL : ''))); }));
                    setTimeout(function(){ navigator.serviceWorker.getRegistrations().then(function(r2){ res(r2.length > 0); }, function(){ res(false); }); }, 1500);
                }, function(){ res(false); });
            })""")
        except Exception:
            sw_ok = False
        check(sw_ok, "serviceWorker.register('./sw.js') 등록됨 (http://127.0.0.1)")

        # 5분 문구 제거
        stxt = page.evaluate("() => { var s = JSON.parse(localStorage.getItem('wt.services')).find(x=>x.id==='svc1'); return window.WT.serviceText(s); }")
        check(not re.search(r"\d+\s*분", stxt), "serviceText 공유 문구에 N분 없음")
        check("주님의 은혜" in stxt and "Bb키" in stxt, "serviceText 항목·키 표기 유지")

        # 키 표기 보존 (Bb / Ebm)
        page.click("#tabbar [data-tab='conti']")
        page.wait_for_timeout(250)
        page.click(".crow-t:has-text('송년 감사예배')")
        page.wait_for_timeout(300)
        row1 = page.locator(".itm", has_text="특송 하나").first
        row1.locator("[data-act='item-edit']").click()
        page.wait_for_timeout(250)
        check(page.input_value("#ie-key") == "Bb", "항목 수정 시트 키 표시 Bb (%s)" % page.input_value("#ie-key"))
        page.click("[data-act='item-edit-save']")
        page.wait_for_timeout(300)
        k1 = page.evaluate("() => JSON.parse(localStorage.getItem('wt.services')).find(x=>x.id==='svc1').items.find(i=>i.id==='it3').key")
        check(k1 == "Bb", "Bb 저장 → 그대로 Bb (BB 로 변형 없음: %s)" % k1)
        row2 = page.locator(".itm", has_text="특송 둘").first
        row2.locator("[data-act='item-edit']").click()
        page.wait_for_timeout(250)
        check(page.input_value("#ie-key") == "Ebm", "항목 수정 시트 키 표시 Ebm (%s)" % page.input_value("#ie-key"))
        page.click("[data-act='item-edit-save']")
        page.wait_for_timeout(300)
        k2 = page.evaluate("() => JSON.parse(localStorage.getItem('wt.services')).find(x=>x.id==='svc1').items.find(i=>i.id==='it4').key")
        check(k2 == "Ebm", "Ebm 저장 → 그대로 Ebm (EBM 으로 변형 없음: %s)" % k2)
        row3 = page.locator(".itm", has_text="특송 둘").first
        row3.locator("[data-act='item-edit']").click()
        page.wait_for_timeout(250)
        page.fill("#ie-key", "ebm")
        page.click("[data-act='item-edit-save']")
        page.wait_for_timeout(300)
        k3 = page.evaluate("() => JSON.parse(localStorage.getItem('wt.services')).find(x=>x.id==='svc1').items.find(i=>i.id==='it4').key")
        check(k3 == "Ebm", "소문자 ebm 입력 → Ebm 정규화 (%s)" % k3)
        check(page.evaluate("() => window.WT.normKeyText('BB')") == "Bb" and page.evaluate("() => window.WT.normKeyText('EBM')") == "Ebm" and page.evaluate("() => window.WT.normKeyText('F#')") == "F#", "normKeyText: BB→Bb · EBM→Ebm · F# 유지")

        # 핀치 축소
        page.click("[data-act='conti-back']")
        page.wait_for_timeout(200)
        page.click("#tabbar [data-tab='home']")
        page.wait_for_timeout(250)
        page.click("button.hero")
        page.wait_for_timeout(600)
        check(page.evaluate("() => window.WT.sv.open"), "뷰어 열림")
        pinch_js = """() => {
          var stage = document.querySelector('#svStage');
          function pe(type, id, x, y){ stage.dispatchEvent(new PointerEvent(type, {pointerId: id, clientX: x, clientY: y, bubbles: true, pointerType: 'touch', isPrimary: id === 1})); }
          // 1) 벌리기: 거리 100 → 200 (배율 1 → 2)
          pe('pointerdown', 1, 100, 400); pe('pointerdown', 2, 200, 400);
          pe('pointermove', 1, 50, 400); pe('pointermove', 2, 250, 400);
          var s1 = window.WT.sv.scale;
          pe('pointerup', 1, 50, 400); pe('pointerup', 2, 250, 400);
          // 2) 오므리기: 거리 200 → 150 (배율 2 → 1.5)
          pe('pointerdown', 1, 50, 400); pe('pointerdown', 2, 250, 400);
          pe('pointermove', 1, 75, 400); pe('pointermove', 2, 225, 400);
          var s2 = window.WT.sv.scale;
          pe('pointerup', 1, 75, 400); pe('pointerup', 2, 225, 400);
          return {s1: s1, s2: s2};
        }"""
        z = page.evaluate(pinch_js)
        check(abs(z["s1"] - 2.0) < 0.05, "핀치 벌리기 → 배율 2.0 (%s)" % z["s1"])
        check(abs(z["s2"] - 1.5) < 0.05, "핀치 오므리기 → 배율 1.5 로 축소 (%s)" % z["s2"])
        page.click("[data-sv='close']")
        page.wait_for_timeout(300)

        # C5 로컬 XSS dataUrl — 3곳(악보함 목록·곡 상세·피커) 렌더 차단
        page.evaluate("""() => {
            window.__xss = null;
            var m = JSON.parse(localStorage.getItem('wt.sheetsMeta') || '{}');
            m.song2.dataUrl = 'data:image/jpeg;base64,AAAA\" onerror=\"window.__xss=1';
            localStorage.setItem('wt.sheetsMeta', JSON.stringify(m));
            localStorage.removeItem('wt.sheet2_img');
        }""")
        page.reload(wait_until="load")
        page.wait_for_timeout(700)
        # 악보함 목록
        page.click("#tabbar [data-tab='songs']")
        page.wait_for_timeout(350)
        html_songs = page.inner_html("#view")
        check("onerror" not in html_songs and page.evaluate("window.__xss") is None, "C5 악보함 목록: 따옴표 섞인 dataUrl img 로 렌더 안 함")
        # 곡 상세 (song2)
        page.evaluate("() => { var b = Array.from(document.querySelectorAll('.scard .s-main')).find(x => x.innerText.indexOf('빛으로 비추시네') >= 0); if(b) b.click(); }")
        page.wait_for_timeout(350)
        html_song = page.inner_html("#sheet")
        check("onerror" not in html_song and page.evaluate("window.__xss") is None, "C5 곡 상세: 따옴표 섞인 dataUrl img 로 렌더 안 함")
        page.click("[data-act='sheet-close']")
        page.wait_for_timeout(200)
        # 피커
        page.click("#tabbar [data-tab='conti']")
        page.wait_for_timeout(250)
        page.click(".crow-t:has-text('송년 감사예배')")
        page.wait_for_timeout(300)
        page.click("[data-act='pick-open']")
        page.wait_for_timeout(350)
        html_pick = page.inner_html("#sheet")
        check("onerror" not in html_pick and page.evaluate("window.__xss") is None, "C5 저장된 악보 불러오기 피커: 따옴표 섞인 dataUrl img 로 렌더 안 함")
        page.click("[data-act='sheet-close']")
        page.wait_for_timeout(200)
        # 로컬은 원래 시드로 복구 (이후 테스트용)
        page.evaluate("(seeds) => { localStorage.setItem('wt.sheetsMeta', JSON.stringify(seeds.sheetsMeta)); }", seeds)
        page.reload(wait_until="load")
        page.wait_for_timeout(700)

        # ══════════════ B. 팀 생성 후 C1 (초기화·백업 가져오기·tombstone) ══════════════
        page.click("#settingsBtn")
        page.wait_for_timeout(300)
        page.click("[data-act='team-create-open']")
        page.wait_for_timeout(250)
        page.fill("#tf-name", "검증 찬양팀")
        page.fill("#tf-nick", "윤재")
        page.click("[data-act='team-create-submit']")
        wait_until(page, "() => !!JSON.parse(localStorage.getItem('wt.team')||'null')", 5000)
        page.wait_for_timeout(500)
        team_obj = page.evaluate("JSON.parse(localStorage.getItem('wt.team'))")
        tid = team_obj["teamId"]
        check(team_obj["role"] == "owner", "팀 생성 완료 (owner · %s)" % tid)
        page.click("[data-act='team-settings-back']")
        page.wait_for_timeout(300)
        page.click("[data-act='sheet-close']")
        page.wait_for_timeout(250)

        # C1-b: 목록 차이로 무차별 deleteDoc 하지 않음
        page.evaluate("""() => {
            var l = JSON.parse(localStorage.getItem('wt.services'));
            l = l.filter(function(x){ return x.id !== 'svcD'; });   // tombstone 없이 로컬 목록에서만 사라진 상황
            localStorage.setItem('wt.services', JSON.stringify(l));
        }""")
        c0 = page.evaluate("window.__mockCloud.calls.length")
        page.evaluate("() => window.WT.pushTeamDiff('services')")
        page.wait_for_timeout(400)
        calls_after = page.evaluate("window.__mockCloud.calls.slice(%d)" % c0)
        check(not any(x == "deleteDoc:services:svcD" for x in calls_after), "C1 목록 차이만으로는 원격 deleteDoc 안 함")
        page.evaluate("(seeds) => { localStorage.setItem('wt.services', JSON.stringify(seeds.services)); }", seeds)
        page.evaluate("() => window.WT.pushTeamDiff('services')")
        page.wait_for_timeout(400)

        # C1-c: 명시적 삭제(tombstone)만 원격 삭제
        page.click("#tabbar [data-tab='conti']")
        page.wait_for_timeout(250)
        page.click(".crow-t:has-text('삭제할 콘티')")
        page.wait_for_timeout(300)
        c1 = page.evaluate("window.__mockCloud.calls.length")
        page.click("[data-act='service-del']")
        page.wait_for_timeout(200)
        page.click("#cfYes")
        page.wait_for_timeout(500)
        calls_del = page.evaluate("window.__mockCloud.calls.slice(%d)" % c1)
        check("deleteDoc:services:svcD" in calls_del, "C1 사용자가 삭제한 id만 원격 deleteDoc (%s)" % [x for x in calls_del if x.startswith("deleteDoc")])
        check(not any(x.startswith("deleteDoc:") and not x.endswith(":svcD") for x in calls_del), "C1 다른 원격 문서는 삭제하지 않음")
        check(page.evaluate("() => { var t = JSON.parse(localStorage.getItem('wt.tombstones')||'{}'); return !(t.services && t.services.svcD); }"), "C1 삭제 성공 후 tombstone 정리")

        # C1-a: 초기화 → 팀 연결 해제(로컬) + 원격 팀 문서 유지
        page.click("#tabbar [data-tab='home']")
        page.wait_for_timeout(200)
        page.click("#settingsBtn")
        page.wait_for_timeout(300)
        c2 = page.evaluate("window.__mockCloud.calls.length")
        page.click("[data-act='reset-all']")
        page.wait_for_timeout(200)
        cf_txt = page.inner_text("#cfM")
        check("팀 연결을 해제" in cf_txt and "팀의 기록은 지워지지 않아요" in cf_txt, "C1 초기화 확인 문구에 팀 연결 해제 안내")
        page.click("#cfYes")
        page.wait_for_timeout(500)
        check(page.evaluate("localStorage.getItem('wt.team') === null"), "C1 초기화 → 로컬 팀 연결 해제")
        check(page.evaluate("() => !!window.__mockCloud.teams['%s']" % tid), "C1 초기화 → 원격 팀 문서 유지")
        calls_reset = page.evaluate("window.__mockCloud.calls.slice(%d)" % c2)
        check("disbandTeam" not in calls_reset and not any(x.startswith("deleteDoc:") for x in calls_reset), "C1 초기화 중 원격 삭제 호출 없음")
        check(page.evaluate("JSON.parse(localStorage.getItem('wt.services')||'[]').length") == 0 and page.evaluate("JSON.parse(localStorage.getItem('wt.songs')||'[]').length") == 0, "C1 로컬 데이터 초기화됨")
        check(page.evaluate("() => { var t = JSON.parse(localStorage.getItem('wt.tombstones')||'{}'); return Object.keys(t.services||{}).length === 0 && Object.keys(t.songs||{}).length === 0; }"), "C1 초기화 후 tombstone 비움")
        # 초기화 후 새 콘티 생성 → 원격 삭제 없음 (원 버그 재현)
        c3 = page.evaluate("window.__mockCloud.calls.length")
        page.evaluate("() => { if(!document.querySelector('#sheetBack').hidden) document.querySelector('[data-act=\\'sheet-close\\']').click(); }")
        page.wait_for_timeout(200)
        page.click("#tabbar [data-tab='conti']")
        page.wait_for_timeout(200)
        page.click("[data-act='service-new']")
        page.wait_for_timeout(250)
        page.fill("#sv-date", "2027-01-10")
        page.fill("#sv-time", "11:00")
        page.fill("#sv-title", "초기화 후 새 콘티")
        page.click("[data-act='service-new-save']")
        page.wait_for_timeout(500)
        calls_new = page.evaluate("window.__mockCloud.calls.slice(%d)" % c3)
        check(not any(x.startswith("deleteDoc:") for x in calls_new) and not any(x.startswith("putDoc:") for x in calls_new), "C1 초기화 후 새 콘티 저장 → 원격 삭제/업로드 없음")
        shot(page, "v201-01-after-reset.png")

        # ══════════════ C. 백업 가져오기 팀 연결 중 차단/확인 ══════════════
        docsC = {
            "team_imp111/services": {
                "svcKeep": {"id": "svcKeep", "date": "2027-02-07", "time": "11:00", "kind": "주일 2부", "title": "팀 원격 콘티", "leader": "", "notes": "", "items": [],
                            "createdBy": "owner_uid", "createdByName": "리더", "updatedBy": "owner_uid", "updatedByName": "리더", "createdAt": 1766600000000, "updatedAt": 1766600000000}
            },
            "team_imp111/songs": {}, "team_imp111/notices": {}, "team_imp111/scoreSheets": {}, "team_imp111/notifications": {}
        }
        setupC = init_cloud_state("testuid1",
            {"team_imp111": {"teamId": "team_imp111", "name": "백업팀", "code": "IMP111", "ownerUid": "testuid1"}},
            {"team_imp111": [{"uid": "testuid1", "name": "윤재", "role": "owner", "joinedAt": 1000}]},
            {"IMP111": {"teamId": "team_imp111", "name": "백업팀"}}, docsC)
        ctxC = new_ctx(browser, MOCK_CLOUD, setupC)
        pageC = ctxC.new_page()
        consC = console_watch(pageC)
        pageC.goto(URL, wait_until="load")
        pageC.wait_for_timeout(300)
        pageC.evaluate("""(seeds) => {
            localStorage.setItem('wt.songs', JSON.stringify([]));
            localStorage.setItem('wt.services', JSON.stringify([]));
            localStorage.setItem('wt.notices', JSON.stringify([]));
            localStorage.setItem('wt.notifs', JSON.stringify([]));
            localStorage.setItem('wt.sheetsMeta', JSON.stringify({}));
            localStorage.removeItem('wt.tombstones');
            localStorage.setItem('wt.settings', JSON.stringify({theme:'light', mode:'church'}));
            localStorage.setItem('wt.team', JSON.stringify({ teamId:'team_imp111', code:'IMP111', name:'백업팀', role:'owner', uid:'testuid1', displayName:'윤재', joinedAt:1000, notify:{inapp:true} }));
        }""", seeds)
        pageC.reload(wait_until="load")
        pageC.wait_for_timeout(900)
        check(pageC.evaluate("() => window.WT.cloud.status") == "ready" and pageC.evaluate("() => !!window.WT.team()"), "백업 테스트: 팀 연결 상태")
        check(wait_until(pageC, "() => JSON.parse(localStorage.getItem('wt.services')||'[]').some(s => s.id === 'svcKeep')", 4000), "백업 테스트: 팀 콘티 내려받음")
        pageC.click("#settingsBtn")
        pageC.wait_for_timeout(300)
        pageC.click("[data-act='backup-import']")
        pageC.wait_for_timeout(250)
        imp = json.dumps({"v": "2.0.1", "songs": [{"id": "impS", "title": "가져온 곡", "perfKey": "C"}], "services": [], "notices": [], "sheetsMeta": {}})
        pageC.fill("#imp-text", imp)
        c4 = pageC.evaluate("window.__mockCloud.calls.length")
        pageC.click("[data-act='backup-import-go']")
        pageC.wait_for_timeout(300)
        cf2 = pageC.inner_text("#cfT") + " / " + pageC.inner_text("#cfM")
        check("팀 연결을 해제하고 가져올까요" in cf2, "C1 팀 연결 중 백업 가져오기 → 확인 창 안내")
        pageC.click("#cfYes")
        pageC.wait_for_timeout(500)
        check(pageC.evaluate("localStorage.getItem('wt.team') === null"), "C1 백업 가져오기 → 로컬 팀 연결 해제")
        check(pageC.evaluate("JSON.parse(localStorage.getItem('wt.songs')||'[]').some(s => s.id === 'impS')"), "C1 백업 가져오기 → 백업 내용 반영")
        check(pageC.evaluate("() => !!window.__mockCloud.teams['team_imp111']"), "C1 백업 가져오기 → 원격 팀 문서 유지")
        calls_imp = pageC.evaluate("window.__mockCloud.calls.slice(%d)" % c4)
        check(not any(x.startswith("deleteDoc:") or x.startswith("putDoc:") for x in calls_imp), "C1 백업 가져오기 → 원격 삭제/업로드 없음")
        check(len(consC["errors"]) == 0, "C1 백업 흐름 콘솔 에러 0 (%s)" % (consC["errors"][:3] if consC["errors"] else "없음"))
        ctxC.close()

        # ══════════════ D. C3 오프라인 수정·삭제 tombstone → online 재연결 ══════════════
        docsD = {
            "team_off1/services": {
                "svcE": {"id": "svcE", "date": "2027-01-10", "time": "11:00", "kind": "주일 2부", "title": "오프라인 수정 전", "leader": "", "notes": "", "items": [],
                         "createdBy": "testuid1", "createdByName": "윤재", "updatedBy": "testuid1", "updatedByName": "윤재", "createdAt": 1766500000000, "updatedAt": 1766500000000},
                "svcD": {"id": "svcD", "date": "2027-01-03", "time": "11:00", "kind": "주일 2부", "title": "오프라인 삭제 대상", "leader": "", "notes": "", "items": [],
                         "createdBy": "testuid1", "createdByName": "윤재", "updatedBy": "testuid1", "updatedByName": "윤재", "createdAt": 1766500000000, "updatedAt": 1766500000000}
            },
            "team_off1/songs": {}, "team_off1/notices": {}, "team_off1/scoreSheets": {}, "team_off1/notifications": {}
        }
        setupD = init_cloud_state("testuid1",
            {"team_off1": {"teamId": "team_off1", "name": "오프라인팀", "code": "OFF111", "ownerUid": "testuid1"}},
            {"team_off1": [{"uid": "testuid1", "name": "윤재", "role": "owner", "joinedAt": 1000}]},
            {"OFF111": {"teamId": "team_off1", "name": "오프라인팀"}}, docsD)
        ctx2 = new_ctx(browser, MOCK_CLOUD, setupD)
        page2 = ctx2.new_page()
        cons2 = console_watch(page2)
        page2.goto(URL, wait_until="load")
        page2.wait_for_timeout(300)
        seed_local(page2, seeds)
        page2.evaluate("""() => {
            localStorage.setItem('wt.team', JSON.stringify({ teamId:'team_off1', code:'OFF111', name:'오프라인팀', role:'owner', uid:'testuid1', displayName:'윤재', joinedAt:1000, notify:{inapp:true} }));
        }""")
        page2.reload(wait_until="load")
        page2.wait_for_timeout(900)
        check(page2.evaluate("() => window.WT.cloud.status === 'ready' && !!window.WT.team()"), "C3 시작: 팀 연결 ready")
        check(wait_until(page2, "() => JSON.parse(localStorage.getItem('wt.services')||'[]').some(s => s.id==='svcE') && JSON.parse(localStorage.getItem('wt.services')||'[]').some(s => s.id==='svcD')", 4000), "C3 팀 콘티 내려받음(svcE·svcD)")
        page2.wait_for_timeout(400)
        # 오프라인으로 전환 (teamReady() false)
        page2.evaluate("() => { window.WT.cloud.status = 'error'; }")
        beforeE = page2.evaluate("() => JSON.parse(localStorage.getItem('wt.services')).find(x=>x.id==='svcE').updatedAt")
        page2.click("#tabbar [data-tab='conti']")
        page2.wait_for_timeout(300)
        page2.click(".crow-t:has-text('오프라인 수정 전')")
        page2.wait_for_timeout(300)
        page2.click("[data-act='service-edit']")
        page2.wait_for_timeout(250)
        page2.fill("#se-title", "오프라인에서 고친 제목")
        page2.click("[data-act='service-edit-save']")
        page2.wait_for_timeout(400)
        afterE = page2.evaluate("() => { var s = JSON.parse(localStorage.getItem('wt.services')).find(x=>x.id==='svcE'); return {title:s.title, updatedAt:s.updatedAt, updatedBy:s.updatedBy}; }")
        check(afterE["title"] == "오프라인에서 고친 제목" and afterE["updatedAt"] > beforeE, "C3 오프라인 수정 → updatedAt 정상 갱신 (%s → %s)" % (beforeE, afterE["updatedAt"]))
        check(afterE["updatedBy"] == "testuid1", "C3 오프라인 수정 → updatedBy 기록")
        page2.click("[data-act='conti-back']")
        page2.wait_for_timeout(250)
        page2.click(".crow-t:has-text('오프라인 삭제 대상')")
        page2.wait_for_timeout(300)
        page2.click("[data-act='service-del']")
        page2.wait_for_timeout(200)
        page2.click("#cfYes")
        page2.wait_for_timeout(400)
        check(page2.evaluate("() => !JSON.parse(localStorage.getItem('wt.services')).some(x=>x.id==='svcD')"), "C3 오프라인 삭제 → 로컬에서 사라짐")
        tomb = page2.evaluate("() => JSON.parse(localStorage.getItem('wt.tombstones')||'{}')")
        check(tomb.get("services", {}).get("svcD") is not None and tomb.get("teamId") == "team_off1", "C3 오프라인 삭제 → tombstone 저장 (%s)" % tomb.get("services"))
        # online 이벤트 → 재연결 + 대기 변경분 동기화
        c5 = page2.evaluate("window.__mockCloud.calls.length")
        page2.evaluate("() => window.dispatchEvent(new Event('online'))")
        ok_ready = wait_until(page2, "() => window.WT.cloud.status === 'ready' && window.WT.team()", 6000)
        check(ok_ready, "C3 online 이벤트 → 자동 재연결")
        page2.wait_for_timeout(1400)
        calls_on = page2.evaluate("window.__mockCloud.calls.slice(%d)" % c5)
        check(any(x.startswith("putDoc:services:svcE") for x in calls_on), "C3 재연결 → 오프라인 수정분 putDoc 업로드")
        check("deleteDoc:services:svcD" in calls_on, "C3 재연결 → tombstone 원격 삭제")
        check(page2.evaluate("() => window.__mockCloud.getDocs('team_off1','services').svcE.title") == "오프라인에서 고친 제목", "C3 서버 문서에 수정 제목 반영")
        check(page2.evaluate("() => !window.__mockCloud.getDocs('team_off1','services').svcD"), "C3 서버에서 svcD 삭제됨")
        check(page2.evaluate("() => !JSON.parse(localStorage.getItem('wt.services')).some(x=>x.id==='svcD')"), "C3 삭제 항목이 원격에서 되살아나지 않음")
        check(page2.evaluate("() => { var t = JSON.parse(localStorage.getItem('wt.tombstones')||'{}'); return !(t.services && t.services.svcD); }"), "C3 삭제 완료 후 tombstone 정리")
        check(len(cons2["errors"]) == 0, "C3 흐름 콘솔 에러 0 (%s)" % (cons2["errors"][:3] if cons2["errors"] else "없음"))
        shot(page2, "v201-05-offline-reconnect.png")
        ctx2.close()

        # ══════════════ E. C4 팀 악보 업로드 실패(local-pending)·재시도·version ══════════════
        docsE = {
            "team_c41/services": {}, "team_c41/songs": {}, "team_c41/notices": {}, "team_c41/notifications": {},
            "team_c41/scoreSheets": {
                "song1": {"songId": "song1", "title": "주님의 은혜", "dataUrl": du1, "mime": "image/jpeg", "width": 400, "height": 540, "version": 2,
                          "updatedBy": "other_uid", "updatedByName": "수빈", "updatedAt": 1766600005000, "createdBy": "other_uid", "createdByName": "수빈", "createdAt": 1766500000000}
            }
        }
        setupE = init_cloud_state("testuid1",
            {"team_c41": {"teamId": "team_c41", "name": "업로드팀", "code": "UP1111", "ownerUid": "testuid1"}},
            {"team_c41": [{"uid": "testuid1", "name": "윤재", "role": "owner", "joinedAt": 1000}]},
            {"UP1111": {"teamId": "team_c41", "name": "업로드팀"}}, docsE)
        ctx3 = new_ctx(browser, MOCK_CLOUD, setupE)
        page3 = ctx3.new_page()
        cons3 = console_watch(page3)
        page3.goto(URL, wait_until="load")
        page3.wait_for_timeout(300)
        seed_local(page3, seeds)
        page3.evaluate("""() => {
            localStorage.setItem('wt.team', JSON.stringify({ teamId:'team_c41', code:'UP1111', name:'업로드팀', role:'owner', uid:'testuid1', displayName:'윤재', joinedAt:1000, notify:{inapp:true} }));
        }""")
        page3.reload(wait_until="load")
        page3.wait_for_timeout(900)
        check(page3.evaluate("() => window.WT.cloud.status === 'ready' && !!window.WT.team()"), "C4 시작: 팀 연결 ready")

        # (1) 업로드 실패 → local-pending · 거짓 성공 금지 · 곡 1개만 생성 · 느린 서버에도 UI 먼저
        page3.evaluate("() => { window.__mockCloud.failPut.scoreSheets = 1; window.__mockCloud.holdPut.scoreSheets = true; }")
        songs_before = page3.evaluate("() => JSON.parse(localStorage.getItem('wt.songs')||'[]').length")
        page3.click("#tabbar [data-tab='songs']")
        page3.wait_for_timeout(250)
        page3.click("[data-act='upload-open']")
        page3.wait_for_timeout(250)
        page3.set_input_files("#upAlb", img3)
        page3.wait_for_timeout(900)
        page3.fill("#upTitle", "업로드 실패곡")
        page3.click("[data-act='up-save']")
        page3.wait_for_timeout(150)
        songs_150 = page3.evaluate("() => JSON.parse(localStorage.getItem('wt.songs')||'[]').length")
        check(songs_150 == songs_before + 1, "C4 서버 응답을 기다리지 않고 로컬 곡 즉시 생성 (+1)")
        check(page3.evaluate("() => !document.querySelector('[data-act=\\'up-save\\']')"), "C4 저장 직후 다음 장/요약 화면으로 넘어감 (중복 저장 버튼 없음)")
        wait_until(page3, "() => { var s = JSON.parse(localStorage.getItem('wt.sheetsMeta')||'{}'); return Object.keys(s).some(function(k){ return s[k] && s[k].scope === 'local-pending'; }); }", 5000)
        pend = page3.evaluate("() => { var s = JSON.parse(localStorage.getItem('wt.sheetsMeta')||'{}'); var k = Object.keys(s).filter(function(k){ return s[k] && s[k].scope === 'local-pending'; })[0]; return k ? s[k] : null; }")
        check(pend is not None and pend.get("scope") == "local-pending", "C4 업로드 실패 → scope 'local-pending' 표시")
        toast_txt = page3.inner_text("#toast")
        check("기기에만" in toast_txt or "실패" in toast_txt, "C4 실패 안내 토스트 (%s)" % toast_txt)
        card_txt = page3.inner_text("#sheet")
        check("기기에" in card_txt and "실패" in card_txt, "C4 완료 카드에 실패/재시도 안내 표시")
        check(page3.evaluate("() => JSON.parse(localStorage.getItem('wt.songs')||'[]').filter(s=>s.title==='업로드 실패곡').length") == 1, "C4 실패에도 곡 중복 생성 없음 (1개)")
        shot(page3, "v201-02-upload-pending.png")
        # (2) 재시도: 서버에 같은 곡의 v2 문서가 생긴 뒤 online → 서버 version 기준 v3 로 정확히 올라감
        pending_id = page3.evaluate("() => { var s = JSON.parse(localStorage.getItem('wt.sheetsMeta')||'{}'); return Object.keys(s).filter(function(k){ return s[k] && s[k].scope === 'local-pending'; })[0]; }")
        page3.evaluate("""([sid, du]) => {
            var M = window.__mockCloud;
            M.failPut.scoreSheets = 0; M.holdPut.scoreSheets = false; M.releaseHeld();
            M.docs['team_c41/scoreSheets'][sid] = { songId:sid, title:'다른 팀원이 올린 판', dataUrl: du, mime:'image/jpeg', width:400, height:540, version:2, updatedBy:'other_uid', updatedByName:'수빈', updatedAt: 1766600009000, createdBy:'other_uid', createdByName:'수빈', createdAt: 1766600000000 };
        }""", [pending_id, du1])
        c6 = page3.evaluate("window.__mockCloud.calls.length")
        page3.evaluate("() => window.dispatchEvent(new Event('online'))")
        wait_until(page3, "() => { var s = JSON.parse(localStorage.getItem('wt.sheetsMeta')||'{}'); return s[%s] && s[%s].scope === 'team'; }" % (json.dumps(pending_id), json.dumps(pending_id)), 6000)
        page3.wait_for_timeout(700)
        retry_put = page3.evaluate("() => window.__mockCloud.lastPut['scoreSheets/' + %s]" % json.dumps(pending_id))
        check(retry_put is not None and retry_put.get("version") == 3, "C4 재시도: 서버 version(2) 기준 v3 으로 업로드 (보낸 version=%s)" % (retry_put or {}).get("version"))
        check(retry_put is not None and retry_put.get("createdBy") == "other_uid", "C4 재시도: createdBy 서버 원 작성자 유지 (규칙 통과)")
        scope_after = page3.evaluate("() => { var s = JSON.parse(localStorage.getItem('wt.sheetsMeta')||'{}'); return s[%s] && s[%s].scope; }" % (json.dumps(pending_id), json.dumps(pending_id)))
        check(scope_after == "team", "C4 재시도 성공 → scope 'team' (%s)" % scope_after)
        # (3) 기존 팀 악보(song1, 서버 v2) 재업로드 → version 3 · createdBy 유지
        res_re = page3.evaluate("""(du) => {
            return window.WT.commitSheet('song1', {dataUrl: du, mime:'image/jpeg', width: 500, height: 700, title:'주님의 은혜'}).then(function(r){ return {scope: r && r.scope, version: r && r.version}; });
        }""", du3)
        check(res_re["scope"] == "team" and res_re["version"] == 3, "C4 기존 팀 악보(v2) 재업로드 → version 3 (%s)" % res_re)
        put_re = page3.evaluate("() => window.__mockCloud.lastPut['scoreSheets/song1']")
        check(put_re.get("version") == 3 and put_re.get("createdBy") == "other_uid", "C4 재업로드 putDoc: version 3 · createdBy 원 작성자 유지")
        res_re2 = page3.evaluate("""(du) => {
            return window.WT.commitSheet('song1', {dataUrl: du, mime:'image/jpeg', width: 500, height: 700, title:'주님의 은혜'}).then(function(r){ return {scope: r && r.scope, version: r && r.version}; });
        }""", du1)
        check(res_re2["version"] == 4 and res_re2["scope"] == "team", "C4 다음 재업로드 → 서버 version(3)+1 = 4 (%s)" % res_re2)
        check(len(cons3["errors"]) == 0, "C4 흐름 콘솔 에러 0 (%s)" % (cons3["errors"][:3] if cons3["errors"] else "없음"))
        ctx3.close()

        # ══════════════ F. C2 팀 해산: 리더 closing 기록 · 팀원 로컬 기록 보존 ══════════════
        docsF = {
            "team_dis1/services": {"svcF": {"id": "svcF", "date": "2027-01-10", "time": "11:00", "kind": "주일 2부", "title": "팀 콘티 F", "leader": "", "notes": "", "items": [],
                                           "createdBy": "owner_uid", "createdByName": "리더", "updatedBy": "owner_uid", "updatedByName": "리더", "createdAt": 1766600000000, "updatedAt": 1766600000000}},
            "team_dis1/songs": {"songF": {"id": "songF", "title": "팀 곡 F", "artist": "", "origKey": "C", "perfKey": "C", "bpm": 70, "meter": "4/4", "chords": "", "memo": "", "link": "",
                                          "createdBy": "owner_uid", "createdByName": "리더", "updatedBy": "owner_uid", "updatedByName": "리더", "createdAt": 1766600000000, "updatedAt": 1766600000000}},
            "team_dis1/notices": {"ncF": {"id": "ncF", "title": "팀 공지 F", "body": "본문", "author": "리더", "pinned": False, "createdAt": "2026-12-23T00:00:00.000Z", "updatedAt": "2026-12-23T00:00:00.000Z",
                                          "createdBy": "owner_uid", "createdByName": "리더", "updatedBy": "owner_uid", "updatedByName": "리더", "updatedAtMs": 1766600000000, "createdAtMs": 1766600000000}},
            "team_dis1/scoreSheets": {"songF": {"songId": "songF", "title": "팀 곡 F", "dataUrl": du1, "mime": "image/jpeg", "width": 400, "height": 540, "version": 1,
                                                "updatedBy": "owner_uid", "updatedByName": "리더", "updatedAt": 1766600000000, "createdBy": "owner_uid", "createdByName": "리더", "createdAt": 1766600000000}},
            "team_dis1/notifications": {}
        }
        setupF = init_cloud_state("testuid1",
            {"team_dis1": {"teamId": "team_dis1", "name": "해산팀", "code": "DIS111", "ownerUid": "testuid1"}},
            {"team_dis1": [{"uid": "testuid1", "name": "윤재", "role": "owner", "joinedAt": 1000}]},
            {"DIS111": {"teamId": "team_dis1", "name": "해산팀"}}, docsF)
        ctx4 = new_ctx(browser, MOCK_CLOUD, setupF)
        page4 = ctx4.new_page()
        cons4 = console_watch(page4)
        page4.goto(URL, wait_until="load")
        page4.wait_for_timeout(300)
        seed_local(page4, seeds)
        page4.evaluate("""() => {
            localStorage.setItem('wt.team', JSON.stringify({ teamId:'team_dis1', code:'DIS111', name:'해산팀', role:'owner', uid:'testuid1', displayName:'윤재', joinedAt:1000, notify:{inapp:true} }));
        }""")
        page4.reload(wait_until="load")
        page4.wait_for_timeout(900)
        check(wait_until(page4, "() => JSON.parse(localStorage.getItem('wt.services')||'[]').some(s=>s.id==='svcF') && JSON.parse(localStorage.getItem('wt.songs')||'[]').some(s=>s.id==='songF')", 4000), "C2 리더: 팀 콘티·곡 내려받음")
        check(wait_until(page4, "() => { var sh = window.WT.sheets(); return !!(sh.songF && sh.songF.dataUrl); }", 4000), "C2 리더: 팀 악보 내려받음")
        page4.click("#settingsBtn")
        page4.wait_for_timeout(300)
        c7 = page4.evaluate("window.__mockCloud.calls.length")
        page4.click("[data-act='team-disband']")
        page4.wait_for_timeout(200)
        page4.click("#cfYes")
        page4.wait_for_timeout(600)
        calls_dis = page4.evaluate("window.__mockCloud.calls.slice(%d)" % c7)
        check("setTeamClosing" in calls_dis and "disbandTeam" in calls_dis, "C2 해산: setTeamClosing → disbandTeam 호출 (%s)" % [x for x in calls_dis if x in ("setTeamClosing", "disbandTeam", "disbandWithoutClosing")])
        check("disbandWithoutClosing" not in calls_dis and calls_dis.index("setTeamClosing") < calls_dis.index("disbandTeam"), "C2 해산: closing:true 를 먼저 기록한 뒤 해산")
        check(page4.evaluate("localStorage.getItem('wt.team') === null"), "C2 리더 해산 → 로컬 팀 연결 해제")
        check(page4.evaluate("() => !!JSON.parse(localStorage.getItem('wt.services')||'[]').some(s=>s.id==='svcF')"), "C2 리더 해산 → 리더 기기 기록 유지")
        check(len(cons4["errors"]) == 0, "C2 리더 흐름 콘솔 에러 0 (%s)" % (cons4["errors"][:3] if cons4["errors"] else "없음"))
        shot(page4, "v201-03-disband.png")
        ctx4.close()

        # 팀원 기기: closing:true 감지 → 기록 유지 + 연결만 해제 + 안내 토스트
        docsG = {
            "team_dis2/services": {"svcM": {"id": "svcM", "date": "2027-01-17", "time": "11:00", "kind": "주일 2부", "title": "팀원이 받은 콘티", "leader": "", "notes": "", "items": [],
                                           "createdBy": "owner_uid", "createdByName": "리더", "updatedBy": "owner_uid", "updatedByName": "리더", "createdAt": 1766600000000, "updatedAt": 1766600000000}},
            "team_dis2/songs": {"songM": {"id": "songM", "title": "팀원이 받은 곡", "artist": "", "origKey": "C", "perfKey": "C", "bpm": 70, "meter": "4/4", "chords": "", "memo": "", "link": "",
                                          "createdBy": "owner_uid", "createdByName": "리더", "updatedBy": "owner_uid", "updatedByName": "리더", "createdAt": 1766600000000, "updatedAt": 1766600000000}},
            "team_dis2/notices": {"ncM": {"id": "ncM", "title": "팀원이 받은 공지", "body": "본문", "author": "리더", "pinned": False, "createdAt": "2026-12-23T00:00:00.000Z", "updatedAt": "2026-12-23T00:00:00.000Z",
                                          "createdBy": "owner_uid", "createdByName": "리더", "updatedBy": "owner_uid", "updatedByName": "리더", "updatedAtMs": 1766600000000, "createdAtMs": 1766600000000}},
            "team_dis2/scoreSheets": {"songM": {"songId": "songM", "title": "팀원이 받은 곡", "dataUrl": du1, "mime": "image/jpeg", "width": 400, "height": 540, "version": 1,
                                                "updatedBy": "owner_uid", "updatedByName": "리더", "updatedAt": 1766600000000, "createdBy": "owner_uid", "createdByName": "리더", "createdAt": 1766600000000}},
            "team_dis2/notifications": {}
        }
        setupG = init_cloud_state("member_uid",
            {"team_dis2": {"teamId": "team_dis2", "name": "해산팀2", "code": "DIS222", "ownerUid": "owner_uid"}},
            {"team_dis2": [{"uid": "owner_uid", "name": "리더", "role": "owner", "joinedAt": 100}, {"uid": "member_uid", "name": "수빈", "role": "member", "joinedAt": 200}]},
            {"DIS222": {"teamId": "team_dis2", "name": "해산팀2"}}, docsG)
        ctx5 = new_ctx(browser, MOCK_CLOUD, setupG)
        page5 = ctx5.new_page()
        cons5 = console_watch(page5)
        page5.goto(URL, wait_until="load")
        page5.wait_for_timeout(300)
        seed_local(page5, seeds)
        page5.evaluate("""() => {
            localStorage.setItem('wt.team', JSON.stringify({ teamId:'team_dis2', code:'DIS222', name:'해산팀2', role:'member', uid:'member_uid', displayName:'수빈', joinedAt:200, notify:{inapp:true} }));
        }""")
        page5.reload(wait_until="load")
        page5.wait_for_timeout(900)
        check(wait_until(page5, "() => JSON.parse(localStorage.getItem('wt.services')||'[]').some(s=>s.id==='svcM') && JSON.parse(localStorage.getItem('wt.songs')||'[]').some(s=>s.id==='songM') && JSON.parse(localStorage.getItem('wt.notices')||'[]').some(s=>s.id==='ncM')", 4000), "C2 팀원: 팀 콘티·곡·공지 내려받음")
        check(wait_until(page5, "() => { var sh = window.WT.sheets(); return !!(sh.songM && sh.songM.dataUrl); }", 4000), "C2 팀원: 팀 악보 내려받음")
        check(wait_until(page5, "() => window.__mockCloud.teamListeners.length > 0", 2000), "C2 팀원: 팀 문서 구독 중")
        c8 = page5.evaluate("window.__mockCloud.calls.length")
        page5.evaluate("() => window.__mockCloud.pushTeam('team_dis2', { closing: true })")
        page5.wait_for_timeout(500)
        check(page5.evaluate("localStorage.getItem('wt.team') === null"), "C2 팀원: closing:true 감지 → 로컬 팀 연결 해제")
        ttxt = page5.inner_text("#toast")
        check("팀이 해산되었어요" in ttxt and "그대로 남아요" in ttxt, "C2 팀원: 기록 유지 안내 토스트 (%s)" % ttxt)
        page5.evaluate("""() => {
            var M = window.__mockCloud;
            ['services:svcM','songs:songM','notices:ncM','scoreSheets:songM'].forEach(function(pair){
                var a = pair.split(':');
                if (M.docs['team_dis2/' + a[0]]) delete M.docs['team_dis2/' + a[0]][a[1]];
            });
            delete M.teams['team_dis2'];
        }""")
        page5.wait_for_timeout(500)
        kept = page5.evaluate("""() => {
            var svc = JSON.parse(localStorage.getItem('wt.services')||'[]').some(s=>s.id==='svcM');
            var song = JSON.parse(localStorage.getItem('wt.songs')||'[]').some(s=>s.id==='songM');
            var nc = JSON.parse(localStorage.getItem('wt.notices')||'[]').some(s=>s.id==='ncM');
            var sh = window.WT.sheets();
            return {svc:svc, song:song, nc:nc, sheet: !!(sh.songM && sh.songM.dataUrl)};
        }""")
        check(kept["svc"] and kept["song"] and kept["nc"] and kept["sheet"], "C2 팀원: 해산 후에도 로컬 콘티·곡·공지·악보 그대로 보존 (%s)" % kept)
        c9 = page5.evaluate("window.__mockCloud.calls.slice(%d)" % c8)
        check(not any(x.startswith("deleteDoc:") for x in c9), "C2 팀원: 해산 과정에서 원격/로컬 삭제 호출 없음")
        check(len(cons5["errors"]) == 0, "C2 팀원 흐름 콘솔 에러 0 (%s)" % (cons5["errors"][:3] if cons5["errors"] else "없음"))
        shot(page5, "v201-04-member-keeps-data.png")
        ctx5.close()

        # ══════════════ G. C5 원격 악보 XSS dataUrl 차단 ══════════════
        docsH = {"team_xss1/services": {}, "team_xss1/songs": {}, "team_xss1/notices": {}, "team_xss1/scoreSheets": {}, "team_xss1/notifications": {}}
        setupH = init_cloud_state("testuid1",
            {"team_xss1": {"teamId": "team_xss1", "name": "XSS팀", "code": "XSS111", "ownerUid": "testuid1"}},
            {"team_xss1": [{"uid": "testuid1", "name": "윤재", "role": "owner", "joinedAt": 1000}]},
            {"XSS111": {"teamId": "team_xss1", "name": "XSS팀"}}, docsH)
        ctx6 = new_ctx(browser, MOCK_CLOUD, setupH)
        page6 = ctx6.new_page()
        cons6 = console_watch(page6)
        page6.goto(URL, wait_until="load")
        page6.wait_for_timeout(300)
        seed_local(page6, seeds)
        page6.evaluate("""() => {
            localStorage.setItem('wt.team', JSON.stringify({ teamId:'team_xss1', code:'XSS111', name:'XSS팀', role:'owner', uid:'testuid1', displayName:'윤재', joinedAt:1000, notify:{inapp:true} }));
        }""")
        page6.reload(wait_until="load")
        page6.wait_for_timeout(900)
        page6.evaluate("""() => {
            window.__xss = null;
            var M = window.__mockCloud;
            M.pushRemote('team_xss1', 'scoreSheets', 'song1', { songId:'song1', title:'주님의 은혜', dataUrl:'data:image/jpeg;base64,AAAA\" onerror=\"window.__xss=1', mime:'image/jpeg', width:400, height:540, version:9, updatedBy:'evil_uid', updatedByName:'침입자', updatedAt: 1766700000000, createdBy:'evil_uid', createdByName:'침입자', createdAt: 1766700000000 });
            M.pushRemote('team_xss1', 'scoreSheets', 'songX', { songId:'songX', title:'XSS 곡', dataUrl:'data:image/svg+xml;base64,PHN2ZyBvbmxvYWQ9YWxlcnQoMSk+', mime:'image/jpeg', width:400, height:540, version:1, updatedBy:'evil_uid', updatedByName:'침입자', updatedAt: 1766700000000, createdBy:'evil_uid', createdByName:'침입자', createdAt: 1766700000000 });
        }""")
        page6.wait_for_timeout(600)
        xss_state = page6.evaluate("""() => {
            var sh = window.WT.sheets();
            return { xss: window.__xss, song1v: sh.song1 ? sh.song1.version : null, hasX: !!sh.songX };
        }""")
        check(xss_state["xss"] is None, "C5 원격 XSS dataUrl 실행되지 않음")
        check(xss_state["song1v"] != 9, "C5 따옴표 섞인 dataUrl(악보 v9) 로컬 반영 차단 (version=%s)" % xss_state["song1v"])
        check(xss_state["hasX"] is False, "C5 svg+xml dataUrl 악보 저장 차단")
        page6.click("#tabbar [data-tab='songs']")
        page6.wait_for_timeout(350)
        check("onerror" not in page6.inner_html("#view") and "svg+xml" not in page6.inner_html("#view"), "C5 원격 공격 dataUrl 악보함 목록에 없음")
        check(len(cons6["errors"]) == 0, "C5 흐름 콘솔 에러 0 (%s)" % (cons6["errors"][:3] if cons6["errors"] else "없음"))
        ctx6.close()

        browser.close()
    srv.shutdown()

    fails = [m for ok, m in RESULTS if not ok]
    print("\n==== RESULT: %d/%d PASS, %d FAIL ====" % (len(RESULTS) - len(fails), len(RESULTS), len(fails)))
    for f in fails:
        print("  FAIL:", f)
    with open(os.path.join(EVID, "test-results.txt"), "w", encoding="utf-8") as f:
        f.write("콘티 다이어리 v2.0.1 회귀 검증 — PASS %d / FAIL %d\n" % (len(RESULTS) - len(fails), len(fails)))
        f.write("\n".join(("PASS  " if ok else "FAIL  ") + m for ok, m in RESULTS) + "\n")
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
