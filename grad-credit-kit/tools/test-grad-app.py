#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""졸업까지 — 실제 크로미움으로 PWA 를 열어 검사하고 스토어용 스크린샷을 만듭니다.

검사 항목
  · 콘솔 에러 / 페이지 예외 0
  · 360px·390px 폭에서 가로 오버플로 0
  · manifest 문법·필수 필드·아이콘 크기
  · 서비스워커 등 등록 → 오프라인 새로고침 후에도 화면이 그려지는지
  · 핵심 흐름: 온보딩 → 과목 추가 → 요건 수정 → 계획 입력 → 새로고침 후 유지
  · 외부(다른 오리진) 요청 0

실행: python3 launch-kit/grad-credit/tools/test-grad-app.py
"""
import http.server
import json
import os
import socketserver
import struct
import sys
import threading

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
ROOT = os.path.dirname(KIT)
SHOTS = os.path.join(KIT, "screenshots")
PORT = 8744
FAIL = []
EXTERNAL = []


def png_size(path):
    with open(path, "rb") as f:
        head = f.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return struct.unpack(">II", head[16:24])


def check(cond, msg):
    print(("  OK   " if cond else "  FAIL ") + msg)
    if not cond:
        FAIL.append(msg)


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=ROOT, **kw)

    def log_message(self, *a):
        pass


def main():
    os.makedirs(SHOTS, exist_ok=True)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d/grad-credit/" % PORT

    with sync_playwright() as p:
        exe = os.environ.get("PW_CHROMIUM_EXEC")
        browser = p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()

        # ── 1. 데스크톱 맥락에서 문법·콘솔 검사 ──────────────────────────
        errors = []
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR")
        page = ctx.new_page()
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
        page.on("request", lambda r: EXTERNAL.append(r.url) if not r.url.startswith(("http://127.0.0.1", "data:", "blob:")) else None)

        page.goto(base, wait_until="load")
        page.wait_for_timeout(600)
        check(len(errors) == 0, "콘솔 에러 없음 (%s)" % (errors[:2] if errors else "0건"))

        # 온보딩이 떠 있는지
        check(page.is_visible("#onboard.on"), "첫 실행 온보딩이 열림")

        # 온보딩 3단계 진행
        page.click("#obNext")
        page.wait_for_timeout(250)
        page.fill("#obSchool", "한국대학교")
        page.fill("#obMajor", "전기공학과")
        page.click("#obScale button[data-v='4.5']")
        page.click("#obNext")
        page.wait_for_timeout(250)
        page.fill("#obTotal", "130")
        page.fill("#obMajorReq", "24")
        page.fill("#obMajorSel", "36")
        page.fill("#obGrad", "2028-02-20")
        page.click("#obNext")
        page.wait_for_timeout(500)
        check(not page.is_visible("#onboard.on"), "온보딩 완료 후 홈으로 이동")
        check("한국대학교" in page.inner_text(".topbar"), "학교 이름이 상단에 반영")

        # 과목 추가
        page.click("[data-act='add-course']")
        page.wait_for_timeout(450)
        page.fill("#fName", "회로이론")
        page.select_option("#fCat", "major-req")
        page.select_option("#fCredit", "3")
        page.click("#fGrades button[data-g='A+']")
        page.click("#fSave")
        page.wait_for_timeout(500)
        txt = page.inner_text("#scr-home")
        check("회로이론" in txt, "과목 추가 후 홈에 표시")
        check("3.00" in txt or "4.50" in txt, "평점이 계산됨")

        # 재수강 토글
        page.click("[data-act='add-course']")
        page.wait_for_timeout(400)
        page.fill("#fName", "회로이론")
        page.select_option("#fCredit", "3")
        page.click("#fGrades button[data-g='B+']")
        page.click("#fRetake")
        page.click("#fSave")
        page.wait_for_timeout(450)
        st = page.evaluate("() => JSON.parse(localStorage.getItem('grad.v1'))")
        check(sum(1 for c in st["courses"] if c.get("exclude")) == 1, "재수강 시 이전 기록이 평점에서 제외")

        # 다른 학기에 과목을 하나 더 (그래프는 학기 2개부터)
        page.click("[data-act='add-course']")
        page.wait_for_timeout(400)
        page.fill("#fName", "전자기학")
        page.select_option("#fSem", "2025-1")
        page.select_option("#fCat", "major-req")
        page.select_option("#fCredit", "3")
        page.click("#fGrades button[data-g='B+']")
        page.click("#fSave")
        page.wait_for_timeout(500)

        # ── 성적 흐름 그래프 ──────────────────────────────────────────
        page.click(".tab[data-tab='grades']")
        page.wait_for_timeout(500)
        chart = page.query_selector("#trendChart")
        check(chart is not None, "성적 탭에 학기별 흐름 그래프가 그려짐")
        sems = page.get_attribute("#trendChart", "data-sems")
        check(sems is not None and int(sems) >= 2, "그래프 학기 축 2개 이상 (%s)" % sems)
        check(page.locator("#trendChart path.line-all").count() >= 1, "전체 평점 곡선이 있음")
        check(page.locator("#trendChart circle.pt-all").count() >= 2, "학기별 포인트가 찍힘")
        page.click("#trendChart [data-point='0']")
        page.wait_for_timeout(350)
        tip = page.inner_text("#chartTip")
        check("전공" in tip and "학점" in tip, "포인트를 누르면 학기 상세가 표시됨")
        # 과목을 바꾸면 그래프가 즉시 다시 그려진다
        page.click("#scr-grades [data-act='add-course']")
        page.wait_for_timeout(400)
        page.fill("#fName", "그래프반응")
        page.select_option("#fSem", "2025-2")
        page.select_option("#fCredit", "3")
        page.click("#fGrades button[data-g='A+']")
        page.click("#fSave")
        page.wait_for_timeout(500)
        check(page.get_attribute("#trendChart", "data-sems") == "3", "과목 추가 후 그래프가 즉시 갱신")
        # 지운다(요건 계산에 영향이 없게)
        page.click("#scr-grades .item:has-text('그래프반응')")
        page.wait_for_timeout(400)
        if page.locator("#fDelete").count():
            page.click("#fDelete")
            page.wait_for_timeout(400)

        # 요건 탭
        page.click(".tab[data-tab='req']")
        page.wait_for_timeout(400)
        check("전공필수" in page.inner_text("#scr-req"), "요건 탭에 항목 표시")
        page.click("[data-act='edit-total']")
        page.wait_for_timeout(350)
        page.fill("#tTotal", "132")
        page.click("#tSave")
        page.wait_for_timeout(400)
        check("132" in page.inner_text("#scr-req"), "졸업학점 수정 반영")

        # 계획 탭
        page.click(".tab[data-tab='plan']")
        page.wait_for_timeout(400)
        page.fill("#inpTarget", "4.0")
        page.wait_for_timeout(450)
        plan_txt = page.inner_text("#scr-plan")
        check("필요한 평균" in plan_txt or "필요 평균" in plan_txt or "/ 4.5" in plan_txt, "목표 평점 계산 결과 표시")

        # 설정 탭 테마
        page.click(".tab[data-tab='settings']")
        page.wait_for_timeout(400)
        page.click("[data-act='theme'][data-v='dark']")
        page.wait_for_timeout(400)
        check(page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "dark", "다크 테마 적용")
        page.click("[data-act='theme'][data-v='system']")
        page.wait_for_timeout(300)

        # 새로고침 후 저장 유지
        page.reload(wait_until="load")
        page.wait_for_timeout(700)
        check("회로이론" in page.inner_text("#scr-home"), "새로고침 후 기록 유지")

        # ── 2. 폭 검사 ────────────────────────────────────────────────
        for width in (360, 390):
            page.set_viewport_size({"width": width, "height": 780})
            for tab in ("home", "grades", "req", "plan", "settings"):
                page.click(".tab[data-tab='%s']" % tab)
                page.wait_for_timeout(220)
                over = page.evaluate("() => Math.max(0, document.documentElement.scrollWidth - window.innerWidth)")
                check(over <= 0, "%dpx · %s 탭 가로 오버플로 없음 (초과 %s)" % (width, tab, over))

        # ── 위젯 다리 (Capacitor 스텁으로 payload 확인) ──────────────
        wctx = browser.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR")
        wctx.add_init_script(
            "window.Capacitor={isNativePlatform:function(){return true;},"
            "Plugins:{GradWidget:{sync:function(o){window.__widgetPayload=o.payload;}}}};")
        wp = wctx.new_page()
        wp.goto(base, wait_until="load")
        wp.wait_for_timeout(700)
        wp.click("#obDemo")
        wp.wait_for_timeout(900)
        raw = wp.evaluate("() => window.__widgetPayload || null")
        payload = json.loads(raw) if raw else None
        check(payload is not None, "위젯으로 값이 전달됨 (GradWidget.sync)")
        if payload:
            check(payload.get("reqTotal") == 130 and payload.get("earned", 0) > 0, "위젯 payload 에 이수학점·졸업학점")
            check(len(payload.get("cats", [])) == 3, "위젯 payload 에 요건 3개")
            check(payload.get("dday") is not None, "위젯 payload 에 D-day")
            check(payload.get("majorGpa") is not None, "위젯 payload 에 전공 평점")
            before = payload.get("earned", 0)
            wp.click("#scr-home [data-act='add-course']")
            wp.wait_for_timeout(400)
            wp.fill("#fName", "위젯동기화")
            wp.select_option("#fCredit", "3")
            wp.click("#fGrades button[data-g='A+']")
            wp.click("#fSave")
            wp.wait_for_timeout(700)
            raw2 = wp.evaluate("() => window.__widgetPayload || null")
            payload2 = json.loads(raw2) if raw2 else {}
            check(payload2.get("earned", 0) == before + 3, "과목을 넣으면 위젯 값도 즉시 갱신")
        wctx.close()

        # ── 3. manifest ─────────────────────────────────────────────
        man = page.evaluate("() => fetch('manifest.json').then(r => r.json())")
        check(bool(man.get("name")) and bool(man.get("start_url")), "manifest 필수 필드")
        ok_icons = True
        for ic in man.get("icons", []):
            path = os.path.join(ROOT, "grad-credit", ic["src"])
            size = png_size(path)
            if not size or "%dx%d" % size != ic["sizes"]:
                ok_icons = False
                print("      아이콘 불일치:", ic["src"], size, ic["sizes"])
        check(ok_icons, "manifest 아이콘 크기 일치")

        # ── 4. 서비스워커 · 오프라인 ─────────────────────────────────
        page.wait_for_timeout(900)
        sw = page.evaluate("() => navigator.serviceWorker.getRegistrations().then(r => r.length)")
        check(sw >= 1, "서비스워커 등록")
        ctx.set_offline(True)
        page.reload(wait_until="load")
        page.wait_for_timeout(700)
        offline_ok = page.evaluate("() => !!document.querySelector('#scr-home .hero')")
        check(offline_ok, "오프라인 상태에서도 화면이 그려짐")
        ctx.set_offline(False)

        # ── 5. 외부 요청 ─────────────────────────────────────────────
        ext = [u for u in EXTERNAL if "127.0.0.1" not in u]
        check(len(ext) == 0, "외부 오리진 요청 없음 (%s)" % (ext[:3] if ext else "0건"))
        check(len(errors) == 0, "전체 흐름 콘솔 에러 없음 (%s)" % (errors[:2] if errors else "0건"))
        ctx.close()

        # ── 6. 스토어용 스크린샷 (720×1280 = 360×640 @2) ──────────────
        actx = browser.new_context(viewport={"width": 360, "height": 640}, device_scale_factor=2,
                                   has_touch=True, is_mobile=True, locale="ko-KR",
                                   user_agent=("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
                                               "(KHTML, like Gecko) Chrome/124 Mobile Safari/537.36"))
        ap = actx.new_page()

        def snap(name):
            """토스트가 사라진 뒤 화면을 찍는다(스토어 이미지에 안내문이 겹치지 않게)."""
            try:
                ap.wait_for_function("() => !document.getElementById('toast').classList.contains('on')", timeout=4000)
            except Exception:
                pass
            ap.wait_for_timeout(160)
            ap.screenshot(path=os.path.join(SHOTS, name))
        ap.goto(base, wait_until="load")
        ap.wait_for_timeout(600)
        ap.evaluate("() => localStorage.clear()")
        ap.reload(wait_until="load")
        ap.wait_for_timeout(700)

        # 1) 예시 데이터로 홈
        ap.click("#obDemo")
        ap.wait_for_timeout(900)
        snap("phone-1-home.png")

        # 2) 성적 탭
        ap.click(".tab[data-tab='grades']")
        ap.wait_for_timeout(600)
        snap("phone-2-grades.png")

        # 3) 요건 탭
        ap.click(".tab[data-tab='req']")
        ap.wait_for_timeout(600)
        snap("phone-3-requirements.png")

        # 4) 계획 탭
        ap.click(".tab[data-tab='plan']")
        ap.wait_for_timeout(600)
        snap("phone-4-plan.png")

        # 5) 과목 추가 시트
        ap.click(".tab[data-tab='home']")
        ap.wait_for_timeout(400)
        ap.click("#btnQuickAdd")
        ap.wait_for_timeout(700)
        ap.fill("#fName", "전력계통공학")
        ap.wait_for_timeout(250)
        snap("phone-5-add-course.png")
        ap.click("#fSave")
        ap.wait_for_timeout(400)

        # 6) 다크 테마 홈
        ap.evaluate("() => { const s = JSON.parse(localStorage.getItem('grad.v1')); s.theme='dark'; localStorage.setItem('grad.v1', JSON.stringify(s)); }")
        ap.reload(wait_until="load")
        ap.wait_for_timeout(800)
        snap("phone-6-home-dark.png")
        ap.click(".tab[data-tab='grades']")
        ap.wait_for_timeout(700)
        snap("phone-7-grades-dark.png")

        ap.evaluate("() => { const s = JSON.parse(localStorage.getItem('grad.v1')); s.theme='system'; localStorage.setItem('grad.v1', JSON.stringify(s)); }")

        actx.close()
        browser.close()

    print()
    if FAIL:
        print("실패 %d건:" % len(FAIL))
        for f in FAIL:
            print("  -", f)
        sys.exit(1)
    print("모두 통과")


if __name__ == "__main__":
    main()
