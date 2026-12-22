#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""사역 다이어리 v1.0.0 — 독립 검수 1: 기능 · 데이터 무결성.

제작 스크립트(test-pastor-app.py)와 금고 분리된 독립 검증입니다.
  · 2027 교회력·공휴일 데이터 3중 대조
      (1) 실물 1호기 diary_data.py  (2) 1호 앱 church-diary/index.html  (3) 안드로이드 위젯 Java MinistrySnapshot
    + 부활절 계산(computus) · 재의 수요일 · 성령강림 · 대림 4주 · 추수감사 · 주일 52주 날짜 검산
  · 저장 데이터 스키마 방어: 깨진 JSON · 알 수 없는 유형/카테고리 · XSS 문자열 · 잘못된 날짜
  · 핵심 연결 로직: 심방 후속 방문일 → 오늘 화면 D-day → 후속 완료 제거 / 양육 단계·수료 / 응답일 자동
  · 셀 출석 집계(최근 4모임 · 연속 결석 · 관심 필요) 를 독립 계산값과 대조
  · JSON 백업 ↔ 복원 왕복 동등성
  · 위젯 페이로드 ↔ Java MinistrySnapshot 키 대조

실행: LD_LIBRARY_PATH=/workspace/work/syslibs/usr/lib/x86_64-linux-gnu \
        python3 pastor-ministry-kit/tools/review-1-data.py
"""
import importlib.util
import json
import os
import re
import sys
import tempfile
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
APPS = os.path.dirname(KIT)
WS = os.path.dirname(APPS)
APP = os.path.join(APPS, "pastor-ministry")
CHURCH = os.path.join(APPS, "church-diary")
JAVA = os.path.join(KIT, "android-overlay", "app", "src", "main", "java", "com", "parkyunjae", "pastorministry")
DIARY_DATA = os.path.join(WS, "documents", "church-diary", "01-believer-qt-diary", "scripts", "diary_data.py")

RESULTS = []


def check(cond, msg):
    ok = bool(cond)
    RESULTS.append((ok, msg))
    print(("PASS  " if ok else "FAIL  ") + msg)
    return ok


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def parse_holidays(html):
    m = re.search(r"var HOLIDAYS = \{(.*?)\n\};", html, re.S)
    out = {}
    for dk, full, short in re.findall(r"'(\d{4}-\d{2}-\d{2})':\s*\{f:'([^']*)',\s*s:'([^']*)'", m.group(1)):
        out[dk] = (full, short)
    return out


def parse_church(html):
    m = re.search(r"var CHURCH_HIGHLIGHTS = \[(.*?)\n\];", html, re.S)
    return [(a, b, c) for a, b, c in re.findall(r"\['(\d{4}-\d{2}-\d{2})',\s*'([^']*)',\s*'([^']*)'\]", m.group(1))]


def parse_sundays(html):
    m = re.search(r"var SUNDAY_FULL = \[(.*?)\n\];", html, re.S)
    return re.findall(r"'((?:[^'\\]|\\.)*)'", m.group(1))


def parse_java_arrays(java):
    src = read(java)
    hol = re.findall(r'\{"(\d{4}-\d{2}-\d{2})",\s*"([^"]*)"\}', src.split("HOLIDAYS = {")[1].split("};")[0])
    ch = re.findall(r'\{"(\d{4}-\d{2}-\d{2})",\s*"([^"]*)"\}', src.split("CHURCH = {")[1].split("};")[0])
    return hol, ch


def easter(y):
    a = y % 19
    b = y // 100
    c = y % 100
    d = b // 4
    e = b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i = c // 4
    k = c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31
    day = ((h + l - 7 * m + 114) % 31) + 1
    import datetime as dt
    return dt.date(y, month, day)


def test_calendar_data():
    import datetime as dt
    html = read(os.path.join(APP, "index.html"))
    hol = parse_holidays(html)
    ch = parse_church(html)
    sun = parse_sundays(html)

    check(len(hol) == 24, "앱 HOLIDAYS 24일 (%d)" % len(hol))
    check(len(ch) == 24, "앱 CHURCH_HIGHLIGHTS 24개 (%d)" % len(ch))
    check(len(sun) == 52, "앱 SUNDAY_FULL 주일 52주 (%d)" % len(sun))

    # 1) 실물 1호기 diary_data.py 대조
    spec = importlib.util.spec_from_file_location("diary_data", DIARY_DATA)
    dd = importlib.util.module_from_spec(spec)
    sys.modules["diary_data"] = dd
    spec.loader.exec_module(dd)
    dd_hol = {d.isoformat(): v for d, v in dd.HOLIDAYS.items()}
    check(set(dd_hol) == set(hol), "공휴일 날짜 24일 = 실물 1호기 diary_data.py")
    check(all(dd_hol[k][0] == hol[k][0] for k in hol), "공휴일 명칭 = 실물 1호기")
    dd_ch = [(d.isoformat(), n) for d, n in dd.CHURCH_HIGHLIGHTS]
    app_ch = [(a, b) for a, b, _ in ch]
    check(dd_ch == app_ch, "교회 절기 24개(날짜·명칭) = 실물 1호기")
    dd_sun = [dd.SUNDAY_FULL[i] for i in range(1, 53)]
    check(dd_sun == sun, "주일 교회력 52주 = 실물 1호기")
    subs = [k for k in hol if "대체공휴일" in hol[k][0]]
    check(len(subs) == 7, "대체공휴일 7일 (%d)" % len(subs))

    # 2) 1호 앱 church-diary 대조
    chtml = read(os.path.join(CHURCH, "index.html"))
    check(parse_holidays(chtml) == hol, "공휴일 = 1호 앱 church-diary 와 완전 일치")
    check(parse_church(chtml) == ch, "교회 절기 = 1호 앱 church-diary 와 완전 일치")
    check(parse_sundays(chtml) == sun, "주일 교회력 = 1호 앱 church-diary 와 완전 일치")

    # 3) 안드로이드 위젯 Java 내장 데이터 대조
    jh, jc = parse_java_arrays(os.path.join(JAVA, "MinistrySnapshot.java"))
    check(len(jh) == 24 and {a: b for a, b in jh} == {k: v[0] for k, v in hol.items()}, "Java MinistrySnapshot HOLIDAYS 24일 = 앱")
    check(len(jc) == 24 and {a: b for a, b in jc} == {a: b for a, b, _ in ch}, "Java MinistrySnapshot CHURCH 24개 = 앱")

    # 4) 독립 계산 검산
    e = easter(2027)
    check(e == dt.date(2027, 3, 28), "부활절 계산(computus) 2027-03-28")
    check("2027-03-28" in [a for a, b, _ in ch] and "부활 주일" in [b for a, b, _ in ch if a == "2027-03-28"], "부활 주일 절기 등록")
    ash = e - dt.timedelta(days=46)
    check(ash == dt.date(2027, 2, 10) and any(a == "2027-02-10" and "재의 수요일" in b for a, b, _ in ch), "재의 수요일 = 부활절 -46일 = 2027-02-10")
    pent = e + dt.timedelta(days=49)
    check(pent == dt.date(2027, 5, 16) and any(a == "2027-05-16" and "성령강림" in b for a, b, _ in ch), "성령강림 주일 = 부활절 +49일 = 2027-05-16")
    # 대림절 첫째 주일: 성탄절 전 네 번째 주일
    xmas = dt.date(2027, 12, 25)
    sundays_before = [xmas - dt.timedelta(days=i) for i in range(0, 29) if (xmas - dt.timedelta(days=i)).weekday() == 6]
    advent1 = sorted(s for s in sundays_before if s < xmas)[0]
    check(advent1 == dt.date(2027, 11, 28) and any(a == "2027-11-28" and "대림절 첫째" in b for a, b, _ in ch), "대림절 첫째 주일 = 성탄 전 넷째 주일 = 2027-11-28")
    check(any(a == "2027-11-21" and "추수감사" in b for a, b, _ in ch), "추수감사 주일 = 2027-11-21")
    # 주일 52주: 첫 주일 = 2027-01-03(주일), 마지막 = 2027-12-26(주일), 7일 간격
    first = dt.date(2027, 1, 3)
    check(first.weekday() == 6 and dt.date(2027, 12, 26).weekday() == 6, "교회력 첫·마지막 주일이 모두 주일")
    check((first + dt.timedelta(weeks=51)).isoformat() == "2027-12-26", "52주 간격 = 51주 뒤가 2027-12-26")
    # 공휴일 날짜가 모두 2027년
    check(all(k.startswith("2027-") for k in hol) and all(a.startswith("2027-") for a, _, _ in ch), "2027년 데이터만 수록")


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


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass


def test_app_integrity():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=APPS))
    base = "http://127.0.0.1:%d/pastor-ministry/" % srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    errs = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            ctx = b.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", timezone_id="Asia/Seoul")
            ctx.add_init_script(MOCK_DATE)
            page = ctx.new_page()
            page.on("pageerror", lambda e: errs.append(str(e)))
            page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)

            # ── A. 깨진 저장 데이터 방어 ────────────────────────────────
            page.goto(base + "index.html", wait_until="load")
            page.evaluate("""() => {
              localStorage.clear();
              localStorage.setItem('pm.visits', '{broken json');
              localStorage.setItem('pm.disciples', '{"not":"array"}');
              localStorage.setItem('pm.groups', '[{"name":"그룹","members":"bad"}]');
              localStorage.setItem('pm.meetings', '[{"groupId":"x","date":"nope","present":"bad"}]');
              localStorage.setItem('pm.prayers', 'null');
              localStorage.setItem('pm.todos', '[1,2,3]');
              localStorage.setItem('pm.events', '[{"title":""},{"date":"bad","title":"정상"}]');
              localStorage.setItem('pm.settings', '{"theme":"neon"}');
            }""")
            page.reload(wait_until="load")
            page.wait_for_timeout(400)
            check("사역 다이어리" in page.inner_text(".brand h1") and page.locator(".tab").count() == 6, "깨진 localStorage 에서도 앱 정상 기동")
            tcount = page.evaluate("() => JSON.parse(localStorage.getItem('pm.todos')||'[]').length")
            check(page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "auto", "알 수 없는 테마 값 → auto 로 복구")
            page.click('.tab[data-tab="prayer"]')
            page.wait_for_timeout(200)
            check("기도 · 할 일" in page.inner_text(".vtitle") and page.locator("#todoList .todo-item").count() == 0, "잘못된 todos([1,2,3]) 는 안전하게 무시")
            page.click('.tab[data-tab="year"]')
            page.wait_for_timeout(200)
            check("정상" in page.inner_text("#view") or page.locator("[data-event-row]").count() >= 1, "빈 제목 일정은 무시 · 정상 일정은 표시")
            check(len(errs) == 0, "깨진 데이터 세션 콘솔·페이지 에러 0 (%s)" % errs[:2])

            # ── B. XSS 문자열 이스케이프 ────────────────────────────────
            ctx2 = b.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", timezone_id="Asia/Seoul")
            ctx2.add_init_script(MOCK_DATE)
            page2 = ctx2.new_page()
            errs2 = []
            page2.on("pageerror", lambda e: errs2.append(str(e)))
            page2.goto(base + "index.html", wait_until="load")
            page2.evaluate("""() => {
              localStorage.clear();
              localStorage.setItem('pm.visits', JSON.stringify([{ id:'x1', name:'<img src=x onerror="window.__xss=1">홍길동', type:'알수없음', date:'2027-01-10', passage:'<b>본문</b>', counsel:'<script>window.__xss=2<\\/script>', prayer:'<svg onload="window.__xss=3">', followUp:'bad-date', followDone:false, createdAt:1 }]));
              localStorage.setItem('pm.todos', JSON.stringify([{ id:'t1', text:'<img src=x onerror="window.__xss=4">할일', due:'bad', cat:'없는카테고리', imp:false, done:false, createdAt:1 }]));
            }""")
            page2.reload(wait_until="load")
            page2.wait_for_timeout(400)
            xs = page2.evaluate("() => window.__xss || 0")
            check(xs == 0, "XSS 문자열(심방 이름·권면·기도·할 일) 실행 안 됨")
            check(page2.locator(".vcard img").count() == 0, "이스케이프된 이름으로 <img> 주입 안 됨")
            # 유형/날짜 정규화 확인 (표시에서)
            page2.click('.tab[data-tab="care"]')
            page2.wait_for_timeout(200)
            check("가정" in page2.inner_text("#visitList"), "알 수 없는 심방 유형 → '가정' 기본값으로 정규화")
            check("잘못된" not in page2.inner_text("#visitList") and page2.locator("#visitList .vcard").count() == 1, "잘못된 후속 날짜(bad-date)는 버리고 카드 1건 표시")
            check(len(errs2) == 0, "XSS 세션 에러 0")
            ctx2.close()

            # ── C. 심방 후속 방문일 → 오늘 D-day → 후속 완료 ──────────────
            ctx3 = b.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", timezone_id="Asia/Seoul")
            ctx3.add_init_script(MOCK_DATE)
            page3 = ctx3.new_page()
            page3.goto(base + "index.html", wait_until="load")
            page3.evaluate("() => localStorage.clear()")
            page3.reload(wait_until="load")
            page3.wait_for_timeout(360)
            page3.click('.hero [data-act="new-visit"]')
            page3.wait_for_timeout(240)
            page3.fill('[data-bind="vf.name"]', "후속테스트 성도")
            page3.fill('[data-change="vf.followUp"]', "2027-01-13")
            page3.wait_for_timeout(120)
            page3.click('[data-act="visit-save"]')
            page3.wait_for_timeout(240)
            page3.click('.tab[data-tab="today"]')
            page3.wait_for_timeout(220)
            today_txt = page3.inner_text("#view")
            check("후속테스트 성도" in today_txt and "D-3" in today_txt, "심방 후속 방문일 → 오늘 화면 D-day (D-3)")
            wp = page3.evaluate("() => window.__ministryWidgetPayload()")
            check(wp["visitName"] == "후속테스트 성도" and wp["visitDday"] == "D-3" and wp["visitCount"] == 1, "위젯 페이로드: 다음 심방 = 후속테스트 성도 D-3")
            page3.locator('#view [data-act="visit-follow-done"]').first.click()
            page3.wait_for_timeout(220)
            wp2 = page3.evaluate("() => window.__ministryWidgetPayload()")
            check(wp2["visitName"] == "" and wp2["visitCount"] == 0, "후속 완료 체크 → 다가오는 심방에서 제거")
            check("후속테스트 성도" not in page3.inner_text("#view").split("오늘의 사역 할 일")[0], "후속 완료 후 오늘 화면 카드에서 제외")

            # ── D. 양육 단계·수료·응답일 ────────────────────────────────
            page3.evaluate("""() => {
              localStorage.setItem('pm.disciples', JSON.stringify([{ id:'d1', name:'양육테스트', course:'제자훈련', total:2, steps:[{done:false,at:''},{done:false,at:''}], start:'2027-01-01', memo:'', createdAt: 1 }]));
              localStorage.setItem('pm.prayers', JSON.stringify([{ id:'p1', text:'기도테스트', answered:false, answeredAt:'', createdAt:'2027-01-05' }]));
            }""")
            page3.reload(wait_until="load")
            page3.wait_for_timeout(360)
            page3.click('.tab[data-tab="care"]')
            page3.wait_for_timeout(200)
            page3.click('[data-act="care-seg"][data-seg="growth"]')
            page3.wait_for_timeout(220)
            page3.locator('#growthList .g-step').nth(0).click()
            page3.wait_for_timeout(200)
            d = page3.evaluate("() => JSON.parse(localStorage.getItem('pm.disciples'))[0]")
            check(d["steps"][0]["done"] is True and d["steps"][0]["at"] == "2027-01-10" and d["steps"][1]["done"] is False, "양육 단계 체크 → 완료일 2027-01-10 기록")
            page3.locator('#growthList .g-step').nth(1).click()
            page3.wait_for_timeout(200)
            check(page3.locator('#growthList .g-step.on').count() == 2 and "100%" in page3.inner_text("#growthList") and "수료" in page3.inner_text("#growthList"), "양육 2/2 → 100% · 수료")
            page3.click('.tab[data-tab="prayer"]')
            page3.wait_for_timeout(200)
            page3.locator('#prayerList [data-act="prayer-toggle"]').first.click()
            page3.wait_for_timeout(220)
            pr = page3.evaluate("() => JSON.parse(localStorage.getItem('pm.prayers'))[0]")
            check(pr["answered"] is True and pr["answeredAt"] == "2027-01-10", "기도 응답 체크 → 응답일 자동 2027-01-10")

            # ── E. 셀 출석 집계 독립 계산 대조 ───────────────────────────
            groups = [{"id": "g1", "name": "검산 목장", "leader": "리더", "meet": "금 19:30", "members": [
                {"id": "a", "name": "가"}, {"id": "b", "name": "나"}, {"id": "c", "name": "다"}, {"id": "d", "name": "라"}], "createdAt": 1}]
            # 6 모임 (최신순으로 데이터가 들어가도록 날짜를 뒤에서 앞으로)
            # dates: 1/10(최신), 1/3, 12/27, 12/20, 12/13, 12/6
            present_sets = [
                ["a", "c"],            # 1/10 : b(1회 결석)·d 결석
                ["a", "b", "c"],       # 1/3  : d 결석
                ["a", "b", "c"],       # 12/27: d 결석
                ["a", "b"],            # 12/20: c·d 결석
                ["a", "c"],            # 12/13: b·d 결석
                ["a", "d"],            # 12/6 : b·c 결석
            ]
            dates = ["2027-01-10", "2027-01-03", "2026-12-27", "2026-12-20", "2026-12-13", "2026-12-06"]
            meetings = [{"id": "m%d" % i, "groupId": "g1", "date": dates[i], "present": present_sets[i], "absentNote": {}, "share": "", "prayer": "", "createdAt": 100 - i} for i in range(6)]
            page3.evaluate("""([groups, meetings]) => {
              localStorage.setItem('pm.groups', JSON.stringify(groups));
              localStorage.setItem('pm.meetings', JSON.stringify(meetings));
            }""", [groups, meetings])
            page3.reload(wait_until="load")
            page3.wait_for_timeout(360)
            page3.click('.tab[data-tab="cell"]')
            page3.wait_for_timeout(260)
            txt = page3.inner_text("#groupCard")
            flat = re.sub(r"\s+", " ", txt)
            # 독립 계산: 최근 4모임 = indices 0..3, 연속 결석 = 최신부터 끊길 때까지
            recent = present_sets[:4]
            exp = {}
            for mem in "abcd":
                exp[mem] = sum(1 for s in recent if mem in s)
                consec = 0
                for s in present_sets:
                    if mem in s:
                        break
                    consec += 1
                exp[mem + "_c"] = consec
            check(exp["a"] == 4 and exp["b"] == 3 and exp["c"] == 3 and exp["d"] == 0, "독립 계산: 최근 4모임 출석 (가4·나3·다3·라0)")
            check(exp["b_c"] == 1 and exp["d_c"] == 5, "독립 계산: 연속 결석 (나1·라5)")
            stats_part = flat.split("출석 현황 (최근 4모임 · 연속 결석)")[1].split("+ 이번 모임 기록")[0] if "출석 현황 (최근 4모임 · 연속 결석)" in flat else flat
            for mem, nm in (("a", "가"), ("b", "나"), ("c", "다"), ("d", "라")):
                m = re.search(re.escape(nm) + r"(?: [^ ]+(?: [^ ]+)?)? 최근 4모임 (\d)/4", stats_part)
                got = int(m.group(1)) if m else -1
                check(got == exp[mem], "셀 출석 현황 %s → 최근 4모임 %d/4 (화면 %s)" % (nm, exp[mem], got))
            check("라 관심 필요 최근 4모임 0/4 연속 결석 5회" in stats_part, "라: 연속 결석 5회 → 관심 필요 표시")
            check(stats_part.count("관심 필요") == 1, "관심 필요 배지는 라에게만 (1건)")
            check("나 최근 4모임 3/4 1회 결석" in stats_part, "나: 마지막 모임 1회 결석 → 관심 필요 아님")
            # 모임 카드 출석률 = 2/4 50%
            mc = page3.inner_text("#meetingList")
            check("2/4 출석 · 50%" in mc, "모임 카드 출석률 2/4 · 50%")

            # ── F. 백업 ↔ 복원 왕복 동등성 ──────────────────────────────
            page3.click('.tab[data-tab="settings"]')
            page3.wait_for_timeout(220)
            tmpdir = tempfile.mkdtemp(prefix="pm-review1-")
            with page3.expect_download(timeout=8000) as dlinfo:
                page3.click('[data-act="export-json"]')
            dl = dlinfo.value
            bkpath = os.path.join(tmpdir, dl.suggested_filename)
            dl.save_as(bkpath)
            bk = json.load(open(bkpath, encoding="utf-8"))
            check(set(bk["data"].keys()) == {"visits", "disciples", "groups", "meetings", "events", "prayers", "todos", "settings"}, "백업 data 키 8종 정확")
            check(bk["app"] == "pastor-ministry" and bk["version"] == 1 and bk["appVersion"] == "1.0.0", "백업 메타 (app/version/appVersion)")
            snap_before = page3.evaluate("""() => ({
              v: JSON.parse(localStorage.getItem('pm.visits')||'[]').map(x => x.id),
              d: JSON.parse(localStorage.getItem('pm.disciples')||'[]').map(x => x.id + ':' + x.steps.filter(s => s.done).length),
              g: JSON.parse(localStorage.getItem('pm.groups')||'[]').map(x => x.id + ':' + x.members.length),
              m: JSON.parse(localStorage.getItem('pm.meetings')||'[]').map(x => x.id + ':' + x.present.length),
              p: JSON.parse(localStorage.getItem('pm.prayers')||'[]').map(x => x.id + ':' + x.answered + ':' + x.answeredAt),
              t: JSON.parse(localStorage.getItem('pm.todos')||'[]').length
            })""")
            page3.click('[data-act="reset-all"]')
            page3.wait_for_timeout(160)
            page3.click('[data-act="confirm-ok"]')
            page3.wait_for_timeout(160)
            page3.click('[data-act="confirm-ok"]')
            page3.wait_for_timeout(240)
            check(page3.evaluate("() => localStorage.getItem('pm.groups') === null && localStorage.getItem('pm.meetings') === null"), "2단계 초기화 → 기록 삭제")
            page3.set_input_files("#importFile", bkpath)
            page3.wait_for_timeout(280)
            page3.click('[data-act="confirm-ok"]')
            page3.wait_for_timeout(320)
            snap_after = page3.evaluate("""() => ({
              v: JSON.parse(localStorage.getItem('pm.visits')||'[]').map(x => x.id),
              d: JSON.parse(localStorage.getItem('pm.disciples')||'[]').map(x => x.id + ':' + x.steps.filter(s => s.done).length),
              g: JSON.parse(localStorage.getItem('pm.groups')||'[]').map(x => x.id + ':' + x.members.length),
              m: JSON.parse(localStorage.getItem('pm.meetings')||'[]').map(x => x.id + ':' + x.present.length),
              p: JSON.parse(localStorage.getItem('pm.prayers')||'[]').map(x => x.id + ':' + x.answered + ':' + x.answeredAt),
              t: JSON.parse(localStorage.getItem('pm.todos')||'[]').length
            })""")
            check(snap_before == snap_after, "백업 → 초기화 → 복원 후 상태 완전 동일")

            # ── G. 위젯 페이로드 ↔ Java MinistrySnapshot 키 대조 ─────────
            wp = page3.evaluate("() => window.__ministryWidgetPayload()")
            jsrc = read(os.path.join(JAVA, "MinistrySnapshot.java"))
            java_keys = set(re.findall(r'o\.opt(?:String|Int|Boolean|JSONArray)\("([^"]+)"', jsrc))
            payload_keys = set(wp.keys()) - {"v", "ts", "todos"}
            missing = payload_keys - java_keys
            check(not missing, "위젯 페이로드 키가 모두 Java MinistrySnapshot 에서 읽힘 (누락 %s)" % sorted(missing))
            check("todos" in jsrc and all(k in jsrc for k in ("optString(\"text\"", "optString(\"cat\"", "optBoolean(\"imp\"", "optString(\"due\"")), "Java 가 todos 항목(text/cat/imp/due) 파싱")
            ws = read(os.path.join(KIT, "android-overlay", "app", "src", "main", "assets", "widget-sync.js"))
            wblock = ws.split("var payload = JSON.stringify({")[1].split("});")[0]
            sync_keys = set(re.findall(r"([A-Za-z]+):", wblock))
            check(payload_keys <= sync_keys, "widget-sync.js 안전망 키가 페이로드와 일치 (차이 %s)" % sorted(payload_keys - sync_keys))
            check(len(errs) == 0, "전체 세션 콘솔·페이지 에러 0")
            b.close()
    finally:
        srv.shutdown()
    return errs



NATIVE_MOCK = r"""
(function(){
  window.__synced = [];
  window.Capacitor = { isNativePlatform: function(){ return true; }, Plugins: { MinistryBridge: {
    syncWidget: function(o){ try { window.__synced.push(JSON.parse(o.payload)); } catch(e) {} return Promise.resolve({saved:true}); },
    shareText: function(){ return Promise.resolve({shared:true}); },
    saveBackup: function(o){ window.__lastBackup = o; return Promise.resolve({ saved: true, path: 'Download/' + o.filename }); }
  } } };
})();
"""


def test_claude_fixes():
    """클로드 검수(2026-12-22) 지적 사항을 반영한 수정의 독립 재검증."""
    print("\n-- 클로드 검수 반영분 (기한 지난 할 일 · 모임 명단 · 백업 검증/롤백 · 초기화 · 네이티브 백업) --")
    srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=APPS))
    base = "http://127.0.0.1:%d/pastor-ministry/" % srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            ctx = b.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", timezone_id="Asia/Seoul")
            ctx.add_init_script(MOCK_DATE)
            page = ctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            page.goto(base + "index.html", wait_until="load")
            page.wait_for_timeout(320)

            # A. 기한 지난 할 일이 오늘 화면에 보이고 '지남' 배지 · 위젯 오늘 할 일 수에 포함
            page.evaluate("""() => {
              localStorage.clear();
              localStorage.setItem('pm.todos', JSON.stringify([
                { id:'t1', text:'지난주 할 일', due:'2027-01-08', cat:'행정', imp:false, done:false, doneAt:'', createdAt:1 },
                { id:'t2', text:'오늘 할 일', due:'2027-01-10', cat:'심방', imp:true, done:false, doneAt:'', createdAt:2 },
                { id:'t3', text:'내일 할 일', due:'2027-01-11', cat:'부서', imp:false, done:false, doneAt:'', createdAt:3 }
              ]));
            }""")
            page.reload(wait_until="load")
            page.wait_for_timeout(380)
            tcard = page.inner_text(".todo-card")
            check("지난주 할 일" in tcard and "지남" in tcard, "기한 지난 할 일 → 오늘 화면에 표시 + '지남' 배지")
            check("오늘 할 일" in tcard and "내일 할 일" not in tcard, "오늘 할 일은 표시 · 내일 할 일은 미표시")
            wp = page.evaluate("() => window.__ministryWidgetPayload()")
            check(wp["todayTodoOpen"] == 2 and wp["todoOpen"] == 3, "위젯 페이로드: 오늘 할 일 2개(기한 지난 것 포함) · 전체 3개")
            # widget-sync.js 안전망도 같은 계산인지
            ws = read(os.path.join(KIT, "android-overlay", "app", "src", "main", "assets", "widget-sync.js"))
            ctxn = b.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", timezone_id="Asia/Seoul")
            ctxn.add_init_script(MOCK_DATE)
            ctxn.add_init_script(NATIVE_MOCK)
            pn = ctxn.new_page()
            pn.goto(base + "index.html", wait_until="load")
            pn.wait_for_timeout(320)
            pn.evaluate("""() => {
              localStorage.clear();
              localStorage.setItem('pm.todos', JSON.stringify([
                { id:'t1', text:'지난주 할 일', due:'2027-01-08', cat:'행정', imp:false, done:false, doneAt:'', createdAt:1 },
                { id:'t2', text:'오늘 할 일', due:'2027-01-10', cat:'심방', imp:true, done:false, doneAt:'', createdAt:2 }
              ]));
            }""")
            pn.reload(wait_until="load")
            pn.wait_for_timeout(360)
            pn.evaluate("() => { window.__synced = []; }")
            pn.evaluate("(src) => { (new Function(src))(); }", ws)
            pn.wait_for_timeout(150)
            synced = pn.evaluate("() => window.__synced")
            check(bool(synced) and synced[-1]["todayTodoOpen"] == 2, "widget-sync.js: 기한 지난 할 일도 오늘 할 일 수에 포함")
            ctxn.close()

            # B. 모임 명단(roster): 나중에 합류한 새 구성원은 이전 모임에 결석으로 세지 않음
            page.evaluate("""() => {
              localStorage.clear();
              localStorage.setItem('pm.groups', JSON.stringify([{ id:'g1', name:'명단 목장', leader:'리더', meet:'금 19:30', members:[{id:'a',name:'가'},{id:'b',name:'나'}], createdAt:1 }]));
              localStorage.setItem('pm.meetings', JSON.stringify([
                { id:'m1', groupId:'g1', date:'2027-01-10', present:['a'], roster:['a','b'], absentNote:{b:'병환'}, share:'', prayer:'', createdAt:2 },
                { id:'m2', groupId:'g1', date:'2027-01-03', present:['a','b'], roster:['a','b'], absentNote:{}, share:'', prayer:'', createdAt:1 }
              ]));
            }""")
            page.reload(wait_until="load")
            page.wait_for_timeout(340)
            page.click('.tab[data-tab="cell"]')
            page.wait_for_timeout(240)
            # UI 로 새 구성원 다 합류 (그룹 수정 → 구성원 추가 → 저장)
            page.click('#groupCard [data-act="group-edit"]')
            page.wait_for_timeout(220)
            page.fill('#groupMemberInput', '다')
            page.press('#groupMemberInput', 'Enter')
            page.wait_for_timeout(160)
            page.click('[data-act="group-save"]')
            page.wait_for_timeout(260)
            gc = page.inner_text('#groupCard')
            flat = re.sub(r"\s+", " ", gc)
            check("다 합류 후 기록 없음" in flat and "관심 필요" not in flat, "합류 전 모임만 있는 새 구성원 → '합류 후 기록 없음' · 관심 필요 아님")
            check("가 최근 2모임 2/2" in flat, "가: 최근 2모임 2/2 (명단 기준)")
            check("나 관심 필요 최근 2모임 1/2 연속 결석 1회" in flat or "나 최근 2모임 1/2 1회 결석" in flat, "나: 최근 2모임 1/2 · 1회 결석")
            mc = page.inner_text('#meetingList')
            check("1/2 출석 · 50%" in mc and "1/3" not in mc, "모임 카드 출석률 = 명단 2명 기준 1/2 · 50% (새 구성원 3명 기준 아님)")

            # 새 모임은 3명 명단으로 저장 → 다 1/1
            page.click('[data-act="meeting-new"]')
            page.wait_for_timeout(260)
            page.fill('[data-change="mf.date"]', "2027-01-17")
            page.wait_for_timeout(120)
            check(page.locator("#meetingForm .att-row").count() == 3, "새 모임 폼은 현재 구성원 3명 표시")
            page.click('[data-act="meeting-save"]')
            page.wait_for_timeout(260)
            ms = page.evaluate("() => JSON.parse(localStorage.getItem('pm.meetings'))")
            mnew = [m for m in ms if m["date"] == "2027-01-17"][0]
            g_after = page.evaluate("() => JSON.parse(localStorage.getItem('pm.groups'))[0]")
            ids3 = ["a", "b", g_after["members"][2]["id"]]
            check(mnew.get("roster") == ids3, "새 모임 저장 시 roster 3명 기록 (%s)" % mnew.get("roster"))
            flat2 = re.sub(r"\s+", " ", page.inner_text('#groupCard'))
            check("다 최근 1모임 1/1" in flat2, "새 모임 후 다: 최근 1모임 1/1")
            check("가 최근 3모임 3/3" in flat2, "가: 최근 3모임 3/3")
            # 옛 모임 수정 폼은 그 시절 명단(2명)만 보여 줌
            page.locator('#meetingList .mcard', has_text="1월 10일").locator('[data-act="meeting-edit"]').click()
            page.wait_for_timeout(240)
            check(page.locator("#meetingForm .att-row").count() == 2, "옛 모임 수정 폼은 그 모임 명단(2명)만 표시")
            page.click('[data-act="meeting-cancel"]')
            page.wait_for_timeout(180)

            # C. 백업 불러오기 검증 + 저장 실패 롤백
            page.evaluate("""() => {
              localStorage.setItem('pm.visits', JSON.stringify([{ id:'vkeep', name:'기존 심방', type:'가정', date:'2027-01-05', passage:'', counsel:'', prayer:'', followUp:'', followDone:false, createdAt:1 }]));
            }""")
            page.reload(wait_until="load")
            page.wait_for_timeout(340)
            page.click('.tab[data-tab="settings"]')
            page.wait_for_timeout(200)
            tmpdir = tempfile.mkdtemp(prefix="pm-review1-fix-")
            okbk = os.path.join(tmpdir, "ok.json")
            json.dump({"app": "pastor-ministry", "version": 1, "data": {"visits": [{"id": "vbk", "name": "백업 심방", "type": "병원", "date": "2027-01-09", "passage": "", "counsel": "", "prayer": "", "followUp": "", "followDone": False, "createdAt": 2}], "todos": []}}, open(okbk, "w", encoding="utf-8"))
            page.set_input_files("#importFile", okbk)
            page.wait_for_timeout(260)
            # 저장 실패 시뮬레이션: pm.visits 쓰기만 예외
            page.evaluate("""() => {
              window.__origSet = Storage.prototype.setItem;
              Storage.prototype.setItem = function(k, v){
                if (k === 'pm.todos') throw new Error('QuotaExceededError');
                return window.__origSet.call(this, k, v);
              };
            }""")
            page.click('[data-act="confirm-ok"]')
            page.wait_for_timeout(300)
            toast = page.inner_text("#toast")
            kept = page.evaluate("() => (JSON.parse(localStorage.getItem('pm.visits')||'[]')[0]||{}).name")
            check("불러오지 못했어요" in toast and kept == "기존 심방", "저장 실패(할당량 등) 시 기존 기록 그대로 롤백 (%s)" % toast[:30])
            page.evaluate("() => { Storage.prototype.setItem = window.__origSet; }")
            # 정상 복원 재시도
            page.set_input_files("#importFile", okbk)
            page.wait_for_timeout(260)
            page.click('[data-act="confirm-ok"]')
            page.wait_for_timeout(300)
            check("백업을 불러왔어요" in page.inner_text("#toast") and page.evaluate("() => (JSON.parse(localStorage.getItem('pm.visits')||'[]')[0]||{}).name") == "백업 심방", "정상 백업은 교체 복원")

            # D. 모든 기록 지우기 → 위젯 페이로드 캐시에 예전 대상 이름이 남지 않음
            page.evaluate("""() => {
              localStorage.setItem('pm.visits', JSON.stringify([{ id:'v9', name:'지워질 성도', type:'병원', date:'2027-01-09', passage:'', counsel:'', prayer:'', followUp:'2027-01-12', followDone:false, createdAt:1 }]));
            }""")
            page.reload(wait_until="load")
            page.wait_for_timeout(450)
            wp0 = page.evaluate("() => window.__ministryWidgetPayload()")
            check(wp0["visitName"] == "지워질 성도", "초기화 전 위젯 페이로드에 심방 이름")
            page.click('.tab[data-tab="settings"]')
            page.wait_for_timeout(200)
            page.click('[data-act="reset-all"]')
            page.wait_for_timeout(180)
            page.click('[data-act="confirm-ok"]')
            page.wait_for_timeout(180)
            page.click('[data-act="confirm-ok"]')
            page.wait_for_timeout(320)
            wp1 = page.evaluate("() => window.__ministryWidgetPayload()")
            cached = page.evaluate("() => { try { return JSON.parse(localStorage.getItem('pm.widgetPayload')||'null'); } catch(e){ return null; } }")
            check(wp1["visitName"] == "" and wp1["visitCount"] == 0, "초기화 후 위젯 페이로드에 심방 정보 없음")
            check(cached is not None and cached.get("visitName", "") == "" and "지워질 성도" not in json.dumps(cached, ensure_ascii=False), "초기화 후 pm.widgetPayload 캐시에 예전 이름 없음")
            check(len(errs) == 0, "클로드 반영분 세션 에러 0 (%s)" % errs[:2])
            ctx.close()
            b.close()
    finally:
        srv.shutdown()


def main():
    print("== 검수 1: 기능 · 데이터 무결성 (독립) ==")
    test_calendar_data()
    test_app_integrity()
    test_claude_fixes()
    passed = sum(1 for ok, _ in RESULTS if ok)
    failed = [m for ok, m in RESULTS if not ok and m]
    print("\n검수 1 결과: %d / %d PASS, %d FAIL" % (passed, len(RESULTS), len(failed)))
    if failed:
        for m in failed:
            print("  -", m)
        sys.exit(1)
    print("검수 1 전체 통과 ✅")


if __name__ == "__main__":
    main()
