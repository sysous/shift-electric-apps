#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""다음세대 다이어리 — 실제 Chromium/Playwright 검수 + 스크린샷 생성 (390×844 · 2x).

실행:
  LD_LIBRARY_PATH=/workspace/work/syslibs/usr/lib/x86_64-linux-gnu \
    python3 apps/nextgen-diary-kit/tools/test-nextgen-app.py

검증 항목
  · 콘솔 에러 0 · 페이지 에러 0 · 외부 오리진 요청 0
  · 360px / 390px 모바일 뷰포트 가로 오버플로 0 (모든 화면·폼·시트·목록·다크)
  · 온보딩(반 만들기·학생 추가) · 예시 데이터
  · 출석: 반 이동·날짜 이동·출석/결석/지각 토글·결석 연락 메모·전원 출석·월 출석률·공유 2종
  · 공과: 추가·수정·삭제·반 필터·공유·XSS 이스케이프
  · 기도: 학생 선택/직접 입력 추가·응답 토글·응답 메모·필터·수정·삭제·공유
  · 행사: 추가·체크리스트 추가/체크/삭제·진행률·수정·날짜 검증·공유·삭제
  · 설정: 테마 3종 유지·JSON 내보내기(네이티브 saveBackup 포함)·다른 앱 백업 거부·복원·2단계 초기화
  · 공유: navigator.share · 클립보드 폴백 · 선택 시트 · 네이티브 NextgenBridge.shareText
  · 터치 크기(44px) · 새로고침 유지 · 스크린샷 16장 (780×1688)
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
    return srv, "http://127.0.0.1:%d/nextgen-diary/" % port


MOCK_INIT = r"""
(function(){
  var _Date = Date;
  var FIXED = new _Date('2026-12-24T09:30:00+09:00').getTime();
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
"""


def tab(page, name):
    if name == "settings":
        page.click("#settingsBtn")
    else:
        page.click('.tab[data-tab="%s"]' % name)
    page.wait_for_timeout(60)


def ctext(page):
    return re.sub(r"\s+", "", view_text(page))


def view_text(page):
    return page.locator("#view").inner_text()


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


def ls_keys(page):
    return page.evaluate("Object.keys(localStorage).filter(k=>k.indexOf('ng.')===0).sort()")


def main():
    srv, base = start_server()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="ko-KR")
        ctx.add_init_script(MOCK_INIT)
        page = ctx.new_page()
        console_errors = []
        page_errors = []
        ext_requests = []
        page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)))
        page.on("request", lambda r: ext_requests.append(r.url) if not r.url.startswith(base) and not r.url.startswith("data:") and not r.url.startswith("blob:") else None)

        # ── 0) 첫 실행 · 온보딩 ────────────────────────────────
        page.goto(base, wait_until="load")
        page.wait_for_timeout(300)
        check(page.locator(".brand h1").inner_text() == "다음세대 다이어리", "앱 제목 '다음세대 다이어리'")
        check("12월 24일" in view_text(page) and "목요일" in view_text(page), "오늘 날짜 12월 24일 목요일 표시")
        check("다음 주일까지 D-3" in view_text(page), "다음 주일 D-3 표시 (12-27 주일)")
        check("처음 오셨나요?" in view_text(page), "빈 상태 온보딩 카드")
        check(len(page.locator(".tab").all()) == 5, "하단 탭 5개 (오늘·출석·공과·기도·행사)")
        shot(page, "phone-1-onboarding")

        # 반 만들기 → 시트 → 학생 추가
        page.click('#view [data-act="open-classes"]')
        page.wait_for_timeout(100)
        check(not page.locator("#sheetBack").is_hidden(), "반 관리 시트 열림")
        shot(page, "phone-2-class-sheet")
        page.fill("#clsName", "초등부")
        page.fill("#clsTeacher", "이준서")
        page.click('#sheet [data-act="class-save"]')
        page.wait_for_timeout(120)
        check("초등부 · 학생 관리" in page.locator("#sheet").inner_text(), "반 추가 → 학생 관리 시트로 이동")
        for nm in ["김민준", "이서연"]:
            page.fill("#stuName", nm)
            page.click('#sheet [data-act="student-add"]')
            page.wait_for_timeout(80)
        check("김민준" in page.locator("#sheet").inner_text() and "이서연" in page.locator("#sheet").inner_text(), "학생 2명 추가")
        shot(page, "phone-3-student-sheet")
        page.click('#sheet [data-act="sheet-close"]')
        page.wait_for_timeout(100)
        compact = re.sub(r"\s+", "", view_text(page))
        check("1개반" in compact and "초등부" in view_text(page), "반·학생이 오늘 화면에 반영")

        # XSS: 반 이름에 태그
        page.click('#view [data-act="open-classes"]')
        page.wait_for_timeout(80)
        page.fill("#clsName", '<svg onload=__xss=1>')
        page.click('#sheet [data-act="class-save"]')
        page.wait_for_timeout(150)
        check(page.evaluate("window.__xss===undefined"), "반 이름 XSS 이스케이프")
        page.click('#sheet [data-act="open-classes"]')
        page.wait_for_timeout(100)
        # 그 반 삭제
        page.locator('#sheet [data-act="class-del"]').last.click()
        page.wait_for_timeout(80)
        page.click('#sheet [data-act="confirm-ok"]')
        page.wait_for_timeout(100)
        check(len(page.evaluate("JSON.parse(localStorage.getItem('ng.classes'))")) == 1, "반 삭제 → 다시 1개 반")
        check(page.locator("#sheetBack").is_hidden(), "반 삭제 후 시트 닫힘")

        # ── 1) 예시 데이터 ────────────────────────────────────
        page.evaluate("localStorage.clear()")
        page.reload(wait_until="load")
        page.wait_for_timeout(250)
        page.click('#view [data-act="seed-sample"]')
        page.wait_for_timeout(100)
        page.click('#sheet [data-act="confirm-ok"]')
        page.wait_for_timeout(200)
        classes = page.evaluate("JSON.parse(localStorage.getItem('ng.classes'))")
        students = page.evaluate("JSON.parse(localStorage.getItem('ng.students'))")
        lessons = page.evaluate("JSON.parse(localStorage.getItem('ng.lessons'))")
        prayers = page.evaluate("JSON.parse(localStorage.getItem('ng.prayers'))")
        events = page.evaluate("JSON.parse(localStorage.getItem('ng.events'))")
        check(len(classes) == 3 and len(students) == 11, "예시: 반 3개 · 학생 11명 (%d/%d)" % (len(classes), len(students)))
        check(len(lessons) == 3 and len(prayers) == 3 and len(events) == 1, "예시: 공과 3 · 기도 3 · 행사 1")
        vt = view_text(page)
        check("3개반" in re.sub(r"\s+", "", vt) and "유년부" in vt and "초등부" in vt and "중고등부" in vt, "오늘 화면에 예시 반 3개")
        check("예수님은 우리를 위해 오셨어요" in vt, "오늘 화면 '이번 주 공과' 미리보기")
        check("겨울 성경학교" in vt and "D-23" in vt, "오늘 화면 다가오는 행사 D-23")
        shot(page, "phone-4-today-light")

        # ── 2) 출석 ──────────────────────────────────────────
        tab(page, "attendance")
        vt = view_text(page)
        check("초등부" in vt and "김민준" in vt and "이서연" in vt, "출석 탭: 초등부 학생 목록")
        check(page.input_value("#attDateInput") == "2026-12-20", "출석 기본 날짜 = 지난 주일 12-20")
        c = ctext(page)
        check("3출석" in c and "1결석" in c and "1지각" in c and "0체크전" in c, "12-20 예시 출석 3·결석 1·지각 1")
        check("이번 달 출석률 80%" in vt, "이번 달 출석률 80% (초등부 4/5)")
        shot(page, "phone-5-attendance-light")
        # 결석 메모가 보임
        note_inputs = page.locator('[data-att-note]')
        check(note_inputs.count() == 1 and note_inputs.first.input_value() == "문자 보냄", "결석 학생 연락 메모 표시")
        # 날짜 이동
        page.click('[data-act="att-next"]'); page.wait_for_timeout(80)
        check(page.input_value("#attDateInput") == "2026-12-21", "다음 날 → 12-21")
        page.click('[data-act="att-today"]'); page.wait_for_timeout(80)
        check(page.input_value("#attDateInput") == "2026-12-24", "오늘 → 12-24")
        check("5체크전" in ctext(page), "오늘은 체크 전 5명")
        # 김민준 출석 → 결석 토글 → 메모 입력
        row = page.locator('.stu-row[data-stu]').filter(has_text="김민준")
        row.locator('[data-s="present"]').click(); page.wait_for_timeout(80)
        check("1출석" in ctext(page), "김민준 출석 표시")
        row.locator('[data-s="absent"]').click(); page.wait_for_timeout(80)
        check("1결석" in ctext(page), "김민준 결석으로 변경")
        note = page.locator('[data-att-note]').first
        check(note.count() == 1, "결석 시 연락 메모 입력칸 표시")
        note.fill("문자 보냄"); note.dispatch_event("change"); page.wait_for_timeout(80)
        att = page.evaluate("JSON.parse(localStorage.getItem('ng.attendance'))")
        check(att["2026-12-24"][classes[1]["id"]][students[3]["id"]]["n"] == "문자 보냄", "결석 연락 메모 저장")
        shot(page, "phone-6-attendance-note-light")
        # 같은 상태 다시 누르면 해제
        row.locator('[data-s="absent"]').click(); page.wait_for_timeout(80)
        check("5체크전" in ctext(page), "같은 상태 다시 누르면 체크 해제")
        # 전원 출석
        page.click('[data-act="att-all-present"]'); page.wait_for_timeout(100)
        check("5출석" in ctext(page) and "0체크전" in ctext(page), "전원 출석 → 5명 출석")
        # 월 출석률 갱신 (12-20 4/5 + 12-24 5/5 = 9/10 → 90%)
        check("이번 달 출석률 90%" in view_text(page), "전원 출석 후 월 출석률 90%")
        # 지각 토글
        row2 = page.locator('.stu-row[data-stu]').filter(has_text="이서연")
        row2.locator('[data-s="late"]').click(); page.wait_for_timeout(80)
        check("4출석" in ctext(page) and "1지각" in ctext(page), "지각 토글 → 출석 4·지각 1")
        shot(page, "phone-7-attendance-marked-light")
        # 공유
        page.click('[data-act="share-att"]'); page.wait_for_timeout(100)
        shares = page.evaluate("window.__share")
        check(len(shares) == 1 and "[초등부 출석] 2026년 12월 24일 (목요일)" in shares[0]["text"] and "출석 4 · 결석 0 · 지각 1 (총 5명)" in shares[0]["text"], "출석 요약 공유 텍스트")
        page.click('[data-act="share-absent"]'); page.wait_for_timeout(80)
        check("없어요" in toast_text(page) and len(page.evaluate("window.__share")) == 1, "결석 없음 → 공유 안내 토스트")
        # 결석자 만들고 결석 연락 공유 + 복사
        row.locator('[data-s="absent"]').click(); page.wait_for_timeout(80)
        page.click('[data-act="share-absent"]'); page.wait_for_timeout(100)
        shares = page.evaluate("window.__share")
        check(len(shares) == 2 and "결석 연락" in shares[1]["text"] and "- 김민준" in shares[1]["text"], "결석 연락 목록 공유")
        page.click('[data-act="copy-att-note"]'); page.wait_for_timeout(80)
        check(len(page.evaluate("window.__clip")) == 1 and "김민준 결석" in page.evaluate("window.__clip")[0], "결석 메모 복사")
        # 반 이동
        page.locator('[data-act="att-class"]').filter(has_text="유년부").click(); page.wait_for_timeout(100)
        check("이도윤" in view_text(page) and page.locator('.stu-row').count() == 3, "반 이동 → 유년부 3명")
        page.locator('[data-act="att-class"]').filter(has_text="초등부").click(); page.wait_for_timeout(80)
        # 새로고침 유지
        page.reload(wait_until="load"); page.wait_for_timeout(250)
        tab(page, "attendance")
        # attDate resets to today on reload → check saved today's record persisted
        att = page.evaluate("JSON.parse(localStorage.getItem('ng.attendance'))")
        check(att["2026-12-24"][classes[1]["id"]][students[3]["id"]]["s"] == "absent", "새로고침 후 출석 기록 유지")
        page.locator('[data-act="att-class"]').filter(has_text="초등부").click(); page.wait_for_timeout(80)
        # 날짜 입력 변경
        page.fill("#attDateInput", "2026-12-13"); page.dispatch_event("#attDateInput", "change"); page.wait_for_timeout(100)
        check("12월 13일" in view_text(page) and "5체크전" in ctext(page), "날짜 직접 입력 12-13")
        page.locator('[data-act="att-sunday"]').click(); page.wait_for_timeout(80)
        check(page.input_value("#attDateInput") == "2026-12-20", "지난 주일 버튼 → 12-20")
        page.locator('[data-act="att-prev"]').click(); page.wait_for_timeout(80)
        check(page.input_value("#attDateInput") == "2026-12-19", "이전 날 → 12-19")
        page.click('[data-act="att-today"]'); page.wait_for_timeout(80)

        # ── 3) 공과 ──────────────────────────────────────────
        tab(page, "lessons")
        vt = view_text(page)
        check("예수님은 우리를 위해 오셨어요" in vt and "새해, 하나님과 함께 출발해요" in vt, "공과 목록 3건")
        check(page.locator('#view .item').count() == 3, "공과 카드 3장")
        shot(page, "phone-8-lessons-light")
        # 필터
        page.locator('[data-act="lesson-filter"]').filter(has_text="유년부").click(); page.wait_for_timeout(80)
        check("아직 공과 메모가 없어요" in view_text(page), "유년부 필터 → 빈 상태")
        page.locator('[data-act="lesson-filter"]').filter(has_text="전체").click(); page.wait_for_timeout(80)
        # 새 공과
        page.click('[data-act="lesson-new"]'); page.wait_for_timeout(120)
        check(page.locator("#lessonForm").count() == 1 and page.input_value("#lfDate") == "2026-12-20", "새 공과 폼 · 기본 날짜 지난 주일")
        shot(page, "phone-9-lesson-form-light")
        page.fill("#lfTitle", "")
        page.click('[data-act="lesson-save"]'); page.wait_for_timeout(80)
        check("제목" in toast_text(page), "제목 없이 저장 → 안내")
        page.fill("#lfTitle", "하나님은 우리를 사랑해요")
        page.fill("#lfPassage", "요한복음 3:16")
        page.locator("#lfClass").select_option(classes[0]["id"])
        page.fill("#lfPoints", "하나님이 세상을 사랑하셔서 아들을 보내셨어요\n우리가 그 사랑을 받았어요")
        page.fill("#lfQuestions", "오늘 내가 감사한 한 가지는 무엇인가요?")
        page.fill("#lfMaterials", "하트 스티커")
        page.fill("#lfMemo", "반별 기도로 마무리")
        page.click('[data-act="lesson-save"]'); page.wait_for_timeout(150)
        lessons2 = page.evaluate("JSON.parse(localStorage.getItem('ng.lessons'))")
        check(len(lessons2) == 4, "공과 저장 → 4건")
        newl = [l for l in lessons2 if l["title"] == "하나님은 우리를 사랑해요"][0]
        check(newl["passage"] == "요한복음 3:16" and "하나님이 세상을 사랑하셔서" in newl["points"] and newl["classId"] == classes[0]["id"], "공과 필드 저장 확인")
        check(page.locator("#lessonForm").count() == 0, "저장 후 폼 닫힘")
        # 수정
        card = page.locator('#view .item').filter(has_text="하나님은 우리를 사랑해요")
        card.locator('[data-act="lesson-edit"]').click(); page.wait_for_timeout(120)
        check(page.input_value("#lfTitle") == "하나님은 우리를 사랑해요" and page.locator("#lfClass").input_value() == classes[0]["id"], "공과 수정 폼 프리필")
        page.fill("#lfTitle", "하나님은 우리를 사랑해요 (수정)")
        page.click('[data-act="lesson-save"]'); page.wait_for_timeout(150)
        check("(수정)" in view_text(page) and len(page.evaluate("JSON.parse(localStorage.getItem('ng.lessons'))")) == 4, "공과 수정 저장")
        # 공유
        page.evaluate("window.__share=[]")
        card = page.locator('#view .item').filter(has_text="(수정)")
        card.locator('[data-act="lesson-share"]').click(); page.wait_for_timeout(100)
        shares = page.evaluate("window.__share")
        check(len(shares) == 1 and "[공과] 하나님은 우리를 사랑해요 (수정)" in shares[0]["text"] and "본문: 요한복음 3:16" in shares[0]["text"] and "핵심 포인트" in shares[0]["text"] and "준비물: 하트 스티커" in shares[0]["text"], "공과 공유 텍스트")
        # 삭제 취소 → 삭제
        card.locator('[data-act="lesson-del"]').click(); page.wait_for_timeout(80)
        check("공과 메모를 지울까요?" in page.locator("#sheet").inner_text(), "공과 삭제 확인 시트")
        page.click('#sheet [data-act="sheet-close"]'); page.wait_for_timeout(60)
        check(len(page.evaluate("JSON.parse(localStorage.getItem('ng.lessons'))")) == 4, "삭제 취소 → 그대로 4건")
        card.locator('[data-act="lesson-del"]').click(); page.wait_for_timeout(80)
        page.click('#sheet [data-act="confirm-ok"]'); page.wait_for_timeout(120)
        check(len(page.evaluate("JSON.parse(localStorage.getItem('ng.lessons'))")) == 3, "공과 삭제 → 3건")

        # ── 4) 기도 ──────────────────────────────────────────
        tab(page, "prayers")
        vt = view_text(page)
        check("이서연" in vt and "친구와 사이좋게 지내게 해 주세요." in vt, "기도 탭: 기도 중 목록")
        check("박서아" not in vt, "기도 중 필터에서 응답된 기도 숨김")
        shot(page, "phone-10-prayers-light")
        # 학생 선택 추가
        page.click('[data-act="prayer-new"]'); page.wait_for_timeout(120)
        check(page.locator("#prayerForm").count() == 1, "기도제목 추가 폼")
        page.locator("#pfStudent").select_option(students[5]["id"])  # 박지호 (초등부)
        page.fill("#pfText", "수학 시험을 잘 치르게 해 주세요.")
        shot(page, "phone-11-prayer-form-light")
        page.click('[data-act="prayer-save"]'); page.wait_for_timeout(150)
        pr = page.evaluate("JSON.parse(localStorage.getItem('ng.prayers'))")
        check(len(pr) == 4, "기도제목 추가 → 4건")
        newp = [x for x in pr if x["text"].startswith("수학 시험")][0]
        check(newp["studentName"] == "박지호" and newp["classId"] == classes[1]["id"] and newp["answered"] is False, "학생 선택 → 이름·반 자동 연결")
        # 직접 입력
        page.click('[data-act="prayer-new"]'); page.wait_for_timeout(120)
        page.fill("#pfName", "새친구")
        page.fill("#pfText", "교회에 처음 온 친구가 편안하게 느끼게 해 주세요.")
        page.click('[data-act="prayer-save"]'); page.wait_for_timeout(150)
        pr = page.evaluate("JSON.parse(localStorage.getItem('ng.prayers'))")
        check(len(pr) == 5 and [x for x in pr if x["studentName"] == "새친구"], "직접 입력 기도제목 추가")
        # 응답 표시
        cardp = page.locator('.prayer').filter(has_text="수학 시험")
        cardp.locator('[data-act="prayer-toggle"]').click(); page.wait_for_timeout(120)
        pr = page.evaluate("JSON.parse(localStorage.getItem('ng.prayers'))")
        np2 = [x for x in pr if x["text"].startswith("수학 시험")][0]
        check(np2["answered"] is True and np2["answeredAt"] == "2026-12-24", "응답 표시 → answered + 응답일 오늘")
        check(page.locator('.prayer').filter(has_text="수학 시험").count() == 0, "응답한 기도는 '기도 중' 목록에서 빠짐")
        # 응답 메모
        page.locator('[data-act="prayer-filter"]').filter(has_text="응답").click(); page.wait_for_timeout(100)
        shot(page, "phone-12-prayers-answered-light")
        note = page.locator('[data-prayer-note]').first
        note.fill("시험 잘 봤다고 감사해요"); note.dispatch_event("change"); page.wait_for_timeout(100)
        pr = page.evaluate("JSON.parse(localStorage.getItem('ng.prayers'))")
        check([x for x in pr if x["text"].startswith("수학 시험")][0]["answeredNote"] == "시험 잘 봤다고 감사해요", "응답 메모 저장")
        # 응답 취소
        page.locator('.prayer').filter(has_text="수학 시험").locator('[data-act="prayer-toggle"]').click(); page.wait_for_timeout(120)
        pr = page.evaluate("JSON.parse(localStorage.getItem('ng.prayers'))")
        check([x for x in pr if x["text"].startswith("수학 시험")][0]["answered"] is False, "응답 취소")
        # 전체 필터
        page.locator('[data-act="prayer-filter"]').filter(has_text="전체").click(); page.wait_for_timeout(100)
        check(page.locator('.prayer').count() == 5, "전체 필터 → 5건")
        # 수정
        page.locator('.prayer').filter(has_text="새친구").locator('[data-act="prayer-edit"]').click(); page.wait_for_timeout(120)
        check(page.input_value("#pfName") == "새친구", "기도제목 수정 프리필")
        page.fill("#pfText", "교회에 처음 온 친구가 편안하게 느끼게 해 주세요. (수정)")
        page.click('[data-act="prayer-save"]'); page.wait_for_timeout(150)
        check("(수정)" in view_text(page), "기도제목 수정 저장")
        # 공유
        page.evaluate("window.__share=[]")
        page.locator('[data-act="prayer-share"]').first.click(); page.wait_for_timeout(100)
        shares = page.evaluate("window.__share")
        check(len(shares) == 1 and "[우리 반 기도제목]" in shares[0]["text"] and "기도하고 있어요" in shares[0]["text"] and "응답 감사" in shares[0]["text"], "기도제목 공유 텍스트")
        # 삭제
        page.locator('.prayer').filter(has_text="새친구").locator('[data-act="prayer-del"]').click(); page.wait_for_timeout(80)
        page.click('#sheet [data-act="confirm-ok"]'); page.wait_for_timeout(120)
        check(len(page.evaluate("JSON.parse(localStorage.getItem('ng.prayers'))")) == 4, "기도제목 삭제 → 4건")
        page.locator('[data-act="prayer-filter"]').filter(has_text="기도 중").click(); page.wait_for_timeout(80)

        # ── 5) 행사 ──────────────────────────────────────────
        tab(page, "events")
        vt = view_text(page)
        check("겨울 성경학교" in vt and "준비 체크 2/8" in vt, "행사 목록: 겨울 성경학교 2/8")
        shot(page, "phone-13-events-light")
        page.locator('[data-act="event-open"]').first.click(); page.wait_for_timeout(120)
        vt = view_text(page)
        check("준비물" in vt and "역할" in vt and "진행" in vt and "이름표 · 목걸이" in vt, "행사 체크리스트 상세")
        shot(page, "phone-14-event-detail-light")
        # 항목 체크
        page.locator('.ck-item').filter(has_text="이름표 · 목걸이").locator('[data-act="ev-item-toggle"]').click(); page.wait_for_timeout(120)
        check("3/8" in view_text(page) or "3/9" in view_text(page), "체크 → 진행률 증가")
        # 항목 추가
        page.locator("#evCat").select_option("역할")
        page.fill("#evAssignee", "박지호")
        page.fill("#evText", "대표 기도")
        page.click('[data-act="ev-item-add"]'); page.wait_for_timeout(120)
        ev = page.evaluate("JSON.parse(localStorage.getItem('ng.events'))")[0]
        newitem = [i for i in ev["checklist"] if i["text"] == "대표 기도"]
        check(len(newitem) == 1 and newitem[0]["cat"] == "역할" and newitem[0]["assignee"] == "박지호" and newitem[0]["done"] is False, "체크리스트 항목 추가 (구분·담당)")
        check("3/9" in view_text(page), "추가 후 3/9")
        # 항목 삭제
        page.locator('.ck-item').filter(has_text="대표 기도").locator('[data-act="ev-item-del"]').click(); page.wait_for_timeout(120)
        check("3/8" in view_text(page), "항목 삭제 → 3/8")
        # 공유
        page.evaluate("window.__share=[]")
        page.locator('[data-act="event-share"]').first.click(); page.wait_for_timeout(100)
        shares = page.evaluate("window.__share")
        check(len(shares) == 1 and "[행사] 겨울 성경학교" in shares[0]["text"] and "진행 3/8 (38%)" in shares[0]["text"] and "☑ 성경학교 교재" in shares[0]["text"], "행사 체크리스트 공유")
        # 수정: 종료일 < 시작일 차단
        page.locator('[data-act="event-edit"]').first.click(); page.wait_for_timeout(120)
        page.fill("#efEnd", "2026-12-01")
        page.click('[data-act="event-save"]'); page.wait_for_timeout(80)
        check("종료일은" in toast_text(page), "종료일 < 시작일 차단")
        page.fill("#efPlace", "본당 3층 체육관")
        page.fill("#efEnd", "2027-01-17")
        page.click('[data-act="event-save"]'); page.wait_for_timeout(150)
        ev = page.evaluate("JSON.parse(localStorage.getItem('ng.events'))")[0]
        check(ev["place"] == "본당 3층 체육관" and ev["endDate"] == "2027-01-17" and len(ev["checklist"]) == 8, "행사 수정 저장 (체크리스트 유지)")
        # 새 행사 추가 (빈 체크리스트) → 삭제
        page.locator('[data-act="event-back"]').first.click(); page.wait_for_timeout(100)
        page.click('[data-act="event-new"]'); page.wait_for_timeout(120)
        page.fill("#efTitle", "여름 수련회")
        page.fill("#efDate", "2027-07-24")
        page.click('[data-act="event-save"]'); page.wait_for_timeout(150)
        evs = page.evaluate("JSON.parse(localStorage.getItem('ng.events'))")
        check(len(evs) == 2 and "여름 수련회" in view_text(page), "새 행사 추가 → 상세 열림")
        check("아직 체크리스트가 비어 있어요" in view_text(page), "새 행사 빈 체크리스트 안내")
        page.locator('[data-act="event-del"]').count()
        page.locator('[data-act="event-edit"]').first.click(); page.wait_for_timeout(100)
        page.click('[data-act="event-cancel"]'); page.wait_for_timeout(80)
        tab(page, "events")
        page.locator('[data-act="event-back"]').first.click() if page.locator('[data-act="event-back"]').count() else None
        page.wait_for_timeout(100)
        page.locator('#view .item').filter(has_text="여름 수련회").locator('[data-act="event-del"]').click(); page.wait_for_timeout(80)
        page.click('#sheet [data-act="confirm-ok"]'); page.wait_for_timeout(120)
        check(len(page.evaluate("JSON.parse(localStorage.getItem('ng.events'))")) == 1, "행사 삭제 → 1건")

        # ── 6) 설정 · 테마 · 백업 ─────────────────────────────
        tab(page, "settings")
        vt = view_text(page)
        check("테마" in vt and "백업 · 복원" in vt and "지금 저장된 기록" in vt and "개인정보처리방침" in vt, "설정 탭 구성")
        shot(page, "phone-15-settings-light")
        page.locator('[data-act="set-theme"][data-v="dark"]').click(); page.wait_for_timeout(120)
        check(page.get_attribute("html", "data-theme") == "dark", "다크 테마 적용")
        page.reload(wait_until="load"); page.wait_for_timeout(250)
        check(page.get_attribute("html", "data-theme") == "dark", "다크 테마 새로고침 유지")
        tab(page, "settings")
        page.locator('[data-act="set-theme"][data-v="light"]').click(); page.wait_for_timeout(100)
        check(page.get_attribute("html", "data-theme") == "light", "라이트 테마 적용")
        # export (web download)
        with page.expect_download(timeout=5000) as dl:
            page.click('[data-act="export-json"]')
        download = dl.value
        fname = download.suggested_filename
        tmp = os.path.join(tempfile.gettempdir(), fname)
        download.save_as(tmp)
        bk = json.load(open(tmp, encoding="utf-8"))
        check(fname.startswith("nextgen-diary-backup-20261224") and bk["app"] == "nextgen-diary" and len(bk["data"]["students"]) == 11, "JSON 내보내기 → 파일명·앱 식별·내용")
        check("내려받았어요" in toast_text(page), "내보내기 안내 토스트")
        # other app backup rejected
        other = os.path.join(tempfile.gettempdir(), "other-backup.json")
        json.dump({"app": "pastor-ministry", "version": 1, "data": {}}, open(other, "w", encoding="utf-8"))
        page.set_input_files("#importFile", other); page.wait_for_timeout(150)
        check("다른 앱" in toast_text(page), "다른 앱 백업 거부")
        # corrupted json
        bad = os.path.join(tempfile.gettempdir(), "bad.json")
        open(bad, "w").write("{not json")
        page.set_input_files("#importFile", bad); page.wait_for_timeout(150)
        check("읽을 수 없어요" in toast_text(page), "깨진 JSON 거부")
        # modify data then restore backup
        page.evaluate("localStorage.removeItem('ng.prayers')")
        page.reload(wait_until="load"); page.wait_for_timeout(200)
        tab(page, "settings")
        page.set_input_files("#importFile", tmp); page.wait_for_timeout(150)
        check("백업을 불러올까요?" in page.locator("#sheet").inner_text() and "학생 11명" in page.locator("#sheet").inner_text(), "불러오기 확인 시트 요약")
        page.click('#sheet [data-act="confirm-ok"]'); page.wait_for_timeout(200)
        pr = page.evaluate("JSON.parse(localStorage.getItem('ng.prayers'))")
        check(len(pr) == 4, "백업 불러오기 → 기도제목 복원 (4건)")
        # 잘못된 구조 백업 → 원래 기록 유지
        # 항목이 빠진 백업은 통째로 거부 (기존 기록 보존)
        broken = os.path.join(tempfile.gettempdir(), "broken.json")
        json.dump({"app": "nextgen-diary", "version": 1, "data": {"classes": [{"id": "x", "name": "테스트"}], "students": "nope", "attendance": {"2026-99-99": {}}}}, open(broken, "w", encoding="utf-8"))
        page.set_input_files("#importFile", broken); page.wait_for_timeout(150)
        page.click('#sheet [data-act="confirm-ok"]'); page.wait_for_timeout(200)
        check("빠져 있거나" in toast_text(page) and len(page.evaluate("JSON.parse(localStorage.getItem('ng.classes'))")) == 3, "항목이 빠진 백업 거부 → 기존 3개 반 유지")
        # 모든 항목은 있지만 내용이 어질러진 백업 → 나쁜 항목만 버리고 정규화 저장 (proto id 교체 포함)
        messy = os.path.join(tempfile.gettempdir(), "messy.json")
        json.dump({"app": "nextgen-diary", "version": 1, "data": {
            "classes": [{"id": "okc1", "name": "  새반  ", "dept": "초등부"}, {"id": "__proto__", "name": "프로토"}],
            "students": [{"id": "__proto__", "classId": "okc1", "name": "홍길동"}, {"id": "s2", "classId": "없는반", "name": "고아"}],
            "attendance": {"2026-12-24": {"okc1": {"x": {"s": "bogus"}}}, "2026-99-99": {}},
            "lessons": [{"id": "l1", "date": "2026-13-01", "title": " 날짜이상 "}],
            "prayers": [{"id": "p1", "studentName": "홍길동", "text": "기도"}],
            "events": [{"id": "e1", "title": "행사", "date": "2026-12-31", "endDate": "2026-12-01", "checklist": [{"text": "항목", "cat": "이상"}]}],
            "settings": {"theme": "neon"}
        }}, open(messy, "w", encoding="utf-8"), ensure_ascii=False)
        page.set_input_files("#importFile", messy); page.wait_for_timeout(150)
        check("지금 이 기기:" in page.locator("#sheet").inner_text() and "불러올 파일:" in page.locator("#sheet").inner_text(), "불러오기 확인 시트에 현재·불러올 건수 비교 표시")
        page.click('#sheet [data-act="confirm-ok"]'); page.wait_for_timeout(200)
        mm = page.evaluate("""(function(){var c=JSON.parse(localStorage.getItem('ng.classes'));var s=JSON.parse(localStorage.getItem('ng.students'));var a=JSON.parse(localStorage.getItem('ng.attendance'));var l=JSON.parse(localStorage.getItem('ng.lessons'));var e=JSON.parse(localStorage.getItem('ng.events'));var st=JSON.parse(localStorage.getItem('ng.settings'));return {c:c,s:s,a:a,l:l,e:e,st:st};})()""")
        check(len(mm["c"]) == 2 and all(x["id"] != "__proto__" and len(x["id"]) <= 48 for x in mm["c"]) and mm["c"][0]["name"] == "새반", "어질러진 백업: 반 정규화 + __proto__ id 교체")
        check(len(mm["s"]) == 1 and mm["s"][0]["name"] == "홍길동" and mm["s"][0]["id"] != "__proto__", "어질러진 백업: 고아 학생(classId 없음) 제거 · 학생 id 교체")
        check(mm["l"][0]["date"] == "2026-12-24" and mm["e"][0]["endDate"] == "" and mm["e"][0]["checklist"][0]["cat"] == "준비물" and mm["st"].get("theme") == "auto", "어질러진 백업: 날짜·종료일·구분·테마 정규화")
        check("2026-99-99" not in mm["a"], "어질러진 백업: 잘못된 날짜 키 제거")
        # restore full backup again
        page.set_input_files("#importFile", tmp); page.wait_for_timeout(150)
        page.click('#sheet [data-act="confirm-ok"]'); page.wait_for_timeout(200)
        check(len(page.evaluate("JSON.parse(localStorage.getItem('ng.classes'))")) == 3, "원래 백업 다시 불러오기 → 3개 반")
        # theme change via header button cycles
        page.evaluate("window.__toast=0")
        page.click('#themeBtn'); page.wait_for_timeout(80)
        check(page.get_attribute("html", "data-theme") in ("light", "dark", "auto"), "헤더 테마 버튼 동작")
        page.locator('[data-act="set-theme"][data-v="light"]').click(); page.wait_for_timeout(80)
        # reset 2 steps
        page.click('[data-act="reset-all"]'); page.wait_for_timeout(100)
        check("모든 기록을 지울까요?" in page.locator("#sheet").inner_text(), "초기화 1단계 확인")
        page.click('#sheet [data-act="confirm-ok"]'); page.wait_for_timeout(100)
        check("정말로 지울까요?" in page.locator("#sheet").inner_text(), "초기화 2단계 확인")
        page.click('#sheet [data-act="sheet-close"]'); page.wait_for_timeout(80)
        check(len(page.evaluate("JSON.parse(localStorage.getItem('ng.classes'))")) == 3, "초기화 취소 → 유지")
        # summary share
        page.evaluate("window.__share=[]")
        page.locator('[data-act="share-all"]').click(); page.wait_for_timeout(120)
        shares = page.evaluate("window.__share")
        check(len(shares) == 1 and "다음세대 다이어리 기록 요약" in shares[0]["text"] and "■ 반 · 학생" in shares[0]["text"], "전체 기록 요약 공유")
        # privacy link
        check(page.locator('a[href="privacy.html"]').count() == 1, "개인정보처리방침 링크")

        # ── 7) 다크 스크린샷 & 네이티브 브릿지 모킹 ───────────
        page.locator('[data-act="set-theme"][data-v="dark"]').click(); page.wait_for_timeout(120)
        tab(page, "today"); shot(page, "phone-16-today-dark")
        tab(page, "attendance"); shot(page, "phone-17-attendance-dark")
        tab(page, "lessons"); shot(page, "phone-18-lessons-dark")
        tab(page, "prayers"); shot(page, "phone-19-prayers-dark")
        tab(page, "events")
        page.locator('[data-act="event-open"]').first.click(); page.wait_for_timeout(120)
        shot(page, "phone-20-event-detail-dark")
        tab(page, "settings"); shot(page, "phone-21-settings-dark")
        page.locator('[data-act="set-theme"][data-v="light"]').click(); page.wait_for_timeout(100)

        # Capacitor native mock
        page.evaluate("""
          window.__native = { share: [], backup: [] };
          window.Capacitor = { isNativePlatform: function(){ return true; }, Plugins: { NextgenBridge: {
            shareText: function(o){ window.__native.share.push(o); return Promise.resolve({ shared: true }); },
            saveBackup: function(o){ window.__native.backup.push(o); return Promise.resolve({ saved: true, path: 'Download/' + o.filename }); }
          } } };
        """)
        tab(page, "attendance")
        page.locator('[data-act="att-class"]').filter(has_text="초등부").click(); page.wait_for_timeout(80)
        page.click('[data-act="share-att"]'); page.wait_for_timeout(120)
        nat = page.evaluate("window.__native")
        check(len(nat["share"]) == 1 and "[초등부 출석]" in nat["share"][0]["text"], "네이티브 NextgenBridge.shareText 호출")
        tab(page, "settings")
        page.click('[data-act="export-json"]'); page.wait_for_timeout(120)
        nat = page.evaluate("window.__native")
        check(len(nat["backup"]) == 1 and nat["backup"][0]["filename"].startswith("nextgen-diary-backup-") and '"app": "nextgen-diary"' in nat["backup"][0]["content"], "네이티브 NextgenBridge.saveBackup 호출")
        check("다운로드 폴더에 저장했어요" in toast_text(page), "네이티브 저장 토스트")
        page.evaluate("delete window.Capacitor")

        # 클립보드 폴백 · 선택 시트
        page.evaluate("""
          Object.defineProperty(navigator, 'share', { configurable: true, value: undefined });
          Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: function(){ return Promise.reject(new Error('no')); } } });
          document.execCommand = function(){ return false; };
        """)
        tab(page, "prayers")
        page.locator('[data-act="prayer-share"]').first.click(); page.wait_for_timeout(150)
        check("공유할 내용" in page.locator("#sheet").inner_text(), "복사·공유 불가 시 선택 시트 표시")
        page.click('#sheet [data-act="confirm-ok"]'); page.wait_for_timeout(100)
        check(page.locator("#sheetBack").is_hidden(), "선택 시트의 닫기(confirm-ok) 버튼으로 시트가 닫힘")
        # 결석 메모 복사 실패 시 선택 시트로 내용 보여 주기
        tab(page, "attendance")
        page.locator('[data-act="att-class"]').filter(has_text="초등부").click(); page.wait_for_timeout(80)
        r3 = page.locator('.stu-row').filter(has_text="김민준")
        r3.locator('[data-s="present"]').click(); page.wait_for_timeout(80)
        r3.locator('[data-s="absent"]').click(); page.wait_for_timeout(100)
        page.locator('[data-act="copy-att-note"]').click(); page.wait_for_timeout(150)
        check("김민준" in page.locator("#sheet").inner_text() and not page.locator("#sheetBack").is_hidden(), "결석 메모 복사 불가 시 선택 시트로 텍스트 표시")
        page.click('#sheet [data-act="confirm-ok"]'); page.wait_for_timeout(100)
        check(page.locator("#sheetBack").is_hidden(), "선택 시트 닫힘 확인")
        tab(page, "prayers")
        page.evaluate("""
          Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: function(t){ window.__clip.push(t); return Promise.resolve(); } } });
        """)
        page.evaluate("window.__clip=[]")
        page.locator('[data-act="prayer-share"]').first.click(); page.wait_for_timeout(120)
        check(len(page.evaluate("window.__clip")) == 1 and "복사했어요" in toast_text(page), "클립보드 폴백 복사")

        # ── 8) 반응형·오버플로·터치 크기 ─────────────────────
        for w in (390, 360):
            page.set_viewport_size({"width": w, "height": 820})
            page.wait_for_timeout(120)
            for t in ["today", "attendance", "lessons", "prayers", "events", "settings"]:
                tab(page, t)
                ov = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
                check(ov <= 0, "%dpx %s 가로 오버플로 0 (%d)" % (w, t, ov))
            # 폼 열림 상태
            tab(page, "lessons"); page.click('[data-act="lesson-new"]'); page.wait_for_timeout(100)
            ov = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            check(ov <= 0, "%dpx 공과 폼 오버플로 0 (%d)" % (w, ov))
            page.click('[data-act="lesson-cancel"]'); page.wait_for_timeout(80)
            tab(page, "events"); page.locator('[data-act="event-open"]').first.click(); page.wait_for_timeout(100)
            ov = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            check(ov <= 0, "%dpx 행사 상세 오버플로 0 (%d)" % (w, ov))
            page.locator('[data-act="event-back"]').first.click(); page.wait_for_timeout(80)
        page.set_viewport_size({"width": 390, "height": 844})
        # 다크에서도 오버플로 0
        page.locator('[data-act="tab"][data-tab="settings"]').first.click(); page.wait_for_timeout(80)
        page.locator('[data-act="set-theme"][data-v="dark"]').click(); page.wait_for_timeout(100)
        for t in ["today", "attendance", "lessons", "prayers", "events", "settings"]:
            tab(page, t)
            ov = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            check(ov <= 0, "390px 다크 %s 가로 오버플로 0 (%d)" % (t, ov))
        page.locator('[data-act="set-theme"][data-v="light"]').click(); page.wait_for_timeout(80)

        # 터치 크기
        tab(page, "attendance")
        sizes = page.evaluate("""Array.from(document.querySelectorAll('.att-btn,.btn,.tab,.icon-btn,.chip-btn,.ck-box,.ck-del')).map(function(e){var r=e.getBoundingClientRect(); return [e.className, Math.round(r.width), Math.round(r.height)];})""")
        small = [s for s in sizes if s[2] < 38]
        check(len(small) == 0, "주요 버튼 높이 38px 이상 (작은 것 %s)" % (small[:3] if small else "0"))
        att_sizes = [s for s in sizes if "att-btn" in s[0]]
        check(all(s[2] >= 44 for s in att_sizes), "출석 버튼 높이 44px 이상")
        tab_sizes = page.evaluate("""Array.from(document.querySelectorAll('.tab')).map(function(e){var r=e.getBoundingClientRect(); return Math.round(r.height);})""")
        check(all(h >= 44 for h in tab_sizes), "하단 탭 높이 44px 이상 (%s)" % tab_sizes)

        # 콘솔·외부 요청
        check(len(console_errors) == 0, "콘솔 에러 0 (%s)" % (console_errors[:2] if console_errors else ""))
        check(len(page_errors) == 0, "페이지 에러 0 (%s)" % (page_errors[:2] if page_errors else ""))
        check(len(ext_requests) == 0, "외부 오리진 요청 0 (%s)" % (ext_requests[:2] if ext_requests else ""))

        # 스크린샷 확인
        files = sorted(f for f in os.listdir(SHOTS) if f.startswith("phone-") and f.endswith(".png"))
        bad = [f for f in files if Image.open(os.path.join(SHOTS, f)).size != (780, 1688)]
        check(len(files) == 21 and not bad, "스크린샷 %d장 780×1688 (390×844 @2x) %s" % (len(files), bad[:2]))
        browser.close()
    srv.shutdown()

    fails = [m for ok, m in RESULTS if not ok]
    print("\n=== SUMMARY: %d PASS / %d FAIL ===" % (len(RESULTS) - len(fails), len(fails)))
    if fails:
        for m in fails:
            print("FAIL:", m)
        sys.exit(1)


if __name__ == "__main__":
    main()
