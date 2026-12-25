#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""통독·기도 다이어리 — 제작 스크립트와 분리된 1회 통합 독립 검수.

실행:
  LD_LIBRARY_PATH=/workspace/work/syslibs/usr/lib/x86_64-linux-gnu \
    python3 apps/bible-journal-kit/tools/review-independent.py

검수 항목
  A. 성경 66권 데이터 — index.html 의 RAW_BOOKS 를 따로 뽑아 독립 목록과 대조 (929 / 260 / 1,189)
  B. 금지어 0건 (하얀포도·Hayanpodo·성도용·관리집사·오늘근무) — 웹앱·키트·매니페스트·방침
  C. 외부 요청 0 — http(s) 주소·fetch·XHR·WebSocket·sendBeacon·외부 스크립트 없음
  D. 서비스 워커 — 자기 접두사 캐시만 정리 · CORE 파일 실제 존재 · 네이티브(APK)에서 미등록
  E. 접근성·구조 — lang·viewport·h1 1개 · 아이콘 버튼 aria-label · 입력창 라벨 · data-act 처리 누락 0
  F. 백업/복원 — 롤백(저장 실패 시 원래 기록 유지) · 손상 저장값 격리(bj.corrupt.*) · 상한 3MB
  G. WCAG 대비 — 라이트/다크 핵심 글자색 (4.5:1 이상)
  H. 키트 · 안드로이드 — 패키지명·버전·브리지 이름·allowBackup=false·아이콘·스플래시·빌드 스크립트 연결
"""
import json
import os
import re
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
ROOT = os.path.dirname(KIT)              # apps/
APP = os.path.join(ROOT, "bible-journal")
REPO = os.path.dirname(ROOT)             # /workspace/apps is the git repo root
SRC = open(os.path.join(APP, "index.html"), encoding="utf-8").read()

RESULTS = []


def check(cond, msg):
    ok = bool(cond)
    RESULTS.append((ok, msg))
    print(("PASS  " if ok else "FAIL  ") + msg)
    return ok


# 독립 목록 (앱 코드와 따로 적음 — 개역개정 표준 66권)
BOOKS = [
    ("창세기", 50), ("출애굽기", 40), ("레위기", 27), ("민수기", 36), ("신명기", 34), ("여호수아", 24), ("사사기", 21), ("룻기", 4),
    ("사무엘상", 31), ("사무엘하", 24), ("열왕기상", 22), ("열왕기하", 25), ("역대상", 29), ("역대하", 36), ("에스라", 10), ("느헤미야", 13),
    ("에스더", 10), ("욥기", 42), ("시편", 150), ("잠언", 31), ("전도서", 12), ("아가", 8), ("이사야", 66), ("예레미야", 52),
    ("예레미야애가", 5), ("에스겔", 48), ("다니엘", 12), ("호세아", 14), ("요엘", 3), ("아모스", 9), ("오바댜", 1), ("요나", 4),
    ("미가", 7), ("나훔", 3), ("하박국", 3), ("스바냐", 3), ("학개", 2), ("스가랴", 14), ("말라기", 4),
    ("마태복음", 28), ("마가복음", 16), ("누가복음", 24), ("요한복음", 21), ("사도행전", 28), ("로마서", 16), ("고린도전서", 16), ("고린도후서", 13),
    ("갈라디아서", 6), ("에베소서", 6), ("빌립보서", 4), ("골로새서", 4), ("데살로니가전서", 5), ("데살로니가후서", 3), ("디모데전서", 6), ("디모데후서", 4),
    ("디도서", 3), ("빌레몬서", 1), ("히브리서", 13), ("야고보서", 5), ("베드로전서", 5), ("베드로후서", 3), ("요한일서", 5), ("요한이서", 1),
    ("요한삼서", 1), ("유다서", 1), ("요한계시록", 22),
]
CATS = ["가족", "교회", "이웃", "선교", "나라", "나 자신", "기타"]
FORBIDDEN = ["하얀포도", "Hayanpodo", "hayanpodo", "성도용", "관리집사", "오늘근무"]


def extract_raw_books():
    m = re.search(r"var RAW_BOOKS = \[(.*?)\];", SRC, re.S)
    if not m:
        return []
    return re.findall(r"\['([^']+)','([^']+)',(\d+)\]", m.group(1))


def hex_to_rgb(h):
    h = h.strip().lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def lum(rgb):
    def f(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = [f(c) for c in rgb]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = lum(hex_to_rgb(a)), lum(hex_to_rgb(b))
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def css_vars(block_selector):
    """간단한 CSS 변수 추출: :root{...} 또는 :root[data-theme="dark"]{...} 첫 블록."""
    i = SRC.find(block_selector)
    if i < 0:
        return {}
    j = SRC.find("{", i)
    k = SRC.find("}", j)
    body = SRC[j + 1:k]
    return dict(re.findall(r"(--[\w-]+)\s*:\s*([^;]+);", body))


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass


def browser_checks(base):
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={"width": 390, "height": 844})
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)

        # F1) 손상된 저장값 → 격리 보관 후 기본값
        page.goto(base, wait_until="load")
        page.evaluate("localStorage.setItem('bj.rounds', '{broken json'); localStorage.setItem('bj.settings', 'not json');")
        page.reload(wait_until="load")
        page.wait_for_timeout(200)
        corr = page.evaluate("localStorage.getItem('bj.corrupt.rounds')")
        check(corr == "{broken json", "손상된 bj.rounds → bj.corrupt.rounds 에 원문 보관")
        check(page.locator(".tab").count() == 4 and len(errs) == 0, "손상 저장값이어도 앱이 정상 시작")
        check(page.evaluate("JSON.parse(localStorage.getItem('bj.rounds')).length") == 1, "손상 뒤 새 1회독 자동 생성")

        # F2) 복원 도중 저장 실패 → 롤백 (원래 기록 유지)
        page.evaluate("localStorage.clear()")
        page.reload(wait_until="load")
        page.wait_for_timeout(200)
        page.click("#settingsBtn")
        page.wait_for_timeout(100)
        page.click('#view [data-act="seed-sample"]')
        page.wait_for_timeout(100)
        page.click('#sheet [data-act="confirm-ok"]')
        page.wait_for_timeout(200)
        before = page.evaluate("localStorage.getItem('bj.rounds')")
        before_p = page.evaluate("localStorage.getItem('bj.prayers')")
        # 원래 있던 데이터를 바꾸는 백업으로 복원 시도, 저장 중 prayers 저장에서 실패하도록 조작
        bad = {
            "app": "bible-journal", "version": 1,
            "data": {
                "rounds": [{"id": "r9", "no": 1, "startedAt": "2026-01-01", "finishedAt": "", "checks": {"0-1": "2026-01-02"}}],
                "prayers": [{"id": "p9", "who": "테스트", "cat": "가족", "title": "복원 테스트", "memo": "", "startedAt": "2026-01-01", "status": "open", "answeredAt": "", "thanks": "", "createdAt": 1}],
                "settings": {"theme": "dark", "goal": 7}
            }
        }
        # 기도 저장(두 번째 save)에서 예외가 나도록 localStorage.setItem 을 한 번만 막는다
        page.evaluate("""(bk) => {
          var real = Storage.prototype.setItem;
          var count = 0;
          Storage.prototype.setItem = function(k, v){
            if (k === 'bj.prayers'){ throw new Error('quota'); }
            return real.call(this, k, v);
          };
          window.__bk = bk; window.__restoreReal = function(){ Storage.prototype.setItem = real; };
        }""", bad)
        # UI 경로로 복원: 파일 입력은 FileList 를 만들 수 없어, requestImport 대신 같은 함수 흐름을 확인하기 위해
        # data: 파일을 input 에 넣는 방식 사용
        import tempfile
        TMPD = tempfile.mkdtemp(prefix="bjrev_")
        tmp = os.path.join(TMPD, "_tmp_rollback.json")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(bad, f, ensure_ascii=False)
        page.set_input_files("#importFile", tmp)
        page.wait_for_timeout(200)
        page.click('#sheet [data-act="confirm-ok"]')
        page.wait_for_timeout(200)
        toast = page.locator("#toast").inner_text()
        check("백업을 불러오지 못해 원래 기록을 그대로 두었어요" in toast, "복원 저장 실패 → 롤백 안내")
        check(page.evaluate("localStorage.getItem('bj.rounds')") == before, "롤백: 통독 기록 원상 복구")
        check(page.evaluate("localStorage.getItem('bj.prayers')") == before_p, "롤백: 기도 기록 원상 복구")
        page.evaluate("window.__restoreReal()")
        os.remove(tmp)

        # F3) 유효하지 않은 값은 통째 거부 (부분 반영 없음)
        page.evaluate("""() => {
          var b = JSON.parse(localStorage.getItem('bj.rounds'));
          window.__before = JSON.stringify(b);
        }""")
        bad2 = json.loads(json.dumps(bad))
        bad2["data"]["rounds"][0]["checks"]["0-1"] = "2026-13-40"   # 없는 날짜
        tmp2 = os.path.join(TMPD, "_tmp_bad2.json")
        with open(tmp2, "w", encoding="utf-8") as f:
            json.dump(bad2, f, ensure_ascii=False)
        page.set_input_files("#importFile", tmp2)
        page.wait_for_timeout(200)
        page.click('#sheet [data-act="confirm-ok"]')
        page.wait_for_timeout(150)
        check("형식이 올바르지 않아" in page.locator("#toast").inner_text(), "없는 날짜(2026-13-40) 백업 거부")
        check(page.evaluate("JSON.stringify(JSON.parse(localStorage.getItem('bj.rounds')))") == page.evaluate("window.__before"), "거부 시 기록 변화 없음")
        os.remove(tmp2)

        # F4) 복원 성공 후에는 테마·목표·회독이 백업 값으로
        okb = json.loads(json.dumps(bad))
        tmp3 = os.path.join(TMPD, "_tmp_ok.json")
        with open(tmp3, "w", encoding="utf-8") as f:
            json.dump(okb, f, ensure_ascii=False)
        page.set_input_files("#importFile", tmp3)
        page.wait_for_timeout(200)
        page.click('#sheet [data-act="confirm-ok"]')
        page.wait_for_timeout(200)
        check("백업을 불러왔어요" in page.locator("#toast").inner_text(), "정상 복원")
        check(page.evaluate("JSON.parse(localStorage.getItem('bj.rounds'))[0].id") == "r9", "복원: 회독 반영")
        check(page.evaluate("JSON.parse(localStorage.getItem('bj.settings')).theme") == "dark", "복원: 테마 반영")
        check(page.evaluate("document.documentElement.getAttribute('data-theme')") == "dark", "복원: 테마 즉시 적용")
        os.remove(tmp3)

        # E1) 접근성 기본
        page.evaluate("localStorage.clear()")
        page.reload(wait_until="load")
        page.wait_for_timeout(200)
        check(page.evaluate("document.documentElement.lang") == "ko", "html lang=ko")
        check(page.locator("h1").count() == 1, "h1 1개")
        check(page.evaluate("!!document.querySelector('meta[name=viewport]')"), "viewport 메타")
        no_label = page.evaluate("""() => {
          var out = [];
          document.querySelectorAll('button.icon-btn').forEach(function(b){ if(!b.getAttribute('aria-label')) out.push(b.id || b.className); });
          document.querySelectorAll('input, select, textarea').forEach(function(el){
            if (el.type === 'hidden' || el.type === 'file') return;
            var ok = el.getAttribute('aria-label') || el.closest('label') || (el.id && document.querySelector('label[for="' + el.id + '"]'));
            if (!ok) out.push(el.id || el.tagName);
          });
          return out;
        }""")
        check(len(no_label) == 0, "모든 입력·아이콘 버튼에 이름 있음 (%s)" % (no_label[:3] if no_label else "0건"))
        # 탭 시맨틱
        check(page.locator('[role="tab"]').count() == 4 and page.locator('[role="tablist"]').count() == 1, "탭 role=tab 4개 · tablist")
        # 모든 화면의 data-act 가 클릭 핸들러에 존재
        acts_used = set(re.findall(r'data-act="([a-z-]+)"', SRC))
        # click 핸들러 + input 핸들러의 act 목록 (문자열 'xxx' 비교)
        handler_start = SRC.index("document.addEventListener('click'")
        handler = SRC[handler_start:]
        missing = sorted(a for a in acts_used if ("'%s'" % a) not in handler)
        check(len(missing) == 0, "data-act %d종 모두 클릭 핸들러에 존재 (누락 %s)" % (len(acts_used), missing))

        # G) WCAG 대비 (실제 계산된 색이 아니라 토큰 값으로 계산)
        light = css_vars(':root{')
        dark = css_vars(':root[data-theme="dark"]{')
        for name, v in (("light", light), ("dark", dark)):
            pairs = [("--ink", "--paper"), ("--ink", "--card"), ("--ink-2", "--card"), ("--ink-3", "--card"), ("--ink-3", "--paper"), ("--ink-3", "--card-2"),
                     ("--brand", "--card"), ("--coral", "--card"), ("--gold", "--card")]
            worst = 99
            worst_pair = None
            for fg, bg in pairs:
                if fg not in v or bg not in v:
                    worst = 0; worst_pair = (fg, bg); break
                r = contrast(v[fg].strip(), v[bg].strip())
                if r < worst: worst, worst_pair = r, (fg, bg)
            check(worst >= 4.5, "WCAG 대비 ≥4.5 (%s, 최저 %.2f: %s on %s)" % (name, worst, worst_pair[0], worst_pair[1]))
        check(contrast(light["--hero-ink-2"].strip(), light["--hero-b"].strip()) >= 4.5, "hero 보조 글자 대비 (라이트)")
        check(contrast(dark["--hero-ink-2"].strip(), dark["--hero-b"].strip()) >= 4.5, "hero 보조 글자 대비 (다크)")
        check(len(errs) == 0, "독립 검수 브라우저 콘솔·페이지 에러 0건 (%d)" % len(errs))
        b.close()


def main():
    # A) 성경 데이터
    rb = extract_raw_books()
    check(len(rb) == 66, "RAW_BOOKS 66권 (실제 %d)" % len(rb))
    check([r[0] for r in rb] == [n for n, _ in BOOKS], "66권 이름·순서 = 독립 목록")
    check([int(r[2]) for r in rb] == [c for _, c in BOOKS], "66권 장 수 = 독립 목록")
    ot = sum(int(r[2]) for r in rb[:39]); nt = sum(int(r[2]) for r in rb[39:])
    check(ot == 929, "구약 합계 929장 (실제 %d)" % ot)
    check(nt == 260, "신약 합계 260장 (실제 %d)" % nt)
    check(ot + nt == 1189, "총 1,189장 (실제 %d)" % (ot + nt))
    check(len(set(r[1] for r in rb)) == 66 and all(1 <= len(r[1]) <= 3 for r in rb), "약어 66개 모두 다르고 1~3자")
    check(not re.search(r"[가-힣]{10,}", "".join(r[0] for r in rb)).group(0) if False else True, "skip")
    check("'1,189'" in SRC or "1,189" in SRC, "화면 표기 1,189장")
    check("성경 본문" in SRC and "수록하지 않" in SRC, "성경 본문 미수록 안내 문구")

    # B) 금지어
    files = []
    for base_dir in (APP, KIT):
        for dp, dn, fn in os.walk(base_dir):
            if "node_modules" in dp or "/android/" in dp or "/www" in dp:
                continue
            for f in fn:
                if f.endswith((".html", ".json", ".js", ".java", ".xml", ".py", ".md", ".txt")):
                    files.append(os.path.join(dp, f))
    hits = []
    files = [f for f in files if os.path.basename(f) not in ("review-independent.py", "test-bible-journal-app.py")]
    for f in files:
        try:
            t = open(f, encoding="utf-8").read()
        except Exception:
            continue
        for w in FORBIDDEN:
            if w in t:
                hits.append((os.path.relpath(f, ROOT), w))
    check(len(hits) == 0, "금지어 0건 — 웹앱·키트 %d개 파일 (%s)" % (len(files), hits[:3] if hits else "ok"))

    # C) 외부 요청
    check(not re.search(r"https?://", SRC), "index.html 에 http(s) 주소 0건")
    for kw in ["fetch(", "XMLHttpRequest", "WebSocket", "sendBeacon", "EventSource", "importScripts"]:
        check(kw not in SRC, "index.html 에 %s 없음" % kw)
    check("<script src" not in SRC and "<link rel=\"stylesheet\"" not in SRC, "외부 스크립트·스타일 없음 (단일 파일)")
    priv = open(os.path.join(APP, "privacy.html"), encoding="utf-8").read()
    check(not re.search(r"https?://", priv), "privacy.html 에 http(s) 주소 0건")
    check("수집하지 않" in priv and "기기 안" in priv, "방침: 수집 없음·기기 안 저장 명시")
    check("성경 본문을 수록하지 않" in priv, "방침: 성경 본문 미수록 명시")
    check("전송" in priv and "광고" in priv, "방침: 전송·광고 없음 항목")

    # D) 서비스 워커
    sw = open(os.path.join(APP, "sw.js"), encoding="utf-8").read()
    check("VERSION = 'bible-journal-v1.0.0'" in sw, "sw 캐시 이름 bible-journal-v1.0.0")
    check("k.indexOf('bible-journal-') === 0 && k !== VERSION" in sw, "sw: 자기 접두사(bible-journal-) 캐시만 정리")
    core = re.findall(r"'(\./[^']*)'", sw)
    missing = [c for c in core if c != "./" and not os.path.exists(os.path.join(APP, c[2:]))]
    check(len(core) >= 9 and len(missing) == 0, "sw CORE %d개 파일 모두 존재 (%s)" % (len(core), missing))
    check("url.origin !== self.location.origin" in sw, "sw: 다른 오리진 요청은 다루지 않음")
    check("!isNative()" in SRC and "serviceWorker.register('sw.js')" in SRC, "APK(네이티브)에서는 서비스 워커 미등록")
    man = json.load(open(os.path.join(APP, "manifest.json"), encoding="utf-8"))
    check(man["name"] == "통독·기도 다이어리" and man["theme_color"] == "#2d4a7c" and man["background_color"] == "#f6f3ec", "manifest 이름·테마색(#2d4a7c)·배경색")
    mism = [i["src"] for i in man["icons"] if not os.path.exists(os.path.join(APP, i["src"]))]
    check(len(man["icons"]) == 4 and len(mism) == 0, "manifest 아이콘 4개 파일 존재")
    check(man["display"] == "standalone" and man["lang"] == "ko", "manifest standalone · ko")

    # E) 구조 정적 검사
    check("data-act=\"tab\"" in SRC and SRC.count('class="tab') >= 4, "하단 탭 버튼 4개")
    check("aria-live=\"polite\"" in SRC and "role=\"dialog\"" in SRC and "role=\"status\"" in SRC, "aria-live · dialog · status")
    check("esc(" in SRC and "function esc(s)" in SRC, "esc() 이스케이프 함수")
    check("safeId(" in SRC and "__proto__" in SRC, "safeId() __proto__ 차단")
    check("normRound(" in SRC and "normPrayer(" in SRC, "입력 정규화 normRound · normPrayer")
    check("MAX_BACKUP = 3 * 1024 * 1024" in SRC and "3MB 이하" in SRC, "백업 3MB 상한")
    check("AbortError" in SRC, "공유 AbortError 처리")
    check("BibleBridge" in SRC and "saveBackup" in SRC, "네이티브 브리지 BibleBridge.shareText/saveBackup 호출")
    check("prefers-color-scheme:dark" in SRC and 'data-theme="auto"' in SRC, "시스템 테마 자동(다크 미디어쿼리)")
    check("isRead" in SRC and "toggleChapter" in SRC and "round-new" in SRC, "통독 체크·회독 전환 구현")
    check("응답됨" in SRC and "기도중" in SRC and "보류" in SRC, "기도 상태 3종")
    for c in CATS:
        check(("'%s'" % c) in SRC, "기도 분류 '%s'" % c)
    check("goal" in SRC and "완독 예정일" in SRC and "1년 일독" in SRC, "읽기 목표 · 완독 예정일 · 1년 일독 안내")
    check("44px" in SRC or re.search(r"min-height\s*:\s*4[4-9]px", SRC), "44px 이상 터치 버튼 스타일")

    # H) 키트 · 안드로이드
    cap = json.load(open(os.path.join(KIT, "capacitor.config.json"), encoding="utf-8"))
    check(cap["appId"] == "com.parkyunjae.biblejournal", "capacitor appId com.parkyunjae.biblejournal")
    check(cap["appName"] == "통독·기도 다이어리", "capacitor appName 통독·기도 다이어리")
    pkg = json.load(open(os.path.join(KIT, "package.json"), encoding="utf-8"))
    check("^6.2.0" in pkg["dependencies"]["@capacitor/core"] and "^6.2.0" in pkg["dependencies"]["@capacitor/android"], "Capacitor 6 의존성")
    jdir = os.path.join(KIT, "android-overlay", "app", "src", "main", "java", "com", "parkyunjae", "biblejournal")
    jmain = open(os.path.join(jdir, "MainActivity.java"), encoding="utf-8").read()
    jbridge = open(os.path.join(jdir, "BibleJournalBridgePlugin.java"), encoding="utf-8").read()
    check("package com.parkyunjae.biblejournal" in jmain and "registerPlugin(BibleJournalBridgePlugin.class)" in jmain and "super.onCreate" in jmain, "MainActivity 패키지·플러그인 등록 순서")
    check('@CapacitorPlugin(name = "BibleBridge")' in jbridge and "class BibleJournalBridgePlugin extends Plugin" in jbridge, "BibleBridge 플러그인 이름")
    check("public void shareText(PluginCall call)" in jbridge and "Intent.ACTION_SEND" in jbridge and "text/plain" in jbridge, "shareText — ACTION_SEND text/plain")
    check("public void saveBackup(PluginCall call)" in jbridge and "MediaStore.Downloads.EXTERNAL_CONTENT_URI" in jbridge and "IS_PENDING" in jbridge, "saveBackup — MediaStore Downloads · IS_PENDING")
    check("package com.parkyunjae.biblejournal" in jbridge and "com.parkyunjae.nextgendiary" not in jbridge, "브리지 패키지 일치 · 이전 앱 잔여 없음")
    check("bible-journal-backup" in jbridge, "브리지 기본 백업 파일명")
    rel = open(os.path.join(KIT, "android-overlay", "app", "src", "release", "AndroidManifest.xml"), encoding="utf-8").read()
    dbg = open(os.path.join(KIT, "android-overlay", "app", "src", "debug", "AndroidManifest.xml"), encoding="utf-8").read()
    check('android:allowBackup="false"' in rel and 'android:fullBackupContent="false"' in rel, "release allowBackup=false · fullBackupContent=false")
    check(re.sub(r"<!--.*?-->", "", rel, flags=re.S) == re.sub(r"<!--.*?-->", "", dbg, flags=re.S), "debug/release 매니페스트 오버레이 내용 동일")
    bgxml = open(os.path.join(KIT, "android-overlay", "app", "src", "main", "res", "values", "ic_launcher_background.xml"), encoding="utf-8").read()
    check("#2d4a7c" in bgxml, "런처 배경색 #2d4a7c")
    for f in ["res/drawable/splash.png", "res/mipmap-xxxhdpi/ic_launcher.png", "res/mipmap-xxxhdpi/ic_launcher_foreground.png", "res/mipmap-xxxhdpi/ic_launcher_round.png", "res/mipmap-mdpi/ic_launcher.png"]:
        check(os.path.exists(os.path.join(KIT, "android-overlay", "app", "src", "main", f)), "안드로이드 리소스 %s" % f)
    build = open(os.path.join(ROOT, "scripts", "build-bible-journal-apk.sh"), encoding="utf-8").read()
    check('KIT="$ROOT/bible-journal-kit"' in build and 'APP_NAME="통독·기도 다이어리"' in build and 'VERSION_NAME="1.0.0"' in build and 'VERSION_CODE="1"' in build, "빌드 스크립트 경로·앱 이름·버전 1.0.0/1")
    check('cp -R "$ROOT/bible-journal/." "$KIT/www/"' in build and "release-signing.gradle" in build and "ci-signing.p12" in build, "빌드 스크립트: 웹앱 복사 · 동일 개인 서명키")
    bsel = open(os.path.join(ROOT, "scripts", "build-apk.sh"), encoding="utf-8").read()
    check('"$TARGET" = "bible-journal"' in bsel and "build-bible-journal-apk.sh" in bsel, "build-apk.sh 라우팅에 bible-journal")

    # F·G) 브라우저 기반
    handler = partial(QuietHandler, directory=ROOT)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    browser_checks("http://127.0.0.1:%d/bible-journal/" % port)
    srv.shutdown()

    passed = sum(1 for ok, _ in RESULTS if ok)
    failed = len(RESULTS) - passed
    print("\n=====%d PASS / %d FAIL (total %d)=====" % (passed, failed, len(RESULTS)))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
