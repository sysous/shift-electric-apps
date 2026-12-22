#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""사역 다이어리 — 실제 Chromium/Playwright 검수 + 스크린샷 생성.

실행:
  LD_LIBRARY_PATH=/workspace/work/syslibs/usr/lib/x86_64-linux-gnu \
    python3 pastor-ministry-kit/tools/test-pastor-app.py

검증 항목
  · 콘솔 에러 0 · 페이지 에러 0 · 외부 오리진 요청 0
  · 360px / 390px 모바일 뷰포트 가로 오버플로 0 (모든 화면·폼·시트·목록·다크)
  · 오늘 화면: 날짜·절기·D-day, 할 일 빠른 추가/체크, 다가오는 심방 D-day·후속 완료, 사역 현황·기도 요약
  · 심방 기록: 작성·자동 저장 없는 폼 저장·검색·유형 필터·후속 완료·수정·삭제·공유 텍스트
  · 양육 진도: 대상 추가·총 단계 변경·단계 체크·수료 판정·필터·수정·삭제
  · 셀·순모임: 그룹 생성·구성원 추가/삭제·모임 출석 체크·결석 메모·지난 기도제목 불러오기·출석 통계(최근 4모임·연속 결석)·공유·수정·삭제
  · 연간 사역: 2027 교회력 달력(공휴일 24일·절기 24개)·날짜 상세·일정 등록·구분 필터·D-day·삭제
  · 기도·할 일: 기도 추가·응답 체크/응답일 자동·필터·삭제, 할 일 카테고리/★중요/마감일·수정 시트·완료 정리
  · 공유하기 4종 포맷: 심방 기록 / 셀 모임 나눔 / 오늘의 사역 요약 / 중보기도 — 클립보드 폴백·navigator.share·네이티브 브릿지
  · 홈 화면 위젯 브릿지: 위젯 페이로드 필드·저장 즉시 동기화·위젯 탭 화면 이동 (Capacitor 목)
  · 설정: 테마 3종·새로고침 유지, JSON 백업/복원, 2단계 초기화, 개인정보처리방침 링크
  · 오프라인 서비스워커: 등록·캐시·오프라인 새로고침 렌더·오프라인 저장
  · 스크린샷 720×1280 (360×640 @2x) 16장 → pastor-ministry-kit/screenshots/
"""
import json
import os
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
    return srv, "http://127.0.0.1:%d/pastor-ministry/" % port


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
  try {
    Object.defineProperty(navigator, 'clipboard', {
      configurable: true,
      value: { writeText: function(t){ window.__clip = String(t); return Promise.resolve(); } }
    });
  } catch (e) {}
  try { Object.defineProperty(navigator, 'share', { configurable: true, writable: true, value: undefined }); } catch (e) {}
})();
"""

MOCK_SHARE_JS = """
window.__shared = null;
Object.defineProperty(navigator, 'share', {
  configurable: true, writable: true,
  value: function(o){ window.__shared = o; return Promise.resolve(); }
});
"""

NATIVE_MOCK_JS = r"""
(function(){
  window.__nativeCalls = [];
  window.Capacitor = {
    isNativePlatform: function(){ return true; },
    Plugins: {
      MinistryBridge: {
        syncWidget: function(o){ try { window.__nativeCalls.push({ m: 'syncWidget', payload: JSON.parse(o.payload) }); } catch(e) { window.__nativeCalls.push({ m: 'syncWidget', raw: o && o.payload }); } return Promise.resolve({ saved: true }); },
        shareText: function(o){ window.__nativeCalls.push({ m: 'shareText', title: o.title, text: o.text }); return Promise.resolve({ shared: true }); },
        saveBackup: function(o){ window.__nativeCalls.push({ m: 'saveBackup', filename: o.filename, bytes: (o.content || '').length }); return Promise.resolve({ saved: true, path: 'Download/' + o.filename }); }
      }
    }
  };
})();
"""


def attach_monitors(page, bag):
    def on_console(m):
        if m.type == "error":
            bag["console"].append(m.text)

    def on_pageerror(e):
        bag["pageerrors"].append(str(e))

    def on_request(r):
        u = r.url
        if not (u.startswith(BASE_URL) or u.startswith("data:") or u.startswith("blob:")):
            bag["external"].append(u)

    page.on("console", on_console)
    page.on("pageerror", on_pageerror)
    page.on("request", on_request)


def new_bag():
    return {"console": [], "pageerrors": [], "external": []}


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


def ls(page, key):
    return page.evaluate("(k) => { const v = localStorage.getItem('pm.' + k); return v == null ? null : JSON.parse(v); }", key)


def run_flow_tests(browser):
    global BASE_URL
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR",
                              timezone_id="Asia/Seoul", color_scheme="light")
    ctx.add_init_script(MOCK_DATE)
    ctx.add_init_script(MOCK_CLIP)
    bag = new_bag()
    page = ctx.new_page()
    attach_monitors(page, bag)
    page.goto(BASE_URL + "index.html", wait_until="load")
    page.wait_for_timeout(500)

    # ── 0. 첫 화면 ─────────────────────────────────────────────────────
    check(page.title() == "사역 다이어리", "문서 제목 = 사역 다이어리")
    check("사역 다이어리" in page.inner_text(".brand h1"), "헤더 브랜드 = 사역 다이어리")
    check(page.locator(".tab").count() == 6, "하단 탭 6개 (오늘·심방양육·셀모임·연간·기도할일·설정)")
    body = page.inner_text("#view")
    check("1월 10일" in body and "주일" in body, "오늘 화면 날짜 = 1월 10일 주일")
    check("2027년 · 10일째 / 365일" in body, "오늘 화면 D-day = 2027년 10일째 / 365일")
    check("예수 수세 주일" in body, "오늘 화면 절기 = 예수 수세 주일")
    check("다가오는 심방" in body and "오늘의 사역 할 일" in body, "오늘 화면에 심방·할 일 카드 표시")
    check("사역 현황" in body and "중보기도" in body and "빠른 공유" in body, "오늘 화면에 사역 현황·중보기도·빠른 공유 카드")

    # ── 1. 오늘: 할 일 빠른 추가·체크 ──────────────────────────────────
    page.fill("#todayTodoInput", "병원 심방 준비 · 김은혜 권사")
    page.click('[data-act="today-todo-cat"][data-cat="심방"]')
    page.wait_for_timeout(140)
    page.fill("#todayTodoInput", "병원 심방 준비 · 김은혜 권사")
    page.click('[data-act="today-todo-imp"]')
    page.wait_for_timeout(140)
    page.click('[data-act="today-todo-add"]')
    page.wait_for_timeout(240)
    t0 = ls(page, "todos")
    check(isinstance(t0, list) and len(t0) == 1 and t0[0]["text"] == "병원 심방 준비 · 김은혜 권사", "오늘 할 일 빠른 추가 저장")
    check(t0[0]["due"] == "2027-01-10" and t0[0]["cat"] == "심방" and t0[0]["imp"] is True, "오늘 할 일 카테고리·★중요·오늘 마감 저장")
    tc = page.inner_text(".todo-card")
    check("병원 심방 준비" in tc and "심방" in tc and "★ 중요" in tc and "오늘" in tc, "오늘 할 일 카드 표시 (제목·카테고리·중요·오늘)")

    page.fill("#todayTodoInput", "주일 설교 원고 마무리")
    page.click('[data-act="today-todo-cat"][data-cat="설교준비"]')
    page.wait_for_timeout(140)
    page.click('[data-act="today-todo-add"]')
    page.wait_for_timeout(240)
    check(page.locator(".todo-card .todo-item").count() == 2, "오늘 할 일 2개 표시")

    page.locator('.todo-card [data-act="todo-toggle"]').first.click()
    page.wait_for_timeout(220)
    t1 = ls(page, "todos")
    done1 = [x for x in t1 if x["done"]]
    check(len(done1) == 1 and done1[0]["doneAt"] == "2027-01-10", "오늘 화면에서 할 일 완료 체크 (완료일 기록)")
    check("완료 1" in page.inner_text(".todo-card"), "오늘 할 일 완료 1 표시")
    page.reload(wait_until="load")
    page.wait_for_timeout(420)
    check("완료 1" in page.inner_text(".todo-card") and page.locator(".todo-card .todo-item").count() == 1, "새로고침 후 완료 1 · 남은 1 유지")

    # ── 2. 심방 기록 ───────────────────────────────────────────────────
    page.click('.hero [data-act="new-visit"]')
    page.wait_for_timeout(300)
    check(page.locator("#visitForm").count() == 1 and "새 심방 기록" in page.inner_text("#visitForm"), "심방 기록 폼 열림")
    check(page.input_value('[data-change="vf.date"]') == "2027-01-10", "새 심방 기본 날짜 = 오늘")
    page.fill('[data-bind="vf.name"]', "김은혜 권사")
    page.click('[data-act="visit-type"][data-type="병원"]')
    page.wait_for_timeout(200)
    check(page.locator('[data-act="visit-type"][data-type="병원"].on').count() == 1, "심방 유형 선택 (병원)")
    page.fill('[data-bind="vf.passage"]', "시편 23편 1-3절 — 두려움 가운데도 함께하시는 목자")
    page.fill('[data-bind="vf.counsel"]', "어머님 수술을 앞두고 마음이 무거우셔서 함께 기도하고 약속의 말씀을 나눴다.")
    page.fill('[data-bind="vf.prayer"]', "수술이 잘 마무리되고 빠르게 회복되도록")
    page.fill('[data-change="vf.followUp"]', "2027-01-13")
    page.wait_for_timeout(150)
    page.click('[data-act="visit-save"]')
    page.wait_for_timeout(280)
    v1 = ls(page, "visits")
    check(isinstance(v1, list) and len(v1) == 1 and v1[0]["name"] == "김은혜 권사" and v1[0]["type"] == "병원", "심방 기록 저장 (이름·유형)")
    check(v1[0]["date"] == "2027-01-10" and v1[0]["followUp"] == "2027-01-13", "심방 날짜·후속 방문일 저장")
    check(v1[0]["passage"].startswith("시편 23편") and v1[0]["counsel"] and v1[0]["prayer"], "본문·권면·기도제목 저장")
    check("후속 D-3 · 1.13" in page.inner_text("#visitList"), "심방 카드 후속 D-day 배지 (D-3 · 1.13)")
    check("심방 기록 · 1" in page.inner_text(".seg"), "탭 헤더·세그먼트 심방 기록 1건")

    # 두 번째 심방 (후속 방문일 포함)
    page.click('.vhead [data-act="new-visit"]')
    page.wait_for_timeout(260)
    page.fill('[data-bind="vf.name"]', "박성호 집사 가정")
    page.click('[data-act="visit-type"][data-type="가정"]')
    page.wait_for_timeout(160)
    page.fill('[data-change="vf.date"]', "2027-01-08")
    page.fill('[data-bind="vf.passage"]', "여호수아 24장 15절 — 오직 여호와를 섬기겠다는 결단")
    page.fill('[data-bind="vf.counsel"]', "자녀 진학 문제로 함께 기도하고 가정예배를 회복하기로 나눴다.")
    page.fill('[data-bind="vf.prayer"]', "가정예배가 매주 이어지도록")
    page.fill('[data-change="vf.followUp"]', "2027-01-15")
    page.wait_for_timeout(120)
    page.click('[data-act="visit-save"]')
    page.wait_for_timeout(260)
    check(len(ls(page, "visits")) == 2, "심방 기록 2건 저장")

    # 오늘 화면 다가오는 심방 D-day
    tab(page, "today")
    v = page.inner_text("#view")
    check("김은혜 권사" in v and "D-3" in v and "박성호 집사 가정" in v and "D-5" in v, "오늘 화면 다가오는 심방 D-day (D-3 · D-5)")
    # 후속 완료 체크 (김은혜)
    page.locator('#view [data-act="visit-follow-done"]').first.click()
    page.wait_for_timeout(240)
    vv = ls(page, "visits")
    donev = [x for x in vv if x["name"] == "김은혜 권사"][0]
    check(donev["followDone"] is True, "오늘 화면에서 후속 케어 완료 체크")
    v2 = page.inner_text("#view")
    check("박성호 집사 가정" in v2 and "김은혜 권사" not in v2.split("다가오는 심방 · 사역")[1].split("오늘의 사역 할 일")[0], "후속 완료한 심방은 다가오는 심방에서 빠짐")

    # 세 번째 심방: 이준호 형제 (후속 미완료 · D-2) — 끝까지 남겨 위젯·복원 검증에 사용
    tab(page, "care")
    page.wait_for_timeout(200)
    page.click('.vhead [data-act="new-visit"]')
    page.wait_for_timeout(260)
    page.fill('[data-bind="vf.name"]', "이준호 형제")
    page.click('[data-act="visit-type"][data-type="새가족"]')
    page.wait_for_timeout(200)
    page.fill('[data-bind="vf.counsel"]', "첫 예배에 나오신 형제님과 신앙 여정을 나누고 목장 연결을 안내했다.")
    page.fill('[data-bind="vf.prayer"]', "새가족 양육을 잘 시작하도록")
    page.fill('[data-change="vf.followUp"]', "2027-01-12")
    page.wait_for_timeout(140)
    page.click('[data-act="visit-save"]')
    page.wait_for_timeout(260)
    check(len(ls(page, "visits")) == 3, "세 번째 심방 기록 저장")
    tab(page, "today")

    # 공유하기 (오늘 요약 — navigator.share)
    page.evaluate(MOCK_SHARE_JS)
    page.click('.hero [data-act="share-today"]')
    page.wait_for_timeout(220)
    shared = page.evaluate("() => window.__shared")
    check(shared and shared.get("title") == "오늘의 사역 요약" and "📋 오늘의 사역 요약" in shared.get("text", ""), "오늘의 사역 요약 navigator.share 호출")
    st = shared.get("text", "") if shared else ""
    check("🗓 2027년 1월 10일 (주일)" in st and "✅ 오늘 할 일" in st and "🚪 다가오는 심방" in st and "이준호 형제" in st and "D-2" in st, "오늘 요약 공유 포맷 (날짜·할 일·다가오는 심방)")
    page.evaluate("() => { delete navigator.share; }")
    page.wait_for_timeout(120)

    # 심방 목록: 검색·필터·수정·공유·삭제
    tab(page, "care")
    page.wait_for_timeout(200)
    check(page.locator("#visitList .vcard").count() == 3, "심방 목록 3건")
    page.fill('[data-bind="visit.search"]', "박성호")
    page.wait_for_timeout(180)
    check(page.locator("#visitList .vcard").count() == 1 and "박성호 집사 가정" in page.inner_text("#visitList"), "심방 검색 (이름)")
    page.fill('[data-bind="visit.search"]', "가정예배")
    page.wait_for_timeout(180)
    check(page.locator("#visitList .vcard").count() == 1 and "박성호" in page.inner_text("#visitList"), "심방 검색 (권면·기도제목 본문)")
    page.fill('[data-bind="visit.search"]', "없는이름")
    page.wait_for_timeout(180)
    check(page.locator("#visitList .vcard").count() == 0 and "없어요" in page.inner_text("#visitList"), "심방 검색 빈 결과 안내")
    page.fill('[data-bind="visit.search"]', "")
    page.wait_for_timeout(180)
    page.click('[data-act="visit-filter"][data-filter="병원"]')
    page.wait_for_timeout(180)
    check(page.locator("#visitList .vcard").count() == 1 and "김은혜 권사" in page.inner_text("#visitList"), "심방 유형 필터 (병원 1건)")
    page.click('[data-act="visit-filter"][data-filter="가정"]')
    page.wait_for_timeout(180)
    check(page.locator("#visitList .vcard").count() == 1 and "박성호" in page.inner_text("#visitList"), "심방 유형 필터 (가정 1건)")
    page.click('[data-act="visit-filter"][data-filter="all"]')
    page.wait_for_timeout(180)
    check(page.locator("#visitList .vcard").count() == 3, "심방 유형 필터 (전체 3건)")

    # 수정: 김은혜 권사 → 이름 변경
    page.locator('#visitList .vcard', has_text="김은혜 권사").locator('[data-act="visit-edit"]').click()
    page.wait_for_timeout(280)
    check(page.locator("#visitForm").count() == 1 and "심방 기록 수정" in page.inner_text("#visitForm"), "심방 수정 폼 열림")
    check(page.input_value('[data-bind="vf.name"]') == "김은혜 권사" and page.input_value('[data-change="vf.followUp"]') == "2027-01-13", "심방 수정 폼에 기존 값 채워짐")
    page.fill('[data-bind="vf.name"]', "김은혜 권사 (재심방)")
    page.click('[data-act="visit-save"]')
    page.wait_for_timeout(260)
    check(len(ls(page, "visits")) == 3 and [x for x in ls(page, "visits") if "재심방" in x["name"]], "심방 수정 저장 (건수 유지)")
    check("재심방" in page.inner_text("#visitList") and "후속 완료 ✓" in page.inner_text("#visitList"), "수정 후 카드 갱신 + 후속 완료 배지")

    # 공유하기 (심방 기록 — 클립보드 폴백)
    page.locator('#visitList .vcard', has_text="박성호 집사 가정").locator('[data-act="share-visit"]').click()
    page.wait_for_timeout(240)
    clip = page.evaluate("() => window.__clip")
    check(clip and clip.startswith("🕊 심방 기록 · 가정") and "🏠 박성호 집사 가정 (가정 심방)" in clip and "📖 본문" in clip and "🙏 기도제목" in clip and "📅 후속 방문" in clip, "심방 기록 공유 포맷 + 클립보드 폴백")
    check("공유 내용을 복사했어요" in page.inner_text("#toast"), "공유 폴백 토스트")

    # 삭제: 박성호
    page.locator('#visitList .vcard', has_text="박성호 집사 가정").locator('[data-act="visit-del"]').click()
    page.wait_for_timeout(220)
    check(page.locator("#sheetBack").is_visible() and "심방 기록 삭제" in page.inner_text("#sheet"), "심방 삭제 확인 시트")
    page.click('[data-act="confirm-ok"]')
    page.wait_for_timeout(260)
    check(len(ls(page, "visits")) == 2 and "박성호" not in page.inner_text("#visitList"), "심방 삭제 후 2건")

    # ── 3. 양육 진도 ───────────────────────────────────────────────────
    page.click('[data-act="care-seg"][data-seg="growth"]')
    page.wait_for_timeout(240)
    check("심방 · 양육" in page.inner_text(".vtitle") and "양육 진도" in page.inner_text(".seg"), "심방·양육 화면 (양육 진도 세그먼트)")
    check(page.locator('[data-act="care-seg"][data-seg="growth"].on').count() == 1, "양육 진도 세그먼트 활성")
    page.click('.vhead [data-act="new-growth"]')
    page.wait_for_timeout(240)
    check(page.locator("#growthForm").count() == 1, "양육 대상 폼 열림")
    page.fill('[data-bind="gf.name"]', "이지민 자매")
    page.fill('[data-bind="gf.course"]', "새가족 양육")
    page.fill('[data-change="gf.total"]', "4")
    page.wait_for_timeout(150)
    page.fill('[data-bind="gf.memo"]', "복음의 기초 · 매주 토요일 오전")
    page.click('[data-act="growth-save"]')
    page.wait_for_timeout(260)
    d1 = ls(page, "disciples")
    check(isinstance(d1, list) and len(d1) == 1 and d1[0]["name"] == "이지민 자매" and d1[0]["course"] == "새가족 양육", "양육 대상 저장 (이름·과정)")
    check(d1[0]["total"] == 4 and len(d1[0]["steps"]) == 4 and all(not s["done"] for s in d1[0]["steps"]), "총 단계 4 · 4단계 배열 생성")
    check(page.locator("#growthList .g-step").count() == 4 and "0%" in page.inner_text("#growthList"), "양육 카드 4단계 · 0% 표시")

    page.locator('#growthList .g-step').nth(0).click()
    page.wait_for_timeout(220)
    d2 = ls(page, "disciples")
    check(d2[0]["steps"][0]["done"] is True and d2[0]["steps"][0]["at"] == "2027-01-10", "양육 1단계 체크 (완료일 기록)")
    check("25%" in page.inner_text("#growthList") and "1단계를 체크했어요" in page.inner_text("#toast"), "양육 25% · 토스트")
    for i in (1, 2, 3):
        page.locator('#growthList .g-step').nth(i).click()
        page.wait_for_timeout(180)
    d3 = ls(page, "disciples")
    check(all(s["done"] for s in d3[0]["steps"]), "양육 4단계 모두 완료")
    gt = page.inner_text("#growthList")
    check("100%" in gt and "수료" in gt, "양육 100% · 수료 배지")
    check("수료를 축하해요" in page.inner_text("#toast"), "양육 수료 축하 토스트")
    page.click('[data-act="growth-filter"][data-filter="done"]')
    page.wait_for_timeout(180)
    check(page.locator("#growthList .gcard").count() == 1, "양육 필터: 수료 1")
    page.click('[data-act="growth-filter"][data-filter="active"]')
    page.wait_for_timeout(180)
    check(page.locator("#growthList .gcard").count() == 0 and "없어요" in page.inner_text("#growthList"), "양육 필터: 진행 중 0")
    page.click('[data-act="growth-filter"][data-filter="all"]')
    page.wait_for_timeout(180)

    # 두 번째 대상 추가
    page.click('.vhead [data-act="new-growth"]')
    page.wait_for_timeout(220)
    page.fill('[data-bind="gf.name"]', "최민서 청년")
    page.fill('[data-bind="gf.course"]', "제자훈련")
    page.fill('[data-change="gf.total"]', "8")
    page.wait_for_timeout(120)
    page.click('[data-act="growth-save"]')
    page.wait_for_timeout(240)
    check(len(ls(page, "disciples")) == 2, "양육 대상 2명")
    page.click('[data-act="growth-filter"][data-filter="active"]')
    page.wait_for_timeout(180)
    check(page.locator("#growthList .gcard").count() == 1 and "최민서 청년" in page.inner_text("#growthList"), "양육 필터: 진행 중 1명")
    page.click('[data-act="growth-filter"][data-filter="all"]')
    page.wait_for_timeout(180)

    # 수정: 이지민 총 단계 5로 늘림 → 4/5 80% · 수료 해제
    page.locator('#growthList .gcard', has_text="이지민").locator('[data-act="growth-edit"]').click()
    page.wait_for_timeout(240)
    page.fill('[data-change="gf.total"]', "5")
    page.wait_for_timeout(120)
    page.fill('[data-bind="gf.course"]', "새가족 양육 (심화)")
    page.click('[data-act="growth-save"]')
    page.wait_for_timeout(240)
    d4 = [x for x in ls(page, "disciples") if x["name"] == "이지민 자매"][0]
    check(d4["total"] == 5 and len(d4["steps"]) == 5 and d4["steps"][3]["done"] is True and d4["steps"][4]["done"] is False, "양육 단계 수정 시 기존 완료 유지 · 새 단계 추가")
    check("80%" in page.inner_text("#growthList"), "양육 4/5 = 80% 표시")
    # 삭제: 최민서
    page.locator('#growthList .gcard', has_text="최민서").locator('[data-act="growth-del"]').click()
    page.wait_for_timeout(200)
    page.click('[data-act="confirm-ok"]')
    page.wait_for_timeout(240)
    check(len(ls(page, "disciples")) == 1, "양육 대상 삭제 후 1명")

    # ── 4. 셀 · 순모임 ─────────────────────────────────────────────────
    tab(page, "cell")
    page.wait_for_timeout(220)
    check(page.locator('[data-act="group-new"]').count() >= 1 and "아직 등록한 그룹이 없어요" in page.inner_text("#view"), "셀 탭 빈 상태 안내")
    page.locator('[data-act="group-new"]').first.click()
    page.wait_for_timeout(240)
    check(page.locator("#groupForm").count() == 1, "그룹 생성 폼 열림")
    page.fill('[data-bind="group.name"]', "은혜 목장")
    page.fill('[data-bind="group.leader"]', "홍길동 목자")
    page.fill('[data-bind="group.meet"]', "금 19:30")
    for nm in ["홍길동", "김은혜", "박성호", "이지민", "최민서"]:
        page.fill("#groupMemberInput", nm)
        page.press("#groupMemberInput", "Enter")
        page.wait_for_timeout(140)
    check(page.locator("#groupForm .memchip").count() == 5, "그룹 구성원 5명 추가 (Enter)")
    # 중복 방지
    page.fill("#groupMemberInput", "홍길동")
    page.press("#groupMemberInput", "Enter")
    page.wait_for_timeout(140)
    check("이미 있는 구성원" in page.inner_text("#toast") and page.locator("#groupForm .memchip").count() == 5, "그룹 구성원 중복 추가 방지")
    page.click('[data-act="group-save"]')
    page.wait_for_timeout(260)
    g1 = ls(page, "groups")
    check(isinstance(g1, list) and len(g1) == 1 and g1[0]["name"] == "은혜 목장" and len(g1[0]["members"]) == 5, "그룹 저장 (이름·구성원 5명)")
    check("은혜 목장" in page.inner_text("#groupCard") and "홍길동 목자 · 금 19:30" in page.inner_text("#groupCard"), "그룹 카드 표시 (리더·모임 시간)")
    check("구성원이 아직 없어요" not in page.inner_text("#groupCard"), "그룹 카드 구성원 표시")

    # 모임 1: 1/10 — 최민서 결석(여행)
    page.click('[data-act="meeting-new"]')
    page.wait_for_timeout(300)
    check(page.locator("#meetingForm").count() == 1 and "모임 기록 · 은혜 목장" in page.inner_text("#meetingForm"), "모임 기록 폼 열림")
    check(page.locator("#meetingForm .att-row").count() == 5, "출석 체크 한 줄에 한 사람 (5행)")
    check("출석 5 / 5" in page.inner_text("[data-att-count]"), "모임 기본 전원 출석 (5/5)")
    page.locator("#meetingForm .att-row", has_text="최민서").locator('[data-act="mf-attend"][data-v="0"]').click()
    page.wait_for_timeout(240)
    check("출석 4 / 5" in page.inner_text("[data-att-count]"), "결석 토글 후 출석 4/5")
    page.fill('#meetingForm input[data-bind="mf.note"]', "여행")
    page.fill('#meetingForm textarea[data-bind="mf.share"]', "누가복음 15장 잃은 양 비유를 나눴다. 한 사람을 향한 목자의 마음을 다시 붙들었다.")
    page.fill('#meetingForm textarea[data-bind="mf.prayer"]', "이번 주 각 가정에 평안과 회복이 있도록\n수험생 자녀들이 평안히 시험을 마치도록")
    page.click('[data-act="meeting-save"]')
    page.wait_for_timeout(280)
    m1 = ls(page, "meetings")
    check(isinstance(m1, list) and len(m1) == 1 and m1[0]["groupId"] == g1[0]["id"] and m1[0]["date"] == "2027-01-10", "모임 저장 (그룹·날짜)")
    check(len(m1[0]["present"]) == 4 and any(n == "여행" for n in m1[0]["absentNote"].values()), "모임 출석 4/5 · 결석 메모 저장")
    mc = page.inner_text("#meetingList")
    check("4/5 출석 · 80%" in mc and "결석 1" in mc and "최민서 (여행)" in mc, "모임 카드 출석률·결석자 메모 표시")
    check("나눔 요약" in mc and "누가복음 15장" in mc and "기도제목" in mc and "수험생 자녀들" in mc, "모임 카드 나눔·기도제목 표시")
    check("1회 결석" in page.inner_text("#groupCard"), "출석 현황: 최민서 1회 결석")

    # 모임 2: 1/17 — 박성호 결석 · 지난 기도제목 불러오기
    page.click('[data-act="meeting-new"]')
    page.wait_for_timeout(280)
    page.fill('[data-change="mf.date"]', "2027-01-17")
    page.wait_for_timeout(160)
    page.locator("#meetingForm .att-row", has_text="박성호").locator('[data-act="mf-attend"][data-v="0"]').click()
    page.wait_for_timeout(240)
    page.fill('#meetingForm input[data-bind="mf.note"]', "시험 기간")
    page.fill('#meetingForm textarea[data-bind="mf.share"]', "요한복음 15장 포도나무와 가지 — 주님 안에 거하는 한 주.")
    page.click('[data-act="mf-load-last-prayer"]')
    page.wait_for_timeout(240)
    pref = page.input_value('#meetingForm textarea[data-bind="mf.prayer"]')
    check("각 가정에 평안" in pref and "불러왔어요" in page.inner_text("#toast"), "지난 모임 기도제목 불러오기")
    page.click('[data-act="meeting-save"]')
    page.wait_for_timeout(280)
    m2 = ls(page, "meetings")
    check(len(m2) == 2, "모임 기록 2회 저장")
    mc2 = page.inner_text("#meetingList")
    check("5/6 출석" not in mc2 and "4/5 출석" in mc2, "모임 카드 2회 표시")
    stats = page.inner_text("#groupCard")
    check("최근 2모임" in stats, "출석 현황 최근 2모임 집계")
    check(page.locator("#groupCard .m-stat", has_text="최민서").inner_text().count("1/2") == 1, "최민서 최근 2모임 1/2")
    check("박성호" in page.locator("#groupCard .m-stat", has_text="박성호").inner_text() and "1/2" in page.locator("#groupCard .m-stat", has_text="박성호").inner_text(), "박성호 최근 2모임 1/2")

    # 공유하기 (셀 모임 — 1/10 모임)
    card_010 = page.locator("#meetingList .mcard", has_text="1월 10일")
    card_010.locator('[data-act="share-meeting"]').click()
    page.wait_for_timeout(240)
    clip = page.evaluate("() => window.__clip")
    check(clip and clip.startswith("🌿 은혜 목장 모임 나눔") and "출석 4/5" in clip and "결석 최민서(여행)" in clip, "셀 모임 공유 포맷 (제목·출석·결석 메모)")
    check("🗓 2027년 1월 10일 (주일) · 인도 홍길동 목자" in clip and "💬 나눔" in clip and "🙏 기도제목" in clip, "셀 모임 공유 포맷 (날짜·나눔·기도제목)")

    # 수정: 1/10 모임 나눔 문구 변경
    card_010.locator('[data-act="meeting-edit"]').click()
    page.wait_for_timeout(280)
    check(page.locator("#meetingForm").count() == 1 and "모임 기록 수정" in page.inner_text("#meetingForm"), "모임 수정 폼 열림")
    page.fill('#meetingForm textarea[data-bind="mf.share"]', "누가복음 15장 — 잃은 양을 찾으시는 목자의 마음 (수정)")
    page.click('[data-act="meeting-save"]')
    page.wait_for_timeout(260)
    check("수정)" in page.inner_text("#meetingList") and len(ls(page, "meetings")) == 2, "모임 수정 저장 (건수 유지)")

    # 삭제: 1/17 모임
    page.locator("#meetingList .mcard", has_text="1월 17일").locator('[data-act="meeting-del"]').click()
    page.wait_for_timeout(200)
    page.click('[data-act="confirm-ok"]')
    page.wait_for_timeout(240)
    check(len(ls(page, "meetings")) == 1, "모임 기록 삭제 후 1회")

    # 임시 그룹 추가 → 삭제 (그룹 삭제 확인)
    page.click('.vhead [data-act="group-new"]')
    page.wait_for_timeout(220)
    page.fill('[data-bind="group.name"]', "청년부 순모임")
    page.fill("#groupMemberInput", "정다은")
    page.press("#groupMemberInput", "Enter")
    page.wait_for_timeout(140)
    page.click('[data-act="group-save"]')
    page.wait_for_timeout(240)
    check(len(ls(page, "groups")) == 2 and "청년부 순모임" in page.inner_text("#groupCard"), "그룹 추가 2번째")
    page.click('#groupCard [data-act="group-del"]')
    page.wait_for_timeout(200)
    check("청년부 순모임" in page.inner_text("#sheet"), "그룹 삭제 확인 시트")
    page.click('[data-act="confirm-ok"]')
    page.wait_for_timeout(240)
    check(len(ls(page, "groups")) == 1 and "은혜 목장" in page.inner_text("#groupCard"), "그룹 삭제 후 은혜 목장만 남음")

    # ── 5. 연간 사역 ───────────────────────────────────────────────────
    tab(page, "year")
    page.wait_for_timeout(260)
    check("2027년 1월" in page.inner_text(".cal-title"), "연간 사역 달력 기본 2027년 1월")
    cal = page.inner_text(".cal-grid")
    check("신정" in cal and "수세 주일" in cal, "달력에 2027 공휴일·교회 절기 라벨")
    check(page.locator('[data-day="2027-01-01"].holiday').count() == 1, "1월 1일 공휴일 표시")
    check("예수 수세 주일" in page.inner_text("#dayDetail") and "2027년 1월 10일" in page.inner_text("#dayDetail"), "오늘 날짜 상세 (절기 표시)")
    page.fill("#eventTitle", "신년 부서 연합 기도회")
    page.click('[data-act="event-kind"][data-kind="부서"]')
    page.wait_for_timeout(180)
    page.fill("#eventTitle", "신년 부서 연합 기도회")
    page.fill("#eventMemo", "오후 2시 · 소예배실")
    page.click('[data-act="event-add"]')
    page.wait_for_timeout(260)
    e1 = ls(page, "events")
    check(isinstance(e1, list) and len(e1) == 1 and e1[0]["date"] == "2027-01-10" and e1[0]["kind"] == "부서" and e1[0]["title"] == "신년 부서 연합 기도회", "날짜 상세에서 사역 일정 등록 (제목·구분·메모)")
    check("신년 부서 연합 기도회" in page.inner_text("#dayDetail") and "오후 2시" in page.inner_text("#dayDetail"), "날짜 상세 일정 목록 표시")

    page.click('[data-act="cal-day"][data-day="2027-01-17"]')
    page.wait_for_timeout(220)
    check("2027년 1월 17일" in page.inner_text("#dayDetail"), "다른 날짜 선택")
    page.fill("#eventTitle", "청년부 겨울 수련회")
    page.click('[data-act="event-add"]')
    page.wait_for_timeout(240)
    e2 = ls(page, "events")
    check(len(e2) == 2 and any(x["title"] == "청년부 겨울 수련회" and x["kind"] == "교회" for x in e2), "두 번째 일정(교회) 등록")
    up = page.inner_text("#view")
    check("신년 부서 연합 기도회" in up and "청년부 겨울 수련회" in up and "D-7" in up, "다가오는 사역 일정 D-day (오늘 · D-7)")
    page.click('[data-act="year-kind"][data-kind="부서"]')
    page.wait_for_timeout(200)
    check(page.locator('[data-event-row]').count() == 1 and "신년 부서 연합 기도회" in page.inner_text("#view"), "일정 필터: 부서 1개")
    page.click('[data-act="year-kind"][data-kind="교회"]')
    page.wait_for_timeout(200)
    check(page.locator('[data-event-row]').count() == 1 and "청년부 겨울 수련회" in page.inner_text("#view"), "일정 필터: 교회 1개")
    page.click('[data-act="year-kind"][data-kind="all"]')
    page.wait_for_timeout(200)
    check(page.locator('[data-event-row]').count() == 2, "일정 필터: 전체 2개")

    page.click('[data-act="cal-day"][data-day="2027-01-01"]')
    page.wait_for_timeout(220)
    check("공휴일" in page.inner_text("#dayDetail") and "신정" in page.inner_text("#dayDetail"), "1/1 날짜 상세 공휴일 표시")
    page.click('[data-act="cal-next"]')
    page.wait_for_timeout(220)
    check("2027년 2월" in page.inner_text(".cal-title") and "설날" in page.inner_text(".cal-grid"), "다음 달 이동 (2027년 2월 · 설날)")
    page.click('[data-act="cal-prev"]')
    page.wait_for_timeout(220)
    check("2027년 1월" in page.inner_text(".cal-title"), "이전 달 이동 (2027년 1월)")

    page.click('[data-act="toggle-church-list"]')
    page.wait_for_timeout(260)
    lists = page.locator(".list-card")
    check(lists.count() == 2, "2027 교회력·공휴일 목록 펼침 (카드 2개)")
    if lists.count() == 2:
        check(lists.nth(0).locator(".ev-row").count() == 24, "2027 공휴일 24일 목록")
        check(lists.nth(1).locator(".ev-row").count() == 24, "2027 주요 교회 절기 24개 목록")
    page.click('[data-act="toggle-church-list"]')
    page.wait_for_timeout(200)
    check(page.locator(".list-card").count() == 0, "교회력 목록 접기")

    # 삭제: 부서 일정
    page.locator('[data-event-row]', has_text="신년 부서 연합 기도회").locator('[data-act="event-del"]').click()
    page.wait_for_timeout(200)
    page.click('[data-act="confirm-ok"]')
    page.wait_for_timeout(240)
    check(len(ls(page, "events")) == 1 and "신년 부서" not in page.inner_text("#view"), "사역 일정 삭제 후 1개")

    # ── 6. 기도 · 할 일 ────────────────────────────────────────────────
    tab(page, "prayer")
    page.wait_for_timeout(220)
    page.fill("#prayerInput", "이번 주 설교 준비와 전하는 마음")
    page.press("#prayerInput", "Enter")
    page.wait_for_timeout(240)
    p1 = ls(page, "prayers")
    check(isinstance(p1, list) and len(p1) == 1 and p1[0]["text"] == "이번 주 설교 준비와 전하는 마음" and p1[0]["createdAt"] == "2027-01-10", "중보기도 Enter 추가 (기록일)")
    page.fill("#prayerInput", "수술 앞둔 김은혜 권사의 어머님")
    page.click('[data-act="prayer-add"]')
    page.wait_for_timeout(240)
    check(len(ls(page, "prayers")) == 2, "중보기도 버튼 추가 2번째")
    check(page.locator("#prayerList .prayer").count() == 2, "기도 목록 2건 (기도 중 필터)")

    page.locator("#prayerList .prayer").first.locator('[data-act="prayer-toggle"]').click()
    page.wait_for_timeout(240)
    p2 = ls(page, "prayers")
    ans = [x for x in p2 if x["answered"]]
    check(len(ans) == 1 and ans[0]["answeredAt"] == "2027-01-10", "기도 응답 체크 · 응답일 자동 기록")
    check(page.locator("#prayerList .prayer").count() == 1, "기도 중 필터에서 응답된 기도는 빠짐")
    page.click('[data-act="prayer-filter"][data-filter="answered"]')
    page.wait_for_timeout(180)
    check(page.locator("#prayerList .prayer").count() == 1 and "응답 2027.01.10" in page.inner_text("#prayerList"), "기도 필터: 응답 1 · 응답일 메타 표시")
    page.click('[data-act="prayer-filter"][data-filter="all"]')
    page.wait_for_timeout(180)
    check(page.locator("#prayerList .prayer").count() == 2, "기도 필터: 전체 2")

    # 기도 공유 (클립보드)
    page.click('.d-actions [data-act="share-prayer"]')
    page.wait_for_timeout(240)
    clip = page.evaluate("() => window.__clip")
    check(clip and clip.startswith("🙏 사역 중보기도") and "기도 중 1 · 응답 1" in clip and "수술 앞둔 김은혜 권사" in clip, "중보기도 공유 포맷")

    page.locator("#prayerList .prayer", has_text="수술 앞둔").locator('[data-act="prayer-del"]').click()
    page.wait_for_timeout(200)
    page.click('[data-act="confirm-ok"]')
    page.wait_for_timeout(240)
    check(len(ls(page, "prayers")) == 1, "기도제목 삭제 후 1")

    # 할 일 추가: 카테고리·★중요·마감일
    page.fill("#todoInput", "월요일 전기 점검표 제출")
    page.click('[data-act="todo-cat"][data-cat="행정"]')
    page.wait_for_timeout(160)
    page.fill("#todoInput", "월요일 전기 점검표 제출")
    page.click('[data-act="todo-imp"]')
    page.wait_for_timeout(160)
    page.fill('[data-change="todo.draft.due"]', "2027-01-12")
    page.wait_for_timeout(140)
    page.click('[data-act="todo-add"]')
    page.wait_for_timeout(260)
    td = ls(page, "todos")
    check(len(td) == 3 and any(x["text"] == "월요일 전기 점검표 제출" and x["cat"] == "행정" and x["imp"] is True and x["due"] == "2027-01-12" for x in td), "사역 할 일 추가 (카테고리·★중요·마감일)")
    tcard = page.inner_text("#todoList")
    check("월요일 전기 점검표 제출" in tcard and "행정" in tcard and "★ 중요" in tcard and "1/12 · D-2" in tcard, "할 일 카드 표시 (카테고리·중요·마감 D-2)")

    page.fill("#todoInput", "구역장 모임 안내 문자")
    page.click('[data-act="todo-cat"][data-cat="부서"]')
    page.wait_for_timeout(160)
    page.click('[data-act="todo-add"]')
    page.wait_for_timeout(240)
    check(len(ls(page, "todos")) == 4 and "마감 없음" in page.inner_text("#todoList"), "마감 없는 할 일 추가 · 마감 없음 표시")

    page.click('[data-act="todo-filter"][data-filter="done"]')
    page.wait_for_timeout(180)
    check(page.locator("#todoList .todo-item").count() == 1 and "병원 심방 준비" in page.inner_text("#todoList"), "할 일 필터: 완료 1")
    page.click('[data-act="todo-filter"][data-filter="open"]')
    page.wait_for_timeout(180)
    check(page.locator("#todoList .todo-item").count() == 3, "할 일 필터: 할 일 3")
    page.click('[data-act="todo-filter"][data-filter="all"]')
    page.wait_for_timeout(180)
    check(page.locator("#todoList .todo-item").count() == 4, "할 일 필터: 전체 4")

    # 수정 시트
    page.locator("#todoList .todo-item", has_text="월요일 전기 점검표 제출").locator('[data-act="todo-edit"]').click()
    page.wait_for_timeout(240)
    check(page.locator("#sheetBack").is_visible() and "할 일 수정" in page.inner_text("#sheet"), "할 일 수정 시트 열림")
    page.fill("#todoEditText", "월요일 전기 점검표 제출 (완료분)")
    page.click('[data-act="todo-edit-cat"][data-cat="부서"]')
    page.wait_for_timeout(140)
    page.uncheck("#todoEditImp")
    page.fill("#todoEditDue", "")
    page.wait_for_timeout(120)
    page.click('[data-act="todo-edit-save"]')
    page.wait_for_timeout(260)
    ed = [x for x in ls(page, "todos") if "전기 점검표" in x["text"]][0]
    check(ed["text"] == "월요일 전기 점검표 제출 (완료분)" and ed["cat"] == "부서" and ed["imp"] is False and ed["due"] == "", "할 일 수정 저장 (제목·카테고리·중요·마감)")
    check("부서" in page.inner_text("#todoList") and "전기 점검표 제출 (완료분)" in page.inner_text("#todoList"), "할 일 수정 후 목록 갱신")

    # 완료 체크 → 완료 정리
    page.locator("#todoList .todo-item", has_text="구역장 모임 안내 문자").locator('[data-act="todo-toggle"]').click()
    page.wait_for_timeout(220)
    check(sum(1 for x in ls(page, "todos") if x["done"]) == 2, "할 일 완료 체크 (완료 2)")
    page.click('[data-act="todo-clear-done"]')
    page.wait_for_timeout(220)
    check("완료한 할 일 정리" in page.inner_text("#sheet"), "완료 정리 확인 시트")
    page.click('[data-act="confirm-ok"]')
    page.wait_for_timeout(240)
    td2 = ls(page, "todos")
    check(len(td2) == 2 and all(not x["done"] for x in td2), "완료한 할 일 정리 후 남은 2개")

    # 위젯 페이로드 확인 (웹앱 상태)
    wp = page.evaluate("() => window.__ministryWidgetPayload()")
    check(wp.get("today") == "2027-01-10" and wp.get("dateLabel", "").startswith("1월 10일") and "예수 수세 주일" in wp.get("event", ""), "위젯 페이로드: 오늘 날짜·절기")
    check(isinstance(wp.get("todos"), list) and wp.get("todoOpen") == 2 and wp.get("prayerOpen") == 0 and wp.get("prayerAnswered") == 1, "위젯 페이로드: 할 일·기도 집계")
    check(wp.get("growthActive") == 1 and wp.get("cellName") == "은혜 목장" and wp.get("cellMembers") == 5, "위젯 페이로드: 양육·셀 요약")
    check(wp.get("visitName") == "이준호 형제" and wp.get("visitDate") == "2027-01-12" and wp.get("visitDday") == "D-2" and wp.get("visitCount") == 1, "위젯 페이로드: 다가오는 심방 (후속 미완료 기준)")

    # ── 7. 설정 · 테마 · 백업 ──────────────────────────────────────────
    tab(page, "settings")
    page.wait_for_timeout(220)
    check("설정 · 백업" in page.inner_text(".vtitle"), "설정 · 백업 화면")
    page.click('[data-act="set-theme"][data-theme="dark"]')
    page.wait_for_timeout(220)
    check(page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "dark", "테마: 딥 네이비 선택")
    page.reload(wait_until="load")
    page.wait_for_timeout(420)
    check(page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "dark", "새로고침 후 딥 네이비 테마 유지")
    paper = page.evaluate("() => getComputedStyle(document.body).getPropertyValue('--paper').trim()")
    check(paper == "#0b1626", "다크 테마 배경색 #0b1626 (%s)" % paper)
    page.click("#themeBtn")
    page.wait_for_timeout(140)
    check(page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "auto", "테마 버튼 순환: dark → auto")
    page.click("#themeBtn")
    page.wait_for_timeout(140)
    paper = page.evaluate("() => getComputedStyle(document.body).getPropertyValue('--paper').trim()")
    check(paper == "#f5efe0", "라이트(미색 페이퍼) 배경색 #f5efe0 (%s)" % paper)
    tab(page, "settings")
    page.wait_for_timeout(200)

    # JSON 내보내기
    tmpdir = tempfile.mkdtemp(prefix="pm-backup-")
    with page.expect_download(timeout=8000) as dlinfo:
        page.click('[data-act="export-json"]')
    dl = dlinfo.value
    backup_path = os.path.join(tmpdir, dl.suggested_filename)
    dl.save_as(backup_path)
    check(dl.suggested_filename == "pastor-ministry-backup-20270110.json", "백업 파일명 (%s)" % dl.suggested_filename)
    with open(backup_path, encoding="utf-8") as f:
        bk = json.load(f)
    check(bk.get("app") == "pastor-ministry" and bk.get("appVersion") == "1.0.0", "백업 JSON 메타 (v1.0.0)")
    d = bk["data"]
    check(len(d["visits"]) == 2 and len(d["disciples"]) == 1 and len(d["groups"]) == 1 and len(d["meetings"]) == 1, "백업에 심방·양육·그룹·모임 포함")
    check(len(d["events"]) == 1 and len(d["prayers"]) == 1 and len(d["todos"]) == 2, "백업에 일정·기도·할 일 포함")

    # 잘못된 백업
    bad_path = os.path.join(tmpdir, "bad.json")
    with open(bad_path, "w", encoding="utf-8") as f:
        f.write('{"hello": "world"}')
    page.set_input_files("#importFile", bad_path)
    page.wait_for_timeout(240)
    check("백업 파일이 아니에요" in page.inner_text("#toast"), "잘못된 파일 불러오기 거부")

    # 모두 지우기 (2단계 확인)
    page.click('[data-act="reset-all"]')
    page.wait_for_timeout(180)
    check("모든 기록 지우기 (1/2)" in page.inner_text("#sheet"), "모두 지우기 1단계 확인 시트")
    page.click('[data-act="confirm-ok"]')
    page.wait_for_timeout(200)
    check("모든 기록 지우기 (2/2)" in page.inner_text("#sheet"), "모두 지우기 2단계 확인 시트")
    page.click('[data-act="confirm-ok"]')
    page.wait_for_timeout(260)
    after = page.evaluate("() => ({ v: localStorage.getItem('pm.visits'), d: localStorage.getItem('pm.disciples'), g: localStorage.getItem('pm.groups'), m: localStorage.getItem('pm.meetings'), e: localStorage.getItem('pm.events'), p: localStorage.getItem('pm.prayers'), t: localStorage.getItem('pm.todos') })")
    check(all(v is None for v in after.values()), "모두 지우기 → 기록 삭제")
    check(page.evaluate("() => localStorage.getItem('pm.settings') !== null"), "모두 지워도 테마 설정은 유지")

    # 백업 불러오기(복원)
    page.set_input_files("#importFile", backup_path)
    page.wait_for_timeout(300)
    st = page.inner_text("#sheet")
    check("백업 불러오기" in st and "심방 2건" in st and "양육 1명" in st and "모임 1회" in st and "할 일 2개" in st, "복원 확인 시트에 기록 수 표시")
    page.click('[data-act="confirm-ok"]')
    page.wait_for_timeout(320)
    check("백업을 불러왔어요" in page.inner_text("#toast"), "복원 완료 토스트")
    rest = page.evaluate("() => ({ v: JSON.parse(localStorage.getItem('pm.visits')||'[]'), d: JSON.parse(localStorage.getItem('pm.disciples')||'[]'), g: JSON.parse(localStorage.getItem('pm.groups')||'[]'), m: JSON.parse(localStorage.getItem('pm.meetings')||'[]'), e: JSON.parse(localStorage.getItem('pm.events')||'[]'), p: JSON.parse(localStorage.getItem('pm.prayers')||'[]'), t: JSON.parse(localStorage.getItem('pm.todos')||'[]') })")
    check(len(rest["v"]) == 2 and any("재심방" in x["name"] for x in rest["v"]) and len(rest["d"]) == 1 and rest["d"][0]["total"] == 5, "백업 복원: 심방·양육")
    check(len(rest["g"]) == 1 and len(rest["m"]) == 1 and len(rest["e"]) == 1 and len(rest["p"]) == 1 and len(rest["t"]) == 2, "백업 복원: 그룹·모임·일정·기도·할 일")
    tab(page, "today")
    check("이준호 형제" in page.inner_text("#view") and "D-2" in page.inner_text("#view"), "복원 후 오늘 화면에 다가오는 심방 반영")

    # 개인정보처리방침 링크
    tab(page, "settings")
    href = page.get_attribute('#view a[href="privacy.html"]', "href")
    check(href == "privacy.html", "설정에 개인정보처리방침 링크")

    # ── 8. 콘솔 · 오류 · 외부 요청 ─────────────────────────────────────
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


SEED_JS = r"""
(function(){
  try {
    if (localStorage.getItem('pm.seed1')) return;
    localStorage.setItem('pm.seed1', '1');
    function set(k, v){ localStorage.setItem('pm.' + k, JSON.stringify(v)); }
    function steps(doneN, total, base){
      var out = [];
      for (var i = 0; i < total; i++) out.push(i < doneN ? { done: true, at: base } : { done: false, at: '' });
      return out;
    }
    set('settings', { theme: 'light' });
    set('visits', [
      { id: 'v1', name: '김은혜 권사', type: '병원', date: '2027-01-10', passage: '시편 23편 1-3절 — 두려움 가운데도 함께하시는 목자', counsel: '어머님 수술을 앞두고 마음이 무거우셔서 함께 기도하고 약속의 말씀을 나눴다. 다음 주 수술 경과를 여쭙기로 했다.', prayer: '수술이 잘 마무리되고 빠르게 회복되도록', followUp: '2027-01-13', followDone: false, createdAt: 1768001000000, updatedAt: 1768001000000 },
      { id: 'v2', name: '박성호 집사 가정', type: '가정', date: '2027-01-08', passage: '여호수아 24장 15절 — 오직 여호와를 섬기겠다는 결단', counsel: '자녀 진학 문제로 함께 기도하고 가정예배를 회복하기로 나눴다.', prayer: '가정예배가 매주 이어지도록', followUp: '2027-01-15', followDone: false, createdAt: 1767901000000, updatedAt: 1767901000000 },
      { id: 'v3', name: '이지민 자매', type: '새가족', date: '2027-01-09', passage: '요한복음 1장 12절', counsel: '첫 신앙생활을 시작한 자매님과 등록 안내와 소그룹 연결을 나눴다.', prayer: '새가족 양육을 잘 마치고 목장에 정착하도록', followUp: '2027-01-20', followDone: false, createdAt: 1767951000000, updatedAt: 1767951000000 },
      { id: 'v4', name: '최영수 장로', type: '전화', date: '2027-01-06', passage: '', counsel: '병환 중인 장로님께 안부 전화를 드리고 함께 기도했다.', prayer: '치료 과정에 평안과 회복이 있도록', followUp: '', followDone: false, createdAt: 1767801000000, updatedAt: 1767801000000 }
    ]);
    set('disciples', [
      { id: 'd1', name: '이지민 자매', course: '새가족 양육', total: 8, steps: steps(3, 8, '2027-01-09'), start: '2027-01-03', memo: '복음의 기초 · 매주 토요일 오전', createdAt: 1768000000000 },
      { id: 'd2', name: '김다온 청년', course: '제자훈련', total: 8, steps: steps(6, 8, '2027-01-07'), start: '2026-12-13', memo: '제자도의 기본 · 격주 화요일 저녁', createdAt: 1767950000000 },
      { id: 'd3', name: '윤하늘 자매', course: '리더 양육', total: 6, steps: steps(6, 6, '2027-01-08'), start: '2026-11-20', memo: '목장 리더 준비 과정 수료', createdAt: 1767900000000 }
    ]);
    set('groups', [
      { id: 'c1', name: '은혜 목장', leader: '홍길동 목자', meet: '금 19:30', members: [
        { id: 'm1', name: '홍길동' }, { id: 'm2', name: '김은혜' }, { id: 'm3', name: '박성호' },
        { id: 'm4', name: '이지민' }, { id: 'm5', name: '최민서' }, { id: 'm6', name: '정다은' }
      ], createdAt: 1767800000000 }
    ]);
    set('meetings', [
      { id: 'me2', groupId: 'c1', date: '2027-01-10', present: ['m1', 'm2', 'm3', 'm4', 'm6'], absentNote: { m5: '여행' },
        share: '누가복음 15장 잃은 양 비유를 나눴다. 한 사람을 향한 목자의 마음을 다시 붙들었다.',
        prayer: '이번 주 각 가정에 평안과 회복이 있도록\n수험생 자녀들이 평안히 시험을 마치도록', createdAt: 1768002000000, updatedAt: 1768002000000 },
      { id: 'me1', groupId: 'c1', date: '2027-01-03', present: ['m1', 'm2', 'm3', 'm4', 'm5'], absentNote: { m6: '병환' },
        share: '신년 주일 말씀을 나누고 한 해의 기도제목을 함께 세웠다.',
        prayer: '2027년 한 해 동안 말씀 안에 굳건히 서도록', createdAt: 1767902000000, updatedAt: 1767902000000 }
    ]);
    set('events', [
      { id: 'e1', date: '2027-01-10', title: '신년 부서 연합 기도회', kind: '부서', memo: '오후 2시 · 소예배실', createdAt: 1768003000000 },
      { id: 'e2', date: '2027-01-17', title: '청년부 겨울 수련회', kind: '교회', memo: '양산 청소년 수련원', createdAt: 1768003100000 },
      { id: 'e3', date: '2027-01-24', title: '구역장 모임', kind: '부서', memo: '주일 오후 1시 · 친교실', createdAt: 1768003200000 },
      { id: 'e4', date: '2027-02-07', title: '설맞이 감사예배', kind: '교회', memo: '오전 11시 · 본당', createdAt: 1768003300000 }
    ]);
    set('prayers', [
      { id: 'p1', text: '이번 주 설교 준비와 전하는 마음', answered: false, answeredAt: '', createdAt: '2027-01-08' },
      { id: 'p2', text: '수술 앞둔 김은혜 권사의 어머님', answered: false, answeredAt: '', createdAt: '2027-01-09' },
      { id: 'p3', text: '다음세대 아이들이 말씀을 사랑하게 하소서', answered: false, answeredAt: '', createdAt: '2027-01-05' },
      { id: 'p4', text: '아내와 자녀들의 건강과 평안', answered: true, answeredAt: '2027-01-10', createdAt: '2027-01-01' }
    ]);
    set('todos', [
      { id: 't1', text: '병원 심방 준비 · 김은혜 권사', due: '2027-01-10', cat: '심방', imp: true, done: false, doneAt: '', createdAt: 1768000100000, updatedAt: 1768000100000 },
      { id: 't2', text: '주일 설교 원고 마무리', due: '2027-01-10', cat: '설교준비', imp: true, done: false, doneAt: '', createdAt: 1768000200000, updatedAt: 1768000200000 },
      { id: 't3', text: '월요일 전기 점검표 제출', due: '2027-01-12', cat: '행정', imp: false, done: false, doneAt: '', createdAt: 1768000300000, updatedAt: 1768000300000 },
      { id: 't4', text: '목장 순모임 순번 안내 문자', due: '', cat: '부서', imp: false, done: false, doneAt: '', createdAt: 1768000400000, updatedAt: 1768000400000 },
      { id: 't5', text: '지난주 부서 보고서 마감', due: '2027-01-10', cat: '부서', imp: false, done: true, doneAt: '2027-01-10', createdAt: 1767900000000, updatedAt: 1767900000000 }
    ]);
  } catch (e) {}
})();
"""


def run_responsive_tests(browser, backup_path):
    """360 / 390px 에서 모든 화면·폼·시트·목록·다크 가로 오버플로 0."""
    for width in (360, 390):
        ctx = browser.new_context(viewport={"width": width, "height": 720}, locale="ko-KR",
                                  timezone_id="Asia/Seoul", color_scheme="light")
        ctx.add_init_script(MOCK_DATE)
        ctx.add_init_script(SEED_JS)
        bag = new_bag()
        page = ctx.new_page()
        attach_monitors(page, bag)
        page.goto(BASE_URL + "index.html", wait_until="load")
        page.wait_for_timeout(450)

        check_overflow(page, "%d 오늘(라이트)" % width)
        tab(page, "care")
        check_overflow(page, "%d 심방 목록" % width)
        page.click('.vhead [data-act="new-visit"]')
        page.wait_for_timeout(260)
        check_overflow(page, "%d 심방 작성 폼" % width)
        page.click('[data-act="visit-cancel"]')
        page.wait_for_timeout(200)
        page.locator('#visitList .vcard [data-act="visit-edit"]').first.click()
        page.wait_for_timeout(260)
        check_overflow(page, "%d 심방 수정 폼" % width)
        page.click('[data-act="visit-cancel"]')
        page.wait_for_timeout(200)

        page.click('[data-act="care-seg"][data-seg="growth"]')
        page.wait_for_timeout(240)
        check_overflow(page, "%d 양육 진도" % width)
        page.click('.vhead [data-act="new-growth"]')
        page.wait_for_timeout(240)
        check_overflow(page, "%d 양육 추가 폼" % width)
        page.click('[data-act="growth-cancel"]')
        page.wait_for_timeout(200)

        tab(page, "cell")
        page.wait_for_timeout(220)
        check_overflow(page, "%d 셀 그룹·출석 현황" % width)
        page.click('[data-act="meeting-new"]')
        page.wait_for_timeout(300)
        check_overflow(page, "%d 모임 기록 폼" % width)
        page.click('[data-act="meeting-cancel"]')
        page.wait_for_timeout(220)
        page.click('#groupCard [data-act="group-edit"]')
        page.wait_for_timeout(240)
        check_overflow(page, "%d 그룹 수정 폼" % width)
        page.click('[data-act="group-cancel"]')
        page.wait_for_timeout(200)

        tab(page, "year")
        page.wait_for_timeout(260)
        check_overflow(page, "%d 연간 사역 달력·날짜 상세" % width)
        page.click('[data-act="toggle-church-list"]')
        page.wait_for_timeout(240)
        check_overflow(page, "%d 교회력 목록 펼침" % width)
        page.click('[data-act="toggle-church-list"]')
        page.wait_for_timeout(180)

        tab(page, "prayer")
        page.wait_for_timeout(220)
        check_overflow(page, "%d 기도·할 일" % width)
        page.locator('#todoList .todo-item [data-act="todo-edit"]').first.click()
        page.wait_for_timeout(240)
        check_overflow(page, "%d 할 일 수정 시트" % width)
        page.click('[data-act="sheet-close"]')
        page.wait_for_timeout(180)

        tab(page, "settings")
        page.wait_for_timeout(220)
        check_overflow(page, "%d 설정" % width)
        page.click('[data-act="widget-help"]')
        page.wait_for_timeout(220)
        check_overflow(page, "%d 위젯 안내 시트" % width)
        page.click('[data-act="sheet-close"]')
        page.wait_for_timeout(180)
        page.click('[data-act="reset-all"]')
        page.wait_for_timeout(200)
        check_overflow(page, "%d 초기화 확인 시트" % width)
        page.click('[data-act="sheet-close"]')
        page.wait_for_timeout(180)

        # 다크 모드 전 화면
        page.click('[data-act="set-theme"][data-theme="dark"]')
        page.wait_for_timeout(220)
        for t in ("today", "care", "cell", "year", "prayer", "settings"):
            tab(page, t)
            page.wait_for_timeout(160)
            check_overflow(page, "%d %s(다크)" % (width, t))
        check(len(bag["console"]) == 0 and len(bag["pageerrors"]) == 0,
              "%d 반응형 세션 콘솔·페이지 에러 0" % width)
        ctx.close()


def run_offline_test(browser):
    ctx = browser.new_context(viewport={"width": 390, "height": 860}, locale="ko-KR",
                              timezone_id="Asia/Seoul", color_scheme="light")
    ctx.add_init_script(MOCK_DATE)
    bag = new_bag()
    page = ctx.new_page()
    attach_monitors(page, bag)
    page.goto(BASE_URL + "index.html", wait_until="load")
    page.wait_for_timeout(320)
    page.fill("#todayTodoInput", "오프라인에서 추가한 사역 할 일")
    page.click('[data-act="today-todo-add"]')
    page.wait_for_timeout(200)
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
    sw_names = page.evaluate("async () => await caches.keys()")
    check(any("pastor-ministry-v1.0.0" in k for k in sw_names), "서비스워커 캐시 이름 pastor-ministry-v1.0.0")
    ctx.set_offline(True)
    page.reload(wait_until="load")
    page.wait_for_timeout(520)
    check(page.title() == "사역 다이어리" and "오늘의 사역 다이어리" in page.inner_text("#view"), "오프라인 새로고침 렌더")
    check("오프라인에서 추가한 사역 할 일" in page.inner_text(".todo-card"), "오프라인에서도 저장 기록 유지")
    tab(page, "year")
    check("2027년 1월" in page.inner_text(".cal-title"), "오프라인 달력 렌더")
    tab(page, "prayer")
    page.fill("#prayerInput", "오프라인에서 더한 기도제목")
    page.press("#prayerInput", "Enter")
    page.wait_for_timeout(200)
    check("오프라인에서 더한 기도제목" in (page.evaluate("() => localStorage.getItem('pm.prayers')") or ""), "오프라인에서 기도제목 저장")
    tab(page, "prayer")
    page.fill("#todoInput", "오프라인 할 일 둘째")
    page.click('[data-act="todo-add"]')
    page.wait_for_timeout(200)
    check("오프라인 할 일 둘째" in (page.evaluate("() => localStorage.getItem('pm.todos')") or ""), "오프라인에서 할 일 저장")
    ctx.set_offline(False)
    check(len(bag["console"]) == 0 and len(bag["pageerrors"]) == 0, "오프라인 콘솔·페이지 에러 0")
    ctx.close()


def run_native_bridge_test(browser):
    """Capacitor 안드로이드 앱 흉내: 위젯 동기화 페이로드 + 네이티브 공유 브릿지 + 위젯 탭 이동."""
    ctx = browser.new_context(viewport={"width": 390, "height": 860}, locale="ko-KR",
                              timezone_id="Asia/Seoul", color_scheme="light")
    ctx.add_init_script(MOCK_DATE)
    ctx.add_init_script(NATIVE_MOCK_JS)
    bag = new_bag()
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
    check("visitName" in p and "prayerOpen" in p and "growthActive" in p and "cellName" in p, "위젯 페이로드: 심방·기도·양육·셀 필드")

    # 할 일 추가 → 즉시 동기화
    page.fill("#todayTodoInput", "네이티브 위젯 동기화 확인")
    page.click('[data-act="today-todo-add"]')
    page.wait_for_timeout(360)
    calls = page.evaluate("() => window.__nativeCalls")
    syncs = [c for c in calls if c.get("m") == "syncWidget"]
    p2 = syncs[-1]["payload"]
    check(p2.get("todoOpen") == 1 and any(t.get("text") == "네이티브 위젯 동기화 확인" for t in p2.get("todos", [])), "할 일 저장 즉시 위젯 페이로드 반영")

    # 심방 저장 → 다음 심방 위젯 반영
    page.click('.hero [data-act="new-visit"]')
    page.wait_for_timeout(260)
    page.fill('[data-bind="vf.name"]', "이준호 형제")
    page.fill('[data-change="vf.followUp"]', "2027-01-12")
    page.wait_for_timeout(140)
    page.click('[data-act="visit-save"]')
    page.wait_for_timeout(360)
    calls = page.evaluate("() => window.__nativeCalls")
    p3 = [c for c in calls if c.get("m") == "syncWidget"][-1]["payload"]
    check(p3.get("visitName") == "이준호 형제" and p3.get("visitDate") == "2027-01-12" and p3.get("visitDday") == "D-2", "심방 저장 즉시 위젯 페이로드 반영 (다음 심방 D-2)")
    check(p3.get("visitCount") == 1, "위젯 페이로드: 다가오는 심방 개수")

    # 네이티브 공유 브릿지
    tab(page, "today")
    page.wait_for_timeout(220)
    page.click('.hero [data-act="share-today"]')
    page.wait_for_timeout(260)
    calls = page.evaluate("() => window.__nativeCalls")
    sh = [c for c in calls if c.get("m") == "shareText"]
    check(len(sh) == 1 and sh[0]["title"] == "오늘의 사역 요약" and "📋 오늘의 사역 요약" in sh[0]["text"] and "네이티브 위젯 동기화 확인" in sh[0]["text"], "네이티브 공유 브릿지 shareText 호출 (시스템 공유 시트)")
    check("공유 시트를 열었어요" in page.inner_text("#toast"), "네이티브 공유 토스트")

    # 위젯 탭 → 특정 화면 열기
    opened = page.evaluate("() => window.__ministryOpenTab('care')")
    page.wait_for_timeout(220)
    check(opened is True and "심방 · 양육" in page.inner_text(".vtitle"), "위젯 탭 화면 이동: __ministryOpenTab('care')")
    opened2 = page.evaluate("() => window.__ministryOpenTab('prayer')")
    page.wait_for_timeout(200)
    check(opened2 is True and "기도 · 할 일" in page.inner_text(".vtitle"), "위젯 탭 화면 이동: __ministryOpenTab('prayer')")
    opened3 = page.evaluate("() => window.__ministryOpenTab('today')")
    page.wait_for_timeout(200)
    check(opened3 is True and "오늘의 사역 다이어리" in page.inner_text(".hero"), "위젯 탭 화면 이동: __ministryOpenTab('today')")
    check(len(bag["console"]) == 0 and len(bag["pageerrors"]) == 0, "네이티브 브릿지 세션 콘솔·페이지 에러 0")
    ctx.close()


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


def scroll_to_card(page, title):
    page.evaluate(
        """(title) => {
          const hs = Array.from(document.querySelectorAll('.card .sh h2'));
          for (const h of hs) {
            if (h.textContent.trim() === title) {
              const c = h.closest('.card');
              window.scrollTo(0, Math.max(0, c.getBoundingClientRect().top + window.scrollY - 66));
              break;
            }
          }
        }""",
        title,
    )
    page.wait_for_timeout(240)


def generate_screenshots(browser):
    ctx = browser.new_context(viewport={"width": 360, "height": 640}, device_scale_factor=2,
                              locale="ko-KR", timezone_id="Asia/Seoul", color_scheme="light")
    ctx.add_init_script(MOCK_DATE)
    ctx.add_init_script(SEED_JS)
    bag = new_bag()
    page = ctx.new_page()
    attach_monitors(page, bag)
    page.goto(BASE_URL + "index.html", wait_until="load")
    page.wait_for_timeout(600)

    # 1. 오늘 (미색)
    shot(page, "phone-1-today-light.png")

    # 2. 심방 목록
    tab(page, "care")
    page.wait_for_timeout(400)
    scroll_to_el(page, "#visitList", 112)
    shot(page, "phone-2-visit-list-light.png")

    # 3. 심방 수정 폼
    page.locator('#visitList .vcard [data-act="visit-edit"]').first.click()
    page.wait_for_timeout(420)
    shot(page, "phone-3-visit-form-light.png")
    page.click('[data-act="visit-cancel"]')
    page.wait_for_timeout(240)

    # 4. 양육 진도
    page.click('[data-act="care-seg"][data-seg="growth"]')
    page.wait_for_timeout(360)
    shot(page, "phone-4-growth-light.png")

    # 5. 셀·순모임
    tab(page, "cell")
    page.wait_for_timeout(360)
    shot(page, "phone-5-cell-light.png")

    # 6. 모임 기록 폼
    page.click('[data-act="meeting-new"]')
    page.wait_for_timeout(420)
    scroll_to_el(page, "#meetingForm", 8)
    shot(page, "phone-6-meeting-form-light.png")
    page.click('[data-act="meeting-cancel"]')
    page.wait_for_timeout(260)

    # 7. 모임 기록 카드
    scroll_to_el(page, "#meetingList", 90)
    shot(page, "phone-7-meeting-list-light.png")

    # 8. 연간 사역 달력
    tab(page, "year")
    page.wait_for_timeout(400)
    shot(page, "phone-8-year-calendar-light.png")

    # 9. 날짜 상세(오늘 — 1/10) + 일정 추가 폼
    scroll_to_el(page, "#dayDetail", 70)
    shot(page, "phone-9-year-day-light.png")

    # 10. 기도·할 일
    tab(page, "prayer")
    page.wait_for_timeout(360)
    shot(page, "phone-10-prayer-light.png")

    # 11. 사역 할 일 카드
    scroll_to_card(page, "사역 할 일")
    shot(page, "phone-11-todo-light.png")

    # 12. 설정·백업
    tab(page, "settings")
    page.wait_for_timeout(360)
    shot(page, "phone-12-settings-light.png")

    # 13. 오늘 (딥 네이비)
    page.click('[data-act="set-theme"][data-theme="dark"]')
    page.wait_for_timeout(260)
    tab(page, "today")
    page.wait_for_timeout(380)
    shot(page, "phone-13-today-dark.png")

    # 14. 심방 목록 (딥 네이비)
    tab(page, "care")
    page.wait_for_timeout(300)
    page.click('[data-act="care-seg"][data-seg="visit"]')
    page.wait_for_timeout(320)
    scroll_to_el(page, "#visitList", 112)
    shot(page, "phone-14-visit-dark.png")

    # 15. 셀 (딥 네이비)
    tab(page, "cell")
    page.wait_for_timeout(360)
    shot(page, "phone-15-cell-dark.png")

    # 16. 연간 사역 (딥 네이비)
    tab(page, "year")
    page.wait_for_timeout(360)
    shot(page, "phone-16-year-dark.png")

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
