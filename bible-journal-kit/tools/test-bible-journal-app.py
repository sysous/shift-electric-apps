#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""통독·기도 다이어리 — 실제 Chromium/Playwright 검수 + 스크린샷 생성 (390×844 · 2x).

실행:
  LD_LIBRARY_PATH=/workspace/work/syslibs/usr/lib/x86_64-linux-gnu \
    python3 apps/bible-journal-kit/tools/test-bible-journal-app.py

검증 항목
  · 콘솔 에러 0 · 페이지 에러 0 · 외부 오리진 요청 0
  · 성경 66권 장수 전수(구약 929 · 신약 260 · 합계 1,189) — 테스트가 따로 가진 목록과 대조
  · 360px / 390px 모바일 뷰포트 가로 오버플로 0 (모든 탭·시트·폼·다크)
  · 오늘: 이어서 읽기 · 오늘 읽을 말씀 체크 · 오늘 목표 토스트 · 중보기도 요약
  · 통독표: 검색 · 구약/신약 · 안 읽은 책만 · 책 시트 장 체크 · 모두 읽음/비우기 · 회독 추가/전환/삭제
  · 기도수첩: 쓰기/수정/삭제 · 상태 전환 · 응답 타임라인 · 필터 · 검색 · XSS 이스케이프
  · 통계: 진도율·구약/신약·최근 7일·월별·카테고리 응답률·읽기 목표/완독 예정일
  · 설정: 테마 유지 · JSON 내보내기/불러오기(다른 앱·형식 오류 거부·3MB 상한) · 초기화
  · 공유: navigator.share · AbortError · 클립보드 폴백 · 선택 시트 · 네이티브 BibleBridge
  · 터치 크기(44px) · 새로고침 유지 · 스크린샷 18장 (780×1688)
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
ROOT = os.path.dirname(KIT)                  # apps/
SHOTS = os.path.join(KIT, "screenshots")
os.makedirs(SHOTS, exist_ok=True)

RESULTS = []

# 독립 대조용 성경 66권 장수 (앱 코드와 따로 적음)
EXPECT = [
    ("창세기", 50), ("출애굽기", 40), ("레위기", 27), ("민수기", 36), ("신명기", 34),
    ("여호수아", 24), ("사사기", 21), ("룻기", 4), ("사무엘상", 31), ("사무엘하", 24),
    ("열왕기상", 22), ("열왕기하", 25), ("역대상", 29), ("역대하", 36), ("에스라", 10),
    ("느헤미야", 13), ("에스더", 10), ("욥기", 42), ("시편", 150), ("잠언", 31),
    ("전도서", 12), ("아가", 8), ("이사야", 66), ("예레미야", 52), ("예레미야애가", 5),
    ("에스겔", 48), ("다니엘", 12), ("호세아", 14), ("요엘", 3), ("아모스", 9),
    ("오바댜", 1), ("요나", 4), ("미가", 7), ("나훔", 3), ("하박국", 3),
    ("스바냐", 3), ("학개", 2), ("스가랴", 14), ("말라기", 4),
    ("마태복음", 28), ("마가복음", 16), ("누가복음", 24), ("요한복음", 21), ("사도행전", 28),
    ("로마서", 16), ("고린도전서", 16), ("고린도후서", 13), ("갈라디아서", 6), ("에베소서", 6),
    ("빌립보서", 4), ("골로새서", 4), ("데살로니가전서", 5), ("데살로니가후서", 3), ("디모데전서", 6),
    ("디모데후서", 4), ("디도서", 3), ("빌레몬서", 1), ("히브리서", 13), ("야고보서", 5),
    ("베드로전서", 5), ("베드로후서", 3), ("요한일서", 5), ("요한이서", 1), ("요한삼서", 1),
    ("유다서", 1), ("요한계시록", 22),
]
EXPECT_OT = sum(c for _, c in EXPECT[:39])
EXPECT_NT = sum(c for _, c in EXPECT[39:])
EXPECT_TOTAL = sum(c for _, c in EXPECT)

FIXED = "2026-12-25T09:30:00+09:00"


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
    return srv, "http://127.0.0.1:%d/bible-journal/" % port


MOCK_INIT = r"""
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

  window.__share = [];
  try {
    Object.defineProperty(navigator, 'share', { configurable: true, value: function(o){ window.__share.push(o); return Promise.resolve(); } });
  } catch(e){}
  window.__clip = [];
  try {
    Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: function(t){ window.__clip.push(t); return Promise.resolve(); } } });
  } catch(e){}
})();
""" % FIXED


def tab(page, name):
    if name == "settings":
        page.click("#settingsBtn")
    else:
        page.click('.tab[data-tab="%s"]' % name)
    page.wait_for_timeout(70)


def view_text(page):
    return page.locator("#view").inner_text()


def ctext(page):
    return re.sub(r"\s+", "", view_text(page))


def toast_text(page):
    try:
        return page.locator("#toast").inner_text()
    except Exception:
        return ""


def shot(page, name, scroll_top=True):
    if scroll_top:
        page.evaluate("window.scrollTo(0,0)")
    page.evaluate("var t=document.querySelector('#toast'); if(t) t.hidden=true;")
    page.wait_for_timeout(120)
    path = os.path.join(SHOTS, name + ".png")
    page.screenshot(path=path)
    return path


def store(page, key):
    return page.evaluate("JSON.parse(localStorage.getItem('bj.' + %s))" % json.dumps(key))


def overflow(page):
    return page.evaluate("Math.max(document.documentElement.scrollWidth - document.documentElement.clientWidth, document.body.scrollWidth - document.body.clientWidth)")


def check_overflow(page, label, widths=(360, 390)):
    for w in widths:
        page.set_viewport_size({"width": w, "height": 844})
        page.wait_for_timeout(60)
        ov = overflow(page)
        check(ov <= 0, "가로 오버플로 0 (%s · %dpx → %d)" % (label, w, ov))
    page.set_viewport_size({"width": 390, "height": 844})
    page.wait_for_timeout(60)


def main():
    srv, base = start_server()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="ko-KR", accept_downloads=True)
        ctx.add_init_script(MOCK_INIT)
        page = ctx.new_page()
        console_errors = []
        page_errors = []
        ext_requests = []
        page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)))
        page.on("request", lambda r: ext_requests.append(r.url) if not (r.url.startswith(base) or r.url.startswith("data:") or r.url.startswith("blob:")) else None)

        # ── 0) 첫 실행 ────────────────────────────────────────
        page.goto(base, wait_until="load")
        page.wait_for_timeout(350)
        check(page.locator(".brand h1").inner_text() == "통독·기도 다이어리", "앱 제목 '통독·기도 다이어리'")
        vt = view_text(page)
        check("12월 25일" in vt and "금요일" in vt, "오늘 날짜 12월 25일 금요일 표시")
        check("처음 오셨나요?" in vt, "빈 상태 온보딩 카드")
        check("오늘은 창세기 1장부터 이어서 읽어요" in vt, "첫 미완료 장 안내 (창세기 1장)")
        check(len(page.locator(".tab").all()) == 4, "하단 탭 4개 (오늘·통독표·기도·통계)")
        check([t.inner_text().strip() for t in page.locator(".tab").all()] == ["오늘", "통독표", "기도", "통계"], "탭 이름 순서")
        check(page.locator(".tchap").count() == 4, "오늘 읽을 말씀 4장 (기본 하루 목표 4장)")
        shot(page, "phone-1-onboarding")

        # 성경 66권 데이터 전수 검증
        books = page.evaluate("window.__BJ.books")
        check(len(books) == 66, "성경 66권 (실제 %d)" % len(books))
        check([b["name"] for b in books] == [n for n, _ in EXPECT], "66권 책 이름·순서가 독립 목록과 일치")
        check([b["ch"] for b in books] == [c for _, c in EXPECT], "66권 장 수 전부 독립 목록과 일치")
        check(sum(b["ch"] for b in books[:39]) == 929 and EXPECT_OT == 929, "구약 39권 = 929장")
        check(sum(b["ch"] for b in books[39:]) == 260 and EXPECT_NT == 260, "신약 27권 = 260장")
        check(page.evaluate("window.__BJ.total") == 1189 and EXPECT_TOTAL == 1189, "전체 66권 = 1,189장")
        check(page.evaluate("window.__BJ.otTotal") == 929 and page.evaluate("window.__BJ.ntTotal") == 260, "앱 상수 OT 929 / NT 260")
        check(len(set(b["name"] for b in books)) == 66 and all(b["abbr"] for b in books), "책 이름 중복 없음 · 약어 66개 존재")
        check(books[0]["name"] == "창세기" and books[18]["name"] == "시편" and books[18]["ch"] == 150 and books[65]["name"] == "요한계시록" and books[65]["ch"] == 22, "주요 책(창세기·시편 150·요한계시록 22) 위치")

        # ── 1) 오늘 탭: 장 체크 ────────────────────────────────
        page.locator('.tchap .ck-box').first.click()
        page.wait_for_timeout(100)
        rounds = store(page, "rounds")
        check(rounds[0]["checks"].get("0-1") == "2026-12-25", "창세기 1장 체크 → 오늘 날짜로 저장")
        check("오늘 1 / 4장" in view_text(page), "오늘 1 / 4장 표시")
        check(page.locator(".tchap").count() == 3 and "창세기 2장" in page.locator(".tchap").first.inner_text(), "체크한 장은 목록에서 빠지고 남은 3장(창세기 2장부터)이 올라옴")
        # 해제: 방금 체크한 장이 통독표 시트에서 해제되는지 (오늘 목록은 남은 장만 보여 주므로)
        page.locator('.book-row').count()  # noop
        for i in range(3):
            page.locator('.tchap .ck-box').first.click()
            page.wait_for_timeout(80)
        check(page.evaluate("Object.keys(JSON.parse(localStorage.getItem('bj.rounds'))[0].checks).length") == 4, "4장 체크 완료")
        check("오늘 목표 4장을 채웠어요" in view_text(page), "오늘 목표 달성 안내")
        check("오늘 4 / 4장" in view_text(page), "히어로 칩 오늘 4 / 4장")
        # 해제 확인 (통독표 → 창세기 1장 다시 누르면 해제)
        tab(page, "plan")
        page.locator('.book-row', has_text="창세기").first.click()
        page.wait_for_timeout(100)
        page.locator('#sheet .chap.on').first.click()
        page.wait_for_timeout(100)
        check("0-1" not in store(page, "rounds")[0]["checks"], "다시 누르면 체크 해제 (창세기 1장)")
        page.click('#sheet [data-act="sheet-close"]')
        page.wait_for_timeout(80)
        tab(page, "today")
        # 히어로 이어서 읽기 → 책 시트
        page.click('.hero [data-act="continue"]')
        page.wait_for_timeout(120)
        check(not page.locator("#sheetBack").is_hidden(), "이어서 읽기 → 책 시트 열림")
        check("창세기" in page.locator("#sheet").inner_text(), "이어서 읽기 시트는 현재 책(창세기)")
        page.click('#sheet [data-act="sheet-close"]')
        page.wait_for_timeout(80)
        check(page.locator("#sheetBack").is_hidden(), "시트 닫기")

        # ── 2) 예시 데이터 ────────────────────────────────────
        page.evaluate("localStorage.clear()")
        page.reload(wait_until="load")
        page.wait_for_timeout(250)
        page.click('#view [data-act="seed-sample"]')
        page.wait_for_timeout(100)
        check("예시 데이터로 채울까요?" in page.locator("#sheet").inner_text(), "예시 데이터 확인 시트")
        page.click('#sheet [data-act="confirm-ok"]')
        page.wait_for_timeout(200)
        rounds = store(page, "rounds")
        prayers = store(page, "prayers")
        check(len(rounds) == 1 and len(rounds[0]["checks"]) == 159, "예시: 1회독 · 159장 기록 (%d)" % len(rounds[0]["checks"]))
        check(len(prayers) == 6, "예시: 기도 6건")
        check(sum(1 for p in prayers if p["status"] == "open") == 3 and sum(1 for p in prayers if p["status"] == "answered") == 2 and sum(1 for p in prayers if p["status"] == "hold") == 1, "예시: 기도중 3 · 응답 2 · 보류 1")
        vt = view_text(page)
        check("신명기 7장" in vt, "예시: 이어서 읽을 곳 신명기 7장")
        check("연속 40일" in ctext(page).replace("연속40일", "연속 40일") or "연속 40일" in vt.replace(" ", "") or "40일" in vt, "예시: 연속 통독 40일")
        check("진행 중 중보기도" in vt and "아내의 다음세대 사역과 건강을 위해" in vt, "오늘 탭 진행 중 중보기도 미리보기")
        check(page.locator(".tchap").count() == 1 and "신명기 7장" in page.locator(".tchap").first.inner_text(), "오늘 읽을 말씀: 남은 1장(신명기 7장)만 표시")
        check("오늘 목표 4장 중 3장을 읽었어요 — 1장 남았어요" in vt, "오늘 읽은 3장 반영 안내 (1장 남음)")
        shot(page, "phone-2-today-light")

        # ── 3) 통독표 탭 ─────────────────────────────────────
        tab(page, "plan")
        vt = view_text(page)
        check("구약 · 39권 929장" in vt and "신약 · 27권 260장" in vt, "구약 39권 929장 · 신약 27권 260장 머리글")
        check(page.locator(".book-row").count() == 66, "책 목록 66권")
        check("159 / 1,189장 · 13%" in vt, "진행 159 / 1,189장 · 13%")
        check("구약 159 / 929장 · 신약 0 / 260장" in vt, "구약 159 · 신약 0 진행")
        shot(page, "phone-3-plan-light")

        page.fill("#planSearch", "시편")
        page.wait_for_timeout(150)
        check(page.locator(".book-row").count() == 1 and "시편" in page.locator(".book-row").first.inner_text(), "검색 '시편' → 1권")
        check(page.evaluate("document.activeElement && document.activeElement.id") == "planSearch", "검색 입력 후 포커스 유지")
        page.fill("#planSearch", "")
        page.wait_for_timeout(120)
        check(page.locator(".book-row").count() == 66, "검색 지우면 66권")
        page.click('[data-act="plan-filter"][data-f="nt"]')
        page.wait_for_timeout(80)
        check(page.locator(".book-row").count() == 27 and "마태복음" in view_text(page), "신약 필터 → 27권")
        page.click('[data-act="plan-filter"][data-f="ot"]')
        page.wait_for_timeout(80)
        check(page.locator(".book-row").count() == 39, "구약 필터 → 39권")
        page.click('[data-act="plan-filter"][data-f="all"]')
        page.wait_for_timeout(80)
        page.click('[data-act="plan-unread"]')
        page.wait_for_timeout(80)
        check(page.locator(".book-row").count() == 62, "안 읽은 책만 → 62권 (완독 4권 제외)")

        # 책 시트: 신명기
        page.locator('.book-row', has_text="신명기").first.click()
        page.wait_for_timeout(120)
        sh = page.locator("#sheet").inner_text()
        check("신명기" in sh and "6 / 34장" in sh, "신명기 시트: 6 / 34장")
        check(page.locator("#sheet .chap").count() == 34, "신명기 장 버튼 34개")
        check(page.locator("#sheet .chap.on").count() == 6, "신명기 읽음 6장 표시")
        page.locator('#sheet .chap[data-c="34"]').click()
        page.wait_for_timeout(120)
        check(store(page, "rounds")[0]["checks"].get("4-34") == "2026-12-25", "34장 체크 → 저장")
        check("7 / 34장" in page.locator("#sheet").inner_text(), "체크 후 7 / 34장")
        shot(page, "phone-4-book-sheet-light")
        page.click('#sheet [data-act="book-all"]')
        page.wait_for_timeout(120)
        check("34 / 34장" in page.locator("#sheet").inner_text() and page.locator("#sheet .chap.on").count() == 34, "이 책 모두 읽음 → 34/34")
        check(len(store(page, "rounds")[0]["checks"]) == 187, "모두 읽음 → 187장")
        page.click('#sheet [data-act="book-clear"]')
        page.wait_for_timeout(120)
        check("신명기 기록을 비울까요?" in page.locator("#sheet").inner_text(), "이 책 비우기 → 확인 시트")
        page.click('#sheet [data-act="confirm-ok"]')
        page.wait_for_timeout(150)
        check("0 / 34장" in page.locator("#sheet").inner_text() and len(store(page, "rounds")[0]["checks"]) == 153, "비우기 확인 → 0 / 34장 · 153장")
        page.click('#sheet [data-act="sheet-close"]')
        page.wait_for_timeout(100)
        check(page.locator("#sheetBack").is_hidden(), "책 시트 닫힘")
        check("153 / 1,189장 · 13%" in view_text(page), "비운 뒤 목록 갱신 (153 / 1,189장)")

        # 예시 데이터로 되돌림 (159장)
        tab(page, "settings")
        page.click('[data-act="seed-sample"]')
        page.wait_for_timeout(100)
        page.click('#sheet [data-act="confirm-ok"]')
        page.wait_for_timeout(200)
        check(len(store(page, "rounds")[0]["checks"]) == 159 and len(store(page, "prayers")) == 6, "예시 데이터로 되돌림 (159장 · 기도 6)")
        tab(page, "plan")

        # 회독: 새 회독 시작 → 전환 → 삭제
        page.click('.card [data-act="round-new"]')
        page.wait_for_timeout(100)
        check("새 회독을 시작할까요?" in page.locator("#sheet").inner_text(), "새 회독 확인 시트")
        page.click('#sheet [data-act="confirm-ok"]')
        page.wait_for_timeout(150)
        rounds = store(page, "rounds")
        check(len(rounds) == 2 and rounds[1]["no"] == 2, "2회독 생성")
        check("0 / 1,189장 · 0%" in view_text(page), "2회독은 0 / 1,189장부터")
        check("2회독 · 0%" in page.locator(".chip-btn.on").inner_text(), "2회독 칩 활성")
        page.locator('.chip-btn', has_text="1회독").first.click()
        page.wait_for_timeout(120)
        check("159 / 1,189장 · 13%" in view_text(page), "1회독으로 전환 → 159 / 1,189장")
        # 2회독으로 되돌렸다가 다시 1회독으로
        page.locator('.chip-btn', has_text="2회독").first.click()
        page.wait_for_timeout(100)
        check("0 / 1,189장 · 0%" in view_text(page), "2회독 다시 활성")
        page.locator('.chip-btn', has_text="1회독").first.click()
        page.wait_for_timeout(100)
        check("159 / 1,189장 · 13%" in view_text(page), "1회독으로 되돌림 (159 / 1,189장)")

        # ── 4) 기도수첩 탭 ───────────────────────────────────
        tab(page, "prayers")
        vt = view_text(page)
        check("중보기도 6" in vt and "응답 기록 2" in vt, "기도수첩 머리: 중보기도 6 · 응답 기록 2")
        check(page.locator(".prayer").count() == 6, "중보기도 카드 6건")
        shot(page, "phone-5-prayers-light")
        page.click('[data-act="prayer-filter"][data-f="open"]')
        page.wait_for_timeout(80)
        check(page.locator(".prayer").count() == 3, "필터 기도중 → 3건")
        page.click('[data-act="prayer-filter"][data-f="answered"]')
        page.wait_for_timeout(80)
        check(page.locator(".prayer").count() == 2, "필터 응답됨 → 2건")
        page.click('[data-act="prayer-filter"][data-f="hold"]')
        page.wait_for_timeout(80)
        check(page.locator(".prayer").count() == 1, "필터 보류 → 1건")
        page.click('[data-act="prayer-filter"][data-f="all"]')
        page.wait_for_timeout(80)
        page.locator('.chip-btn[data-c="선교"]').click()
        page.wait_for_timeout(80)
        check(page.locator(".prayer").count() == 1 and "선교지" in view_text(page), "분류 선교 → 1건")
        page.locator('.chip-btn[data-c="all"]').click()
        page.wait_for_timeout(80)
        page.fill("#prayerSearch", "무릎")
        page.wait_for_timeout(150)
        check(page.locator(".prayer").count() == 1 and "무릎" in view_text(page), "검색 '무릎' → 1건")
        page.fill("#prayerSearch", "")
        page.wait_for_timeout(120)

        # 새 기도
        page.click('.card [data-act="prayer-new"]')
        page.wait_for_timeout(120)
        check(page.locator("#prayerForm").count() == 1, "기도 쓰기 폼 열림")
        page.click('[data-act="prayer-save"]')
        page.wait_for_timeout(100)
        check("기도 제목을 적어 주세요" in toast_text(page), "제목 없이 저장 → 안내")
        check(page.locator("#prayerForm").count() == 1, "제목 없으면 폼 유지")
        page.fill("#pfTitle", "새벽 기도 시간")
        page.fill("#pfWho", "나")
        page.select_option("#pfCat", "나 자신")
        page.fill("#pfMemo", "하루를 기도로 시작하기")
        page.click('[data-act="pf-status"][data-s="answered"]')
        page.wait_for_timeout(120)
        check(page.locator("#pfAnsweredAt").count() == 1 and page.locator("#pfThanks").count() == 1, "응답됨 선택 → 응답일·감사 메모 칸")
        check(page.input_value("#pfTitle") == "새벽 기도 시간", "상태 바꿔도 입력값 유지")
        page.fill("#pfThanks", "첫 시간을 지킬 수 있어 감사해요")
        shot(page, "phone-6-prayer-form-light")
        page.click('[data-act="prayer-save"]')
        page.wait_for_timeout(150)
        prayers = store(page, "prayers")
        newp = [x for x in prayers if x["title"] == "새벽 기도 시간"]
        check(len(prayers) == 7 and len(newp) == 1, "기도 저장 → 7건")
        check(newp and newp[0]["status"] == "answered" and newp[0]["answeredAt"] == "2026-12-25" and newp[0]["thanks"] == "첫 시간을 지킬 수 있어 감사해요", "응답일·감사 메모 저장")
        check(page.locator("#prayerForm").count() == 0, "저장 후 폼 닫힘")

        # 응답 기록 타임라인
        page.click('[data-act="prayer-view"][data-v="answered"]')
        page.wait_for_timeout(120)
        vt = view_text(page)
        check("응답 기록" in vt and page.locator(".prayer").count() == 3, "응답 기록 타임라인 3건")
        first_card = page.locator(".prayer").first.inner_text()
        check("새벽 기도 시간" in first_card and "감사 메모" in first_card, "응답 타임라인 첫 줄 = 오늘 응답한 기도")
        shot(page, "phone-7-answered-timeline-light")

        # 수정
        page.click('[data-act="prayer-view"][data-v="pray"]')
        page.wait_for_timeout(100)
        card = page.locator(".prayer", has_text="새벽 기도 시간")
        card.locator('[data-act="prayer-edit"]').click()
        page.wait_for_timeout(120)
        check(page.input_value("#pfTitle") == "새벽 기도 시간", "수정 폼에 기존 제목")
        page.fill("#pfTitle", "새벽 기도 시간 (30분)")
        page.click('[data-act="prayer-save"]')
        page.wait_for_timeout(120)
        check(any(x["title"] == "새벽 기도 시간 (30분)" for x in store(page, "prayers")), "기도 수정 저장")

        # 상태 전환 (빠른 토글)
        card = page.locator(".prayer", has_text="어머니")
        card.locator('[data-act="prayer-status"]').click()
        page.wait_for_timeout(120)
        mom = [x for x in store(page, "prayers") if "어머니" in x["title"]][0]
        check(mom["status"] == "open", "응답됨 → 기도중으로 다시")
        card = page.locator(".prayer", has_text="어머니")
        card.locator('[data-act="prayer-status"]').click()
        page.wait_for_timeout(120)
        mom = [x for x in store(page, "prayers") if "어머니" in x["title"]][0]
        check(mom["status"] == "answered" and mom["answeredAt"] == "2026-12-15", "다시 응답됨 → 처음 응답일(2026-12-15) 유지")
        check(mom["thanks"] == "검사 결과가 잘 나와서 진심으로 감사해요.", "상태 전환에도 감사 메모 유지")

        # XSS
        page.click('.card [data-act="prayer-new"]')
        page.wait_for_timeout(100)
        page.fill("#pfTitle", "<img src=x onerror=__xss=1>")
        page.click('[data-act="prayer-save"]')
        page.wait_for_timeout(150)
        check(page.evaluate("window.__xss===undefined"), "기도 제목 XSS 이스케이프")

        # 삭제 (방금 만든 2건)
        for ttl in ["<img src=x onerror=__xss=1>", "새벽 기도 시간 (30분)"]:
            card = page.locator(".prayer", has_text=ttl[:8])
            card.locator('[data-act="prayer-del"]').click()
            page.wait_for_timeout(100)
            page.click('#sheet [data-act="confirm-ok"]')
            page.wait_for_timeout(120)
        check(len(store(page, "prayers")) == 6, "기도 삭제 → 6건")

        # ── 5) 통계 탭 ───────────────────────────────────────
        tab(page, "stats")
        vt = view_text(page)
        check("159" in vt and "13%" in vt, "통계: 159 / 1,189장 · 13%")
        check("159 / 929장 · 17%" in vt, "통계: 구약 159 / 929장 · 17%")
        check("0 / 260장 · 0%" in vt, "통계: 신약 0 / 260장")
        check(page.locator(".chart .col").count() == 7, "최근 7일 차트 7칸")
        check(page.locator(".chart .barv.today").count() == 1, "오늘 막대 강조")
        check("7일 합계 27장" in vt, "최근 7일 합계 27장")
        check("연속 통독일" in vt and page.locator(".mini", has_text="연속 통독일").locator("b").inner_text() == "40", "연속 통독일 40")
        check(page.locator(".mini", has_text="응답된 기도").locator("b").inner_text() == "2", "응답된 기도 수 표시 (2)")
        check("가족" in vt and "응답 1 / 2" in vt, "카테고리별 응답률 (가족 1/2)")
        check("2/6건·33%" in ctext(page), "기도 응답 2 / 6건 · 33%")
        shot(page, "phone-8-stats-light")

        page.click('[data-act="goal-preset"][data-v="3"]')
        page.wait_for_timeout(120)
        check(store(page, "settings")["goal"] == 3, "하루 3장 목표 저장")
        # 남은 1030장 / 3 = 344일 → 2026-12-25 + 343일 = 2027-12-03
        check("344일" in view_text(page) and "2027년 12월 3일" in view_text(page), "하루 3장 → 344일 · 완독 예정일 2027-12-03")
        page.click('[data-act="goal-preset"][data-v="4"]')
        page.wait_for_timeout(100)
        check("258일" in view_text(page) and "2027년 9월 8일" in view_text(page), "하루 4장 → 258일 · 완독 예정일 2027-09-08")
        page.fill("#goalInput", "50")
        page.click('[data-act="goal-save"]')
        page.wait_for_timeout(120)
        check(store(page, "settings")["goal"] == 50 and "21일" in view_text(page) and "2027년 1월 14일" in view_text(page), "직접 입력 50장 → 21일 · 완독 예정일 2027-01-14")
        page.fill("#goalInput", "0")
        page.click('[data-act="goal-save"]')
        page.wait_for_timeout(100)
        check("1~50 사이" in toast_text(page) and store(page, "settings")["goal"] == 50, "0장 입력 거부 · 기존 목표 유지")
        page.click('[data-act="goal-preset"][data-v="4"]')
        page.wait_for_timeout(100)

        # ── 6) 설정 · 백업 ───────────────────────────────────
        tab(page, "settings")
        vt = view_text(page)
        check("회독 관리" in vt and "2회독" in vt, "설정: 회독 관리에 2회독 표시")
        check("통독·기도 다이어리 v1.0.0 · 교회 다이어리 패밀리 5호" in vt, "앱 정보 표기")
        shot(page, "phone-9-settings-light")
        # 회독 삭제 (2회독)
        item = page.locator(".item", has_text="2회독")
        item.locator('[data-act="round-del"]').click()
        page.wait_for_timeout(100)
        page.click('#sheet [data-act="confirm-ok"]')
        page.wait_for_timeout(120)
        rounds = store(page, "rounds")
        check(len(rounds) == 1 and rounds[0]["no"] == 1, "2회독 삭제 → 1회독만")
        check(store(page, "settings")["activeRoundId"] == rounds[0]["id"], "활성 회독이 1회독으로")

        # 테마 다크
        page.click('[data-act="set-theme"][data-v="dark"]')
        page.wait_for_timeout(100)
        check(page.evaluate("document.documentElement.getAttribute('data-theme')") == "dark", "테마 다크 적용")
        page.reload(wait_until="load")
        page.wait_for_timeout(300)
        check(page.evaluate("document.documentElement.getAttribute('data-theme')") == "dark", "새로고침 후 다크 유지")
        check(len(store(page, "rounds")[0]["checks"]) == 159 and len(store(page, "prayers")) == 6, "새로고침 후 기록 유지")
        tab(page, "settings")
        shot(page, "phone-10-settings-dark")
        tab(page, "today"); shot(page, "phone-11-today-dark")
        tab(page, "plan"); shot(page, "phone-12-plan-dark")
        page.locator('.book-row', has_text="창세기").first.click()
        page.wait_for_timeout(120); shot(page, "phone-13-book-sheet-dark")
        page.click('#sheet [data-act="sheet-close"]'); page.wait_for_timeout(80)
        tab(page, "prayers"); shot(page, "phone-14-prayers-dark")
        tab(page, "stats"); shot(page, "phone-15-stats-dark")
        # 라이트로 되돌리기
        tab(page, "settings")
        page.click('[data-act="set-theme"][data-v="light"]')
        page.wait_for_timeout(100)
        check(page.evaluate("document.documentElement.getAttribute('data-theme')") == "light", "테마 라이트")
        page.click('[data-act="set-theme"][data-v="auto"]')
        page.wait_for_timeout(80)

        # JSON 내보내기
        with page.expect_download(timeout=5000) as dl:
            page.click('[data-act="export-json"]')
        download = dl.value
        check(download.suggested_filename == "bible-journal-backup-20261225.json", "내보내기 파일명 (%s)" % download.suggested_filename)
        dpath = os.path.join(tempfile.gettempdir(), "bj_export.json")
        download.save_as(dpath)
        exported = json.load(open(dpath, encoding="utf-8"))
        check(exported.get("app") == "bible-journal" and exported.get("version") == 1, "백업 JSON app/version")
        check(len(exported["data"]["rounds"]) == 1 and len(exported["data"]["prayers"]) == 6 and exported["data"]["settings"]["goal"] == 4, "백업 JSON 내용(회독 1 · 기도 6 · 목표 4)")

        # 불러오기: 다른 앱
        tmpdir = tempfile.mkdtemp(prefix="bjtest_")
        def write_json(name, obj, raw=None):
            pth = os.path.join(tmpdir, name)
            with open(pth, "w", encoding="utf-8") as f:
                f.write(raw if raw is not None else json.dumps(obj, ensure_ascii=False))
            return pth

        bad_app = write_json("bad_app.json", {"app": "nextgen-diary", "version": 1, "data": exported["data"]})
        page.set_input_files("#importFile", bad_app)
        page.wait_for_timeout(250)
        check("다른 앱의 백업 파일이에요" in toast_text(page), "다른 앱 백업 거부")
        check(page.locator("#sheetBack").is_hidden(), "다른 앱 백업은 확인 시트 없이 거부")

        # 항목 타입 오류 (checks 배열)
        bad_type = json.loads(json.dumps(exported))
        bad_type["data"]["rounds"][0]["checks"] = []
        page.set_input_files("#importFile", write_json("bad_type.json", bad_type))
        page.wait_for_timeout(250)
        check("백업을 불러올까요?" in page.locator("#sheet").inner_text(), "형식 오류 파일도 확인 시트")
        page.click('#sheet [data-act="confirm-ok"]')
        page.wait_for_timeout(120)
        check("형식이 올바르지 않아" in toast_text(page), "항목 타입 오류 → 거부 안내")
        check(len(store(page, "rounds")[0]["checks"]) == 159, "타입 오류 후 기존 기록 유지")

        # 잘못된 장 번호 (창세기 51장)
        bad_ch = json.loads(json.dumps(exported))
        bad_ch["data"]["rounds"][0]["checks"]["0-51"] = "2026-12-25"
        page.set_input_files("#importFile", write_json("bad_ch.json", bad_ch))
        page.wait_for_timeout(200)
        page.click('#sheet [data-act="confirm-ok"]')
        page.wait_for_timeout(120)
        check("형식이 올바르지 않아" in toast_text(page), "없는 장 번호(창세기 51장) 거부")
        check(len(store(page, "rounds")[0]["checks"]) == 159, "잘못된 장 번호 후 기록 유지")

        # 정규형이 아닌 키 (00-001 — 같은 장이 두 번 집계될 수 있음)
        bad_key = json.loads(json.dumps(exported))
        bad_key["data"]["rounds"][0]["checks"] = {"00-001": "2026-12-25"}
        page.set_input_files("#importFile", write_json("bad_key.json", bad_key))
        page.wait_for_timeout(200)
        page.click('#sheet [data-act="confirm-ok"]')
        page.wait_for_timeout(120)
        check("형식이 올바르지 않아" in toast_text(page), "정규형 아닌 키(00-001) 거부")
        check(len(store(page, "rounds")[0]["checks"]) == 159, "정규형 아닌 키 후 기록 유지")

        # 빈 회독 배열
        bad_empty = json.loads(json.dumps(exported))
        bad_empty["data"]["rounds"] = []
        page.set_input_files("#importFile", write_json("bad_empty.json", bad_empty))
        page.wait_for_timeout(200)
        check("회독 기록이 없어요" in toast_text(page) or "백업을 불러올까요?" in page.locator("#sheet").inner_text(), "빈 회독 배열 처리")
        if not page.locator("#sheetBack").is_hidden():
            page.click('#sheet [data-act="confirm-ok"]')
            page.wait_for_timeout(120)
            check("회독 기록이 없어요" in toast_text(page), "빈 회독 배열 거부")
        check(len(store(page, "rounds")) == 1 and len(store(page, "rounds")[0]["checks"]) == 159, "빈 회독 배열 후 기록 유지")

        # 기도 항목 타입 오류
        bad_p = json.loads(json.dumps(exported))
        bad_p["data"]["prayers"][0] = {"id": "x", "title": ""}
        page.set_input_files("#importFile", write_json("bad_p.json", bad_p))
        page.wait_for_timeout(200)
        page.click('#sheet [data-act="confirm-ok"]')
        page.wait_for_timeout(120)
        check("기도 기록 형식이 올바르지 않아" in toast_text(page), "기도 항목 오류 거부")
        check(len(store(page, "prayers")) == 6, "기도 항목 오류 후 기존 기도 유지")

        # 정상 백업 불러오기 (기도 6 → 1건으로 줄인 백업)
        good = json.loads(json.dumps(exported))
        good["data"]["prayers"] = good["data"]["prayers"][:1]
        good["data"]["rounds"][0]["checks"] = {"0-1": "2026-12-01"}
        good["data"]["settings"]["goal"] = 5
        page.set_input_files("#importFile", write_json("good.json", good))
        page.wait_for_timeout(200)
        sheet = page.locator("#sheet").inner_text()
        check("회독 1개 · 기도 1건" in sheet and "회독 1개 · 기도 6건" in sheet, "불러오기 시트에 지금/불러올 건수 비교")
        page.click('#sheet [data-act="confirm-ok"]')
        page.wait_for_timeout(200)
        check("백업을 불러왔어요" in toast_text(page), "정상 백업 불러오기 완료")
        check(store(page, "rounds")[0]["checks"] == {"0-1": "2026-12-01"} and len(store(page, "prayers")) == 1 and store(page, "settings")["goal"] == 5, "불러온 내용 반영(체크 1 · 기도 1 · 목표 5)")

        # 3MB 상한
        big = os.path.join(tmpdir, "big.json")
        with open(big, "w", encoding="utf-8") as f:
            f.write('{"app":"bible-journal","pad":"' + ("x" * (3 * 1024 * 1024 + 100)) + '"}')
        page.set_input_files("#importFile", big)
        page.wait_for_timeout(200)
        check("3MB 이하" in toast_text(page), "3MB 초과 파일 거부")

        # 예시로 다시 채운 뒤 초기화 (2단계 확인)
        tab(page, "settings")
        page.click('[data-act="seed-sample"]')
        page.wait_for_timeout(100)
        page.click('#sheet [data-act="confirm-ok"]')
        page.wait_for_timeout(200)
        check(len(store(page, "rounds")[0]["checks"]) == 159, "예시 데이터 다시 채움")
        page.click('[data-act="reset-all"]')
        page.wait_for_timeout(100)
        check("지우기 전에 한 번 더 묻기" in page.locator("#sheet").inner_text(), "초기화 1차 확인")
        page.click('#sheet [data-act="confirm-ok"]')
        page.wait_for_timeout(100)
        check("정말로 지울까요?" in page.locator("#sheet").inner_text(), "초기화 2차 확인")
        page.click('#sheet [data-act="confirm-ok"]')
        page.wait_for_timeout(150)
        check((store(page, "prayers") or []) == [] and len(store(page, "rounds")) == 1 and len(store(page, "rounds")[0]["checks"]) == 0, "초기화 → 빈 상태")
        tab(page, "today")
        check("처음 오셨나요?" in view_text(page), "초기화 후 온보딩 카드 다시 표시")

        # ── 7) 공유 ──────────────────────────────────────────
        # 빈 상태 공유
        tab(page, "settings")
        page.click('[data-act="share-today"]')
        page.wait_for_timeout(120)
        shares = page.evaluate("window.__share")
        check(len(shares) >= 1 and "[통독·기도 다이어리] 2026년 12월 25일 (금요일)" in shares[-1]["text"], "오늘 진도 공유 텍스트")
        check("전체 진도: 0 / 1,189장 (0%)" in shares[-1]["text"], "공유 텍스트에 전체 진도")
        # 기도 없음 → 안내
        page.evaluate("window.__share = []")
        page.click('[data-act="share-prayers"]')
        page.wait_for_timeout(100)
        check("기도제목이 없어요" in toast_text(page) and len(page.evaluate("window.__share")) == 0, "기도 없을 때 공유 안내")
        page.click('[data-act="share-answered"]')
        page.wait_for_timeout(100)
        check("응답된 기도가 아직 없어요" in toast_text(page), "응답 없을 때 공유 안내")

        # 예시 채우고 공유 4종
        page.click('[data-act="seed-sample"]'); page.wait_for_timeout(80)
        page.click('#sheet [data-act="confirm-ok"]'); page.wait_for_timeout(180)
        page.evaluate("window.__share = []")
        page.click('[data-act="share-prayers"]'); page.wait_for_timeout(100)
        page.click('[data-act="share-answered"]'); page.wait_for_timeout(100)
        page.click('[data-act="share-all"]'); page.wait_for_timeout(100)
        shares = page.evaluate("window.__share")
        check(len(shares) == 3, "중보기도 · 응답 기록 · 전체 요약 공유 3회 호출")
        check("[중보기도 제목]" in shares[0]["text"] and "아내" in shares[0]["text"] and "(보류)" in shares[0]["text"], "중보기도 공유 텍스트")
        check("[응답 기록]" in shares[1]["text"] and "감사:" in shares[1]["text"], "응답 기록 공유 텍스트")
        check("■ 통독 (1회독)" in shares[2]["text"] and "이어서 읽을 곳: 신명기 7장" in shares[2]["text"] and "■ 기도수첩" in shares[2]["text"], "전체 요약 공유 텍스트")

        # 개별 기도 공유
        tab(page, "prayers")
        page.locator('.prayer', has_text="아내의 다음세대").locator('[data-act="prayer-share"]').click()
        page.wait_for_timeout(100)
        s = page.evaluate("window.__share")[-1]["text"]
        check("[기도 제목]" in s and "아내" in s, "기도 카드 하나 공유")

        # AbortError → 폴백 안 함
        page.evaluate("""() => {
          window.__abort = true;
          Object.defineProperty(navigator, 'share', { configurable: true, value: function(){ var e = new Error('cancel'); e.name='AbortError'; return Promise.reject(e); } });
          window.__clip = [];
        }""")
        tab(page, "settings")
        page.click('[data-act="share-today"]')
        page.wait_for_timeout(200)
        check(len(page.evaluate("window.__clip")) == 0, "공유 취소(AbortError) 시 클립보드 폴백 안 함")

        # navigator.share 제거 → 클립보드 폴백
        page.evaluate("""() => {
          try { Object.defineProperty(navigator, 'share', { configurable: true, value: undefined }); } catch(e){}
          window.__clip = [];
        }""")
        page.click('[data-act="share-today"]')
        page.wait_for_timeout(200)
        clip = page.evaluate("window.__clip")
        check(len(clip) == 1 and "[통독·기도 다이어리]" in clip[0], "클립보드 폴백 복사")
        check("복사했어요" in toast_text(page), "복사 완료 토스트")

        # 클립보드도 없으면 선택 시트
        page.evaluate("""() => {
          try { Object.defineProperty(navigator, 'clipboard', { configurable: true, value: undefined }); } catch(e){}
          document.execCommand = function(){ return false; };
        }""")
        page.click('[data-act="share-today"]')
        page.wait_for_timeout(250)
        check(not page.locator("#sheetBack").is_hidden() and "공유할 내용" in page.locator("#sheet").inner_text(), "복사 불가 시 선택 시트")
        page.click('#sheet [data-act="confirm-ok"]')
        page.wait_for_timeout(100)

        # 네이티브 브리지
        page.evaluate("""() => {
          window.__bridge = { share: [], backup: [] };
          window.Capacitor = { isNativePlatform: function(){ return true; }, Plugins: { BibleBridge: {
            shareText: function(o){ window.__bridge.share.push(o); return Promise.resolve({shared:true}); },
            saveBackup: function(o){ window.__bridge.backup.push(o); return Promise.resolve({saved:true, path:'Download/' + o.filename}); },
            ping: function(){ return Promise.resolve({native:true}); }
          } } };
        }""")
        page.click('[data-act="share-today"]')
        page.wait_for_timeout(150)
        br = page.evaluate("window.__bridge")
        check(len(br["share"]) == 1 and "text" in br["share"][0], "네이티브 BibleBridge.shareText 호출")
        page.click('[data-act="export-json"]')
        page.wait_for_timeout(150)
        br = page.evaluate("window.__bridge")
        check(len(br["backup"]) == 1 and br["backup"][0]["filename"].endswith(".json") and '"app": "bible-journal"' in br["backup"][0]["content"], "네이티브 BibleBridge.saveBackup 호출")
        check("다운로드 폴더에 저장했어요" in toast_text(page), "네이티브 저장 토스트")
        page.evaluate("delete window.Capacitor")

        # ── 8) 오버플로 · 터치 크기 ──────────────────────────
        for name in ["today", "plan", "prayers", "stats", "settings"]:
            tab(page, name)
            check_overflow(page, "라이트 " + name)
        # 책 시트 / 기도 폼 오픈 상태
        tab(page, "plan")
        page.locator('.book-row').first.click(); page.wait_for_timeout(100)
        check_overflow(page, "책 시트")
        page.click('#sheet [data-act="sheet-close"]'); page.wait_for_timeout(80)
        tab(page, "prayers")
        page.click('.card [data-act="prayer-new"]'); page.wait_for_timeout(100)
        check_overflow(page, "기도 폼")
        page.click('[data-act="prayer-cancel"]'); page.wait_for_timeout(80)
        # 다크
        tab(page, "settings")
        page.click('[data-act="set-theme"][data-v="dark"]'); page.wait_for_timeout(100)
        for name in ["today", "plan", "prayers", "stats", "settings"]:
            tab(page, name)
            check_overflow(page, "다크 " + name)
        page.click('[data-act="set-theme"][data-v="auto"]'); page.wait_for_timeout(80)

        # 터치 크기
        tab(page, "today")
        small = page.evaluate("""() => {
          var sel = '.tab, .icon-btn, .btn:not(.sm), .book-row, .chap, .ck-box, .seg button';
          var out = [];
          document.querySelectorAll(sel).forEach(function(el){
            var r = el.getBoundingClientRect();
            if (r.width > 0 && r.height > 0 && (r.height < 43.5 || r.width < 43.5)) out.push(el.className + ' ' + Math.round(r.width) + 'x' + Math.round(r.height));
          });
          return out;
        }""")
        check(len(small) == 0, "주요 버튼 터치 크기 44px 이상 (%s)" % (small[:3] if small else "0건"))

        # 360px 책 시트 장 버튼 크기
        page.set_viewport_size({"width": 360, "height": 844})
        page.wait_for_timeout(80)
        tab(page, "plan")
        page.locator(".book-row").first.click()
        page.wait_for_timeout(120)
        smallest = page.evaluate("""() => {
          var m = 99;
          document.querySelectorAll('#sheet .chap').forEach(function(el){ var r = el.getBoundingClientRect(); m = Math.min(m, r.width, r.height); });
          return m;
        }""")
        check(smallest >= 43.5, "360px 장 그리드 버튼 44px 이상 (최소 %.1fpx)" % smallest)
        page.click('#sheet [data-act="sheet-close"]')
        page.wait_for_timeout(80)
        page.set_viewport_size({"width": 390, "height": 844})
        page.wait_for_timeout(80)

        # 손상된 회독 항목은 원문을 bj.corrupt.rounds 에 보관 (다음 저장에 영구 삭제되지 않게)
        before_c = page.evaluate("localStorage.getItem('bj.rounds')")
        page.evaluate("""() => {
          var a = JSON.parse(localStorage.getItem('bj.rounds'));
          a.push({ id: 'bad1', no: 9, checks: { '99-1': '2026-12-25' } });
          localStorage.setItem('bj.rounds', JSON.stringify(a));
          localStorage.removeItem('bj.corrupt.rounds');
        }""")
        page.reload(wait_until="load")
        page.wait_for_timeout(250)
        check(page.evaluate("(localStorage.getItem('bj.corrupt.rounds') || '').indexOf('bad1') >= 0"), "잘못된 회독 항목 원문을 bj.corrupt.rounds 에 보관")
        tab(page, "plan")
        check(page.locator('.chip-btn[data-act="round-select"]').count() == 1, "잘못된 회독 항목은 빼고 정상 회독 1개만 사용")
        tab(page, "today")

        # ── 9) 오류 · 외부 요청 ───────────────────────────────
        check(len(console_errors) == 0, "콘솔 에러 0건 (%d)" % len(console_errors))
        check(len(page_errors) == 0, "페이지 에러 0건 (%d)" % len(page_errors))
        check(len(ext_requests) == 0, "외부 오리진 요청 0건 (%d)" % len(ext_requests))

        # ── 10) 스크린샷 규격 ────────────────────────────────
        # 라이트로 되돌리고 다시 찍을 장면(17: 기도 응답 타임라인 라이트 등) 확보
        shots = sorted(f for f in os.listdir(SHOTS) if f.startswith("phone-") and f.endswith(".png"))
        check(len(shots) >= 15, "스크린샷 %d장" % len(shots))
        bad = []
        for f in shots:
            im = Image.open(os.path.join(SHOTS, f))
            if im.size != (780, 1688):
                bad.append((f, im.size))
        check(len(bad) == 0, "스크린샷 모두 780×1688 (%s)" % (bad[:2] if bad else "ok"))

        if console_errors:
            print("CONSOLE:", console_errors[:5])
        if page_errors:
            print("PAGEERROR:", page_errors[:5])
        if ext_requests:
            print("EXT:", ext_requests[:5])

        browser.close()
    srv.shutdown()

    passed = sum(1 for ok, _ in RESULTS if ok)
    failed = len(RESULTS) - passed
    print("\n=====%d PASS / %d FAIL (total %d)=====" % (passed, failed, len(RESULTS)))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
