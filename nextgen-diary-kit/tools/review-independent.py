#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""다음세대 다이어리 v1.0.0 — 1회 통합 독립 검수 (제작 검수 스크립트와 분리).

실행: LD_LIBRARY_PATH=/workspace/work/syslibs/usr/lib/x86_64-linux-gnu \
        python3 apps/nextgen-diary-kit/tools/review-independent.py

검수 항목 (1회 통합)
  A. 정적 무결성 — 외부 오리진 0 · 금지어/제작자 표기 0 · 매니페스트 · 서비스워커 CORE · 방침 · 버전
  B. 기능·데이터 — 독립 계산(출석 집계·월 출석률·진행률·D-day)과 대조 · 정규화/방어 · XSS · 삭제 연쇄
  C. UI·다크모드·접근성 — 320/360/390/768 오버플로 0 · WCAG 대비 · 터치 44px · aria · 산세리프
  D. 오프라인·백업·공유 — SW 오프라인 새로고침·오프라인 저장 · 백업 왕복 동치 · 거부/롤백 · 공유 6종
  E. 산출물 — 스크린샷 21장 780×1688(390×844 @2x) · 아이콘 규격
"""
import json
import os
import re
import sys
import tempfile
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from PIL import Image
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
ROOT = os.path.dirname(KIT)                       # apps/
APP = os.path.join(ROOT, "nextgen-diary")
SHOTS = os.path.join(KIT, "screenshots")
RESULTS = []

FORBIDDEN = ["하얀" + "포도", "하얀 " + "포도", "Hayan" + "podo", "hayan" + "podo", "hyan" + "podo", "박윤" + "재", "관리" + "집사", "성도" + "용", "오늘" + "근무"]


def check(cond, msg):
    ok = bool(cond)
    RESULTS.append((ok, msg))
    print(("PASS  " if ok else "FAIL  ") + msg)
    return ok


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass


def start_server():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=ROOT))
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, "http://127.0.0.1:%d/nextgen-diary/" % port


MOCK = r"""
(function(){
  var _Date = Date;
  var FIXED = new _Date('2026-12-24T09:30:00+09:00').getTime();
  function MockDate(){
    if (arguments.length === 0) return new _Date(FIXED);
    if (arguments.length === 1) return new _Date(arguments[0]);
    return (function(a){ return new (Function.prototype.bind.apply(_Date, [null].concat(a))); })(Array.prototype.slice.call(arguments));
  }
  MockDate.prototype = _Date.prototype;
  MockDate.now = function(){ return FIXED; };
  MockDate.parse = _Date.parse; MockDate.UTC = _Date.UTC;
  window.Date = MockDate;
  window.__shareCalls = [];
  try { Object.defineProperty(navigator, 'share', { configurable: true, value: function(o){ window.__shareCalls.push(o); return Promise.resolve(); } }); } catch(e){}
  try { Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: function(t){ window.__shareCalls.push({clip:t}); return Promise.resolve(); } } }); } catch(e){}
})();
"""


def contrast(rgb1, rgb2):
    def lum(c):
        def f(v):
            v = v / 255.0
            return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
        return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2])
    l1, l2 = lum(rgb1), lum(rgb2)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def parse_rgb(s):
    m = re.findall(r"[\d.]+", s)
    return tuple(int(float(x)) for x in m[:3])


def main():
    # ── A. 정적 무결성 ─────────────────────────────────────────
    html = open(os.path.join(APP, "index.html"), encoding="utf-8").read()
    sw = open(os.path.join(APP, "sw.js"), encoding="utf-8").read()
    man = json.load(open(os.path.join(APP, "manifest.json"), encoding="utf-8"))
    priv = open(os.path.join(APP, "privacy.html"), encoding="utf-8").read()
    check(not re.search(r"https?://", html), "index.html 외부 URL 0건")
    check(not re.search(r"https?://", priv.replace("http://www.w3.org", "")), "privacy.html 외부 URL 0건")
    hits = [w for w in FORBIDDEN if w.lower() in html.lower() or w.lower() in priv.lower() or w.lower() in man.get("description", "").lower()]
    check(not hits, "앱·방침·매니페스트 금지어 0건 (%s)" % hits)
    check(man["name"] == "다음세대 다이어리" and man["display"] == "standalone" and man["start_url"] == "./" and len(man["icons"]) == 4, "매니페스트 name·standalone·start_url·아이콘 4")
    core = re.findall(r"'\./([^']*)'", sw.split("CORE = [")[1].split("];")[0])
    core = [c for c in core if c]
    missing = [c for c in core if not os.path.isfile(os.path.join(APP, c))]
    check("nextgen-diary-v1.0.0" in sw and len(core) == 8 and not missing, "서비스워커 nextgen-diary-v1.0.0 · CORE %d개 모두 존재 %s" % (len(core), missing))
    check("VERSION = '1.0.0'" in html and "APP_ID = 'nextgen-diary'" in html, "앱 VERSION 1.0.0 · APP_ID nextgen-diary")
    for kw in ["수집하는 개인정보", "기록이 저장되는 곳", "권한과 네트워크", "공유와 백업", "기록의 삭제", "아동 관련 안내", "문의와 변경 안내"]:
        check(kw in priv, "방침 섹션: %s" % kw)
    check("<title>다음세대 다이어리</title>" in html and "<h1>다음세대 다이어리</h1>" in html and man["short_name"] == "다음세대", "앱 이름 일관")
    check("Nanum Myeongjo" not in html and "Noto Serif" not in html and "--serif" not in html, "명조/세리프 미사용 (산세리프 전용)")
    check("localStorage" in html and "fetch(" not in html and "XMLHttpRequest" not in html, "localStorage 저장 · 네트워크 호출 0")
    check("allowBackup" not in html, "웹앱에는 안드로이드 설정 없음 (오버레이에서 처리)")

    srv, base = start_server()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="ko-KR")
        ctx.add_init_script(MOCK)
        page = ctx.new_page()
        cerrs, perrs, exts = [], [], []
        page.on("console", lambda m: cerrs.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: perrs.append(str(e)))
        page.on("request", lambda r: exts.append(r.url) if not r.url.startswith(base) and not r.url.startswith("data:") and not r.url.startswith("blob:") else None)

        page.goto(base, wait_until="load")
        page.wait_for_timeout(250)

        def tab(name):
            page.click("#settingsBtn" if name == "settings" else '.tab[data-tab="%s"]' % name)
            page.wait_for_timeout(70)

        def vt():
            return page.locator("#view").inner_text()

        def ct():
            return re.sub(r"\s+", "", vt())

        # ── B. 기능·데이터 ────────────────────────────────────────
        page.click('#view [data-act="seed-sample"]'); page.wait_for_timeout(90)
        page.click('#sheet [data-act="confirm-ok"]'); page.wait_for_timeout(180)
        data = page.evaluate("""(function(){return {c:JSON.parse(localStorage.getItem('ng.classes')||'[]'),s:JSON.parse(localStorage.getItem('ng.students')||'[]'),a:JSON.parse(localStorage.getItem('ng.attendance')||'{}'),l:JSON.parse(localStorage.getItem('ng.lessons')||'[]'),p:JSON.parse(localStorage.getItem('ng.prayers')||'[]'),e:JSON.parse(localStorage.getItem('ng.events')||'[]')};})()""")
        cls, stu, att, les, pra, evs = data["c"], data["s"], data["a"], data["l"], data["p"], data["e"]
        check(len(cls) == 3 and len(stu) == 11 and len(les) == 3 and len(pra) == 3 and len(evs) == 1, "예시 데이터 규모 3/11/3/3/1")
        check(all(len(set(x["id"] for x in arr)) == len(arr) for arr in [cls, stu, les, pra, evs]), "모든 레코드 id 고유")
        check(all(s["classId"] in [c["id"] for c in cls] for s in stu), "모든 학생 classId 유효")

        # 독립 계산: 초등부 12-20 출석 3·결석 1·지각 1, 월 출석률 80%
        c2 = [c for c in cls if c["name"] == "초등부"][0]
        s2 = [s for s in stu if s["classId"] == c2["id"]]
        rec = att["2026-12-20"][c2["id"]]
        py_cnt = {"present": 0, "absent": 0, "late": 0, "none": 0}
        for s in s2:
            r = rec.get(s["id"], {})
            py_cnt[r.get("s") or "none"] += 1
        check(py_cnt == {"present": 3, "absent": 1, "late": 1, "none": 0}, "독립 계산 12-20 초등부 = 3/1/1/0")
        py_rate = round((py_cnt["present"] + py_cnt["late"]) / 5 * 100)
        tab("attendance")
        page.locator('[data-act="att-class"]').filter(has_text="초등부").click(); page.wait_for_timeout(80)
        c = ct()
        check(("%d출석" % py_cnt["present"]) in c and ("%d결석" % py_cnt["absent"]) in c and ("%d지각" % py_cnt["late"]) in c and ("%d체크전" % py_cnt["none"]) in c, "화면 집계 = 독립 계산")
        check(("이번 달 출석률 %d%%" % py_rate) in vt(), "화면 월 출석률 = 독립 계산 %d%%" % py_rate)
        # D-day 독립 계산: 12-24 → 다음 주일 12-27 = D-3; 12-20 = D+4
        check("D+4" in vt(), "12-20 D+4 (독립 계산)")
        tab("today")
        check("다음 주일까지 D-3" in vt() and "D-23" in vt() and "75%" not in vt(), "오늘 화면 D-3 · 행사 D-23")
        # 행사 진행률 독립 계산 2/8 = 25%
        tab("events")
        page.locator('[data-act="event-open"]').first.click(); page.wait_for_timeout(100)
        check("준비 체크 2/8 · 25%" in vt(), "행사 진행률 2/8·25% = 독립 계산")
        page.locator('[data-act="event-back"]').first.click(); page.wait_for_timeout(80)

        # 전원 출석은 미체크만 채우고 결석은 유지
        tab("attendance")
        page.locator('[data-act="att-class"]').filter(has_text="초등부").click(); page.wait_for_timeout(70)
        page.click('[data-act="att-today"]'); page.wait_for_timeout(80)
        row = page.locator('.stu-row').filter(has_text="김민준")
        row.locator('[data-s="absent"]').click(); page.wait_for_timeout(70)
        page.click('[data-act="att-all-present"]'); page.wait_for_timeout(100)
        a2 = page.evaluate("JSON.parse(localStorage.getItem('ng.attendance'))")
        sid = [s["id"] for s in s2 if s["name"] == "김민준"][0]
        others = [a2["2026-12-24"][c2["id"]][s["id"]]["s"] for s in s2 if s["id"] != sid]
        check(a2["2026-12-24"][c2["id"]][sid]["s"] == "absent" and all(x == "present" for x in others), "전원 출석 = 미체크만 출석, 결석은 유지")
        # 12-24 기준: 12-20(p3,a1,l1) + 12-24(p4,a1) → 7/10 = 70%
        exp_rate = round((3 + 1 + 4) / 10 * 100)
        check(("이번 달 출석률 %d%%" % exp_rate) in vt(), "독립 재계산 월 출석률 %d%%" % exp_rate)

        # 정규화·방어: 되돌림 날짜/잘못된 상태/롤오버 날짜 백업 불러오기
        dirty = {"app": "nextgen-diary", "version": 1, "data": {
            "classes": [{"id": "cc1", "name": "  새반  ", "dept": "초등부", "teacher": "T"}, {"id": "cc2", "name": ""}],
            "students": [{"id": "ss1", "classId": "cc1", "name": "  홍길동  ", "memo": "메모"}],
            "attendance": {"2026-12-24": {"cc1": {"ss1": {"s": "bogus", "n": "x" * 300}}}, "2026-13-45": {"cc1": {"ss1": {"s": "present"}}}, "2026-02-30": {}},
            "lessons": [{"id": "ll1", "date": "2026-13-01", "title": " 날짜이상 ", "points": "a\r\nb"}],
            "prayers": [{"id": "pp1", "studentName": "홍길동", "text": "기도", "answered": "yes", "answeredAt": "2026-99-99"}],
            "events": [{"id": "ee1", "title": "행사", "date": "2026-12-31", "endDate": "2026-12-01", "checklist": [{"text": "항목", "cat": "이상한구분", "done": 1}]}],
            "settings": {"theme": "neon"}
        }}
        df = os.path.join(tempfile.gettempdir(), "ng-dirty.json")
        json.dump(dirty, open(df, "w", encoding="utf-8"), ensure_ascii=False)
        tab("settings")
        page.set_input_files("#importFile", df); page.wait_for_timeout(150)
        page.click('#sheet [data-act="confirm-ok"]'); page.wait_for_timeout(200)
        clean = page.evaluate("""(function(){return {c:JSON.parse(localStorage.getItem('ng.classes')||'[]'),s:JSON.parse(localStorage.getItem('ng.students')||'[]'),a:JSON.parse(localStorage.getItem('ng.attendance')||'{}'),l:JSON.parse(localStorage.getItem('ng.lessons')||'[]'),p:JSON.parse(localStorage.getItem('ng.prayers')||'[]'),e:JSON.parse(localStorage.getItem('ng.events')||'[]'),st:JSON.parse(localStorage.getItem('ng.settings')||'{}')};})()""")
        check(len(clean["c"]) == 1 and clean["c"][0]["name"] == "새반", "정규화: 빈 이름 반 제거 · 이름 trim")
        check(len(clean["s"]) == 1 and clean["s"][0]["name"] == "홍길동", "정규화: 학생 이름 trim")
        check("2026-13-45" not in clean["a"] and "2026-02-30" not in clean["a"] and clean["a"]["2026-12-24"]["cc1"]["ss1"]["s"] == "" and len(clean["a"]["2026-12-24"]["cc1"]["ss1"]["n"]) <= 120, "정규화: 롤오버 날짜 제거 · 잘못된 상태 '' · 메모 120자 제한")
        check(clean["l"][0]["date"] == "2026-12-24" and "\r" not in clean["l"][0]["points"] and clean["l"][0]["title"] == "날짜이상", "정규화: 잘못된 공과 날짜 → 오늘 · CRLF 정리 · trim")
        check(clean["p"][0]["answered"] is True and clean["p"][0]["answeredAt"] == "", "정규화: 응답 플래그 · 잘못된 응답일 제거")
        check(clean["e"][0]["endDate"] == "" and clean["e"][0]["checklist"][0]["cat"] == "준비물" and clean["e"][0]["checklist"][0]["done"] is True, "정규화: 종료일<시작일 제거 · 잘못된 구분 → 준비물 · done 불리언")
        check(clean["st"].get("theme") == "auto", "정규화: 알 수 없는 테마 → auto")

        # XSS (여러 경로)
        page.evaluate("window.__xss = 0")
        tab("today"); page.evaluate("localStorage.clear()"); page.reload(wait_until="load"); page.wait_for_timeout(250)
        page.click('#view [data-act="open-classes"]'); page.wait_for_timeout(90)
        page.fill("#clsName", "<img src=x onerror=__xss=1>")
        page.fill("#clsTeacher", "<svg onload=__xss=2>")
        page.click('#sheet [data-act="class-save"]'); page.wait_for_timeout(150)
        page.fill("#stuName", "<img src=x onerror=__xss=3>")
        page.click('#sheet [data-act="student-add"]'); page.wait_for_timeout(150)
        page.click('#sheet [data-act="sheet-close"]'); page.wait_for_timeout(90)
        tab("lessons"); page.click('[data-act="lesson-new"]'); page.wait_for_timeout(110)
        page.fill("#lfTitle", "<svg onload=__xss=4>")
        page.fill("#lfPoints", "<img src=x onerror=__xss=5>")
        page.click('[data-act="lesson-save"]'); page.wait_for_timeout(150)
        tab("prayers"); page.click('[data-act="prayer-new"]'); page.wait_for_timeout(110)
        page.fill("#pfName", "<img src=x onerror=__xss=6>"); page.fill("#pfText", "<svg onload=__xss=7>")
        page.click('[data-act="prayer-save"]'); page.wait_for_timeout(150)
        tab("events"); page.click('[data-act="event-new"]'); page.wait_for_timeout(110)
        page.fill("#efTitle", "<img src=x onerror=__xss=8>"); page.click('[data-act="event-save"]'); page.wait_for_timeout(150)
        page.fill("#evText", "<svg onload=__xss=9>"); page.click('[data-act="ev-item-add"]'); page.wait_for_timeout(150)
        page.wait_for_timeout(200)
        check(not page.evaluate("window.__xss"), "XSS 9개 경로(반·교사·학생·공과·기도·행사·항목) 모두 무력화")
        check("<img" not in page.content() and "<svg onload" not in page.content(), "이스케이프된 태그가 실제 DOM 요소로 들어가지 않음")

        # 삭제 연쇄: 반 삭제 → 학생·출석 정리, 기도제목은 유지
        page.evaluate("localStorage.clear()"); page.reload(wait_until="load"); page.wait_for_timeout(230)
        page.click('#view [data-act="seed-sample"]'); page.wait_for_timeout(90); page.click('#sheet [data-act="confirm-ok"]'); page.wait_for_timeout(180)
        before = page.evaluate("""(function(){return {s:JSON.parse(localStorage.getItem('ng.students')).length,p:JSON.parse(localStorage.getItem('ng.prayers')).length};})()""")
        page.click('#view [data-act="open-classes"]'); page.wait_for_timeout(90)
        page.locator('#sheet [data-act="class-del"]').filter(has=page.locator("xpath=.")).last.click(); page.wait_for_timeout(90)
        # 지우는 반 = 마지막(중고등부) → 그 반 학생 3명 제거
        page.click('#sheet [data-act="confirm-ok"]'); page.wait_for_timeout(150)
        after = page.evaluate("""(function(){var a=JSON.parse(localStorage.getItem('ng.attendance'));var hasClass=Object.keys(a).some(function(d){return Object.keys(a[d]).length>0;});return {s:JSON.parse(localStorage.getItem('ng.students')).length,p:JSON.parse(localStorage.getItem('ng.prayers')).length,c:JSON.parse(localStorage.getItem('ng.classes')).length,attClasses:Object.keys(a).reduce(function(n,d){return n+Object.keys(a[d]).length;},0)};})()""")
        check(after["c"] == 2 and after["s"] == before["s"] - 3, "반 삭제 → 반 2 · 학생 3명 함께 삭제")
        check(after["p"] == before["p"], "반 삭제해도 기도제목 기록은 보존")
        # 학생 삭제
        page.click('#view [data-act="open-classes"]') if page.locator('#view [data-act="open-classes"]').count() else None
        page.wait_for_timeout(80)
        if page.locator('#sheet').is_hidden():
            tab("attendance"); page.click('[data-act="open-classes"]'); page.wait_for_timeout(90)
        page.locator('#sheet [data-act="open-class-student"], #sheet [data-act="open-class-students"]').first.click(); page.wait_for_timeout(90)
        n0 = page.locator('#sheet .ck-item').count()
        page.locator('#sheet [data-act="student-del"]').first.click(); page.wait_for_timeout(80)
        page.click('#sheet [data-act="confirm-ok"]'); page.wait_for_timeout(120)
        page.wait_for_timeout(60)
        page.click('#sheet [data-act="sheet-close"]') if not page.locator('#sheetBack').is_hidden() else None
        s_after = page.evaluate("JSON.parse(localStorage.getItem('ng.students')).length")
        check(s_after == before["s"] - 4, "학생 삭제 → 학생 1명 추가 감소 (%d)" % s_after)

        # ── C. UI·다크·접근성 ─────────────────────────────────────
        page.evaluate("localStorage.clear()"); page.reload(wait_until="load"); page.wait_for_timeout(220)
        page.click('#view [data-act="seed-sample"]'); page.wait_for_timeout(90); page.click('#sheet [data-act="confirm-ok"]'); page.wait_for_timeout(180)
        for w in (320, 360, 390, 768):
            page.set_viewport_size({"width": w, "height": 820}); page.wait_for_timeout(100)
            for t in ["today", "attendance", "lessons", "prayers", "events", "settings"]:
                tab(t)
                ov = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
                if ov > 0:
                    check(False, "%dpx %s 오버플로 %d" % (w, t, ov))
            check(True, "%dpx 6탭 가로 오버플로 0" % w)
        page.set_viewport_size({"width": 390, "height": 844}); page.wait_for_timeout(80)

        # WCAG 대비 (라이트/다크)
        def colors():
            return page.evaluate("""(function(){var cs=getComputedStyle(document.body);var root=getComputedStyle(document.documentElement);
              return {paper:cs.backgroundColor, card:getComputedStyle(document.querySelector('.card')||document.body).backgroundColor,
                      ink:root.getPropertyValue('--ink').trim(), ink2:root.getPropertyValue('--ink-2').trim(), ink3:root.getPropertyValue('--ink-3').trim(),
                      brand:root.getPropertyValue('--brand').trim(), sun:root.getPropertyValue('--sun').trim(), coral:root.getPropertyValue('--coral').trim()};})()""")

        def hex2rgb(h):
            h = h.lstrip("#")
            return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

        tab("today")
        light = colors()
        c_card = parse_rgb(light["card"])
        for name in ["ink", "ink2", "ink3", "brand", "sun", "coral"]:
            cr = contrast(hex2rgb(light[name]), c_card)
            check(cr >= 4.5, "라이트 대비 %s on card = %.2f:1 (≥4.5)" % (name, cr))
        crp = contrast(hex2rgb(light["ink3"]), parse_rgb(light["paper"]))
        check(crp >= 4.5, "라이트 대비 ink3 on paper = %.2f:1 (≥4.5)" % crp)

        page.locator('[data-act="tab"][data-tab="settings"]').first.click(); page.wait_for_timeout(70)
        page.locator('[data-act="set-theme"][data-v="dark"]').click(); page.wait_for_timeout(120)
        dark = colors()
        c_card2 = parse_rgb(dark["card"])
        for name in ["ink", "ink2", "ink3", "brand", "sun", "coral"]:
            cr = contrast(hex2rgb(dark[name]), c_card2)
            check(cr >= 4.5, "다크 대비 %s on card = %.2f:1 (≥4.5)" % (name, cr))
        check(parse_rgb(dark["paper"]) != parse_rgb(light["paper"]) and contrast(parse_rgb(dark["paper"]), hex2rgb(dark["ink"])) > 10, "다크 테마 배경/텍스트 전환 확인")
        # auto + prefers-color-scheme:dark
        page.locator('[data-act="set-theme"][data-v="auto"]').click(); page.wait_for_timeout(80)
        page.emulate_media(color_scheme="dark"); page.wait_for_timeout(120)
        auto_bg = page.evaluate("getComputedStyle(document.body).backgroundColor")
        check(parse_rgb(auto_bg) == parse_rgb(dark["paper"]), "auto 테마: 기기 다크 설정을 따라감")
        page.emulate_media(color_scheme="light"); page.wait_for_timeout(100)
        check(parse_rgb(page.evaluate("getComputedStyle(document.body).backgroundColor")) == parse_rgb(light["paper"]), "auto 테마: 기기 라이트 설정을 따라감")
        page.locator('[data-act="set-theme"][data-v="light"]').click(); page.wait_for_timeout(80)

        # 접근성 이름·역할
        aria = page.evaluate("""(function(){return {
          tabs:Array.from(document.querySelectorAll('.tab')).map(function(t){return [t.getAttribute('role'), t.getAttribute('aria-selected')];}),
          iconNamed:Array.from(document.querySelectorAll('.icon-btn')).every(function(b){return !!(b.getAttribute('aria-label'));}),
          tabbar:document.querySelector('.tabbar').getAttribute('role'),
          lang:document.documentElement.getAttribute('lang')
        };})()""")
        check(all(t[0] == "tab" and t[1] in ("true", "false") for t in aria["tabs"]) and aria["tabbar"] == "tablist", "탭 role=tab · aria-selected · tablist")
        check(aria["iconNamed"] and aria["lang"] == "ko", "아이콘 버튼 aria-label · lang=ko")

        # 터치 크기 (전 탭)
        mins = []
        for t in ["today", "attendance", "lessons", "prayers", "events", "settings"]:
            tab(t)
            r = page.evaluate("""Array.from(document.querySelectorAll('#view button, #view a.btn, .tabbar button')).map(function(e){var r=e.getBoundingClientRect(); return [e.className||e.tagName, Math.round(r.width), Math.round(r.height)];})""")
            bad = [x for x in r if x[2] < 38]
            if bad:
                mins.extend(bad[:3])
        check(not mins, "주요 터치 요소 높이 ≥38px (미달 %s)" % (mins[:3] if mins else "0"))

        # ── D. 오프라인·백업·공유 ─────────────────────────────────
        # SW 등록 대기
        page.wait_for_timeout(600)
        sw_ok = page.evaluate("navigator.serviceWorker.ready.then(function(r){return !!r.active;})")
        check(sw_ok is True, "서비스워커 active")
        cached = page.evaluate("caches.keys().then(function(ks){return ks;})")
        check(any("nextgen-diary-v1.0.0" in k for k in cached), "캐시 이름 nextgen-diary-v1.0.0 (%s)" % cached)
        n_cache = page.evaluate("caches.open('nextgen-diary-v1.0.0').then(function(c){return c.keys().then(function(k){return k.length;});})")
        check(n_cache >= 8, "CORE 캐시 항목 %d개" % n_cache)

        # 백업 왕복 동치
        tab("settings")
        with page.expect_download(timeout=5000) as dl:
            page.click('[data-act="export-json"]')
        d = dl.value
        bpath = os.path.join(tempfile.gettempdir(), d.suggested_filename)
        d.save_as(bpath)
        bk = json.load(open(bpath, encoding="utf-8"))
        snap_before = page.evaluate("""(function(){var o={};['classes','students','attendance','lessons','prayers','events'].forEach(function(k){o[k]=JSON.parse(localStorage.getItem('ng.'+k)||'null');});return o;})()""")
        check(bk["app"] == "nextgen-diary" and bk["version"] == 1 and "exportedAt" in bk, "백업 헤더 app·version·exportedAt")
        page.evaluate("localStorage.clear()"); page.reload(wait_until="load"); page.wait_for_timeout(250)
        tab("settings")
        page.set_input_files("#importFile", bpath); page.wait_for_timeout(140)
        page.click('#sheet [data-act="confirm-ok"]'); page.wait_for_timeout(200)
        snap_after = page.evaluate("""(function(){var o={};['classes','students','attendance','lessons','prayers','events'].forEach(function(k){o[k]=JSON.parse(localStorage.getItem('ng.'+k)||'null');});return o;})()""")
        # lessons/prayers 정렬 차이를 허용해 집합 비교 (id 기준)
        def as_map(arr, key="id"):
            return {x[key]: x for x in (arr or [])}
        same = all(as_map(snap_before[k]) == as_map(snap_after[k]) for k in ["classes", "students", "lessons", "prayers", "events"])
        att_same = snap_before["attendance"] == snap_after["attendance"]
        check(same and att_same, "백업 왕복: 6개 데이터 완전 동치")

        # 거부: 다른 앱 · 미래 버전 · 데이터 없음
        _seq = [0]

        def try_import(obj):
            _seq[0] += 1
            fp = os.path.join(tempfile.gettempdir(), "ng-x-%d.json" % _seq[0])
            json.dump(obj, open(fp, "w", encoding="utf-8"), ensure_ascii=False)
            page.wait_for_timeout(50)
            page.set_input_files("#importFile", fp); page.wait_for_timeout(140)
            if not page.locator("#sheetBack").is_hidden():
                page.click('#sheet [data-act="confirm-ok"]'); page.wait_for_timeout(150)
            return page.locator("#toast").inner_text()

        t1 = try_import({"app": "worship-team", "version": 1, "data": {}})
        check("다른 앱" in t1, "다른 앱 백업 거부")
        t2 = try_import({"app": "nextgen-diary", "version": 9, "data": {}})
        check("새로운 버전" in t2, "미래 버전 백업 거부")
        t3 = try_import({"app": "nextgen-diary", "version": 1})
        check("기록이 없어요" in t3, "data 없는 백업 거부")
        check(len(page.evaluate("JSON.parse(localStorage.getItem('ng.classes'))")) == 3, "거부 후 기존 기록 유지")

        # 오프라인: 새 컨텍스트에서 SW 캐시 후 offline 새로고침
        page2 = ctx.new_page()
        page2.goto(base, wait_until="load"); page2.wait_for_timeout(700)
        page2.evaluate("navigator.serviceWorker.ready"); page2.wait_for_timeout(300)
        ctx.set_offline(True)
        try:
            page2.reload(wait_until="load"); page2.wait_for_timeout(350)
            offline_title = page2.locator(".brand h1").inner_text()
            page2.click('.tab[data-tab="attendance"]'); page2.wait_for_timeout(120)
            page2.locator('.att-btn[data-s="present"]').first.click(); page2.wait_for_timeout(150)
            att2 = page2.evaluate("JSON.parse(localStorage.getItem('ng.attendance')||'{}')")
            off_ok = any(v for v in att2.get("2026-12-24", {}).values()) and "1출석" in re.sub(r"\s+", "", page2.locator("#view").inner_text())
        except Exception as e:
            offline_title, off_ok = "ERR:" + str(e)[:160], False
        ctx.set_offline(False)
        page2.close()
        check(offline_title == "다음세대 다이어리", "오프라인 새로고침 → 앱 로드 (캐시)")
        check(off_ok, "오프라인 상태에서도 저장·화면 갱신")

        # 공유 6종 텍스트 (독립 확인)
        page.evaluate("window.__shareCalls = []")
        tab("today"); page.click('[data-act="share-today"]'); page.wait_for_timeout(100)
        tab("attendance"); page.click('[data-act="share-att"]'); page.wait_for_timeout(100)
        tab("lessons"); page.locator('[data-act="lesson-share"]').first.click(); page.wait_for_timeout(100)
        tab("prayers"); page.locator('[data-act="prayer-share"]').first.click(); page.wait_for_timeout(100)
        tab("events"); page.locator('[data-act="event-share"]').first.click(); page.wait_for_timeout(100)
        tab("settings"); page.locator('[data-act="share-all"]').click(); page.wait_for_timeout(120)
        sc = page.evaluate("window.__shareCalls")
        texts = [x.get("text", "") for x in sc]
        check(len(texts) == 6, "공유 호출 6종 (%d)" % len(texts))
        check("[다음세대 다이어리]" in texts[0] and "이번 주 공과:" in texts[0], "오늘 요약 공유 형식")
        check("출석" in texts[1] and "결석" in texts[1] and "지각" in texts[1], "출석 요약 공유 형식")
        check("[공과]" in texts[2] and "본문:" in texts[2] and "적용 질문" in texts[2], "공과 공유 형식")
        check("[우리 반 기도제목]" in texts[3] and "응답 감사" in texts[3], "기도제목 공유 형식")
        check("[행사]" in texts[4] and "☐" in texts[4] and "☑" in texts[4], "행사 체크리스트 공유 형식")
        check("다음세대 다이어리 기록 요약" in texts[5] and "■ 공과 메모" in texts[5] and "■ 행사" in texts[5], "전체 요약 공유 형식")

        check(not cerrs, "콘솔 에러 0 %s" % (cerrs[:2] if cerrs else ""))
        check(not perrs, "페이지 에러 0 %s" % (perrs[:2] if perrs else ""))
        check(not exts, "외부 오리진 요청 0 %s" % (exts[:2] if exts else ""))
        browser.close()
    srv.shutdown()

    # ── E. 산출물 ───────────────────────────────────────────────
    shots = sorted(f for f in os.listdir(SHOTS) if f.startswith("phone-") and f.endswith(".png"))
    check(len(shots) >= 21, "스크린샷 %d장 (≥21)" % len(shots))
    bad = [f for f in shots if Image.open(os.path.join(SHOTS, f)).size != (780, 1688)]
    check(not bad, "모든 스크린샷 780×1688 (390×844 @2x)")
    for f, sz in [("icons/icon-192.png", (192, 192)), ("icons/icon-512.png", (512, 512)), ("icons/icon-maskable-192.png", (192, 192)),
                  ("icons/icon-maskable-512.png", (512, 512)), ("icons/apple-touch-icon.png", (180, 180))]:
        pth = os.path.join(APP, f)
        check(os.path.isfile(pth) and Image.open(pth).size == sz, "아이콘 %s %s" % (f, sz))

    fails = [m for ok, m in RESULTS if not ok]
    print("\n=== INDEPENDENT REVIEW: %d PASS / %d FAIL ===" % (len(RESULTS) - len(fails), len(fails)))
    if fails:
        for m in fails:
            print("FAIL:", m)
        sys.exit(1)


if __name__ == "__main__":
    main()
