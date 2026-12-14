#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""플레이스토어용 스크린샷(1080x1920) + 검수용 화면 캡처."""
import http.server
import os
import socketserver
import threading

from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
OUT = os.path.join(ROOT, 'playstore-launch-kit', 'screenshots')
PORT = 8733


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=ROOT, **kw)

    def log_message(self, *a):
        pass


def main():
    os.makedirs(OUT, exist_ok=True)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(('127.0.0.1', PORT), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    with sync_playwright() as p:
        exe = os.environ.get('PW_CHROMIUM_EXEC')
        browser = p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()
        # 432 x 768 css * 2.5 = 1080 x 1920
        ctx = browser.new_context(viewport={'width': 432, 'height': 768},
                                  device_scale_factor=2.5, has_touch=True,
                                  user_agent=('Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 '
                                              '(KHTML, like Gecko) Chrome/124 Mobile Safari/537.36'))
        page = ctx.new_page()

        # ---- 1. 온보딩 (처음 여는 화면) ----
        page.goto('http://127.0.0.1:%d/shift-calendar/' % PORT, wait_until='load')
        page.wait_for_timeout(700)
        page.screenshot(path=os.path.join(OUT, 'phone-1-onboarding.png'))

        # ---- 2. 메인 달력 (이번 달 1일부터 패턴 적용) ----
        first = page.evaluate("""() => {
            const n = new Date();
            const p = (v) => String(v).padStart(2, '0');
            return n.getFullYear() + '-' + p(n.getMonth() + 1) + '-01';
        }""")
        page.fill('#obStart', first)
        page.dispatch_event('#obStart', 'change')
        page.wait_for_timeout(200)
        page.click('.patcard[data-cycle="주주야비"]')
        page.wait_for_timeout(200)
        page.click('.chipbtn[data-code="주"]')
        page.wait_for_timeout(150)
        page.click('#obGo')
        page.wait_for_timeout(500)
        # 실제 사용 화면처럼 메모 몇 개
        page.evaluate("""([first]) => {
            const [y, m] = first.split('-');
            localStorage.setItem('sc.m.' + y + '-' + m + '-16', '야간 인수인계 · 지하 기계실 점검');
            localStorage.setItem('sc.m.' + y + '-' + m + '-22', '비번 - 병원 예약');
        }""", [first])
        page.reload(wait_until='load')
        page.wait_for_timeout(700)
        page.screenshot(path=os.path.join(OUT, 'phone-2-calendar.png'))

        # ---- 3. 날짜 편집 시트 ----
        page.click('.day[data-key]')
        page.wait_for_timeout(600)
        page.screenshot(path=os.path.join(OUT, 'phone-3-day-sheet.png'))
        page.click('#sheetClose')
        page.wait_for_timeout(400)

        # ---- 4. 패턴 설정 시트 ----
        page.click('#patOpen')
        page.wait_for_timeout(600)
        page.screenshot(path=os.path.join(OUT, 'phone-4-pattern-sheet.png'))
        page.click('#setClose')
        page.wait_for_timeout(300)

        # ---- 5. 다크 모드 메인 ----
        ctx2 = browser.new_context(viewport={'width': 432, 'height': 768}, device_scale_factor=2.5,
                                   color_scheme='dark', has_touch=True)
        p2 = ctx2.new_page()
        p2.goto('http://127.0.0.1:%d/shift-calendar/' % PORT, wait_until='load')
        p2.wait_for_timeout(400)
        p2.evaluate("""() => {
            localStorage.setItem('sc.seen','1');
            localStorage.setItem('sc.cfg', JSON.stringify({cycle:'주주야비', start:new Date().toISOString().slice(0,10), offset:0}));
        }""")
        p2.reload(wait_until='load')
        p2.wait_for_timeout(600)
        p2.screenshot(path=os.path.join(OUT, 'phone-5-dark.png'))
        ctx2.close()

        # ---- 6. 전기 계산기 ----
        page.goto('http://127.0.0.1:%d/electric-calc/' % PORT, wait_until='load')
        page.wait_for_timeout(600)
        page.screenshot(path=os.path.join(OUT, 'phone-6-electric.png'))
        page.click('.tab[data-pane="brk"]')
        page.wait_for_timeout(500)
        page.screenshot(path=os.path.join(OUT, 'phone-7-electric-breaker.png'))

        # ---- 안내 페이지 ----
        page.goto('http://127.0.0.1:%d/' % PORT, wait_until='load')
        page.wait_for_timeout(400)
        page.screenshot(path=os.path.join(OUT, 'index-page.png'))

        # ---- 개인정보처리방침 ----
        page.goto('http://127.0.0.1:%d/playstore-launch-kit/privacy.html' % PORT, wait_until='load')
        page.wait_for_timeout(400)
        page.screenshot(path=os.path.join(OUT, 'privacy-page.png'))

        ctx.close()
        browser.close()
    httpd.shutdown()
    print('done')


if __name__ == '__main__':
    main()
