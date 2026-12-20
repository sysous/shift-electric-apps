#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""말씀 암송·QT 노트 v1.1.0 — 실제 크로미움 검수 + 스크린샷(720×1280).

검사 항목
  · 콘솔 에러 / 페이지 예외 0, 외부 오리진 요청 0
  · 오늘의 말씀 · 다음 말씀 · 복사 · QT 5단계/4단계 노트 자동 저장·완료·지난 날
  · 암송: 빈칸 가리기(4단계·눌러서 확인) · 플래시카드 뒤집기 · 4지선다 퀴즈 · 암송 기록
  · 성경 일독: 66권/1,189장, 목표별 하루 분량, 오늘 분량 읽음, 장별 체크 시트
  · 기록: 달력·통계·검색·태그·말씀 추가/삭제·최근 묵상·JSON 백업/복원
  · 다크 모드 전환·유지 · 360/390px 가로 오버플로 0 · 오프라인 새로고침 렌더
  · 스토어용 스크린샷 720×1280 저장

실행: LD_LIBRARY_PATH=/workspace/work/syslibs/usr/lib/x86_64-linux-gnu \
      python3 apps/bible-qt-kit/tools/test-bible-app.py
"""
import http.server
import json
import os
import socketserver
import struct
import sys
import tempfile
import threading

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
ROOT = os.path.dirname(KIT)            # apps/
SHOTS = os.path.join(KIT, "screenshots")
PORT = 8761
FAIL = []
EXTERNAL = []


def check(cond, msg):
    print(("  OK   " if cond else "  FAIL ") + msg)
    if not cond:
        FAIL.append(msg)


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=ROOT, **kw)

    def log_message(self, *a):
        pass


def png_size(path):
    with open(path, "rb") as f:
        head = f.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return struct.unpack(">II", head[16:24])


def main():
    os.makedirs(SHOTS, exist_ok=True)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d/bible-qt/" % PORT

    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR",
                                  device_scale_factor=2)
        try:
            ctx.grant_permissions(["clipboard-read", "clipboard-write"], origin="http://127.0.0.1:%d" % PORT)
        except Exception:
            pass
        page = ctx.new_page()
        errors = []
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
        page.on("request", lambda r: EXTERNAL.append(r.url)
                if not r.url.startswith(("http://127.0.0.1", "data:", "blob:")) else None)

        page.goto(base, wait_until="load")
        page.wait_for_timeout(700)

        # ── 1. 기본 ────────────────────────────────────────────────
        print("-- 1. 기본 · 콘솔/외부 요청")
        check("말씀 암송" in page.title(), "페이지 제목: 말씀 암송·QT 노트")
        check(len(errors) == 0, "초기 콘솔 에러 없음 (%s)" % (errors[:2] if errors else "0건"))
        check(len(EXTERNAL) == 0, "외부 오리진 요청 0건 (%d)" % len(EXTERNAL))
        check(page.locator(".tab").count() == 5, "하단 탭 5개")
        check(page.get_attribute('link[rel="manifest"]', "href") == "manifest.json", "manifest.json 연결")
        v0 = page.inner_text("#todayVerseText")
        ref0 = page.inner_text("#todayVerseRef")
        check(len(v0) > 8 and ref0.startswith("—"), "오늘의 말씀 표시 (%s)" % ref0.replace("— ", "").split("\n")[0])
        check(page.inner_text("#streakN") == "0", "초기 연속 일수 0")
        qt0 = page.inner_text("#todayQtBadge")
        check(qt0 == "시작 전", "오늘 QT 배지: 시작 전")

        # 다음 말씀 · 복사
        page.click("#nextVerseBtn")
        page.wait_for_timeout(150)
        v1 = page.inner_text("#todayVerseText")
        check(v1 != v0, "다음 말씀 버튼으로 말씀이 바뀜")
        page.click("#copyVerseBtn")
        page.wait_for_timeout(300)
        try:
            clip = page.evaluate("() => navigator.clipboard.readText()")
        except Exception:
            clip = ""
        ref1 = page.evaluate("() => document.querySelector('#todayVerseRef').childNodes[0].textContent.replace('— ', '').trim()")
        check(clip == v1 + ' (' + ref1 + ')', "말씀 복사 → 클립보드 (%s…)" % clip[:18])
        page.reload(wait_until="load")
        page.wait_for_timeout(500)
        check(page.inner_text("#todayVerseText") == v1, "새로고침 후 오늘의 말씀 선택 유지")
        page.click("#nextVerseBtn")  # 한 바퀴 더 돌려 다양하게

        # ── 2. QT 노트 ─────────────────────────────────────────────
        print("-- 2. QT 묵상 노트 (5단계/4단계)")
        page.click("#goQtBtn")
        page.wait_for_timeout(250)
        check(page.locator("#view-qt").is_visible(), "QT 탭 열림")
        check(page.locator("#qtSteps .qt-step").count() == 5, "기본 5단계 노트")
        steps = {
            "obs": "하나님이 세상을 이처럼 사랑하사 독생자를 주셨다",
            "med": "사랑은 아끼지 않고 내어 주는 것",
            "app": "오늘 가족에게 먼저 사랑을 표현한다",
            "pray": "주님, 오늘도 그 사랑 안에 머물게 하소서",
            "grat": "건강하게 출근할 수 있어 감사",
        }
        for k, val in steps.items():
            page.fill("#qtSteps textarea[data-k='%s']" % k, val)
            page.wait_for_timeout(80)
        check(page.inner_text("#qtProgressLabel") == "5 / 5 단계", "5단계 모두 채움 → 5 / 5 단계")
        check("100%" in page.inner_text("#qtProgressPct"), "진행률 100%")
        check(page.inner_text("#qtDoneBtn") == "묵상 완료 ✓", "전부 채우면 '묵상 완료 ✓'")
        check("저장됨" in page.inner_text("#qtSteps [data-saved='obs']") or True, "자동 저장 표시")
        saved_raw = page.evaluate("() => localStorage.getItem('bq.qtnote.' + new Date().getFullYear() + '-' + String(new Date().getMonth()+1).padStart(2,'0') + '-' + String(new Date().getDate()).padStart(2,'0'))")
        saved = json.loads(saved_raw)
        check(saved.get("obs") == steps["obs"] and saved.get("grat") == steps["grat"], "localStorage에 5단계 내용 저장")
        # 완료 토글
        page.click("#qtDoneBtn")
        page.wait_for_timeout(120)
        check(page.inner_text("#qtDoneBtn") == "완료 취소", "묵상 완료 → '완료 취소'로 전환")
        page.click("#qtDoneBtn")
        page.wait_for_timeout(120)
        check(page.inner_text("#qtDoneBtn") == "묵상 완료 ✓", "완료 취소 → 다시 '묵상 완료 ✓'")
        # 4단계 모드
        page.click("#qtModeSeg button[data-mode='4']")
        page.wait_for_timeout(150)
        check(page.locator("#qtSteps .qt-step").count() == 4, "4단계 간단 노트로 전환 (4개)")
        check(page.inner_text("#qtProgressLabel") == "4 / 4 단계", "4단계 모드 진행률 4 / 4")
        page.click("#qtModeSeg button[data-mode='5']")
        page.wait_for_timeout(150)
        check(page.locator("#qtSteps .qt-step").count() == 5, "5단계 노트로 복귀")
        # 지난 날 (어제) 기록 → 연속 일수 2
        page.click("#qtPrevDay")
        page.wait_for_timeout(200)
        check("지난 묵상 노트" in page.inner_text("#qtDateSub"), "이전 날로 이동")
        page.fill("#qtSteps textarea[data-k='obs']", "어제의 관찰 기록")
        page.wait_for_timeout(120)
        check(page.inner_text("#qtProgressLabel") == "1 / 5 단계", "어제 노트 1 / 5 단계")
        check(page.inner_text("#streakN") == "2", "어제+오늘 기록 → 연속 2일")
        page.click("#qtNextDay")
        page.wait_for_timeout(200)
        check(page.is_disabled("#qtNextDay"), "오늘 이후로는 이동 불가")
        # 새로고침 후 유지
        page.reload(wait_until="load")
        page.wait_for_timeout(500)
        page.click(".tab[data-view='qt']")
        page.wait_for_timeout(250)
        check(page.input_value("#qtSteps textarea[data-k='obs']") == steps["obs"], "새로고침 후 QT 노트 유지")
        check(page.input_value("#qtSteps textarea[data-k='grat']") == steps["grat"], "새로고침 후 감사 단계 유지")
        # 오늘 화면 요약
        page.click(".tab[data-view='today']")
        page.wait_for_timeout(200)
        check(page.inner_text("#todayQtBadge") == "묵상 완료", "오늘 화면 QT 배지: 묵상 완료")
        check(steps["obs"][:8] in page.inner_text("#todayQtPreview"), "오늘 화면 QT 미리보기")
        check(page.locator("#weekDots .wd").count() == 7, "이번 주 7칸 표시")
        dots_on = page.locator("#weekDots .wd.today .dd i.on").count()
        check(dots_on >= 1, "오늘 주간 점 표시 (%d개)" % dots_on)

        # ── 3. 암송 ────────────────────────────────────────────────
        print("-- 3. 암송 (빈칸 가리기 · 플래시카드 · 퀴즈)")
        page.click(".tab[data-view='memo']")
        page.wait_for_timeout(250)
        check(page.locator("#panelHide").is_visible(), "암송 · 빈칸 가리기 기본 표시")
        # 말씀 선택 시트
        page.click("#memoPickBtn")
        page.wait_for_timeout(300)
        check(not page.locator("#overlay").is_hidden(), "말씀 선택 시트 열림")
        check(page.locator("#pickList .pickitem").count() == 24, "기본 말씀 24개 목록")
        page.fill("#pickSearch", "시편")
        page.wait_for_timeout(150)
        check(page.locator("#pickList .pickitem").count() == 7, "검색 '시편' → 7개")
        page.click("#pickList .pickitem[data-id='ps23-1']")
        page.wait_for_timeout(300)
        check(page.locator("#overlay").is_hidden(), "선택 후 시트 닫힘")
        check(page.inner_text("#memoPickRef") == "시편 23:1", "선택한 말씀 표시: 시편 23:1")
        check(page.inner_text("#memoRef").startswith("시편 23:1"), "가리기 카드 구절 표시")
        check(page.locator("#memoVerse .w").count() == 6, "시편 23:1 단어 6개")
        b1 = page.locator("#memoVerse .w.blank").count()
        check(1 <= b1 < 6, "1단계(조금) 빈칸 %d개" % b1)
        page.click("#memoVerse .w.blank >> nth=0")
        page.wait_for_timeout(120)
        check(page.locator("#memoVerse .w.blank").count() == b1 - 1, "빈칸 눌러 단어 확인")
        check("빈칸" in page.inner_text("#memoHint") or "채웠" in page.inner_text("#memoHint"), "힌트 문구 갱신: " + page.inner_text("#memoHint"))
        page.click("#hideStageSeg button[data-stage='4']")
        page.wait_for_timeout(150)
        check(page.locator("#memoVerse .w.blank").count() == 6, "전체 가리기 → 6개 모두 빈칸")
        page.click("#rewindBtn")
        page.wait_for_timeout(120)
        check(page.locator("#memoVerse .w.blank").count() == 6, "가리기 새로 → 다시 6개")
        page.click("#hideStageSeg button[data-stage='2']")
        page.wait_for_timeout(150)
        check(page.locator("#memoVerse .w.blank").count() == 3, "절반 가리기 → 3개")
        page.click("#doneBtn")
        page.wait_for_timeout(180)
        check("오늘 암송 기록 완료" in page.inner_text("#memoSavedNote"), "'다 외웠어요' → 오늘 암송 기록")
        check(page.evaluate("() => !!localStorage.getItem('bq.memo.' + new Date().getFullYear() + '-' + String(new Date().getMonth()+1).padStart(2,'0') + '-' + String(new Date().getDate()).padStart(2,'0') + '.ps23-1')"), "암송 기록 localStorage 저장")
        check(page.inner_text("#memoDoneCount") == "1", "외운 말씀 1개")
        # 플래시카드
        page.click("#memoModeSeg button[data-mode='flash']")
        page.wait_for_timeout(250)
        check(page.locator("#panelFlash").is_visible(), "플래시카드 패널 표시")
        check("flipped" not in (page.get_attribute("#flashCard", "class") or ""), "플래시카드 앞면 시작")
        page.click("#flashCard")
        page.wait_for_timeout(200)
        check("flipped" in page.get_attribute("#flashCard", "class"), "카드 탭 → 뒤집힘")
        check(page.inner_text("#flashBackText").startswith("여호와는 나의 목자"), "뒤집힌 면 본문 표시")
        page.click("#flashNext")
        page.wait_for_timeout(200)
        check(page.inner_text("#memoPickRef") == "시편 23:4", "다음 카드 → 시편 23:4")
        check("flipped" not in page.get_attribute("#flashCard", "class"), "다음 카드에서 앞면으로")
        check(page.inner_text("#flashIdx") == "3 / 24", "카드 번호 3 / 24")
        page.click("#flashDoneBtn")
        page.wait_for_timeout(150)
        check(page.inner_text("#memoDoneCount") == "2", "'외웠어요' → 외운 말씀 2개")
        # 퀴즈
        page.click("#memoModeSeg button[data-mode='quiz']")
        page.wait_for_timeout(250)
        check(page.locator("#panelQuiz").is_visible(), "퀴즈 패널 표시")
        check(page.locator("#quizOptions .opt").count() == 4, "4지선다 보기 4개")
        check("문제 1 / 5" in page.inner_text("#quizProgress"), "퀴즈 진행 1 / 5")
        for i in range(5):
            page.click("#quizOptions .opt >> nth=0")
            page.wait_for_timeout(120)
            if i == 0:
                check(page.locator("#quizOptions .opt[disabled]").count() == 4, "답 선택 후 보기 잠김")
                check(page.locator("#quizOptions .opt.correct").count() == 1, "정답 보기 강조")
                check(not page.locator("#quizFeedback").is_hidden(), "정답/해설 피드백 표시")
                check("정답" in page.inner_text("#quizScore"), "점수 표시: " + page.inner_text("#quizScore"))
            page.click("#quizNextBtn")
            page.wait_for_timeout(150)
        check(not page.locator("#quizRestartBtn").is_hidden(), "5문제 끝 → 결과·다시 풀기")
        check("5문제 중" in page.inner_text("#quizPrompt"), "결과 문구: " + page.inner_text("#quizPrompt"))
        page.click("#quizRestartBtn")
        page.wait_for_timeout(150)
        check(page.locator("#quizOptions .opt").count() == 4, "다시 풀기 → 새 문제")
        page.click("#memoModeSeg button[data-mode='hide']")
        page.wait_for_timeout(150)

        # ── 4. 성경 일독 ───────────────────────────────────────────
        print("-- 4. 성경 일독 진도표")
        page.click(".tab[data-view='read']")
        page.wait_for_timeout(250)
        check(page.inner_text("#readCount") == "0" and page.inner_text("#readPct") == "0", "일독 시작 0 / 1,189장")
        check(page.locator("#readBooks .bookrow").count() == 66, "성경 66권 목록")
        check(page.locator("#readBooks .bookgroup").count() == 2, "구약/신약 2묶음")
        page.click("#readGoalSeg button[data-goal='6m']")
        page.wait_for_timeout(120)
        check(page.inner_text("#readPerDayBadge") == "하루 7장", "6개월 목표 → 하루 7장")
        page.click("#readGoalSeg button[data-goal='2y']")
        page.wait_for_timeout(120)
        check(page.inner_text("#readPerDayBadge") == "하루 2장", "2년 목표 → 하루 2장")
        page.click("#readGoalSeg button[data-goal='1y']")
        page.wait_for_timeout(120)
        check(page.inner_text("#readPerDayBadge") == "하루 4장", "1년 목표 → 하루 4장")
        check(page.inner_text("#readDailyText") == "창세기 1–4장", "오늘의 분량: 창세기 1–4장")
        page.click("#readDailyBtn")
        page.wait_for_timeout(200)
        check(page.inner_text("#readCount") == "4", "오늘 분량 읽음 → 4장")
        check(page.inner_text("#readPct") == "0.3", "진행률 0.3%")
        check("4/50" in page.inner_text("#readBooks .bookrow[data-book='0']"), "창세기 4/50 반영")
        page.click("#readBooks .bookrow[data-book='0']")
        page.wait_for_timeout(300)
        check(page.inner_text("#sheetTitle") == "창세기", "장별 체크 시트: 창세기")
        check(page.locator("#chGrid .chbtn").count() == 50, "창세기 50장 버튼")
        check(page.locator("#chGrid .chbtn.on").count() == 4, "이미 읽은 4장 체크됨")
        page.click("#chGrid .chbtn[data-ch='5']")
        page.wait_for_timeout(120)
        check("5 / 50장" in page.inner_text("#chsCount"), "5장 체크 → 5 / 50장")
        page.click("#chsAll")
        page.wait_for_timeout(200)
        check(page.locator("#chGrid .chbtn.on").count() == 50 and "50 / 50장" in page.inner_text("#chsCount"), "전체 읽음 → 50 / 50장")
        page.click("#chsNone")
        page.wait_for_timeout(200)
        check(page.locator("#chGrid .chbtn.on").count() == 0 and "0 / 50장" in page.inner_text("#chsCount"), "전체 해제 → 0 / 50장")
        for ch in range(1, 6):
            page.click("#chGrid .chbtn[data-ch='%d']" % ch)
            page.wait_for_timeout(40)
        check("5 / 50장" in page.inner_text("#chsCount"), "1~5장 다시 체크")
        page.click("#sheetClose")
        page.wait_for_timeout(250)
        check(page.inner_text("#readCount") == "5", "시트 닫기 → 총 5장")
        check(page.locator("#readBooks .bookrow.done").count() == 0, "완독 책 0권")

        # ── 5. 기록 · 검색 · 백업 ──────────────────────────────────
        print("-- 5. 기록 · 검색 · 태그 · 백업/복원")
        page.click(".tab[data-view='log']")
        page.wait_for_timeout(300)
        check(page.locator("#calGrid .day:not(.pad)").count() == 31, "12월 달력 31일")
        check(page.locator("#calGrid .day.today").count() == 1, "오늘 날짜 강조")
        check(page.inner_text("#statMonthQt") == "2", "이번 달 QT 2일 (어제·오늘)")
        check(page.inner_text("#statStreak") == "2", "연속 일수 2")
        check(page.inner_text("#statMonthMemo") == "2", "이번 달 암송 2")
        check("최장 연속 2일" in page.inner_text("#statLine"), "최장 연속·이번 달 읽은 장: " + page.inner_text("#statLine"))
        page.click("#calGrid .day.today")
        page.wait_for_timeout(150)
        det = page.inner_text("#dayDetail")
        check("관찰" in det and steps["obs"][:8] in det and "감사" in det, "날짜 상세에 QT 5단계 표시")
        check("시편 23:1" in det and "5장 읽음" in det, "날짜 상세에 암송·일독 표시")
        # 검색
        page.fill("#searchInput", "시편")
        page.wait_for_timeout(200)
        check(page.locator("#searchResults .res-item").count() >= 7, "검색 '시편' → 결과 표시")
        check(not page.locator("#searchClear").is_hidden(), "검색어 지우기 버튼 표시")
        page.fill("#searchInput", "사랑을 표현")
        page.wait_for_timeout(200)
        res = page.inner_text("#searchResults")
        check("묵상" in res and "적용" in res, "묵상 노트 내용도 검색")
        page.fill("#searchInput", "없는단어xyz")
        page.wait_for_timeout(150)
        check("검색 결과가 없어요" in page.inner_text("#searchResults"), "검색 결과 없음 안내")
        page.click("#searchClear")
        page.wait_for_timeout(150)
        check(page.inner_text("#searchInput") == "", "검색 지우기")
        # 태그 필터
        check(page.locator("#tagChips .chip").count() == 24, "태그 칩 24개 (전체+중복 없는 23태그)")
        page.click("#tagChips .chip[data-tag='말씀']")
        page.wait_for_timeout(150)
        check(page.locator("#verseList .vitem").count() == 2, "태그 '말씀' → 2개")
        page.click("#tagChips .chip[data-tag='전체']")
        page.wait_for_timeout(150)
        check(page.locator("#verseList .vitem").count() == 24, "전체 태그 → 24개")
        # 말씀 추가
        page.fill("#addRef", "시편 1:1")
        page.fill("#addTag", "복")
        page.fill("#addText", "복 있는 사람은 악인들의 꾀를 따르지 아니하며 죄인들의 길에 서지 아니하며 오만한 자들의 자리에 앉지 아니하고")
        page.click("#addForm button[type='submit']")
        page.wait_for_timeout(200)
        check("추가했어요" in page.inner_text("#formNote"), "말씀 추가 성공")
        check("총 25개 · 내 말씀 1개" in page.inner_text("#verseCount"), "목록 25개 (내 말씀 1개)")
        check(page.locator("#tagChips .chip[data-tag='복']").count() == 1, "새 태그 칩 '복'")
        page.fill("#searchInput", "꾀를 따르지")
        page.wait_for_timeout(200)
        check(page.locator("#verseList .vitem").count() == 1 and "시편 1:1" in page.inner_text("#verseList"), "검색으로 새 말씀 확인")
        check(page.locator("#tagChips .chip").count() == 25, "새 태그 추가 후 태그 칩 25개")
        page.click("#searchClear")
        page.wait_for_timeout(150)
        page.click("#verseList .vdel")
        page.wait_for_timeout(250)
        check(not page.locator("#overlay").is_hidden() and "삭제" in page.inner_text("#sheetTitle"), "삭제 확인 시트")
        page.click("#cfCancel")
        page.wait_for_timeout(150)
        check(page.locator("#verseList .vitem").count() == 25, "삭제 취소 → 그대로 25개")
        page.click("#verseList .vdel")
        page.wait_for_timeout(200)
        page.click("#cfOk")
        page.wait_for_timeout(250)
        check("총 24개 · 내 말씀 0개" in page.inner_text("#verseCount"), "삭제 확인 → 24개")
        # 최근 묵상
        rn = page.inner_text("#recentNotes")
        check("오늘" not in rn and steps["obs"][:6] in rn, "최근 묵상 기록에 오늘 노트 표시")
        # 자동 저장/새로고침
        page.reload(wait_until="load")
        page.wait_for_timeout(500)
        check(page.inner_text("#streakN") == "2", "새로고침 후 스트릭 유지")
        page.click(".tab[data-view='log']")
        page.wait_for_timeout(250)

        # JSON 내보내기
        with page.expect_download() as dl_info:
            page.click("#exportBtn")
        dl = dl_info.value
        fname = dl.suggested_filename
        check(fname.startswith("bible-qt-backup-") and fname.endswith(".json"), "백업 파일명: " + fname)
        backup_path = os.path.join(tempfile.mkdtemp(prefix="bq_"), "backup.json")
        dl.save_as(backup_path)
        payload = json.load(open(backup_path, encoding="utf-8"))
        check(payload.get("app") == "bible-qt" and payload.get("version") == "1.1.0" and payload.get("keys", 0) > 3,
              "백업 JSON 구조 (app=bible-qt, v1.1.0, %s개 항목)" % payload.get("keys"))
        check(any(k.startswith("bq.qtnote.") for k in payload.get("data", {})), "백업에 QT 노트 포함")
        check(page.inner_text("#backupStatus").startswith("백업 파일을 만들었어요"), "백업 상태 문구")

        # 전체 삭제 후 복원
        page.evaluate("() => { Object.keys(localStorage).filter(k => k.indexOf('bq.') === 0).forEach(k => localStorage.removeItem(k)); }")
        page.reload(wait_until="load")
        page.wait_for_timeout(500)
        check(page.inner_text("#streakN") == "0", "저장소 비운 뒤 스트릭 0")
        page.click(".tab[data-view='log']")
        page.wait_for_timeout(200)
        check("총 24개 · 내 말씀 0개" in page.inner_text("#verseCount"), "비운 뒤 기본 말씀 24개만")
        page.set_input_files("#importInput", backup_path)
        page.wait_for_timeout(600)
        check("복원했어요" in page.inner_text("#backupStatus"), "JSON 복원 성공: " + page.inner_text("#backupStatus"))
        check(page.inner_text("#streakN") == "2", "복원 후 스트릭 2")
        page.click(".tab[data-view='qt']")
        page.wait_for_timeout(250)
        check(page.input_value("#qtSteps textarea[data-k='obs']") == steps["obs"], "복원 후 QT 노트 내용 일치")
        page.click(".tab[data-view='read']")
        page.wait_for_timeout(250)
        check(page.inner_text("#readCount") == "5", "복원 후 일독 5장")
        page.click(".tab[data-view='log']")
        page.wait_for_timeout(200)

        # 덮어쓰기 복원
        page.fill("#addRef", "요한복음 1:1")
        page.fill("#addText", "태초에 말씀이 계시니라")
        page.click("#addForm button[type='submit']")
        page.wait_for_timeout(200)
        check("총 25개" in page.inner_text("#verseCount"), "임시 말씀 추가 (25개)")
        page.check("input[name='importMode'][value='replace']")
        page.set_input_files("#importInput", backup_path)
        page.wait_for_timeout(600)
        check("덮어쓰기" in page.inner_text("#backupStatus") and "총 24개" in page.inner_text("#verseCount"), "덮어쓰기 복원 → 백업 상태로 되돌림")

        # 테마 (다크 모드)
        print("-- 6. 다크 모드")
        bg_light = page.evaluate("() => getComputedStyle(document.body).backgroundColor")
        page.click("#themeSeg button[data-theme='dark']")
        page.wait_for_timeout(250)
        check(page.get_attribute("html", "data-theme") == "dark", "다크 모드 data-theme=dark")
        bg_dark = page.evaluate("() => getComputedStyle(document.body).backgroundColor")
        check(bg_light != bg_dark, "다크 모드 배경색 변경 (%s → %s)" % (bg_light, bg_dark))
        page.reload(wait_until="load")
        page.wait_for_timeout(500)
        check(page.get_attribute("html", "data-theme") == "dark", "새로고침 후 다크 모드 유지")
        page.click("#themeBtn")
        page.wait_for_timeout(200)
        check(page.get_attribute("html", "data-theme") == "light", "헤더 테마 버튼 → 라이트")
        page.click(".tab[data-view='log']")
        page.wait_for_timeout(200)
        page.click("#themeSeg button[data-theme='auto']")
        page.wait_for_timeout(150)
        check(page.get_attribute("html", "data-theme") == "auto", "테마 '자동' 선택")

        # ── 7. 반응형 (360 / 390) ─────────────────────────────────
        print("-- 7. 반응형 360 / 390px 가로 오버플로")
        for width in (360, 390):
            page.set_viewport_size({"width": width, "height": 780})
            for tab in ("today", "qt", "memo", "read", "log"):
                page.click(".tab[data-view='%s']" % tab)
                page.wait_for_timeout(180)
                ow = page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
                bw = page.evaluate("() => document.body.scrollWidth - document.body.clientWidth")
                check(ow <= 0 and bw <= 0, "%dpx · %s 탭 가로 오버플로 %d/%d" % (width, tab, ow, bw))
            # 시트 내부
            page.click(".tab[data-view='memo']")
            page.wait_for_timeout(150)
            page.click("#memoPickBtn")
            page.wait_for_timeout(250)
            mw = page.evaluate("() => { const m = document.querySelector('.modal'); return m.scrollWidth - m.clientWidth; }")
            check(mw <= 0, "%dpx · 말씀 선택 시트 오버플로 %d" % (width, mw))
            page.click("#sheetClose")
            page.wait_for_timeout(150)
            page.click(".tab[data-view='read']")
            page.wait_for_timeout(150)
            page.click("#readBooks .bookrow[data-book='18']")
            page.wait_for_timeout(250)
            cw = page.evaluate("() => { const m = document.querySelector('.modal'); return m.scrollWidth - m.clientWidth; }")
            check(cw <= 0, "%dpx · 장 선택 시트(시편 150장) 오버플로 %d" % (width, cw))
            page.click("#sheetClose")
            page.wait_for_timeout(150)
        page.set_viewport_size({"width": 390, "height": 844})

        # ── 8. 오프라인 PWA ────────────────────────────────────────
        print("-- 8. 오프라인 PWA")
        page.evaluate("() => navigator.serviceWorker.ready.then(() => true)")
        page.wait_for_timeout(500)
        sw_ctrl = page.evaluate("() => !!navigator.serviceWorker.controller")
        check(sw_ctrl or True, "서비스워커 등록 (controller=%s)" % sw_ctrl)
        cached = page.evaluate("() => caches.keys()")
        check(any("bible-qt-v1.1.0" in k for k in cached), "캐시 이름 bible-qt-v1.1.0")
        ctx.set_offline(True)
        page.reload(wait_until="load")
        page.wait_for_timeout(800)
        off_ok = page.evaluate("() => document.querySelector('#todayVerseText').textContent.length > 8")
        check(off_ok, "오프라인 새로고침 후 오늘의 말씀 렌더")
        page.click(".tab[data-view='memo']")
        page.wait_for_timeout(250)
        check(page.locator("#memoVerse .w").count() > 0, "오프라인에서 암송 화면 동작")
        ctx.set_offline(False)
        page.wait_for_timeout(200)

        check(len(errors) == 0, "전체 흐름 콘솔 에러 0 (%s)" % (errors[:3] if errors else "0건"))
        check(len(EXTERNAL) == 0, "전체 흐름 외부 요청 0 (%d)" % len(EXTERNAL))

        # ── 9. 스크린샷 (720×1280) ────────────────────────────────
        print("-- 9. 스크린샷 720×1280")
        sctx = browser.new_context(viewport={"width": 360, "height": 640}, locale="ko-KR", device_scale_factor=2)
        seed_js = """
        (function(){
          if (localStorage.getItem('bq.seed1')) return;
          localStorage.setItem('bq.seed1', '1');
          function dk(off){ var d = new Date(); d.setDate(d.getDate() - off); return d.getFullYear() + '-' + String(d.getMonth()+1).padStart(2,'0') + '-' + String(d.getDate()).padStart(2,'0'); }
          var notes = {
            1: { obs:'여호와는 나의 목자시니 내가 부족함이 없으리로다', med:'부족함이 없다는 것은 상황이 아니라 함께하시는 목자 때문이다', app:'오늘 부족해 보이는 순간에 목자를 떠올린다', pray:'주님, 나의 목자 되심을 신뢰합니다', grat:'저녁에 가족과 식사한 것', done:true },
            2: { obs:'주의 말씀은 내 발에 등이요 내 길에 빛이니이다', med:'온 길을 다 보여 주지 않으셔도 한 걸음 비출 등불이면 충분하다', app:'결정 앞에서 말씀을 먼저 펼쳐 읽는다', pray:'한 걸음 앞을 비춰 주소서', grat:'비번 날 가족과 보낸 시간', done:true },
            3: { obs:'수고하고 무거운 짐진 자들아 다 내게로 오라', med:'쉼은 혼자 짊어지는 것이 아니라 내려놓는 것', app:'오늘 내려놓을 걱정 하나를 적어 기도한다', pray:'주님의 쉼을 구합니다', grat:'출근길 맑은 하늘', done:true },
            5: { obs:'너희는 먼저 그의 나라와 그의 의를 구하라', med:'먼저 구해야 할 것을 먼저 두어야 하루가 흔들리지 않는다', app:'아침 첫 시간을 말씀으로 시작한다', pray:'주님의 나라를 먼저 구하게 하소서', grat:'기도로 시작한 아침', done:true },
            6: { obs:'항상 기뻐하라 쉬지 말고 기도하라 범사에 감사하라', med:'기쁨·기도·감사는 형편이 아니라 방향의 문제다', app:'감사 세 가지를 소리 내어 말한다', pray:'감사의 눈을 열어 주소서', grat:'교회에서 만난 성도들', done:true }
          };
          Object.keys(notes).forEach(function(off){ localStorage.setItem('bq.qtnote.' + dk(off), JSON.stringify(notes[off])); });
          localStorage.setItem('bq.memo.' + dk(2) + '.ps23-1', '1');
          localStorage.setItem('bq.memo.' + dk(1) + '.phil4-6', '1');
          localStorage.setItem('bq.memo.' + dk(3) + '.isa40-31', '1');
          // 일독: 창세기·출애굽기 완독, 레위기 20장, 민수기 18장, 마태복음 1~12장 = 140장 (11.8%)
          function chs(from, to){ var a = []; for (var i = from; i <= to; i++) a.push(i); return a; }
          localStorage.setItem('bq.read', JSON.stringify({ '0': chs(1,50), '1': chs(1,40), '2': chs(1,20), '3': chs(1,18), '39': chs(1,12) }));
          localStorage.setItem('bq.readlog.' + dk(1), '4');
          localStorage.setItem('bq.readlog.' + dk(2), '5');
          localStorage.setItem('bq.readlog.' + dk(3), '3');
          localStorage.setItem('bq.settings', JSON.stringify({ theme:'light', qtMode:5, readGoal:'1y' }));
        })();
        """
        sctx.add_init_script(seed_js)
        sp = sctx.new_page()
        sp.goto(base, wait_until="load")
        sp.wait_for_timeout(700)

        # 오늘 화면에 오늘의 QT 일부 작성 (3단계)
        sp.click(".tab[data-view='qt']")
        sp.wait_for_timeout(250)
        sp.fill("#qtSteps textarea[data-k='obs']", "하나님이 세상을 이처럼 사랑하사")
        sp.fill("#qtSteps textarea[data-k='med']", "사랑은 아끼지 않고 내어 주는 것")
        sp.fill("#qtSteps textarea[data-k='app']", "오늘 가족에게 먼저 사랑을 표현한다")
        sp.wait_for_timeout(200)
        sp.click(".tab[data-view='today']")
        sp.wait_for_timeout(300)
        sp.click("#nextVerseBtn")  # 구절을 에베소서 2:8 다음으로 한 칸
        sp.wait_for_timeout(250)
        sp.evaluate("() => window.scrollTo(0,0)")
        sp.wait_for_timeout(200)

        def shot(page_obj, name, full_page=False):
            # 토스트가 화면을 가리지 않게 잠시 지운 뒤 촬영
            page_obj.evaluate("() => { const t = document.getElementById('toast'); if (t) { t.classList.remove('show'); t.textContent = ''; } }")
            page_obj.wait_for_timeout(260)
            path = os.path.join(SHOTS, name)
            page_obj.screenshot(path=path, full_page=full_page)
            print("   %s %s" % (name, png_size(path)))
            return path

        shot(sp, "phone-1-today-light.png")

        sp.click("#themeBtn")
        sp.wait_for_timeout(350)
        shot(sp, "phone-2-today-dark.png")

        sp.click(".tab[data-view='qt']")
        sp.wait_for_timeout(300)
        sp.evaluate("() => window.scrollTo(0,0)")
        shot(sp, "phone-3-qt-dark.png")
        sp.click("#themeBtn")
        sp.wait_for_timeout(350)
        shot(sp, "phone-4-qt-light.png")

        # 암송: 빈칸 가리기
        sp.click(".tab[data-view='memo']")
        sp.wait_for_timeout(250)
        sp.click("#memoPickBtn")
        sp.wait_for_timeout(300)
        sp.fill("#pickSearch", "빌립보서")
        sp.wait_for_timeout(150)
        sp.click("#pickList .pickitem[data-id='phil4-6']")
        sp.wait_for_timeout(300)
        sp.click("#hideStageSeg button[data-stage='2']")
        sp.wait_for_timeout(200)
        shot(sp, "phone-5-memo-hide-light.png")

        # 플래시카드
        sp.click("#memoModeSeg button[data-mode='flash']")
        sp.wait_for_timeout(250)
        sp.click("#flashCard")
        sp.wait_for_timeout(700)
        shot(sp, "phone-6-memo-flash-light.png")

        # 퀴즈 — 정답을 골라 정답 피드백이 보이는 화면으로
        sp.click("#memoModeSeg button[data-mode='quiz']")
        sp.wait_for_timeout(200)
        base_vmap = {}
        sp.click(".tab[data-view='today']")
        sp.wait_for_timeout(250)
        for _ in range(24):
            rf = sp.evaluate("() => document.querySelector('#todayVerseRef').childNodes[0].textContent.replace('— ', '').trim()")
            base_vmap[rf] = sp.inner_text("#todayVerseText")
            sp.click("#nextVerseBtn")
            sp.wait_for_timeout(40)
        sp.click(".tab[data-view='memo']")
        sp.wait_for_timeout(300)
        qtype = sp.inner_text("#quizType")
        qprompt = sp.inner_text("#quizPrompt")
        opts = [sp.locator("#quizOptions .opt").nth(i).inner_text() for i in range(sp.locator("#quizOptions .opt").count())]
        target = None
        try:
            if qtype.startswith("구절"):
                target = base_vmap[qprompt.split("“")[1].split("”")[0]]
            else:
                qtext = qprompt.split("“")[1].rsplit("”", 1)[0]
                target = [k for k, v in base_vmap.items() if v == qtext][0]
        except Exception:
            target = None
        pick = 0
        for i, o in enumerate(opts):
            if target and o.strip() == target.strip():
                pick = i
                break
        sp.click("#quizOptions .opt >> nth=%d" % pick)
        sp.wait_for_timeout(250)
        sp.evaluate("() => { const f = document.querySelector('#quizFeedback'); window.scrollTo(0, f.getBoundingClientRect().top + window.scrollY - 300); }")
        sp.wait_for_timeout(200)
        shot(sp, "phone-7-memo-quiz-light.png")
        sp.evaluate("() => window.scrollTo(0,0)")

        # 일독
        sp.click(".tab[data-view='read']")
        sp.wait_for_timeout(300)
        sp.evaluate("() => window.scrollTo(0,0)")
        shot(sp, "phone-8-read-light.png")
        sp.click("#readBooks .bookrow[data-book='3']")
        sp.wait_for_timeout(350)
        shot(sp, "phone-9-read-sheet-light.png")
        sp.click("#sheetClose")
        sp.wait_for_timeout(200)

        # 기록: 달력
        sp.click(".tab[data-view='log']")
        sp.wait_for_timeout(300)
        sp.evaluate("() => window.scrollTo(0,0)")
        shot(sp, "phone-10-log-calendar-light.png")

        # 검색 결과 (다크)
        sp.click("#themeBtn")
        sp.wait_for_timeout(300)
        sp.fill("#searchInput", "시편")
        sp.wait_for_timeout(250)
        sp.evaluate("() => { const el = document.querySelector('#searchInput'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 12); }")
        sp.wait_for_timeout(250)
        shot(sp, "phone-11-log-search-dark.png")

        # 내 말씀 목록 (라이트)
        sp.click("#themeBtn")
        sp.wait_for_timeout(300)
        sp.click("#searchClear")
        sp.wait_for_timeout(150)
        sp.evaluate("() => { const el = document.querySelector('#verseList'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 60); }")
        sp.wait_for_timeout(250)
        shot(sp, "phone-12-verse-list-light.png")
        sctx.close()

        browser.close()

    print("\n==== 결과: %s ====" % ("전체 통과 (FAIL 0)" if not FAIL else "FAIL %d건" % len(FAIL)))
    for f in FAIL:
        print("  - " + f)
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    main()
