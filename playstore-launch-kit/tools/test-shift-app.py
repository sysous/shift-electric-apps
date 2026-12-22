#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""교대근무표 PWA 기능 테스트 (실제 브라우저에서 조작)."""
import http.server
import os
import socketserver
import threading

from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
PORT = 8735
fails = []


def ok(cond, msg):
    print(('  OK   ' if cond else '  FAIL ') + msg)
    if not cond:
        fails.append(msg)


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=ROOT, **kw)

    def log_message(self, *a):
        pass


def cell(page, key):
    return page.get_attribute('.day[data-key="%s"]' % key, 'data-code')


def main():
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(('127.0.0.1', PORT), H)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = 'http://127.0.0.1:%d/shift-calendar/' % PORT

    with sync_playwright() as p:
        exe = os.environ.get('PW_CHROMIUM_EXEC')
        b = p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()
        ctx = b.new_context(viewport={'width': 390, 'height': 844})
        page = ctx.new_page()
        errs = []
        page.on('pageerror', lambda e: errs.append(str(e)))
        page.goto(url, wait_until='load')
        page.wait_for_timeout(500)

        print('== 첫 실행')
        ok(page.is_visible('#onboard'), '첫 실행에 온보딩이 뜬다')
        ok(page.inner_text('#nextOffDate').find('패턴을 설정') >= 0, '패턴 없을 때 안내 문구')
        ok(page.inner_text('#ymText') == page.inner_text('#ymText') and '. ' in page.inner_text('#ymText'), 'v1.5.0 헤더 연월 표시 (%s)' % page.inner_text('#ymText'))

        print('== 패턴 적용 (주·주·야·비, 2026-12-01, 주)')
        page.fill('#obStart', '2026-12-01')
        page.dispatch_event('#obStart', 'change')
        page.click('.patcard[data-cycle="주주야비"]')
        page.click('.chipbtn[data-code="주"]')
        page.click('#obGo')
        page.wait_for_timeout(400)
        ok(not page.is_visible('#onboard'), '온보딩이 닫힌다')
        exp = {'2026-12-01': '주', '2026-12-02': '주', '2026-12-03': '야', '2026-12-04': '비',
               '2026-12-05': '주', '2026-12-08': '비', '2026-12-15': '야', '2026-12-31': '야'}
        for k, v in exp.items():
            ok(cell(page, k) == v, '%s = %s (실제 %s)' % (k, v, cell(page, k)))
        stats = page.inner_text('#stats').replace('\n', ' ')
        ok('16' in stats, '12월 집계에 주 16일 포함 (%s)' % stats[:40])

        print('== 이 달 근무 달력 좌우 스와이프 (v1.4.2)')
        swipe_js = """(args) => {
          const el = document.querySelector(args.sel);
          if (!el) return 'no-element';
          const r = el.getBoundingClientRect();
          const x0 = r.left + r.width / 2, y0 = r.top + r.height / 2;
          const mk = (type, x, y) => {
            const t = new Touch({identifier: 7, target: el, clientX: x, clientY: y});
            const act = type === 'touchend' ? [] : [t];
            return new TouchEvent(type, {bubbles: true, cancelable: true,
              touches: act, targetTouches: act, changedTouches: [t]});
          };
          el.dispatchEvent(mk('touchstart', x0, y0));
          el.dispatchEvent(mk('touchmove', x0 + args.dx / 2, y0 + args.dy / 2));
          el.dispatchEvent(mk('touchend', x0 + args.dx, y0 + args.dy));
        }"""
        dec_stats = stats
        page.evaluate(swipe_js, {'sel': '#grid .day[data-key="2026-12-15"]', 'dx': -90, 'dy': 4})
        page.wait_for_timeout(200)
        ok(page.inner_text('#ymText') == '2027. 01' and page.inner_text('#monthLabel') == '1월',
           '달력 왼쪽 스와이프 → 다음 달 2027년 1월 (%s)' % page.inner_text('#ymText'))
        ok(page.inner_text('#mpTitle') == '2027. 01', '달 선택 표시 2027. 01 (%s)' % page.inner_text('#mpTitle'))
        ok(page.locator('#grid .day[data-key="2027-01-01"]').count() == 1, '그리드가 2027년 1월로 바뀜')
        ok(page.inner_text('#stats').replace('\n', ' ') != dec_stats, '일수 요약도 1월 값으로 바뀜')
        page.evaluate(swipe_js, {'sel': '#grid .day[data-key="2027-01-15"]', 'dx': 90, 'dy': 0})
        page.wait_for_timeout(200)
        ok(page.inner_text('#ymText') == '2026. 12' and
           page.inner_text('#stats').replace('\n', ' ') == dec_stats, '달력 오른쪽 스와이프 → 12월로 복귀(요약 포함)')
        page.evaluate(swipe_js, {'sel': '#grid .day[data-key="2026-12-15"]', 'dx': 0, 'dy': -160})
        page.evaluate(swipe_js, {'sel': '#grid .day[data-key="2026-12-15"]', 'dx': -90, 'dy': 80})
        page.evaluate(swipe_js, {'sel': '#grid .day[data-key="2026-12-15"]', 'dx': -20, 'dy': 0})
        page.wait_for_timeout(200)
        ok(page.inner_text('#ymText') == '2026. 12', '세로·대각선·짧은 이동은 달을 바꾸지 않음')

        print('== 새로고침 후 유지')
        page.reload(wait_until='load')
        page.wait_for_timeout(400)
        ok(not page.is_visible('#onboard'), '다시 열면 온보딩이 뜨지 않는다')
        ok(cell(page, '2026-12-04') == '비', '패턴이 저장되어 유지된다')

        print('== 하루만 수정 + 메모')
        page.click('.day[data-key="2026-12-20"]')
        page.wait_for_timeout(350)
        page.click('#opts .opt[data-code="휴"]')
        page.fill('#memoBox', '연차')
        page.dispatch_event('#memoBox', 'change')
        page.click('#sheetDone')
        page.wait_for_timeout(300)
        ok(cell(page, '2026-12-20') == '휴', '20일을 휴무로 바꾼다')
        page.reload(wait_until='load')
        page.wait_for_timeout(400)
        ok(cell(page, '2026-12-20') == '휴', '바꾼 값이 새로고침 후에도 남는다')

        print('== 원래대로 (패턴 복원)')
        page.click('.day[data-key="2026-12-20"]')
        page.wait_for_timeout(300)
        page.click('#clearDay')
        page.click('#sheetDone')
        page.wait_for_timeout(300)
        ok(cell(page, '2026-12-20') == '비', '원래대로 → 패턴값(비)으로 돌아온다 (실제 %s)' % cell(page, '2026-12-20'))

        print('== 설정에서 패턴 변경 (주·야·비, 12/15~)')
        page.click('#menuBtn')
        page.wait_for_timeout(300)
        page.click('#patOpen')
        page.wait_for_timeout(350)
        page.click('#setList .patcard[data-cycle="주야비"]')
        page.fill('#setStart', '2026-12-15')
        page.dispatch_event('#setStart', 'change')
        page.click('#setCode .chipbtn[data-code="주"]')
        page.click('#setApply')
        page.wait_for_timeout(350)
        ok(cell(page, '2026-12-15') == '주', '새 패턴 15일 = 주 (실제 %s)' % cell(page, '2026-12-15'))
        ok(cell(page, '2026-12-16') == '야', '16일 = 야 (실제 %s)' % cell(page, '2026-12-16'))
        ok(cell(page, '2026-12-13') == '주', '시작일 이전 날짜는 이전 패턴 그대로 (13일 주, 실제 %s)' % cell(page, '2026-12-13'))

        print('== 체크리스트')
        page.click('#tabbar button[data-tab="todo"]')
        page.wait_for_timeout(250)
        page.fill('#todoInput', '야간 점검')
        page.click('#todoForm button[type="submit"]')
        page.wait_for_timeout(250)
        ok('야간 점검' in page.inner_text('#todoList'), '할 일 추가')
        page.click('#todoList li:last-child .chk')
        page.wait_for_timeout(200)
        ok('on' in (page.get_attribute('#todoList li:last-child .chk', 'class') or ''), '완료 표시')

        print('== 모든 기록 지우기')
        page.click('#tabbar button[data-tab="cal"]')
        page.click('#menuBtn')
        page.wait_for_timeout(300)
        page.click('#patOpen')
        page.wait_for_timeout(300)
        page.click('#setReset')
        page.wait_for_timeout(150)
        ok('정말' in page.inner_text('#setReset'), '한 번 누르면 확인 단계')
        page.click('#setReset')
        page.wait_for_timeout(400)
        ok(page.is_visible('#onboard'), '지운 뒤 온보딩이 다시 뜬다')
        left = page.evaluate("() => Object.keys(localStorage).filter(k => k.indexOf('sc.') === 0).length")
        ok(left == 0, 'localStorage sc.* 키 0개 (남은 %d)' % left)

        print('== 빈 달력으로 시작')
        page.click('#obSkip')
        page.wait_for_timeout(300)
        page.reload(wait_until='load')
        page.wait_for_timeout(400)
        ok(not page.is_visible('#onboard'), '건너뛰면 온보딩이 다시 뜨지 않는다')
        ok(cell(page, '2026-12-15') == '', '빈 달력은 근무가 비어 있다')

        ok(not errs, 'JS 예외 0 (발견 %d)' % len(errs))
        for e in errs[:4]:
            print('        ', e)
        ctx.close()
        b.close()
    httpd.shutdown()
    print('\n=== %s ===' % ('전부 통과' if not fails else '실패 %d건' % len(fails)))
    for f in fails:
        print(' -', f)


if __name__ == '__main__':
    main()
