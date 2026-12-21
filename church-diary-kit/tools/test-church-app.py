#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""교회 다이어리 — 실제 Chromium/Playwright 검수 + 스크린샷 생성.

실행:
  LD_LIBRARY_PATH=/workspace/work/syslibs/usr/lib/x86_64-linux-gnu \
    python3 church-diary-kit/tools/test-church-app.py

검증 항목
  · 콘솔 에러 0 · 페이지 에러 0 · 외부 오리진 요청 0
  · 360px / 390px 모바일 뷰포트 가로 오버플로 0 (모든 화면·폼·시트·목록 펼침)
  · 오늘 화면 자동 저장 · 새로고침 유지 · 오프라인 서비스워커 렌더
  · 할 일(To-Do): 오늘 화면 빠른 추가·체크, 할 일 탭 추가·필터·수정·삭제·완료 일괄 정리, 달력 날짜 상세 연동
  · 공유하기: 설교·QT·할 일·일독 공유 텍스트 포맷, 클립보드 폴백, navigator.share 및 네이티브 브릿지
  · 홈 화면 위젯 브릿지: 위젯 페이로드·저장 즉시 동기화·위젯 탭 화면 이동 (Capacitor 목)
  · 설교 노트 작성·자동 저장·수정·날짜 이동·복사·검색·삭제
  · QT 날짜 이동·감사 3가지·텍스트 복사 / 기도제목 추가·응답 체크·필터·삭제
  · 달력 2027년 1월·3월 이동, 공휴일 24일·절기 24개 목록, 기록 배지, 날짜 상세
  · 성경 66권 1,189장 통독표: 제안 체크, 권 펼침, 장 체크, 전체 체크, 신약 전환, 목표일 변경
  · 설정: 테마 3종, JSON 내보내기/불러오기, 모두 지우기
  · 스크린샷 720×1280 (360×640 @2x) 9장 → church-diary-kit/screenshots/
"""
import json
import os
import shutil
import sys
import tempfile
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from functools import partial

from PIL import Image
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
ROOT = os.path.dirname(KIT)                  # apps/
SHOTS = os.path.join(KIT, "screenshots")
os.makedirs(SHOTS, exist_ok=True)

BASE_URL = None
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
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, "http://127.0.0.1:%d/church-diary/" % port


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


def attach_monitors(page, bag):
    def on_console(m):
        if m.type == "error":
            bag["console"].append(m.text)

    def on_pageerror(e):
        bag["pageerrors"].append(str(e))

    page.on("console", on_console)
    page.on("pageerror", on_pageerror)


def overflow_info(page):
    return page.evaluate(
        """() => {
          const w = window.innerWidth;
          const doc = document.documentElement;
          let bad = [];
          const els = document.querySelectorAll('body *');
          for (const el of els) {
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
              if (!clipped) bad.push((el.tagName + '.' + (el.className || '')).slice(0, 70) + ' [' + Math.round(r.left) + '~' + Math.round(r.right) + ']');
            }
          }
          return { sw: doc.scrollWidth, bw: document.body.scrollWidth, w: w, bad: bad.slice(0, 10) };
        }"""
    )


def check_overflow(page, label):
    info = overflow_info(page)
    ok = info["sw"] <= info["w"] and info["bw"] <= info["w"] and not info["bad"]
    check(ok, "%s 가로 오버플로 0 (scrollWidth %d / %d, 넘침 %d)" % (label, info["sw"], info["w"], len(info["bad"])))
    if not ok:
        print("    ↳", info)
    return ok


def tab(page, name):
    page.click('.tab[data-tab="%s"]' % name)
    page.wait_for_timeout(180)


def run_flow_tests(browser):
    global BASE_URL
    ctx = browser.new_context(
        viewport={"width": 390, "height": 860}, locale="ko-KR",
        timezone_id="Asia/Seoul", color_scheme="light",
        permissions=["clipboard-read", "clipboard-write"],
    )
    ctx.add_init_script(MOCK_DATE)
    bag = {"console": [], "pageerrors": [], "external": []}
    ctx.on("request", lambda r: bag["external"].append(r.url)
           if r.url.startswith("http") and not r.url.startswith(BASE_URL.rsplit("/church-diary/", 1)[0]) else None)
    page = ctx.new_page()
    attach_monitors(page, bag)
    url = BASE_URL + "index.html"
    page.goto(url, wait_until="load")
    page.wait_for_timeout(500)

    # ── 1. 첫 로드 · 오늘 ──────────────────────────────────────────────
    check(page.title() == "교회 다이어리", "문서 제목 = 교회 다이어리")
    check("교회 다이어리" in page.inner_text(".brand h1"), "헤더 브랜드 = 교회 다이어리")
    check(page.locator(".tab").count() == 6, "하단 탭 6개 (오늘·달력·설교·QT·기도·할일·일독)")
    body = page.inner_text("#view")
    check("1월 10일" in body and "주일" in body, "오늘 화면 날짜 = 1월 10일 주일")
    check("2027년 · 10일째 / 365일" in body, "오늘 화면 D-day = 2027년 10일째")
    check("예수 수세 주일" in body, "오늘 화면 절기 = 예수 수세 주일")
    check("본문" in body and "묵상" in body, "오늘의 말씀 QT 입력 카드 표시")
    check("오늘 할 일" in body, "오늘 화면에 오늘 할 일 카드 표시")

    # ── 2. 오늘 화면 자동 저장 + 새로고침 유지 ────────────────────────
    tk = "2027-01-10"
    page.fill('[data-bind="qt.passage"][data-day="%s"]' % tk, "마태복음 3:13-17")
    page.fill('[data-bind="qt.meditation"][data-day="%s"]' % tk, "나는 사랑받는 존재다. 그분의 기쁨이 먼저 나를 붙든다.")
    page.fill('[data-bind="qt.thanks.0"][data-day="%s"]' % tk, "주일 예배로 함께 모여 찬양할 수 있어 감사합니다.")
    page.fill('[data-bind="qt.thanks.1"][data-day="%s"]' % tk, "가족의 건강을 지켜 주셔서 감사합니다.")
    page.fill('[data-bind="qt.thanks.2"][data-day="%s"]' % tk, "새 한 주를 말씀으로 시작하게 하셔서 감사합니다.")
    page.wait_for_timeout(120)
    saved = page.evaluate("() => JSON.parse(localStorage.getItem('cd.qt.%s'))" % tk)
    check(saved and saved["passage"] == "마태복음 3:13-17", "오늘 QT 본문 localStorage 자동 저장")
    check(saved and len(saved["thanks"]) == 3 and saved["thanks"][2].startswith("새 한 주"), "감사 3가지 자동 저장")
    check(page.locator('[data-qt-stats][data-day="%s"] .stat.on' % tk).count() >= 2, "오늘 화면 QT 완료 배지 갱신")
    check("3 / 3" in page.inner_text('[data-thanks-count][data-day="%s"]' % tk), "감사 개수 3 / 3 표시")
    check("자동 저장됨" in page.inner_text("[data-savehint]"), "자동 저장 표시")
    page.reload(wait_until="load")
    page.wait_for_timeout(400)
    check(page.input_value('[data-bind="qt.passage"][data-day="%s"]' % tk) == "마태복음 3:13-17", "새로고침 후 QT 본문 유지")
    check("사랑받는 존재다" in page.input_value('[data-bind="qt.meditation"][data-day="%s"]' % tk), "새로고침 후 묵상 유지")
    check(page.input_value('[data-bind="qt.thanks.0"][data-day="%s"]' % tk).startswith("주일 예배로"), "새로고침 후 감사 유지")

    # ── 2-1. 오늘 화면 할 일(To-Do) 빠른 추가·체크 ──────────────────────
    page.fill("#todayTodoInput", "주일 식당 봉사 준비")
    page.press("#todayTodoInput", "Enter")
    page.wait_for_timeout(220)
    check(page.locator(".todo-card .todo-item").count() == 1 and "주일 식당 봉사 준비" in page.inner_text(".todo-card"), "오늘 화면 할 일 Enter 추가")
    todos0 = page.evaluate("() => JSON.parse(localStorage.getItem('cd.todos')||'[]')")
    check(len(todos0) == 1 and todos0[0]["date"] == tk and todos0[0]["text"] == "주일 식당 봉사 준비", "할 일 localStorage 저장 (오늘 날짜)")
    page.locator(".todo-card .tcheck").first.click()
    page.wait_for_timeout(220)
    todos1 = page.evaluate("() => JSON.parse(localStorage.getItem('cd.todos')||'[]')")
    check(todos1[0]["done"] is True and todos1[0]["doneAt"] == tk, "오늘 화면에서 할 일 완료 체크")
    check("모두 마쳤어요" in page.inner_text(".todo-card"), "오늘 할 일 모두 완료 안내")
    page.reload(wait_until="load")
    page.wait_for_timeout(380)
    check("완료 1" in page.inner_text(".todo-card"), "새로고침 후 완료 1 유지")

    # ── 2-2. 할 일(To-Do) 탭 — 추가 · 카테고리 · 중요 · 필터 · 수정 · 삭제 ──
    tab(page, "todo")
    check("할 일" in page.inner_text(".vtitle"), "할 일 탭 열림")
    check(page.locator(".todo-list .todo-item").count() == 0 and "남은 할 일이 없어요" in page.inner_text(".todo-list"), "기본 필터: 남은 할 일 없음")
    page.fill("#todoInput", "주일 예배 안내 카톡 보내기")
    page.dispatch_event("#todoDate", "change")
    page.click('[data-act="todo-cat"][data-cat="사역·봉사"]')
    page.wait_for_timeout(160)
    page.click('[data-act="todo-imp"]')
    page.wait_for_timeout(160)
    check(page.input_value("#todoInput") == "주일 예배 안내 카톡 보내기", "할 일 입력값 유지 (카테고리·중요 전환)")
    page.click('[data-act="todo-add"]')
    page.wait_for_timeout(220)
    check(page.locator(".todo-list .todo-item").count() == 1, "할 일 추가 1")
    item1 = page.locator(".todo-list .todo-item").first.inner_text()
    check("주일 예배 안내 카톡 보내기" in item1 and "사역·봉사" in item1 and "중요" in item1 and "오늘" in item1, "할 일 카드 표시 (제목·카테고리·중요·오늘)")
    page.fill("#todoInput", "매일 QT · 감사 3가지 적기")
    page.click('[data-act="todo-mode"][data-mode="always"]')
    page.wait_for_timeout(160)
    page.click('[data-act="todo-cat"][data-cat="말씀·기도"]')
    page.wait_for_timeout(160)
    check(page.input_value("#todoInput") == "매일 QT · 감사 3가지 적기", "할 일 입력값 유지 (상시 전환)")
    page.press("#todoInput", "Enter")
    page.wait_for_timeout(220)
    check(page.locator(".todo-list .todo-item").count() == 2, "할 일 추가 2")
    item2 = page.locator(".todo-list .todo-item").nth(1).inner_text()
    check("매일 QT · 감사 3가지 적기" in item2 and "상시" in item2 and "말씀·기도" in item2, "상시 할 일 표시")
    page.click('[data-act="todo-filter"][data-filter="done"]')
    page.wait_for_timeout(180)
    check(page.locator(".todo-list .todo-item").count() == 1 and "주일 식당 봉사 준비" in page.inner_text(".todo-list"), "할 일 필터: 완료 1")
    page.click('[data-act="todo-filter"][data-filter="all"]')
    page.wait_for_timeout(180)
    check(page.locator(".todo-list .todo-item").count() == 3, "할 일 필터: 전체 3")
    page.click('[data-act="todo-filter"][data-filter="open"]')
    page.wait_for_timeout(180)
    check(page.locator(".todo-list .todo-item").count() == 2, "할 일 필터: 할 일 2")
    page.locator(".todo-list .todo-item .tcheck").first.click()
    page.wait_for_timeout(220)
    done_cnt = page.evaluate("() => JSON.parse(localStorage.getItem('cd.todos')).filter(t => t.done).length")
    check(done_cnt == 2 and page.locator(".todo-list .todo-item").count() == 1, "할 일 탭에서 완료 체크 (완료 2개·남은 1개)")
    page.locator(".todo-list .todo-item", has_text="매일 QT · 감사 3가지 적기").locator('[data-act="todo-edit"]').click()
    page.wait_for_timeout(220)
    check(page.locator("#sheetBack").is_visible() and "할 일 수정" in page.inner_text("#sheet"), "할 일 수정 시트 열림")
    check(page.is_checked("#todoEditAlways") is True and page.is_disabled("#todoEditDate") is True, "상시 할 일은 날짜 비활성")
    page.fill("#todoEditText", "매일 QT · 감사 3가지 · 기도제목 적기")
    page.click('#todoEditCats .fchip[data-cat="일상"]')
    page.uncheck("#todoEditAlways")
    page.fill("#todoEditDate", "2027-01-11")
    page.click('[data-act="todo-edit-save"]')
    page.wait_for_timeout(240)
    edited = page.evaluate("() => JSON.parse(localStorage.getItem('cd.todos')).filter(t => t.text.indexOf('매일 QT') === 0)[0]")
    check(edited and edited["text"] == "매일 QT · 감사 3가지 · 기도제목 적기" and edited["date"] == "2027-01-11" and edited["cat"] == "일상", "할 일 수정 저장 (제목·날짜·카테고리)")
    page.click('[data-act="todo-filter"][data-filter="done"]')
    page.wait_for_timeout(180)
    page.locator(".todo-list .todo-item", has_text="주일 예배 안내 카톡 보내기").locator('[data-act="todo-del"]').click()
    page.wait_for_timeout(180)
    check("할 일 삭제" in page.inner_text("#sheet"), "할 일 삭제 확인 시트")
    page.click('[data-act="confirm-ok"]')
    page.wait_for_timeout(240)
    check(page.locator(".todo-list .todo-item").count() == 1 and "주일 식당 봉사 준비" in page.inner_text(".todo-list"), "할 일 삭제 후 완료 1개")
    page.click('[data-act="todo-filter"][data-filter="open"]')
    page.wait_for_timeout(180)
    check(page.locator(".todo-list .todo-item").count() == 1 and "매일 QT · 감사 3가지 · 기도제목 적기" in page.inner_text(".todo-list"), "할 일 수정 후 할 일 필터 1개")

    # ── 3. 설교 노트 작성 ─────────────────────────────────────────────
    tab(page, "sermon")
    check("주일 설교 노트" in page.inner_text(".vtitle"), "설교 탭 열림")
    page.click('[data-act="sermon-new"]')
    page.wait_for_timeout(200)
    date_default = page.input_value('[data-change="sermon.date"]')
    check(date_default == "2027-01-10", "새 설교 기본 날짜 = 오늘(주일)")
    page.fill('[data-bind="sermon.title"]', "사랑받는 자여, 일어나라")
    page.fill('[data-bind="sermon.passage"]', "마태복음 3:13-17")
    page.fill('[data-bind="sermon.preacher"]', "담임목사")
    page.fill('[data-bind="sermon.point.0"]', "하나님은 예수님을 사랑하는 아들이라 하셨다.")
    page.fill('[data-bind="sermon.point.1"]', "우리는 행함이 아니라 은혜로 사랑받는 자다.")
    page.fill('[data-bind="sermon.point.2"]', "사랑받은 자는 오늘 그 사랑을 이웃에게 흘려보낸다.")
    page.fill('[data-bind="sermon.step"]', "이번 주 한 사람에게 먼저 따뜻하게 인사하기")
    page.wait_for_timeout(120)
    draft = page.evaluate("() => JSON.parse(localStorage.getItem('cd.sermon.2027-01-10'))")
    check(draft and draft["title"] == "사랑받는 자여, 일어나라", "설교 입력 중 자동 저장")
    page.check('[data-change="sermon.done"]')
    page.wait_for_timeout(80)
    check(page.evaluate("() => JSON.parse(localStorage.getItem('cd.sermon.2027-01-10')).done") is True, "실천 체크 자동 저장")
    page.click('[data-act="sermon-save"]')
    page.wait_for_timeout(220)
    check(page.locator("#sermonForm").count() == 0, "저장 후 설교 폼 닫힘")
    cards = page.locator(".sermon-card")
    check(cards.count() == 1, "설교 목록 1편")
    ctext = cards.first.inner_text()
    check("사랑받는 자여, 일어나라" in ctext and "마태복음 3:13-17" in ctext and "담임목사" in ctext, "설교 카드 제목·본문·설교자")
    check(cards.first.locator(".points li").count() == 3, "핵심 메시지 3줄 표시")
    check("실천 완료" in ctext and "한 사람에게 먼저" in ctext, "적용 한 걸음·실천 완료 표시")

    # 검색
    page.fill('[data-bind="sermon.search"]', "은혜로")
    page.wait_for_timeout(120)
    check(page.locator(".sermon-card").count() == 1, "설교 검색(본문 텍스트) 1편")
    page.fill('[data-bind="sermon.search"]', "없는단어zzz")
    page.wait_for_timeout(120)
    check(page.locator(".sermon-card").count() == 0 and "없어요" in page.inner_text("#sermonList"), "설교 검색 빈 결과 안내")
    page.fill('[data-bind="sermon.search"]', "")
    page.wait_for_timeout(120)

    # 복사
    page.click('.sermon-card [data-act="sermon-copy"]')
    page.wait_for_timeout(200)
    clip = page.evaluate("() => navigator.clipboard.readText()")
    check(clip.startswith("[주일 설교 노트]") and "제목: 사랑받는 자여" in clip and "3. 사랑받은 자는" in clip, "설교 노트 텍스트 복사")
    check("복사했어요" in page.inner_text("#toast"), "복사 토스트")

    # 수정 + 날짜 이동
    page.click('.sermon-card [data-act="sermon-edit"]')
    page.wait_for_timeout(200)
    check(page.input_value('[data-bind="sermon.title"]') == "사랑받는 자여, 일어나라", "수정 폼에 기존 값 채워짐")
    page.fill('[data-bind="sermon.title"]', "사랑받는 자여, 일어나라 (수정)")
    page.fill('[data-change="sermon.date"]', "2027-01-03")
    page.dispatch_event('[data-change="sermon.date"]', "change")
    page.wait_for_timeout(150)
    moved = page.evaluate("() => ({ old: localStorage.getItem('cd.sermon.2027-01-10'), neu: localStorage.getItem('cd.sermon.2027-01-03') })")
    check(moved["old"] is None and moved["neu"] is not None, "설교 날짜 변경 시 기록 이동(1/10 → 1/3)")
    page.click('[data-act="sermon-save"]')
    page.wait_for_timeout(200)
    ctext = page.locator(".sermon-card").first.inner_text()
    check("1월 3일" in ctext and "(수정)" in ctext, "수정 후 목록 갱신")
    # 두 번째 설교(오늘) 추가
    page.click('[data-act="sermon-new"]')
    page.wait_for_timeout(150)
    page.fill('[data-bind="sermon.title"]', "세례 요한의 고백")
    page.fill('[data-bind="sermon.passage"]', "요한복음 1:29-34")
    page.fill('[data-bind="sermon.point.0"]', "보라, 세상 죄를 지고 가는 하나님의 어린 양")
    page.click('[data-act="sermon-save"]')
    page.wait_for_timeout(220)
    check(page.locator(".sermon-card").count() == 2, "설교 2편 목록")
    # 삭제(확인 시트)
    page.locator('.sermon-card [data-act="sermon-del"]').first.click()
    page.wait_for_timeout(150)
    check(page.locator("#sheetBack").is_visible() and "삭제" in page.inner_text("#sheet"), "설교 삭제 확인 시트")
    page.click('[data-act="confirm-ok"]')
    page.wait_for_timeout(220)
    check(page.locator(".sermon-card").count() == 1, "설교 삭제 후 1편")

    # ── 4. QT · 감사 · 기도 ──────────────────────────────────────────
    tab(page, "qt")
    check("2027년 1월 10일" in page.inner_text(".dn-title"), "QT 탭 날짜 = 2027년 1월 10일")
    check(page.input_value('[data-bind="qt.passage"][data-day="%s"]' % tk) == "마태복음 3:13-17", "QT 탭에서 오늘 본문 표시")
    page.click('[data-act="qt-prev"]')
    page.wait_for_timeout(180)
    check("2027년 1월 9일" in page.inner_text(".dn-title"), "QT 이전 날 이동")
    page.fill('input[data-bind="qt.passage"][data-day="2027-01-09"]', "시편 23:1-6")
    page.fill('textarea[data-bind="qt.meditation"][data-day="2027-01-09"]', "여호와는 나의 목자시니 부족함이 없다.")
    page.wait_for_timeout(100)
    check(page.evaluate("() => !!localStorage.getItem('cd.qt.2027-01-09')"), "이전 날 QT 저장")
    page.click('[data-act="qt-next"]')
    page.wait_for_timeout(180)
    check(page.input_value('input[data-bind="qt.passage"][data-day="%s"]' % tk) == "마태복음 3:13-17", "QT 다음 날 이동 후 오늘 값 복귀")
    page.click('[data-act="qt-next"]')
    page.wait_for_timeout(150)
    check("2027년 1월 11일" in page.inner_text(".dn-title"), "QT 다음 날(1/11) 이동")
    check(page.inner_text('textarea[data-bind="qt.meditation"][data-day="2027-01-11"]') == "", "기록 없는 날은 빈 입력칸")
    page.click('[data-act="qt-today"]')
    page.wait_for_timeout(180)
    check("2027년 1월 10일" in page.inner_text(".dn-title"), "QT 오늘 버튼")

    # QT 복사
    page.click('[data-act="qt-copy"]')
    page.wait_for_timeout(200)
    clip = page.evaluate("() => navigator.clipboard.readText()")
    check(clip.startswith("[QT 노트] 2027년 1월 10일 (주일)") and "감사\n1. 주일 예배로" in clip, "QT 텍스트 복사")

    # 기도제목
    page.fill("#prayerInput", "이번 주 설교 준비와 전하는 마음")
    page.press("#prayerInput", "Enter")
    page.wait_for_timeout(220)
    check(page.locator(".prayer").count() == 1, "기도제목 Enter 추가")
    page.fill("#prayerInput", "다음세대 아이들이 말씀을 사랑하게 하소서")
    page.click('[data-act="prayer-add"]')
    page.wait_for_timeout(220)
    check(page.locator(".prayer").count() == 2, "기도제목 추가 버튼 2번째")
    page.locator(".prayer .pcheck").first.click()  # newest first
    page.wait_for_timeout(220)
    check(page.locator(".prayer.answered").count() == 1, "기도 응답 체크")
    ans_txt = page.locator(".prayer.answered .pmeta").inner_text()
    check("응답 2027.01.10" in ans_txt, "응답일 오늘 날짜 기록 (%s)" % ans_txt)
    page.click('[data-act="prayer-filter"][data-filter="answered"]')
    page.wait_for_timeout(150)
    check(page.locator(".prayer").count() == 1 and page.locator(".prayer.answered").count() == 1, "기도 필터: 응답")
    page.click('[data-act="prayer-filter"][data-filter="open"]')
    page.wait_for_timeout(150)
    check(page.locator(".prayer").count() == 1 and page.locator(".prayer.answered").count() == 0, "기도 필터: 기도 중")
    page.click('[data-act="prayer-filter"][data-filter="all"]')
    page.wait_for_timeout(150)
    # 응답 해제 후 재체크
    page.locator(".prayer.answered .pcheck").first.click()
    page.wait_for_timeout(200)
    check(page.locator(".prayer.answered").count() == 0, "응답 체크 해제")
    page.locator(".prayer .pcheck").first.click()
    page.wait_for_timeout(200)
    check(page.locator(".prayer.answered").count() == 1, "응답 다시 체크")
    # 삭제
    page.locator('.prayer [data-act="prayer-del"]').first.click()
    page.wait_for_timeout(150)
    check("기도제목 삭제" in page.inner_text("#sheet"), "기도제목 삭제 확인 시트")
    page.click('[data-act="confirm-ok"]')
    page.wait_for_timeout(220)
    check(page.locator(".prayer").count() == 1, "기도제목 삭제 후 1개")

    # ── 5. 달력 ───────────────────────────────────────────────────────
    tab(page, "calendar")
    check("2027년 1월" in page.inner_text(".cal-title"), "달력 기본 = 2027년 1월")
    check(page.locator(".cal-grid .day").count() == 42, "2027년 1월 달력 칸 42")
    d1 = page.locator('.day[data-day="2027-01-01"]')
    check("holiday" in d1.get_attribute("class") and "신정" in d1.inner_text(), "1/1 신정 공휴일 표시")
    d3 = page.locator('.day[data-day="2027-01-03"]')
    check("신년 주일" in d3.inner_text() and d3.locator(".dot.s").count() == 1, "1/3 신년 주일 + 설교 배지")
    d6 = page.locator('.day[data-day="2027-01-06"]')
    check("주현일" in d6.inner_text(), "1/6 주현일 절기 표시")
    d10 = page.locator('.day[data-day="2027-01-10"]')
    check("today" in d10.get_attribute("class") and "sel" in d10.get_attribute("class"), "오늘(1/10) 선택 상태")
    check("수세 주일" in d10.inner_text(), "1/10 예수 수세 주일 라벨")
    check(d10.locator(".dot.q").count() == 1 and d10.locator(".dot.p").count() == 1, "1/10 QT·기도 배지")
    d9 = page.locator('.day[data-day="2027-01-09"]')
    check(d9.locator(".dot.q").count() == 1, "1/9 QT 배지")
    detail = page.inner_text(".detail")
    check("2027년 1월 10일 (주일)" in detail and "예수 수세 주일" in detail, "날짜 상세에 날짜·절기 표시")
    check("마태복음 3:13-17" in detail and "이번 주 설교 준비" in detail, "날짜 상세에 QT·기도 기록 표시")
    check(d10.locator(".dot.t").count() == 1, "1/10 달력 날짜에 할 일 배지")
    check("할 일" in detail and "주일 식당 봉사 준비" in detail, "날짜 상세에 1/10 할 일 표시")
    page.fill("#dayTodoInput", "월요일 전기 점검표 제출")
    page.click('[data-act="day-todo-add"]')
    page.wait_for_timeout(240)
    day_todos = page.evaluate("() => JSON.parse(localStorage.getItem('cd.todos')).filter(t => t.date === '2027-01-10')")
    check(len(day_todos) == 2 and any(t["text"] == "월요일 전기 점검표 제출" for t in day_todos), "날짜 상세에서 그 날 할 일 추가")
    check("월요일 전기 점검표 제출" in page.inner_text(".detail"), "날짜 상세에 추가한 할 일 표시")

    # 월 이동 및 목록
    page.click('[data-act="cal-next"]')
    page.wait_for_timeout(200)
    check("2027년 2월" in page.inner_text(".cal-title"), "다음 달 = 2027년 2월")
    check("설 전날" in page.locator('.day[data-day="2027-02-06"]').inner_text(), "2/6 설 전날 표시")
    check("재의 수요일" in page.locator('.day[data-day="2027-02-10"]').inner_text(), "2/10 재의 수요일 표시")
    page.click('[data-act="cal-prev"]')
    page.wait_for_timeout(200)
    page.click('[data-act="toggle-lists"]')
    page.wait_for_timeout(220)
    check(page.locator(".lists-grid").count() == 1, "공휴일·절기 목록 펼침")
    hrows = page.locator(".list-card").nth(0).locator(".ev-row").count()
    crows = page.locator(".list-card").nth(1).locator(".ev-row").count()
    check(hrows == 24, "2027 공휴일 목록 24일 (%d)" % hrows)
    check(crows == 24, "2027 교회 절기 목록 24개 (%d)" % crows)
    page.locator('.list-card').nth(1).locator('.ev-row[data-day="2027-03-28"]').click()
    page.wait_for_timeout(260)
    check("2027년 3월" in page.inner_text(".cal-title"), "절기 목록 클릭 → 3월 이동")
    check("부활 주일" in page.inner_text(".detail"), "3/28 부활 주일 상세 표시")
    page.click('[data-act="cal-today-date"]')
    page.wait_for_timeout(220)
    check("2027년 1월" in page.inner_text(".cal-title") and "sel" in page.locator('.day[data-day="2027-01-10"]').get_attribute("class"), "오늘로 버튼 → 1/10 선택")
    # 날짜 상세 → 설교 작성/수정 연결
    page.click('.detail [data-act="day-sermon"][data-day="2027-01-10"]')
    page.wait_for_timeout(250)
    check(page.locator("#sermonForm").count() == 1 and page.input_value('[data-change="sermon.date"]') == "2027-01-10", "날짜 상세 → 새 설교 폼(날짜 채움)")
    page.click('[data-act="sermon-cancel"]')
    page.wait_for_timeout(200)
    # 날짜 상세 → QT 이동
    tab(page, "calendar")
    page.click('.day[data-day="2027-01-03"]')
    page.wait_for_timeout(220)
    page.click('.detail [data-act="day-qt"][data-day="2027-01-03"]')
    page.wait_for_timeout(220)
    check("2027년 1월 3일" in page.inner_text(".dn-title"), "날짜 상세 → 그날 QT 화면 이동")

    # ── 6. 성경 통독표 ───────────────────────────────────────────────
    tab(page, "read")
    check("성경 66권 통독표" in page.inner_text(".vtitle"), "일독 탭 열림")
    check("0%" in page.inner_text(".ring-center") and "0/1,189장" in page.inner_text(".ring-center"), "초기 진행률 0%")
    check("오늘까지 권장 33장 중 0장" in page.inner_text(".pace"), "오늘까지 권장 분량 안내 (33장)")
    # today is 2027-01-10 (after start 2027-01-01): pace should show 권장
    pace = page.inner_text(".pace")
    check("오늘까지 권장" in pace or "하루" in pace, "페이스 문구 표시 (%s)" % pace.replace("\n", " / ")[:50])
    sug = page.locator(".sug-chip")
    check(sug.count() == 3 and "창세기 1장" in sug.first.inner_text(), "오늘의 읽기 제안 3개 (창세기 1장부터)")
    sug.first.click()
    page.wait_for_timeout(220)
    check("1/1,189장" in page.inner_text(".ring-center"), "제안 체크 → 1장 진행")
    check("창세기 2장" in page.locator(".sug-chip").first.inner_text(), "제안이 창세기 2장으로 갱신")
    page.locator('.book-h[data-bi="0"]').click()
    page.wait_for_timeout(220)
    check(page.locator('.book[data-bi="0"] .ch, .book .ch').count() == 50, "창세기 펼침 → 50장 버튼")
    page.locator('.ch[data-bi="0"][data-ch="2"]').click()
    page.wait_for_timeout(200)
    check(page.locator('.ch[data-bi="0"][data-ch="2"]').get_attribute("aria-pressed") == "true", "2장 체크")
    page.click('.book.open [data-act="book-all"]')
    page.wait_for_timeout(220)
    check("50/1,189장" in page.inner_text(".ring-center"), "창세기 전체 체크 → 50장")
    check(page.locator('.ch[data-bi="0"].on').count() == 50, "창세기 50장 모두 on")
    page.locator('.ch[data-bi="0"][data-ch="50"]').click()
    page.wait_for_timeout(200)
    check("49/1,189장" in page.inner_text(".ring-center"), "50장 해제 → 49장")
    page.click('[data-act="read-ft"][data-ft="nt"]')
    page.wait_for_timeout(220)
    check(page.locator(".book").count() == 27 and "마태복음" in page.locator(".bname").first.inner_text(), "신약 27권 전환")
    page.click('[data-act="read-ft"][data-ft="ot"]')
    page.wait_for_timeout(220)
    check(page.locator(".book").count() == 39, "구약 39권 전환")
    # 목표일 변경
    page.fill('[data-change="plan.target"]', "2027-06-30")
    page.dispatch_event('[data-change="plan.target"]', "change")
    page.wait_for_timeout(220)
    check(page.evaluate("() => JSON.parse(localStorage.getItem('cd.plan')).target") == "2027-06-30", "목표 완독일 저장")
    check("2027.06.30" in page.inner_text(".pace"), "목표일 바뀐 페이스 문구 반영")
    page.fill('[data-change="plan.target"]', "2027-12-31")
    page.dispatch_event('[data-change="plan.target"]', "change")
    page.wait_for_timeout(220)
    # 새로고침 유지
    page.reload(wait_until="load")
    page.wait_for_timeout(400)
    tab(page, "read")
    check("49/1,189장" in page.inner_text(".ring-center"), "새로고침 후 일독 49장 유지")
    # 오늘 화면에도 일독 반영
    tab(page, "today")
    check("49장 · 4%" in page.inner_text("#view"), "오늘 화면에 일독 49장·4% 반영")
    check("이번 주 설교 준비" in page.inner_text("#view"), "오늘 화면 기도제목 카드")
    check("창세기 50장" in page.inner_text("#view") or "창세기 50" in page.inner_text("#view"), "오늘 화면 다음 읽을 말씀")
    check("월요일 전기 점검표 제출" in page.inner_text(".todo-card"), "오늘 화면에 오늘 날짜 할 일 표시")

    # ── 6-1. 할 일 완료 일괄 정리 ──────────────────────────────────────
    tab(page, "todo")
    page.click('[data-act="todo-filter"][data-filter="done"]')
    page.wait_for_timeout(180)
    check(page.locator(".todo-list .todo-item").count() == 1 and "주일 식당 봉사 준비" in page.inner_text(".todo-list"), "완료 필터 1 (주일 식당 봉사 준비)")
    page.click('[data-act="todo-clear-done"]')
    page.wait_for_timeout(180)
    check("완료한 할 일 정리" in page.inner_text("#sheet"), "완료 일괄 정리 확인 시트")
    page.click('[data-act="confirm-ok"]')
    page.wait_for_timeout(240)
    todos_after_clear = page.evaluate("() => JSON.parse(localStorage.getItem('cd.todos')||'[]')")
    check(len(todos_after_clear) == 2 and all(not t["done"] for t in todos_after_clear), "완료 일괄 정리 후 남은 할 일 2")
    check("완료한 할 일 1개를 정리했어요" in page.inner_text("#toast"), "완료 정리 토스트")

    # ── 6-2. 공유하기 (카카오톡 등) — 브라우저 폴백 · navigator.share ──────────
    page.evaluate("() => { try { Object.defineProperty(navigator, 'share', { value: undefined, configurable: true }); } catch(e) {} }")
    tab(page, "sermon")
    page.locator('.sermon-card [data-act="share-sermon"]').first.click()
    page.wait_for_timeout(260)
    clip = page.evaluate("() => navigator.clipboard.readText()")
    check(clip.startswith("📖 주일 설교 노트") and "━━━━━━━━━━━━" in clip and "제목: 사랑받는 자여, 일어나라 (수정)" in clip and "적용 한 걸음" in clip and "실천 완료" in clip, "설교 노트 공유 텍스트 포맷")
    check("공유 내용을 복사했어요" in page.inner_text("#toast"), "공유 폴백: 클립보드 복사 안내")
    tab(page, "qt")
    page.click('.vhead [data-act="share-qt"]')
    page.wait_for_timeout(260)
    clip = page.evaluate("() => navigator.clipboard.readText()")
    check(clip.startswith("🙏 오늘의 QT · 감사 · 기도제목") and "본문: 마태복음 3:13-17" in clip and "✨ 감사 3가지" in clip and "1. 주일 예배로" in clip and "🙌 기도제목" in clip and "이번 주 설교 준비" in clip, "QT·감사·기도제목 공유 텍스트 포맷")
    tab(page, "todo")
    page.click('[data-act="share-todo"]')
    page.wait_for_timeout(260)
    clip = page.evaluate("() => navigator.clipboard.readText()")
    check(clip.startswith("✅ 오늘의 할 일") and "☐ 해야 할 일 1개" in clip and "월요일 전기 점검표 제출" in clip, "오늘의 To-Do 공유 텍스트 포맷")
    tab(page, "read")
    page.click('[data-act="share-read"]')
    page.wait_for_timeout(260)
    clip = page.evaluate("() => navigator.clipboard.readText()")
    check(clip.startswith("📚 성경 일독 진행 현황") and "49 / 1,189장 (4%)" in clip and "· 구약 49 / 929장" in clip and "🌱 다음 읽을 말씀" in clip and "창세기 50장" in clip, "성경 일독 진행 현황 공유 텍스트 포맷")
    page.evaluate("() => { window.__shared = null; Object.defineProperty(navigator, 'share', { value: function(d){ window.__shared = d; return Promise.resolve(); }, configurable: true }); }")
    page.click('[data-act="share-read"]')
    page.wait_for_timeout(220)
    shared = page.evaluate("() => window.__shared")
    check(shared and shared.get("title") == "성경 일독 진행 현황" and "📚 성경 일독 진행 현황" in shared.get("text", ""), "navigator.share 우선 호출")
    page.evaluate("() => { try { Object.defineProperty(navigator, 'share', { value: undefined, configurable: true }); } catch(e) {} }")
    tab(page, "today")
    check(page.locator('.todo-card [data-act="share-todo"]').count() == 1 and page.locator('.card [data-act="share-qt"]').count() >= 1 and page.locator('.card [data-act="share-sermon"]').count() >= 1, "오늘 화면 공유 버튼 (할 일·QT·설교)")


    # ── 7. 설정 · 테마 · 백업 ────────────────────────────────────────
    page.click("#settingsBtn")
    page.wait_for_timeout(220)
    check(page.locator("#sheetBack").is_visible() and "설정과 백업" in page.inner_text("#sheet"), "설정 시트 열림")
    st_text = page.inner_text("#sheet")
    check("1" in st_text and "48" in st_text or "49" in st_text, "설정 현황 표시")
    check("할 일 남음" in st_text and "홈 화면 위젯" in st_text and "교회 다이어리 v1.1.0" in st_text, "설정: 할 일 현황·위젯·버전 1.1.0 표시")
    page.click('[data-act="widget-help"]')
    page.wait_for_timeout(200)
    help_txt = page.inner_text("#sheet")
    check("위젯 놓는 방법" in help_txt and "4×2" in help_txt and "4×1" in help_txt and "교회 다이어리" in help_txt, "위젯 놓는 방법 안내 시트")
    page.click('#sheet .form-actions [data-act="sheet-close"]')
    page.wait_for_timeout(160)
    page.click("#settingsBtn")
    page.wait_for_timeout(180)
    page.click('[data-act="widget-sync"]')
    page.wait_for_timeout(200)
    check("안드로이드 앱에서만" in page.inner_text("#toast"), "브라우저에서 위젯 새로고침 폴백 안내")
    page.click('[data-act="set-theme"][data-theme="dark"]')
    page.wait_for_timeout(220)
    check(page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "dark", "설정에서 다크 테마 적용")
    page.click('[data-act="sheet-close"]')
    page.wait_for_timeout(160)
    page.reload(wait_until="load")
    page.wait_for_timeout(380)
    check(page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "dark", "새로고침 후 다크 테마 유지")
    paper = page.evaluate("() => getComputedStyle(document.body).getPropertyValue('--paper').trim()")
    check(paper == "#0b1626", "다크 테마 배경색 #0b1626 (%s)" % paper)
    page.click("#themeBtn")
    page.wait_for_timeout(140)
    check(page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "auto", "테마 버튼 순환: dark → auto")
    page.click("#themeBtn")
    page.wait_for_timeout(140)
    check(page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "light", "테마 버튼 순환: auto → light")
    paper = page.evaluate("() => getComputedStyle(document.body).getPropertyValue('--paper').trim()")
    check(paper == "#f5efe0", "라이트(미색 페이퍼) 배경색 #f5efe0 (%s)" % paper)

    # JSON 내보내기
    page.click("#settingsBtn")
    page.wait_for_timeout(200)
    tmpdir = tempfile.mkdtemp(prefix="cd-backup-")
    with page.expect_download(timeout=8000) as dlinfo:
        page.click('[data-act="export-json"]')
    dl = dlinfo.value
    backup_path = os.path.join(tmpdir, dl.suggested_filename)
    dl.save_as(backup_path)
    check(dl.suggested_filename == "church-diary-backup-20270110.json", "백업 파일명 (%s)" % dl.suggested_filename)
    with open(backup_path, encoding="utf-8") as f:
        bk = json.load(f)
    check(bk.get("app") == "church-diary" and bk.get("appVersion") == "1.1.0", "백업 JSON 메타 (v1.1.0)")
    check("2027-01-03" in bk["data"]["sermons"] and "2027-01-10" in bk["data"]["qt"], "백업에 설교·QT 포함")
    check(len(bk["data"]["prayers"]) == 1 and sum(len(v) for v in bk["data"]["read"].values()) == 49, "백업에 기도·일독 포함")
    check(len(bk["data"]["todos"]) == 2 and any(t["text"] == "월요일 전기 점검표 제출" for t in bk["data"]["todos"]), "백업에 할 일 포함")
    check(bk["data"]["plan"]["target"] == "2027-12-31", "백업에 일독 계획 포함")

    # 잘못된 백업
    bad_path = os.path.join(tmpdir, "bad.json")
    with open(bad_path, "w", encoding="utf-8") as f:
        f.write('{"hello": "world"}')
    page.set_input_files("#importFile", bad_path)
    page.wait_for_timeout(220)
    check("백업 파일이 아니에요" in page.inner_text("#toast"), "잘못된 파일 불러오기 거부")

    # 모두 지우기
    page.click('[data-act="reset-all"]')
    page.wait_for_timeout(160)
    check("모든 기록 지우기" in page.inner_text("#sheet"), "모두 지우기 확인 시트")
    page.click('[data-act="confirm-ok"]')
    page.wait_for_timeout(250)
    stats_after = page.evaluate("() => ({ s: Object.keys(localStorage).filter(k => k.indexOf('cd.sermon.')===0).length, q: Object.keys(localStorage).filter(k => k.indexOf('cd.qt.')===0).length, p: localStorage.getItem('cd.prayers'), t: localStorage.getItem('cd.todos'), r: localStorage.getItem('cd.read') })")
    check(stats_after["s"] == 0 and stats_after["q"] == 0 and stats_after["p"] is None and stats_after["t"] is None and stats_after["r"] is None, "모두 지우기 → 기록 삭제 (할 일 포함)")
    check(page.evaluate("() => localStorage.getItem('cd.settings') !== null"), "모두 지워도 테마 설정은 유지")

    # 백업 불러오기(복원)
    page.click("#settingsBtn")
    page.wait_for_timeout(180)
    page.set_input_files("#importFile", backup_path)
    page.wait_for_timeout(260)
    st = page.inner_text("#sheet")
    check("백업 불러오기" in st and "설교 1편" in st and "QT 2일" in st and "할 일 2개" in st, "복원 확인 시트에 기록 수 표시 (할 일 포함)")
    page.click('[data-act="confirm-ok"]')
    page.wait_for_timeout(320)
    check("백업을 불러왔어요" in page.inner_text("#toast"), "복원 완료 토스트")
    restored = page.evaluate("() => ({ s: JSON.parse(localStorage.getItem('cd.sermon.2027-01-03')||'null'), q: JSON.parse(localStorage.getItem('cd.qt.2027-01-10')||'null'), p: JSON.parse(localStorage.getItem('cd.prayers')||'[]').length, t: JSON.parse(localStorage.getItem('cd.todos')||'[]').length, r: JSON.parse(localStorage.getItem('cd.read')||'{}') })")
    check(restored["s"] and restored["s"]["title"].startswith("사랑받는 자여"), "백업 복원: 설교 노트")
    check(restored["q"] and restored["q"]["passage"] == "마태복음 3:13-17", "백업 복원: QT")
    check(restored["p"] == 1 and restored["t"] == 2 and sum(len(v) for v in restored["r"].values()) == 49, "백업 복원: 기도·할 일·일독")
    tab(page, "today")
    check("사랑받는 자여" in page.inner_text("#view"), "복원 후 오늘 화면에 설교 반영")

    # ── 8. 개인정보처리방침 링크 ─────────────────────────────────────
    page.click("#settingsBtn")
    page.wait_for_timeout(180)
    href = page.get_attribute('#sheet a[href="privacy.html"]', "href")
    check(href == "privacy.html", "설정에 개인정보처리방침 링크")
    page.click('[data-act="sheet-close"]')

    # ── 9. 콘솔 · 오류 · 외부 요청 ───────────────────────────────────
    check(len(bag["console"]) == 0, "콘솔 에러 0 (%d)" % len(bag["console"]))
    if bag["console"]:
        print("    ↳", bag["console"][:5])
    check(len(bag["pageerrors"]) == 0, "페이지 예외 0 (%d)" % len(bag["pageerrors"]))
    if bag["pageerrors"]:
        print("    ↳", bag["pageerrors"][:5])
    check(len(bag["external"]) == 0, "외부 오리진 요청 0 (%d)" % len(bag["external"]))
    if bag["external"]:
        print("    ↳", bag["external"][:5])
    ctx.close()
    return backup_path


def run_responsive_tests(browser, backup_path):
    """360 / 390px 에서 모든 화면·폼·시트·목록 펼침 상태 가로 오버플로 0."""
    for width in (360, 390):
        ctx = browser.new_context(viewport={"width": width, "height": 720}, locale="ko-KR",
                                  timezone_id="Asia/Seoul", color_scheme="light")
        ctx.add_init_script(MOCK_DATE)
        bag = {"console": [], "pageerrors": []}
        page = ctx.new_page()
        attach_monitors(page, bag)
        page.goto(BASE_URL + "index.html", wait_until="load")
        page.wait_for_timeout(420)

        # 빈 상태
        for t in ("today", "calendar", "sermon", "qt", "todo", "read"):
            tab(page, t)
            check_overflow(page, "%dpx · 빈 화면 %s" % (width, t))

        # 기록 있는 상태 (백업 복원)
        page.click("#settingsBtn")
        page.wait_for_timeout(180)
        page.set_input_files("#importFile", backup_path)
        page.wait_for_timeout(250)
        page.click('[data-act="confirm-ok"]')
        page.wait_for_timeout(320)

        tab(page, "today")
        check_overflow(page, "%dpx · 오늘(기록 있음)" % width)

        tab(page, "todo")
        check_overflow(page, "%dpx · 할 일 목록(기록 있음)" % width)
        page.locator('.todo-list .todo-item [data-act="todo-edit"]').first.click()
        page.wait_for_timeout(220)
        check_overflow(page, "%dpx · 할 일 수정 시트" % width)
        page.click('[data-act="sheet-close"]')
        page.wait_for_timeout(160)

        tab(page, "calendar")
        check_overflow(page, "%dpx · 달력(1월)" % width)
        page.click('.day[data-day="2027-01-10"]')
        page.wait_for_timeout(220)
        check_overflow(page, "%dpx · 날짜 상세(할 일 포함)" % width)
        page.click('[data-act="toggle-lists"]')
        page.wait_for_timeout(220)
        check_overflow(page, "%dpx · 달력 목록 펼침" % width)
        page.click('[data-act="cal-next"]')
        page.wait_for_timeout(200)
        check_overflow(page, "%dpx · 달력(2월)" % width)
        page.click('[data-act="cal-prev"]')
        page.wait_for_timeout(180)

        tab(page, "sermon")
        check_overflow(page, "%dpx · 설교 목록" % width)
        page.click('[data-act="sermon-new"]')
        page.wait_for_timeout(200)
        check_overflow(page, "%dpx · 설교 작성 폼" % width)
        page.fill('[data-bind="sermon.title"]', "아주 긴 제목을 넣어도 넘치지 않는지 확인하는 긴 제목 테스트 문장입니다 정말로 길게 써 봅니다")
        page.click('[data-act="sermon-cancel"]')
        page.wait_for_timeout(200)

        tab(page, "qt")
        check_overflow(page, "%dpx · QT·기도" % width)

        tab(page, "read")
        check_overflow(page, "%dpx · 일독 요약" % width)
        page.locator('.book-h[data-bi="0"]').click()
        page.wait_for_timeout(220)
        check_overflow(page, "%dpx · 일독 창세기 펼침(50장)" % width)
        page.locator('.book-h[data-bi="18"]').click()
        page.wait_for_timeout(220)
        check_overflow(page, "%dpx · 일독 시편 펼침(150장)" % width)
        page.click('[data-act="read-ft"][data-ft="nt"]')
        page.wait_for_timeout(200)
        check_overflow(page, "%dpx · 일독 신약" % width)

        page.click("#settingsBtn")
        page.wait_for_timeout(220)
        check_overflow(page, "%dpx · 설정 시트" % width)
        page.click('[data-act="sheet-close"]')

        # 다크 테마
        page.click("#themeBtn")
        page.wait_for_timeout(120)
        page.click("#themeBtn")
        page.wait_for_timeout(120)
        for t in ("today", "calendar", "sermon", "qt", "todo", "read"):
            tab(page, t)
            check_overflow(page, "%dpx · 다크 %s" % (width, t))

        check(len(bag["console"]) == 0 and len(bag["pageerrors"]) == 0,
              "%dpx 콘솔·페이지 에러 0" % width)
        ctx.close()


def run_offline_test(browser):
    ctx = browser.new_context(viewport={"width": 390, "height": 860}, locale="ko-KR",
                              timezone_id="Asia/Seoul", color_scheme="light")
    ctx.add_init_script(MOCK_DATE)
    bag = {"console": [], "pageerrors": []}
    page = ctx.new_page()
    attach_monitors(page, bag)
    page.goto(BASE_URL + "index.html", wait_until="load")
    page.wait_for_timeout(300)
    page.fill('[data-bind="qt.passage"][data-day="2027-01-10"]', "시편 23:1-6")
    page.wait_for_timeout(120)
    ready = page.evaluate("""() => new Promise(res => {
        if (!('serviceWorker' in navigator)) return res(false);
        navigator.serviceWorker.ready.then(r => res(!!r.active)).catch(() => res(false));
    })""")
    check(ready is True, "서비스워커 등록·활성화")
    cached = page.evaluate("""async () => {
        const keys = await caches.keys();
        if (!keys.length) return 0;
        const c = await caches.open(keys[0]);
        const ks = await c.keys();
        return ks.length;
    }""")
    check(cached >= 7, "오프라인 캐시에 핵심 리소스 저장 (%d개)" % cached)
    ctx.set_offline(True)
    page.reload(wait_until="load")
    page.wait_for_timeout(500)
    check(page.title() == "교회 다이어리" and "오늘의 교회 다이어리" in page.inner_text("#view"), "오프라인 새로고침 렌더")
    check(page.input_value('[data-bind="qt.passage"][data-day="2027-01-10"]') == "시편 23:1-6", "오프라인에서도 저장 기록 유지")
    tab(page, "calendar")
    check("2027년 1월" in page.inner_text(".cal-title"), "오프라인 달력 렌더")
    tab(page, "qt")
    page.fill('input[data-bind="qt.passage"][data-day="2027-01-10"]', "시편 23:1-6 (오프라인 수정)")
    page.wait_for_timeout(150)
    check("오프라인 수정" in page.evaluate("() => localStorage.getItem('cd.qt.2027-01-10')"), "오프라인에서 자동 저장")
    tab(page, "todo")
    page.fill("#todoInput", "오프라인에서 추가한 할 일")
    page.click('[data-act="todo-add"]')
    page.wait_for_timeout(200)
    check("오프라인에서 추가한 할 일" in page.evaluate("() => localStorage.getItem('cd.todos')||''"), "오프라인에서 할 일 저장")
    ctx.set_offline(False)
    check(len(bag["console"]) == 0 and len(bag["pageerrors"]) == 0, "오프라인 콘솔·페이지 에러 0")
    ctx.close()


NATIVE_MOCK_JS = r"""
(function(){
  window.__nativeCalls = [];
  window.Capacitor = {
    isNativePlatform: function(){ return true; },
    Plugins: {
      ChurchDiaryBridge: {
        syncWidget: function(o){ try { window.__nativeCalls.push({ m: 'syncWidget', payload: JSON.parse(o.payload) }); } catch(e) { window.__nativeCalls.push({ m: 'syncWidget', raw: o && o.payload }); } return Promise.resolve({ saved: true }); },
        shareText: function(o){ window.__nativeCalls.push({ m: 'shareText', title: o.title, text: o.text }); return Promise.resolve({ shared: true }); }
      }
    }
  };
})();
"""


def run_native_bridge_test(browser):
    """Capacitor 안드로이드 앱 흉내: 위젯 동기화 페이로드 + 네이티브 공유 브릿지 + 위젯 탭 이동."""
    ctx = browser.new_context(viewport={"width": 390, "height": 860}, locale="ko-KR",
                              timezone_id="Asia/Seoul", color_scheme="light")
    ctx.add_init_script(MOCK_DATE)
    ctx.add_init_script(NATIVE_MOCK_JS)
    bag = {"console": [], "pageerrors": []}
    page = ctx.new_page()
    attach_monitors(page, bag)
    page.goto(BASE_URL + "index.html", wait_until="load")
    page.wait_for_timeout(900)
    calls = page.evaluate("() => window.__nativeCalls")
    syncs = [c for c in calls if c.get("m") == "syncWidget"]
    check(len(syncs) >= 1, "네이티브 브릿지: 앱 시작 시 위젯 동기화 호출")
    p = syncs[-1]["payload"] if syncs else {}
    check(p.get("today") == "2027-01-10" and p.get("dateLabel", "").startswith("1월 10일"), "위젯 페이로드: 오늘 날짜·요일")
    check("예수 수세 주일" in p.get("event", "") and isinstance(p.get("todos"), list), "위젯 페이로드: 오늘 절기·할 일 배열")
    # 오늘 할 일 추가 → 즉시 위젯 동기화
    page.fill("#todayTodoInput", "위젯 동기화 테스트 할 일")
    page.click('[data-act="today-todo-add"]')
    page.wait_for_timeout(350)
    calls = page.evaluate("() => window.__nativeCalls")
    syncs = [c for c in calls if c.get("m") == "syncWidget"]
    p2 = syncs[-1]["payload"] if syncs else {}
    check(len(syncs) >= 2 and any(t.get("text") == "위젯 동기화 테스트 할 일" and t.get("date") == "2027-01-10" for t in p2.get("todos", [])), "할 일 저장 즉시 위젯 페이로드 갱신")
    # QT 저장 → 위젯 QT 반영
    page.fill('[data-bind="qt.passage"][data-day="2027-01-10"]', "마태복음 3:13-17")
    page.fill('[data-bind="qt.meditation"][data-day="2027-01-10"]', "나는 사랑받는 존재다")
    page.wait_for_timeout(320)
    calls = page.evaluate("() => window.__nativeCalls")
    p3 = [c for c in calls if c.get("m") == "syncWidget"][-1]["payload"]
    check(p3.get("qtPassage") == "마태복음 3:13-17" and "사랑받는" in p3.get("qtMeditation", ""), "QT 저장 즉시 위젯 페이로드 반영")
    # 일독 체크 → 진행률 반영
    tab(page, "read")
    page.locator(".sug-chip").first.click()
    page.wait_for_timeout(320)
    calls = page.evaluate("() => window.__nativeCalls")
    p4 = [c for c in calls if c.get("m") == "syncWidget"][-1]["payload"]
    check(p4.get("readCount") == 1 and p4.get("readTotal") == 1189, "일독 체크 즉시 위젯 페이로드 반영")
    # 네이티브 공유 브릿지 (카카오톡 등 시스템 공유 시트)
    tab(page, "qt")
    page.click('.vhead [data-act="share-qt"]')
    page.wait_for_timeout(220)
    calls = page.evaluate("() => window.__nativeCalls")
    sh = [c for c in calls if c.get("m") == "shareText"]
    check(len(sh) == 1 and sh[0]["title"] == "오늘의 QT · 감사 · 기도제목" and sh[0]["text"].startswith("🙏 오늘의 QT · 감사 · 기도제목") and "본문: 마태복음 3:13-17" in sh[0]["text"], "네이티브 공유 브릿지 shareText 호출 (시스템 공유 시트)")
    check("공유 시트를 열었어요" in page.inner_text("#toast"), "네이티브 공유 토스트")
    # 위젯 탭 → 특정 화면 열기
    opened = page.evaluate("() => window.__churchDiaryOpenTab('todo')")
    page.wait_for_timeout(220)
    check(opened is True and "할 일" in page.inner_text(".vtitle"), "위젯 탭 화면 이동: __churchDiaryOpenTab('todo')")
    opened2 = page.evaluate("() => window.__churchDiaryOpenTab('qt')")
    page.wait_for_timeout(200)
    check(opened2 is True and "QT" in page.inner_text(".vtitle"), "위젯 탭 화면 이동: __churchDiaryOpenTab('qt')")
    check(len(bag["console"]) == 0 and len(bag["pageerrors"]) == 0, "네이티브 브릿지 세션 콘솔·페이지 에러 0")
    ctx.close()


SEED_JS = r"""
(function(){
  try {
    if (localStorage.getItem('cd.seed1')) return;
    localStorage.setItem('cd.seed1', '1');
    function set(k, v){ localStorage.setItem('cd.' + k, JSON.stringify(v)); }
    function chs(a, b){ var r = []; for (var i = a; i <= b; i++) r.push(i); return r; }
    set('settings', { theme: 'light' });
    set('plan', { start: '2027-01-01', target: '2027-12-31' });
    set('sermon.2027-01-10', {
      date: '2027-01-10', title: '사랑받는 자여, 일어나라', passage: '마태복음 3:13-17', preacher: '담임목사',
      points: ['하나님은 예수님을 사랑하는 아들이라 하셨다.', '우리는 행함이 아니라 은혜로 사랑받는 자다.', '사랑받은 자는 오늘 그 사랑을 이웃에게 흘려보낸다.'],
      step: '이번 주 한 사람에게 먼저 따뜻하게 인사하기', done: true, updatedAt: Date.now()
    });
    set('sermon.2027-01-03', {
      date: '2027-01-03', title: '새해, 말씀 앞에 새로 서다', passage: '여호수아 1:1-9', preacher: '담임목사',
      points: ['주님은 “일어나 건너가라”고 오늘도 말씀하신다.', '성공의 조건이 아니라 동행의 약속이 먼저다.', '말씀을 묵상하고 지키는 하루를 세우자.'],
      step: '매일 아침 QT로 하루를 시작하기', done: true, updatedAt: Date.now()
    });
    set('sermon.2026-12-27', {
      date: '2026-12-27', title: '감사로 닫는 한 해', passage: '시편 103:1-5', preacher: '담임목사',
      points: ['잊지 말라, 그분의 모든 은혜를.', '연약한 우리를 새롭게 하시는 분.', '감사는 기억에서 시작된다.'],
      step: '올해의 은혜 열 가지를 감사노트에 적기', done: true, updatedAt: Date.now()
    });
    set('qt.2027-01-10', { passage: '마태복음 3:13-17', meditation: '하나님이 기뻐하시는 아들이라 하셨다. 내가 무엇을 잘해서가 아니라 그분의 사랑이 먼저 나를 붙들고 있음을 기억한다. 오늘도 사랑받은 자의 걸음으로 살아가자.', thanks: ['주일 예배로 함께 모여 찬양할 수 있어 감사합니다.', '가족의 건강을 지켜 주셔서 감사합니다.', '새 한 주를 말씀으로 시작하게 하셔서 감사합니다.'] });
    set('qt.2027-01-09', { passage: '시편 23:1-6', meditation: '여호와는 나의 목자시니 부족함이 없다. 푸른 풀밭으로 이끄시는 주님을 신뢰한다.', thanks: ['한 주를 지켜 주셔서 감사합니다.', '기도 가운데 평안을 주셔서 감사합니다.', '이웃과 나눈 따뜻한 식탁에 감사합니다.'] });
    set('qt.2027-01-07', { passage: '이사야 43:1-5', meditation: '“너는 내 것이라.” 두려워하지 말라는 말씀을 붙든다.', thanks: ['새벽에 주신 평안', '', ''] });
    set('qt.2027-01-03', { passage: '여호수아 1:1-9', meditation: '마음을 강하게 하고 담대히 하라. 함께하시는 하나님이 계시기 때문이다.', thanks: ['새해 첫 주일에 말씀을 주셔서 감사합니다.', '가족과 함께 예배드려 감사합니다.', '한 해의 방향을 주셔서 감사합니다.'] });
    set('prayers', [
      { id: 'p1', text: '이번 주 설교 준비와 전하는 마음', createdAt: '2027-01-08', answered: false, answeredAt: null },
      { id: 'p2', text: '다음세대 아이들이 말씀을 사랑하게 하소서', createdAt: '2027-01-05', answered: false, answeredAt: null },
      { id: 'p3', text: '교회 리모델링 공사가 안전하게 마무리되도록', createdAt: '2027-01-04', answered: false, answeredAt: null },
      { id: 'p4', text: '아내와 자녀들의 건강과 평안', createdAt: '2027-01-01', answered: true, answeredAt: '2027-01-10' }
    ]);
    set('todos', [
      { id: 't1', text: '주일 식당 봉사 준비', date: '2027-01-10', cat: '사역·봉사', imp: true, done: false, doneAt: null, createdAt: 1768000100000, updatedAt: 1768000100000 },
      { id: 't2', text: '성경 일독 창세기 31~33장', date: '2027-01-10', cat: '말씀·기도', imp: false, done: false, doneAt: null, createdAt: 1768000000000, updatedAt: 1768000000000 },
      { id: 't3', text: '다음세대 주일학교 교재 챙기기', date: '', cat: '일상', imp: false, done: false, doneAt: null, createdAt: 1768000200000, updatedAt: 1768000200000 },
      { id: 't4', text: '주보 인쇄실에 맡기기', date: '2027-01-10', cat: '사역·봉사', imp: false, done: true, doneAt: '2027-01-10', createdAt: 1767900000000, updatedAt: 1767900000000 },
      { id: 't5', text: '매일 QT · 감사 3가지 적기', date: '', cat: '말씀·기도', imp: false, done: false, doneAt: null, createdAt: 1768000300000, updatedAt: 1768000300000 }
    ]);
    set('read', { '0': chs(1, 30), '1': chs(1, 2), '39': chs(1, 10) });
  } catch (e) {}
})();
"""


def shot(page, name):
    path = os.path.join(SHOTS, name)
    page.screenshot(path=path)
    im = Image.open(path)
    assert im.size == (720, 1280), (name, im.size)
    print("  📸 %s %s" % (name, im.size))


def scroll_to_el(page, selector, offset=10):
    page.evaluate(
        """([sel, off]) => { const el = document.querySelector(sel); if (!el) return; const y = el.getBoundingClientRect().top + window.scrollY - off; window.scrollTo(0, y); }""",
        [selector, offset],
    )
    page.wait_for_timeout(220)


def generate_screenshots(browser):
    ctx = browser.new_context(viewport={"width": 360, "height": 640}, device_scale_factor=2,
                              locale="ko-KR", timezone_id="Asia/Seoul", color_scheme="light")
    ctx.add_init_script(MOCK_DATE)
    ctx.add_init_script(SEED_JS)
    bag = {"console": [], "pageerrors": []}
    page = ctx.new_page()
    attach_monitors(page, bag)
    page.goto(BASE_URL + "index.html", wait_until="load")
    page.wait_for_timeout(600)

    # 1. 오늘 (미색)
    shot(page, "phone-1-today-light.png")

    # 2. 달력 (2027년 1월)
    tab(page, "calendar")
    page.wait_for_timeout(400)
    page.evaluate("window.scrollTo(0, 78)")
    page.wait_for_timeout(250)
    shot(page, "phone-2-calendar-light.png")

    # 3. 날짜 상세 (1/10 — 예수 수세 주일 + QT·기도·할 일)
    scroll_to_el(page, ".detail", 8)
    shot(page, "phone-3-day-detail-light.png")

    # 3-2. 할 일 (To-Do) 탭 — 목록·필터
    tab(page, "todo")
    page.wait_for_timeout(400)
    page.evaluate("""() => { const hs = Array.from(document.querySelectorAll('.card .sh h2')); for (const h of hs) { if (h.textContent.trim() === '할 일 목록') { const c = h.closest('.card'); window.scrollTo(0, Math.max(0, c.getBoundingClientRect().top + window.scrollY - 70)); break; } } }""")
    page.wait_for_timeout(250)
    shot(page, "phone-12-todo-light.png")

    # 4. 설교 노트 목록
    tab(page, "sermon")
    page.wait_for_timeout(350)
    shot(page, "phone-4-sermon-list-light.png")

    # 5. 설교 노트 작성 (오늘 설교 수정 폼)
    page.locator('.sermon-card [data-act="sermon-edit"]').first.click()
    page.wait_for_timeout(450)
    shot(page, "phone-5-sermon-form-light.png")
    page.click('[data-act="sermon-cancel"]')
    page.wait_for_timeout(250)

    # 6. QT · 감사
    tab(page, "qt")
    page.wait_for_timeout(400)
    shot(page, "phone-6-qt-light.png")

    # 7. 기도제목 (응답 체크)
    page.evaluate("""() => { const hs = Array.from(document.querySelectorAll('.card .sh h2')); for (const h of hs) { if (h.textContent.trim() === '기도제목') { const c = h.closest('.card'); window.scrollTo(0, c.getBoundingClientRect().top + window.scrollY - 8); break; } } }""")
    page.wait_for_timeout(300)
    shot(page, "phone-7-qt-prayer-light.png")

    # 8. 성경 66권 통독표
    tab(page, "read")
    page.wait_for_timeout(400)
    shot(page, "phone-8-read-light.png")

    # 9. 딥 네이비 다크 — 오늘
    page.click("#settingsBtn")
    page.wait_for_timeout(250)
    page.click('[data-act="set-theme"][data-theme="dark"]')
    page.wait_for_timeout(300)
    page.click('[data-act="sheet-close"]')
    page.wait_for_timeout(220)
    tab(page, "today")
    page.wait_for_timeout(450)
    shot(page, "phone-9-today-dark.png")

    # 10. 딥 네이비 다크 — QT
    tab(page, "qt")
    page.wait_for_timeout(450)
    shot(page, "phone-10-qt-dark.png")

    # 10-2. 딥 네이비 다크 — 할 일
    tab(page, "todo")
    page.wait_for_timeout(450)
    page.evaluate("""() => { const hs = Array.from(document.querySelectorAll('.card .sh h2')); for (const h of hs) { if (h.textContent.trim() === '할 일 목록') { const c = h.closest('.card'); window.scrollTo(0, Math.max(0, c.getBoundingClientRect().top + window.scrollY - 70)); break; } } }""")
    page.wait_for_timeout(250)
    shot(page, "phone-13-todo-dark.png")

    # 11. 성경 통독표 — 창세기 펼침 (라이트)
    page.click("#settingsBtn")
    page.wait_for_timeout(250)
    page.click('[data-act="set-theme"][data-theme="light"]')
    page.wait_for_timeout(250)
    page.click('[data-act="sheet-close"]')
    page.wait_for_timeout(200)
    tab(page, "read")
    page.wait_for_timeout(300)
    page.locator('.book-h[data-bi="0"]').click()
    page.wait_for_timeout(300)
    scroll_to_el(page, ".seg", 150)
    shot(page, "phone-11-read-books-light.png")

    check(len(bag["console"]) == 0 and len(bag["pageerrors"]) == 0,
          "스크린샷 세션 콘솔·페이지 에러 0")
    ctx.close()


def main():
    global BASE_URL
    srv, BASE_URL = start_server()
    print("로컬 서버:", BASE_URL)
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            print("\n== 1) 기능 흐름 검수 (390px) ==")
            backup_path = run_flow_tests(browser)
            print("\n== 2) 반응형 오버플로 검수 (360 / 390px) ==")
            run_responsive_tests(browser, backup_path)
            print("\n== 3) 오프라인 서비스워커 검수 ==")
            run_offline_test(browser)
            print("\n== 3-2) 네이티브 브릿지(위젯·공유) 검수 ==")
            run_native_bridge_test(browser)
            print("\n== 4) 스크린샷 720×1280 생성 ==")
            generate_screenshots(browser)
            browser.close()
    finally:
        srv.shutdown()

    passed = sum(1 for ok, _ in RESULTS if ok)
    failed = [m for ok, m in RESULTS if not ok]
    print("\n==================================================")
    print("검수 결과: %d / %d PASS, %d FAIL" % (passed, len(RESULTS), len(failed)))
    if failed:
        print("실패 목록:")
        for m in failed:
            print("  -", m)
        sys.exit(1)
    print("전체 통과 ✅")


if __name__ == "__main__":
    main()
