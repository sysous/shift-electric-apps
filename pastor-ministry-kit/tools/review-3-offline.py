#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""사역 다이어리 v1.0.0 — 독립 검수 3: 오프라인 · 백업 · 공유 4종 · 위젯.

  · 서비스 워커: 버전 · CORE 9개 파일 존재 · 등록 · 오프라인 새로고침 렌더 · 오프라인 저장
  · 오프라인 보장: index/privacy/manifest/sw 외부 오리진 참조 0 · fetch/XHR/WebSocket 0
  · JSON 백업: 구조·내용 · 잘못된 파일 거부 · 2단계 초기화 · 복원 동등성
  · 공유 4종 포맷: 심방 기록 / 셀 모임 나눔 / 오늘의 사역 요약 / 중보기도 (+클립보드 폴백)
  · 위젯: 페이로드 스키마 · widget-sync.js 안전망과 앱 계산값 일치 · 위젯 탭 이동 6화면 · check-widgets.py

실행: LD_LIBRARY_PATH=/workspace/work/syslibs/usr/lib/x86_64-linux-gnu \
        python3 pastor-ministry-kit/tools/review-3-offline.py
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
APPS = os.path.dirname(KIT)
APP = os.path.join(APPS, "pastor-ministry")
RESULTS = []


def check(cond, msg):
    ok = bool(cond)
    RESULTS.append((ok, msg))
    print(("PASS  " if ok else "FAIL  ") + msg)
    return ok


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass


MOCK_DATE = r"""
(function(){
  var _Date = Date;
  var FIXED = new _Date('2027-01-10T09:30:00+09:00').getTime();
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
"""

MOCK_CLIP = r"""
(function(){
  window.__clip = null;
  try { Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: function(t){ window.__clip = String(t); return Promise.resolve(); } } }); } catch(e) {}
  try { Object.defineProperty(navigator, 'share', { configurable: true, writable: true, value: undefined }); } catch(e) {}
})();
"""

NATIVE_MOCK = r"""
(function(){
  window.__nativeCalls = [];
  window.Capacitor = {
    isNativePlatform: function(){ return true; },
    Plugins: { MinistryBridge: {
      syncWidget: function(o){ try { window.__nativeCalls.push({ m: 'syncWidget', payload: JSON.parse(o.payload) }); } catch(e) { window.__nativeCalls.push({ m: 'syncWidget', raw: o && o.payload }); } return Promise.resolve({ saved: true }); },
      shareText: function(o){ window.__nativeCalls.push({ m: 'shareText', title: o.title, text: o.text }); return Promise.resolve({ shared: true }); }
    } }
  };
})();
"""


def static_checks():
    sw = read(os.path.join(APP, "sw.js"))
    check("var VERSION = 'pastor-ministry-v1.0.0'" in sw, "sw.js VERSION = pastor-ministry-v1.0.0")
    core = re.findall(r"'(\./[^']*)'", sw.split("var CORE = [")[1].split("];")[0])
    check(len(core) == 9, "sw.js CORE 9개 항목 (%d)" % len(core))
    missing = []
    for c in core:
        rel = c[2:]
        p = os.path.join(APP, "index.html" if rel == "" else rel)
        if not os.path.isfile(p):
            missing.append(c)
    check(not missing, "sw.js CORE 가 가리키는 파일 모두 존재 (누락 %s)" % missing)
    check(all(not c.startswith("http") for c in core), "sw.js CORE 는 상대 경로만 (외부 없음)")

    man = json.loads(read(os.path.join(APP, "manifest.json")))
    check(man.get("name") == "사역 다이어리" and man.get("short_name") == "사역 다이어리", "manifest 이름 = 사역 다이어리")
    check(man.get("display") == "standalone" and man.get("start_url") == "./" and man.get("scope") == "./", "manifest standalone · start_url/scope")
    check(man.get("theme_color") == "#12233d" and man.get("background_color") == "#f5efe0", "manifest 테마 색 (#12233d / #f5efe0)")
    icons = man.get("icons", [])
    check(len(icons) == 4 and any(i.get("purpose") == "maskable" for i in icons), "manifest 아이콘 4종 + maskable")
    check(all(os.path.isfile(os.path.join(APP, i["src"])) for i in icons), "manifest 아이콘 파일 존재")
    check(not re.search(r"https?://", json.dumps(man)), "manifest 외부 URL 0")

    html = read(os.path.join(APP, "index.html"))
    priv = read(os.path.join(APP, "privacy.html"))
    check(not re.search(r"https?://", html), "index.html 에 http(s) URL 0 (완전 오프라인)")
    check(not re.search(r"https?://", priv), "privacy.html 에 http(s) URL 0")
    check(not re.search(r"<script[^>]+src=|<link[^>]+href=[\"']https?://", html), "외부 스크립트·스타일시트 0")
    for kw in ("fetch(", "XMLHttpRequest", "WebSocket", "sendBeacon", "EventSource"):
        check(kw not in html, "index.html 에 %s 없음 (네트워크 전송 0)" % kw)
    check("serviceWorker.register('./sw.js')" in html, "index.html 이 ./sw.js 서비스워커 등록")
    check("privacy.html" in html and "manifest.json" in html, "index.html 이 manifest·privacy 연결")


def offline_test(browser, base):
    ctx = browser.new_context(viewport={"width": 390, "height": 860}, locale="ko-KR", timezone_id="Asia/Seoul")
    ctx.add_init_script(MOCK_DATE)
    errs = []
    page = ctx.new_page()
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    page.goto(base + "index.html", wait_until="load")
    page.wait_for_timeout(320)
    # 온라인에서 기록 하나 저장
    page.click('.hero [data-act="new-visit"]')
    page.wait_for_timeout(240)
    page.fill('[data-bind="vf.name"]', "오프라인 저장 확인")
    page.click('[data-act="visit-save"]')
    page.wait_for_timeout(240)
    page.click('.tab[data-tab="today"]')
    page.wait_for_timeout(200)
    page.fill("#todayTodoInput", "온라인에서 더한 할 일")
    page.click('[data-act="today-todo-add"]')
    page.wait_for_timeout(200)

    ready = page.evaluate("""() => new Promise(res => {
        if (!('serviceWorker' in navigator)) return res(false);
        navigator.serviceWorker.ready.then(r => res(!!r.active)).catch(() => res(false));
    })""")
    check(ready is True, "서비스워커 등록·활성화")
    names = page.evaluate("async () => await caches.keys()")
    check(any("pastor-ministry-v1.0.0" in n for n in names), "캐시 이름 pastor-ministry-v1.0.0 (%s)" % names)
    cached = page.evaluate("""async () => {
        const keys = await caches.keys();
        if (!keys.length) return { n: 0, urls: [] };
        const c = await caches.open(keys[0]);
        const reqs = await c.keys();
        return { n: reqs.length, urls: reqs.map(r => r.url.split('/pastor-ministry/')[1] || '') };
    }""")
    check(cached["n"] >= 9, "오프라인 캐시 핵심 리소스 %d개 (≥ 9)" % cached["n"])
    need = {"index.html", "manifest.json", "privacy.html", "icons/icon-192.png", "icons/icon-512.png", "icons/icon-maskable-512.png"}
    check(need <= set(cached["urls"]), "캐시에 필수 리소스 포함 (누락 %s)" % sorted(need - set(cached["urls"])))

    ctx.set_offline(True)
    page.reload(wait_until="load")
    page.wait_for_timeout(520)
    check(page.title() == "사역 다이어리" and "오늘의 사역 다이어리" in page.inner_text("#view"), "오프라인 새로고침 렌더")
    check("온라인에서 더한 할 일" in page.inner_text(".todo-card"), "오프라인에서도 저장 기록 유지")
    ok_tabs = True
    for t, mark in (("care", "심방 · 양육"), ("cell", "셀 · 순모임"), ("year", "연간 사역"), ("prayer", "기도 · 할 일"), ("settings", "설정 · 백업"), ("today", "오늘의 사역 다이어리")):
        page.click('.tab[data-tab="%s"]' % t)
        page.wait_for_timeout(200)
        txt = page.inner_text("#view")
        if mark not in txt:
            ok_tabs = False
            print("    ↳ 오프라인 탭 실패:", t)
    check(ok_tabs, "오프라인에서 6탭 모두 렌더")
    page.click('.tab[data-tab="prayer"]')
    page.wait_for_timeout(200)
    page.fill("#prayerInput", "오프라인에서 더한 기도제목")
    page.press("#prayerInput", "Enter")
    page.wait_for_timeout(200)
    check("오프라인에서 더한 기도제목" in (page.evaluate("() => localStorage.getItem('pm.prayers')") or ""), "오프라인에서 기도제목 저장")
    page.fill("#todoInput", "오프라인에서 더한 할 일 2")
    page.click('[data-act="todo-add"]')
    page.wait_for_timeout(200)
    check("오프라인에서 더한 할 일 2" in (page.evaluate("() => localStorage.getItem('pm.todos')") or ""), "오프라인에서 할 일 저장")
    page.click('.tab[data-tab="year"]')
    page.wait_for_timeout(200)
    check("2027년 1월" in page.inner_text(".cal-title"), "오프라인 달력 렌더")
    ctx.set_offline(False)
    check(len(errs) == 0, "오프라인 세션 콘솔·페이지 에러 0 (%s)" % errs[:3])
    ctx.close()


def backup_test(browser, base):
    ctx = browser.new_context(viewport={"width": 390, "height": 860}, locale="ko-KR", timezone_id="Asia/Seoul")
    ctx.add_init_script(MOCK_DATE)
    page = ctx.new_page()
    page.goto(base + "index.html", wait_until="load")
    page.wait_for_timeout(320)
    page.evaluate("() => localStorage.clear()")
    page.reload(wait_until="load")
    page.wait_for_timeout(320)
    # 간단히 UI 로 심방 1 · 할일 1 · 기도 1
    page.click('.hero [data-act="new-visit"]')
    page.wait_for_timeout(220)
    page.fill('[data-bind="vf.name"]', "백업테스트 권사")
    page.fill('[data-bind="vf.counsel"]', "함께 기도했다.")
    page.fill('[data-change="vf.followUp"]', "2027-01-18")
    page.wait_for_timeout(120)
    page.click('[data-act="visit-save"]')
    page.wait_for_timeout(240)
    page.click('.tab[data-tab="today"]')
    page.wait_for_timeout(200)
    page.fill("#todayTodoInput", "백업테스트 할 일")
    page.click('[data-act="today-todo-add"]')
    page.wait_for_timeout(200)
    page.click('.tab[data-tab="prayer"]')
    page.wait_for_timeout(200)
    page.fill("#prayerInput", "백업테스트 기도제목")
    page.press("#prayerInput", "Enter")
    page.wait_for_timeout(220)
    page.click('.tab[data-tab="settings"]')
    page.wait_for_timeout(200)
    page.click('[data-act="set-theme"][data-theme="light"]')
    page.wait_for_timeout(180)

    tmpdir = tempfile.mkdtemp(prefix="pm-review3-")
    with page.expect_download(timeout=8000) as dlinfo:
        page.click('[data-act="export-json"]')
    dl = dlinfo.value
    bkpath = os.path.join(tmpdir, dl.suggested_filename)
    dl.save_as(bkpath)
    check(dl.suggested_filename == "pastor-ministry-backup-20270110.json", "백업 파일명 (%s)" % dl.suggested_filename)
    bk = json.load(open(bkpath, encoding="utf-8"))
    check(bk.get("app") == "pastor-ministry" and bk.get("appVersion") == "1.0.0" and bk.get("version") == 1 and "exportedAt" in bk, "백업 메타 4필드")
    d = bk["data"]
    check(set(d) == {"visits", "disciples", "groups", "meetings", "events", "prayers", "todos", "settings"}, "백업 data 8컬렉션")
    v = d["visits"][0]
    check(v["name"] == "백업테스트 권사" and v["followUp"] == "2027-01-18" and v["type"] == "가정", "백업 심방 내용 보존")
    check(d["todos"][0]["text"] == "백업테스트 할 일" and d["todos"][0]["due"] == "2027-01-10", "백업 할 일 내용 보존")
    check(d["prayers"][0]["text"] == "백업테스트 기도제목" and d["prayers"][0]["answered"] is False, "백업 기도 내용 보존")

    bad = os.path.join(tmpdir, "bad.json")
    open(bad, "w", encoding="utf-8").write('{"hello":"world"}')
    page.set_input_files("#importFile", bad)
    page.wait_for_timeout(240)
    check("백업 파일이 아니에요" in page.inner_text("#toast"), "잘못된 백업 파일 거부")
    other = os.path.join(tmpdir, "church-diary-backup.json")
    open(other, "w", encoding="utf-8").write('{"app":"church-diary","version":1,"data":{"visits":[{"name":"x"}],"todos":[{"text":"y"}]}}')
    page.set_input_files("#importFile", other)
    page.wait_for_timeout(240)
    check("백업 파일이 아니에요" in page.inner_text("#toast") and page.evaluate("() => JSON.parse(localStorage.getItem('pm.todos')||'[]').length") == 1, "다른 앱(교회 다이어리) 백업 거부 · 기존 기록 유지")
    noapp = os.path.join(tmpdir, "noapp.json")
    open(noapp, "w", encoding="utf-8").write('{"data":{"visits":[{"name":"x"}]}}')
    page.set_input_files("#importFile", noapp)
    page.wait_for_timeout(240)
    check("백업 파일이 아니에요" in page.inner_text("#toast"), "app 표시 없는 JSON 거부")
    empty = os.path.join(tmpdir, "empty.json")
    open(empty, "w", encoding="utf-8").write('{"app":"pastor-ministry","version":1,"data":{"visits":[],"todos":[]}}')
    page.set_input_files("#importFile", empty)
    page.wait_for_timeout(240)
    check("불러올 기록이 없어요" in page.inner_text("#toast"), "기록 없는 사역 다이어리 백업 거부")

    # 2단계 초기화
    page.click('[data-act="reset-all"]')
    page.wait_for_timeout(180)
    s1 = page.inner_text("#sheet")
    check("모든 기록 지우기 (1/2)" in s1, "초기화 1단계 확인 시트")
    page.click('[data-act="confirm-ok"]')
    page.wait_for_timeout(180)
    s2 = page.inner_text("#sheet")
    check("모든 기록 지우기 (2/2)" in s2, "초기화 2단계 확인 시트")
    page.click('[data-act="confirm-ok"]')
    page.wait_for_timeout(240)
    left = page.evaluate("() => ['visits','disciples','groups','meetings','events','prayers','todos'].filter(k => localStorage.getItem('pm.'+k) !== null)")
    check(left == [], "2단계 초기화 후 7개 기록 키 삭제 (%s)" % left)
    check(page.evaluate("() => localStorage.getItem('pm.settings')") == '{"theme":"light"}', "초기화 후에도 테마 설정 유지 (light)")

    page.set_input_files("#importFile", bkpath)
    page.wait_for_timeout(300)
    st = page.inner_text("#sheet")
    check("백업 불러오기" in st and "심방 1건" in st and "기도 1개" in st and "할 일 1개" in st, "복원 확인 시트 기록 수 안내")
    page.click('[data-act="confirm-ok"]')
    page.wait_for_timeout(300)
    check("백업을 불러왔어요" in page.inner_text("#toast"), "복원 완료 토스트")
    restored = page.evaluate("() => ({ v: JSON.parse(localStorage.getItem('pm.visits')||'[]'), t: JSON.parse(localStorage.getItem('pm.todos')||'[]'), p: JSON.parse(localStorage.getItem('pm.prayers')||'[]') })")
    check(len(restored["v"]) == 1 and restored["v"][0]["name"] == "백업테스트 권사" and restored["v"][0]["followUp"] == "2027-01-18", "복원: 심방")
    check(len(restored["t"]) == 1 and restored["t"][0]["text"] == "백업테스트 할 일" and len(restored["p"]) == 1, "복원: 할 일·기도")
    ctx.close()


def share_test(browser, base):
    ctx = browser.new_context(viewport={"width": 390, "height": 860}, locale="ko-KR", timezone_id="Asia/Seoul")
    ctx.add_init_script(MOCK_DATE)
    ctx.add_init_script(MOCK_CLIP)
    page = ctx.new_page()
    page.goto(base + "index.html", wait_until="load")
    page.wait_for_timeout(320)
    page.evaluate("""() => {
      localStorage.clear();
      localStorage.setItem('pm.visits', JSON.stringify([{ id:'v1', name:'홍길동 집사', type:'병원', date:'2027-01-09', passage:'시편 23편 1-3절 <b>참조</b>', counsel:'수술 앞둔 가정과 기도했다.', prayer:'수술 회복', followUp:'2027-01-13', followDone:false, createdAt:1 }]));
      localStorage.setItem('pm.groups', JSON.stringify([{ id:'c1', name:'소망 목장', leader:'이목자', meet:'금 19:30', members:[{id:'m1',name:'가'},{id:'m2',name:'나'},{id:'m3',name:'다'}], createdAt:1 }]));
      localStorage.setItem('pm.meetings', JSON.stringify([{ id:'me1', groupId:'c1', date:'2027-01-10', present:['m1','m2'], absentNote:{m3:'시험'}, share:'마태복음 5장 팔복을 나눴다.', prayer:'가정에 평안', createdAt:1 }]));
      localStorage.setItem('pm.prayers', JSON.stringify([{ id:'p1', text:'설교 준비', answered:false, answeredAt:'', createdAt:'2027-01-08' }, { id:'p2', text:'회복', answered:true, answeredAt:'2027-01-10', createdAt:'2027-01-05' }]));
      localStorage.setItem('pm.todos', JSON.stringify([{ id:'t1', text:'심방 준비', due:'2027-01-10', cat:'심방', imp:true, done:false, doneAt:'', createdAt:1 }]));
    }""")
    page.reload(wait_until="load")
    page.wait_for_timeout(380)

    # ① 심방 기록
    page.click('.tab[data-tab="care"]')
    page.wait_for_timeout(220)
    page.locator('[data-act="share-visit"]').first.click()
    page.wait_for_timeout(220)
    clip = page.evaluate("() => window.__clip")
    check(clip is not None and clip.splitlines()[0] == "🕊 심방 기록 · 병원", "공유① 심방 기록 헤더")
    check("🏠 홍길동 집사 (병원 심방)" in clip and "📖 본문: 시편 23편 1-3절 <b>참조</b>" in clip and "✍ 권면" in clip and "🙏 기도제목" in clip and "📅 후속 방문: 2027년 1월 13일" in clip, "공유① 심방 기록 필드 (이름·본문·권면·기도·후속)")
    check(clip.count("━━━━━━━━━━━━") == 1 and "<b>참조</b>" in clip, "공유① 구분선 1개 · 사용자가 적은 문자 그대로")
    check("공유 내용을 복사했어요" in page.inner_text("#toast"), "공유 클립보드 폴백 토스트")

    # ② 셀 모임 나눔
    page.click('.tab[data-tab="cell"]')
    page.wait_for_timeout(220)
    page.locator('[data-act="share-meeting"]').first.click()
    page.wait_for_timeout(220)
    clip = page.evaluate("() => window.__clip")
    check(clip.splitlines()[0] == "🌿 소망 목장 모임 나눔", "공유② 셀 모임 헤더")
    check("🗓 2027년 1월 10일 (주일) · 인도 이목자" in clip and "👥 출석 2/3 · 결석 다(시험)" in clip, "공유② 날짜·인도·출석·결석 메모")
    check("💬 나눔" in clip and "마태복음 5장 팔복을 나눴다." in clip and "🙏 기도제목" in clip and "가정에 평안" in clip, "공유② 나눔·기도제목 섹션")

    # ③ 오늘의 사역 요약
    page.click('.tab[data-tab="today"]')
    page.wait_for_timeout(220)
    page.click('.hero [data-act="share-today"]')
    page.wait_for_timeout(220)
    clip = page.evaluate("() => window.__clip")
    check(clip.splitlines()[0] == "📋 오늘의 사역 요약", "공유③ 오늘의 사역 요약 헤더")
    check("🗓 2027년 1월 10일 (주일)" in clip and "⛪ 예수 수세 주일" in clip, "공유③ 날짜·오늘 절기")
    check("✅ 오늘 할 일 1개" in clip and "⭐ 심방 준비 [심방]" in clip, "공유③ 오늘 할 일 (★중요·카테고리)")
    check("🚪 다가오는 심방" in clip and "1.13 홍길동 집사 (병원) D-3" in clip, "공유③ 다가오는 심방 D-day")
    check("🙏 중보기도" in clip and "· 설교 준비" in clip and "회복" not in clip.split("🙏 중보기도")[1], "공유③ 기도 중인 제목만")

    # ④ 중보기도 목록
    page.click('.tab[data-tab="prayer"]')
    page.wait_for_timeout(220)
    page.click('[data-act="share-prayer"]')
    page.wait_for_timeout(220)
    clip = page.evaluate("() => window.__clip")
    check(clip.splitlines()[0] == "🙏 사역 중보기도" and "기도 중 1 · 응답 1" in clip, "공유④ 중보기도 헤더·집계")
    check("기도 중\n· 설교 준비" in clip and "응답\n· 회복 (2027.01.10)" in clip, "공유④ 기도 중/응답 목록·응답일")
    ctx.close()


PAYLOAD_KEYS = {"v", "ts", "today", "dateLabel", "event", "dday", "todos", "todoOpen", "todayTodoOpen",
                "visitName", "visitType", "visitDate", "visitDday", "visitCount", "prayerOpen", "prayerAnswered",
                "growthActive", "cellName", "cellMeet", "cellMembers"}


def widget_test(browser, base):
    # 1) 웹앱 페이로드 + 위젯 탭 이동
    ctx = browser.new_context(viewport={"width": 390, "height": 860}, locale="ko-KR", timezone_id="Asia/Seoul")
    ctx.add_init_script(MOCK_DATE)
    page = ctx.new_page()
    page.goto(base + "index.html", wait_until="load")
    page.wait_for_timeout(320)
    page.evaluate("""() => {
      localStorage.clear();
      localStorage.setItem('pm.visits', JSON.stringify([{ id:'v1', name:'다음심방 성도', type:'가정', date:'2027-01-08', passage:'', counsel:'', prayer:'', followUp:'2027-01-12', followDone:false, createdAt:1 }]));
      localStorage.setItem('pm.todos', JSON.stringify([{ id:'t1', text:'오늘 할 일', due:'2027-01-10', cat:'심방', imp:true, done:false, doneAt:'', createdAt:1 }, { id:'t2', text:'나중 할 일', due:'2027-01-20', cat:'행정', imp:false, done:false, doneAt:'', createdAt:2 }]));
      localStorage.setItem('pm.prayers', JSON.stringify([{ id:'p1', text:'기도', answered:false, answeredAt:'', createdAt:'2027-01-01' }]));
      localStorage.setItem('pm.disciples', JSON.stringify([{ id:'d1', name:'양육', course:'제자훈련', total:4, steps:[{done:true,at:'2027-01-01'},{done:false,at:''},{done:false,at:''},{done:false,at:''}], start:'2027-01-01', memo:'', createdAt:1 }]));
      localStorage.setItem('pm.groups', JSON.stringify([{ id:'c1', name:'은혜 목장', leader:'리더', meet:'금 19:30', members:[{id:'m1',name:'가'},{id:'m2',name:'나'}], createdAt:1 }]));
      localStorage.setItem('pm.events', JSON.stringify([{ id:'e1', date:'2027-01-10', title:'일정', kind:'교회', memo:'', createdAt:1 }]));
    }""")
    page.reload(wait_until="load")
    page.wait_for_timeout(380)
    wp = page.evaluate("() => window.__ministryWidgetPayload()")
    check(set(wp.keys()) == PAYLOAD_KEYS, "위젯 페이로드 키 20개 정확 (차이 %s)" % sorted(set(wp.keys()) ^ PAYLOAD_KEYS))
    check(wp["today"] == "2027-01-10" and wp["dateLabel"] == "1월 10일 주일" and "예수 수세 주일" in wp["event"] and wp["dday"] == "2027년 · 10일째 / 365일", "페이로드: 날짜·절기·D-day")
    check(wp["todoOpen"] == 2 and wp["todayTodoOpen"] == 1, "페이로드: 전체 할 일 2 · 오늘 할 일 1")
    check(wp["todos"][0]["text"] == "오늘 할 일" and wp["todos"][0]["imp"] is True and wp["todos"][0]["due"] == "2027-01-10", "페이로드: 할 일 항목 (중요 먼저·due)")
    check(wp["visitName"] == "다음심방 성도" and wp["visitType"] == "가정" and wp["visitDate"] == "2027-01-12" and wp["visitDday"] == "D-2" and wp["visitCount"] == 1, "페이로드: 다음 심방 (D-2)")
    check(wp["prayerOpen"] == 1 and wp["prayerAnswered"] == 0 and wp["growthActive"] == 1, "페이로드: 기도·양육 집계")
    check(wp["cellName"] == "은혜 목장" and wp["cellMeet"] == "금 19:30" and wp["cellMembers"] == 2, "페이로드: 셀 요약")

    opened = {}
    for t, mark in (("care", "심방 · 양육"), ("cell", "셀 · 순모임"), ("year", "연간 사역"), ("prayer", "기도 · 할 일"), ("settings", "설정 · 백업"), ("today", "오늘의 사역 다이어리")):
        r = page.evaluate("(t) => window.__ministryOpenTab(t)", t)
        page.wait_for_timeout(180)
        opened[t] = bool(r) and mark in page.inner_text("#view")
    check(all(opened.values()), "위젯 탭 이동 __ministryOpenTab 6화면 (%s)" % opened)
    check(page.evaluate("() => window.__ministryOpenTab('nope')") is False, "알 수 없는 탭 이름은 false")
    ctx.close()

    # 2) widget-sync.js 안전망: 네이티브 목으로 앱 계산값과 비교
    ctx2 = browser.new_context(viewport={"width": 390, "height": 860}, locale="ko-KR", timezone_id="Asia/Seoul")
    ctx2.add_init_script(MOCK_DATE)
    ctx2.add_init_script(NATIVE_MOCK)
    page2 = ctx2.new_page()
    page2.goto(base + "index.html", wait_until="load")
    page2.wait_for_timeout(320)
    page2.evaluate("""() => {
      localStorage.clear();
      localStorage.setItem('pm.visits', JSON.stringify([{ id:'v1', name:'위젯 성도', type:'병원', date:'2027-01-08', passage:'', counsel:'', prayer:'', followUp:'2027-01-13', followDone:false, createdAt:1 }]));
      localStorage.setItem('pm.todos', JSON.stringify([{ id:'t1', text:'위젯 할 일', due:'2027-01-10', cat:'심방', imp:false, done:false, doneAt:'', createdAt:1 }]));
      localStorage.setItem('pm.prayers', JSON.stringify([{ id:'p1', text:'p', answered:false, answeredAt:'', createdAt:'2027-01-01' }]));
      localStorage.setItem('pm.groups', JSON.stringify([{ id:'c1', name:'은혜 목장', leader:'', meet:'금 19:30', members:[{id:'m1',name:'가'}], createdAt:1 }]));
    }""")
    page2.reload(wait_until="load")
    page2.wait_for_timeout(500)
    app_payload = page2.evaluate("() => window.__ministryWidgetPayload()")
    ws = read(os.path.join(KIT, "android-overlay", "app", "src", "main", "assets", "widget-sync.js"))
    page2.evaluate("() => { window.__nativeCalls = []; }")
    page2.evaluate("(src) => { (new Function(src))(); }", ws)
    page2.wait_for_timeout(200)
    calls = page2.evaluate("() => window.__nativeCalls")
    syncs = [c for c in calls if c.get("m") == "syncWidget"]
    check(len(syncs) == 1, "widget-sync.js → MinistryBridge.syncWidget 호출")
    p = syncs[0]["payload"] if syncs else {}
    same_keys = ("today", "dateLabel", "todos", "todoOpen", "visitName", "visitType", "visitDate", "visitDday", "visitCount", "prayerOpen", "prayerAnswered", "growthActive", "cellName", "cellMeet", "cellMembers")
    diff = [k for k in same_keys if p.get(k) != app_payload.get(k)]
    check(not diff, "widget-sync.js 페이로드 = 앱 widgetPayload() (차이 %s)" % diff)
    check(p.get("todayTodoOpen") == app_payload.get("todayTodoOpen"), "widget-sync.js 오늘 할 일 수 일치")
    # 네이티브 공유 브릿지
    page2.evaluate("() => window.__ministryShareText('제목', '본문 텍스트')")
    page2.wait_for_timeout(200)
    calls = page2.evaluate("() => window.__nativeCalls")
    sh = [c for c in calls if c.get("m") == "shareText"]
    check(len(sh) == 1 and sh[0]["title"] == "제목" and sh[0]["text"] == "본문 텍스트", "네이티브 shareText 브릿지 호출")
    ctx2.close()

    # 3) check-widgets.py
    r = subprocess.run([sys.executable, os.path.join(HERE, "check-widgets.py")], capture_output=True, text=True)
    check(r.returncode == 0 and "모두 통과" in r.stdout, "check-widgets.py 통과 (RemoteViews 안전 태그·리시버·브릿지)")
    print(r.stdout.strip())


def main():
    print("== 검수 3: 오프라인 · 백업 · 공유 4종 · 위젯 (독립) ==")
    static_checks()
    srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=APPS))
    base = "http://127.0.0.1:%d/pastor-ministry/" % srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            offline_test(b, base)
            backup_test(b, base)
            share_test(b, base)
            widget_test(b, base)
            b.close()
    finally:
        srv.shutdown()
    passed = sum(1 for ok, _ in RESULTS if ok)
    failed = [m for ok, m in RESULTS if not ok]
    print("\n검수 3 결과: %d / %d PASS, %d FAIL" % (passed, len(RESULTS), len(failed)))
    if failed:
        for m in failed:
            print("  -", m)
        sys.exit(1)
    print("검수 3 전체 통과 ✅")


if __name__ == "__main__":
    main()
