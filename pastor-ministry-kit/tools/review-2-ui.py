#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""사역 다이어리 v1.0.0 — 독립 검수 2: UI · 레이아웃 · 반응형 · 접근성.

  · 360px · 390px: 모든 탭 · 폼 · 시트 · 목록 펼침 · 라이트/다크 가로 오버플로 0
  · 하단 탭 라벨 6개가 잘리지 않음 (scrollWidth ≤ clientWidth)
  · 접근성 기본: 모든 버튼이 이름(text/aria-label)을 가짐 · 입력칸에 aria-label/placeholder/연결 라벨
  · 터치 크기: 하단 탭 높이 ≥ 44px · 주 버튼 높이 ≥ 38px · 입력칸 높이 ≥ 40px
  · 색 대비(WCAG): 라이트/다크 주요 텍스트·강조색 대비 계산
  · prefers-color-scheme: auto 테마가 기기 다크 설정을 따름
  · 스크린샷 16장 720×1280 · 홍보 이미지 규격

실행: LD_LIBRARY_PATH=/workspace/work/syslibs/usr/lib/x86_64-linux-gnu \
        python3 pastor-ministry-kit/tools/review-2-ui.py
"""
import os
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from PIL import Image
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
APPS = os.path.dirname(KIT)
DOCS = os.path.join(APPS, "..", "documents", "weekly-apps", "2026-12-22-pastor-ministry")
SHOTS = os.path.join(KIT, "screenshots")
PROMO = os.path.join(KIT, "promo")
RESULTS = []


def check(cond, msg):
    ok = bool(cond)
    RESULTS.append((ok, msg))
    print(("PASS  " if ok else "FAIL  ") + msg)
    return ok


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

SEED_JS = r"""
(function(){
  try {
    if (localStorage.getItem('pm.r2seed')) return;
    localStorage.setItem('pm.r2seed', '1');
    function set(k, v){ localStorage.setItem('pm.' + k, JSON.stringify(v)); }
    function steps(doneN, total){ var out=[]; for (var i=0;i<total;i++) out.push(i<doneN?{done:true,at:'2027-01-09'}:{done:false,at:''}); return out; }
    set('settings', { theme: 'light' });
    set('visits', [
      { id:'v1', name:'김은혜 권사', type:'병원', date:'2027-01-10', passage:'시편 23편 1-3절 — 두려움 가운데도 함께하시는 목자', counsel:'어머님 수술을 앞두고 마음이 무거우셔서 함께 기도하고 약속의 말씀을 나눴다.', prayer:'수술이 잘 마무리되고 빠르게 회복되도록', followUp:'2027-01-13', followDone:false, createdAt:1 },
      { id:'v2', name:'박성호 집사 가정', type:'가정', date:'2027-01-08', passage:'여호수아 24장 15절 — 오직 여호와를 섬기겠다는 결단', counsel:'자녀 진학 문제로 함께 기도하고 가정예배를 회복하기로 나눴다.', prayer:'가정예배가 매주 이어지도록', followUp:'2027-01-15', followDone:false, createdAt:2 },
      { id:'v3', name:'이지민 자매', type:'새가족', date:'2027-01-09', passage:'요한복음 1장 12절', counsel:'첫 신앙생활을 시작한 자매님과 등록 안내와 소그룹 연결을 나눴다.', prayer:'새가족 양육을 잘 마치고 목장에 정착하도록', followUp:'', followDone:false, createdAt:3 }
    ]);
    set('disciples', [
      { id:'d1', name:'이지민 자매', course:'새가족 양육', total:8, steps:steps(3,8), start:'2027-01-03', memo:'복음의 기초', createdAt:1 },
      { id:'d2', name:'김다온 청년', course:'제자훈련', total:8, steps:steps(6,8), start:'2026-12-13', memo:'제자도의 기본', createdAt:2 }
    ]);
    set('groups', [{ id:'c1', name:'은혜 목장', leader:'홍길동 목자', meet:'금 19:30', members:[{id:'m1',name:'홍길동'},{id:'m2',name:'김은혜'},{id:'m3',name:'박성호'},{id:'m4',name:'이지민'},{id:'m5',name:'최민서'},{id:'m6',name:'정다은'}], createdAt:1 }]);
    set('meetings', [
      { id:'me2', groupId:'c1', date:'2027-01-10', present:['m1','m2','m3','m4','m6'], absentNote:{m5:'여행'}, share:'누가복음 15장 잃은 양 비유를 나눴다. 한 사람을 향한 목자의 마음을 다시 붙들었다.', prayer:'이번 주 각 가정에 평안과 회복이 있도록\n수험생 자녀들이 평안히 시험을 마치도록', createdAt:2 },
      { id:'me1', groupId:'c1', date:'2027-01-03', present:['m1','m2','m3','m4','m5'], absentNote:{m6:'병환'}, share:'신년 주일 말씀을 나누고 한 해의 기도제목을 함께 세웠다.', prayer:'2027년 한 해 동안 말씀 안에 굳건히 서도록', createdAt:1 }
    ]);
    set('events', [
      { id:'e1', date:'2027-01-10', title:'신년 부서 연합 기도회', kind:'부서', memo:'오후 2시 · 소예배실', createdAt:1 },
      { id:'e2', date:'2027-01-17', title:'청년부 겨울 수련회', kind:'교회', memo:'양산 청소년 수련원', createdAt:2 },
      { id:'e3', date:'2027-02-07', title:'설맞이 감사예배', kind:'교회', memo:'오전 11시 · 본당', createdAt:3 }
    ]);
    set('prayers', [
      { id:'p1', text:'이번 주 설교 준비와 전하는 마음', answered:false, answeredAt:'', createdAt:'2027-01-08' },
      { id:'p2', text:'수술 앞둔 김은혜 권사의 어머님', answered:false, answeredAt:'', createdAt:'2027-01-09' },
      { id:'p3', text:'아내와 자녀들의 건강과 평안', answered:true, answeredAt:'2027-01-10', createdAt:'2027-01-01' }
    ]);
    set('todos', [
      { id:'t1', text:'병원 심방 준비 · 김은혜 권사', due:'2027-01-10', cat:'심방', imp:true, done:false, doneAt:'', createdAt:1 },
      { id:'t2', text:'주일 설교 원고 마무리', due:'2027-01-10', cat:'설교준비', imp:true, done:false, doneAt:'', createdAt:2 },
      { id:'t3', text:'월요일 전기 점검표 제출', due:'2027-01-12', cat:'행정', imp:false, done:false, doneAt:'', createdAt:3 },
      { id:'t4', text:'목장 순모임 순번 안내 문자', due:'', cat:'부서', imp:false, done:false, doneAt:'', createdAt:4 },
      { id:'t5', text:'지난주 부서 보고서 마감', due:'2027-01-10', cat:'부서', imp:false, done:true, doneAt:'2027-01-10', createdAt:5 }
    ]);
  } catch (e) {}
})();
"""

OVERFLOW_JS = """() => {
  const w = window.innerWidth;
  const doc = document.documentElement;
  let bad = [];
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
      if (!clipped) bad.push((el.tagName + '.' + (el.className || '')).slice(0, 60));
    }
  }
  return { sw: doc.scrollWidth, bw: document.body.scrollWidth, w: w, bad: bad.slice(0, 5) };
}"""


def overflow_ok(page):
    info = page.evaluate(OVERFLOW_JS)
    return info["sw"] <= info["w"] and info["bw"] <= info["w"] and not info["bad"], info


def tab(page, name):
    page.click('.tab[data-tab="%s"]' % name)
    page.wait_for_timeout(170)


def hex_to_rgb(h):
    h = h.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def luminance(rgb):
    def f(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (f(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = luminance(hex_to_rgb(a)), luminance(hex_to_rgb(b))
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def test_viewports(browser, base):
    for width in (360, 390):
        ctx = browser.new_context(viewport={"width": width, "height": 740}, locale="ko-KR", timezone_id="Asia/Seoul", color_scheme="light")
        ctx.add_init_script(MOCK_DATE)
        ctx.add_init_script(SEED_JS)
        page = ctx.new_page()
        page.goto(base + "index.html", wait_until="load")
        page.wait_for_timeout(420)

        ok, info = overflow_ok(page)
        check(ok, "%d 오늘 화면 가로 오버플로 0 (%s)" % (width, info if not ok else "ok"))

        # 하단 탭 라벨 잘림 없음 + 높이
        tabs = page.evaluate("""() => Array.from(document.querySelectorAll('.tab')).map(b => {
            const sp = b.querySelector('span');
            const r = b.getBoundingClientRect();
            return { t: sp ? sp.textContent.trim() : '', fit: sp ? sp.scrollWidth <= sp.clientWidth + 1 : false, h: Math.round(r.height), w: Math.round(r.width) };
        })""")
        check(len(tabs) == 6 and all(t["fit"] for t in tabs), "%d 하단 탭 라벨 6개 잘림 없음 (%s)" % (width, ", ".join(t["t"] for t in tabs)))
        check(all(t["h"] >= 44 for t in tabs), "%d 하단 탭 터치 높이 ≥ 44px (min %d)" % (width, min(t["h"] for t in tabs)))

        # 접근성: 버튼 이름 · 입력칸 라벨
        a11y = page.evaluate("""() => {
            const noName = [];
            for (const b of document.querySelectorAll('button')) {
                if (b.closest('[hidden]')) continue;
                const nm = (b.getAttribute('aria-label') || b.textContent || '').trim();
                if (!nm) noName.push(b.outerHTML.slice(0, 80));
            }
            const noLabel = [];
            for (const el of document.querySelectorAll('input:not([type=hidden]), textarea')) {
                const has = el.getAttribute('aria-label') || el.getAttribute('placeholder') || el.closest('label');
                if (!has) noLabel.push(el.outerHTML.slice(0, 80));
            }
            return { noName: noName.slice(0, 5), noLabel: noLabel.slice(0, 5) };
        }""")
        check(not a11y["noName"], "%d 모든 버튼에 접근 가능한 이름 (%s)" % (width, a11y["noName"]))
        check(not a11y["noLabel"], "%d 모든 입력칸에 라벨/안내문 (%s)" % (width, a11y["noLabel"]))

        # 터치 크기: 주 버튼
        sizes = page.evaluate("""() => Array.from(document.querySelectorAll('.btn')).filter(b => !b.closest('[hidden]')).map(b => Math.round(b.getBoundingClientRect().height))""")
        check(all(h >= 38 for h in sizes), "%d 버튼 높이 ≥ 38px (min %d)" % (width, min(sizes) if sizes else 0))
        inp = page.evaluate("""() => Array.from(document.querySelectorAll('input[type=text], input[type=date], textarea')).filter(e => !e.closest('[hidden]')).map(e => Math.round(e.getBoundingClientRect().height))""")
        check(all(h >= 40 for h in inp), "%d 입력칸 높이 ≥ 40px (min %d)" % (width, min(inp) if inp else 0))

        # 탭마다 오버플로 + 폼·시트 열린 상태
        states = []
        tab(page, "care"); states.append(("심방 목록", page.evaluate(OVERFLOW_JS)))
        page.click('.vhead [data-act="new-visit"]'); page.wait_for_timeout(220); states.append(("심방 폼", page.evaluate(OVERFLOW_JS)))
        page.click('[data-act="visit-cancel"]'); page.wait_for_timeout(150)
        page.click('[data-act="care-seg"][data-seg="growth"]'); page.wait_for_timeout(200); states.append(("양육", page.evaluate(OVERFLOW_JS)))
        page.click('.vhead [data-act="new-growth"]'); page.wait_for_timeout(200); states.append(("양육 폼", page.evaluate(OVERFLOW_JS)))
        page.click('[data-act="growth-cancel"]'); page.wait_for_timeout(150)
        tab(page, "cell"); states.append(("셀", page.evaluate(OVERFLOW_JS)))
        page.click('[data-act="meeting-new"]'); page.wait_for_timeout(240); states.append(("모임 폼", page.evaluate(OVERFLOW_JS)))
        page.click('[data-act="meeting-cancel"]'); page.wait_for_timeout(150)
        page.click('#groupCard [data-act="group-edit"]'); page.wait_for_timeout(200); states.append(("그룹 폼", page.evaluate(OVERFLOW_JS)))
        page.click('[data-act="group-cancel"]'); page.wait_for_timeout(150)
        tab(page, "year"); states.append(("연간", page.evaluate(OVERFLOW_JS)))
        page.click('[data-act="toggle-church-list"]'); page.wait_for_timeout(200); states.append(("교회력 목록", page.evaluate(OVERFLOW_JS)))
        page.click('[data-act="toggle-church-list"]'); page.wait_for_timeout(150)
        tab(page, "prayer"); states.append(("기도·할일", page.evaluate(OVERFLOW_JS)))
        page.locator('#todoList .todo-item [data-act="todo-edit"]').first.click(); page.wait_for_timeout(200); states.append(("할일 수정 시트", page.evaluate(OVERFLOW_JS)))
        page.click('[data-act="sheet-close"]'); page.wait_for_timeout(150)
        tab(page, "settings"); states.append(("설정", page.evaluate(OVERFLOW_JS)))
        page.click('[data-act="widget-help"]'); page.wait_for_timeout(200); states.append(("위젯 안내 시트", page.evaluate(OVERFLOW_JS)))
        page.click('[data-act="sheet-close"]'); page.wait_for_timeout(150)
        page.click('[data-act="reset-all"]'); page.wait_for_timeout(180); states.append(("초기화 1단계 시트", page.evaluate(OVERFLOW_JS)))
        page.click('[data-act="sheet-close"]'); page.wait_for_timeout(150)
        for name, info in states:
            ok = info["sw"] <= info["w"] and info["bw"] <= info["w"] and not info["bad"]
            check(ok, "%d %s 가로 오버플로 0 (%s)" % (width, name, info if not ok else "ok"))

        # 다크
        page.click('[data-act="set-theme"][data-theme="dark"]'); page.wait_for_timeout(200)
        for t in ("today", "care", "cell", "year", "prayer", "settings"):
            tab(page, t)
            ok, info = overflow_ok(page)
            check(ok, "%d %s(다크) 가로 오버플로 0 (%s)" % (width, t, info if not ok else "ok"))
        ctx.close()


def test_contrast_and_auto_theme(browser, base):
    # 라이트 · 다크 대비
    pairs_light = [("#12213a", "#fffbf2", "본문 ink/card"), ("#44536b", "#fffbf2", "보조 ink-2/card"), ("#1e7a5e", "#fffbf2", "에메랄드/card"), ("#a9813a", "#fffbf2", "골드/card")]
    pairs_dark = [("#f2ecdb", "#112039", "본문 ink/card"), ("#c0c9d8", "#112039", "보조 ink-2/card"), ("#58c9a1", "#112039", "에메랄드/card"), ("#e2bd70", "#112039", "골드/card")]
    for a, b, nm in pairs_light:
        r = contrast(a, b)
        need = 4.5 if "골드" not in nm else 3.0
        check(r >= need, "라이트 대비 %s %.1f:1 (≥ %.1f)" % (nm, r, need))
    for a, b, nm in pairs_dark:
        r = contrast(a, b)
        need = 4.5 if "골드" not in nm else 3.0
        check(r >= need, "다크 대비 %s %.1f:1 (≥ %.1f)" % (nm, r, need))

    # prefers-color-scheme: dark + theme auto → 다크 팔레트
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", timezone_id="Asia/Seoul", color_scheme="dark")
    ctx.add_init_script(MOCK_DATE)
    page = ctx.new_page()
    page.goto(base + "index.html", wait_until="load")
    page.wait_for_timeout(360)
    paper = page.evaluate("() => getComputedStyle(document.body).getPropertyValue('--paper').trim()")
    card = page.evaluate("() => getComputedStyle(document.querySelector('.card')).backgroundColor")
    card_n = card.replace(" ", "")
    check(paper == "#0b1626" and card_n == "rgb(17,32,57)", "auto 테마: 기기 다크 설정 따름 (--paper %s, card %s)" % (paper, card))
    ctx.close()

    # 와이드 화면(>=480) 심방 폼 두 칸 정렬
    ctx = browser.new_context(viewport={"width": 600, "height": 900}, locale="ko-KR", timezone_id="Asia/Seoul")
    ctx.add_init_script(MOCK_DATE)
    page = ctx.new_page()
    page.goto(base + "index.html", wait_until="load")
    page.wait_for_timeout(320)
    page.click('.hero [data-act="new-visit"]')
    page.wait_for_timeout(260)
    tops = page.evaluate("""() => Array.from(document.querySelectorAll('#visitForm .two .field')).map(f => Math.round(f.getBoundingClientRect().top))""")
    check(len(tops) == 2 and abs(tops[0] - tops[1]) <= 1, "600px 폭: 날짜·후속 방문일 두 칸 상단 정렬 (top %s)" % tops)
    ctx.close()


def test_assets():
    want = {
        "promo_banner.png": (1200, 630),
        "promo_card_01.png": (1080, 1080),
        "promo_card_02.png": (1080, 1080),
        "promo_card_03.png": (1080, 1080),
        "icon-512-square.png": (512, 512),
        "widget_home_mockup.png": (1080, 1180),
    }
    for f, sz in want.items():
        p = os.path.join(PROMO, f)
        ok = os.path.isfile(p)
        check(ok, "홍보 이미지 존재: %s" % f)
        if ok:
            with Image.open(p) as im:
                check(im.size == sz, "홍보 이미지 규격 %s %s (기대 %s)" % (f, im.size, sz))
    fg = os.path.join(KIT, "graphics", "feature-graphic.png")
    with Image.open(fg) as im:
        check(im.size == (1024, 578), "피처 그래픽 1024×578 (%s)" % (im.size,))
    shots = sorted(f for f in os.listdir(SHOTS) if f.startswith("phone-") and f.endswith(".png"))
    check(len(shots) == 16, "실제 앱 스크린샷 16장 (%d)" % len(shots))
    sizes = set()
    for f in shots:
        with Image.open(os.path.join(SHOTS, f)) as im:
            sizes.add(im.size)
    check(sizes == {(720, 1280)}, "스크린샷 모두 720×1280 (%s)" % sorted(sizes))
    for f in ("icon-192.png", "icon-512.png", "icon-maskable-192.png", "icon-maskable-512.png", "apple-touch-icon.png"):
        p = os.path.join(APPS, "pastor-ministry", "icons", f)
        with Image.open(p) as im:
            exp = (192, 192) if "192" in f else (512, 512) if "512" in f else (180, 180)
            check(im.size == exp, "PWA 아이콘 %s %s" % (f, im.size))


def main():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=APPS))
    base = "http://127.0.0.1:%d/pastor-ministry/" % srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    print("== 검수 2: UI · 레이아웃 · 반응형 · 접근성 (독립) ==")
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            test_viewports(b, base)
            test_contrast_and_auto_theme(b, base)
            b.close()
    finally:
        srv.shutdown()
    test_assets()
    passed = sum(1 for ok, _ in RESULTS if ok)
    failed = [m for ok, m in RESULTS if not ok]
    print("\n검수 2 결과: %d / %d PASS, %d FAIL" % (passed, len(RESULTS), len(failed)))
    if failed:
        for m in failed:
            print("  -", m)
        sys.exit(1)
    print("검수 2 전체 통과 ✅")


if __name__ == "__main__":
    main()
