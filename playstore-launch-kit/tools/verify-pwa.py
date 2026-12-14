#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""두 PWA 를 실제 크로미움으로 열어 검사한다.

- 콘솔 에러/페이지 예외 0
- 360px / 390px 폭에서 가로 오버플로 0
- manifest.json 문법 + 필수 필드 + 아이콘 크기 일치
- 서비스워커 등록 성공 → 오프라인 전환 후 새로고침해도 화면이 그려지는지
- 외부(다른 오리진) 요청 0
"""
import http.server
import json
import os
import socketserver
import struct
import threading
import sys

from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
PORT = 8731
FAIL = []


def png_size(path):
    with open(path, 'rb') as f:
        head = f.read(24)
    if head[:8] != b'\x89PNG\r\n\x1a\n':
        return None
    return struct.unpack('>II', head[16:24])


def check(cond, msg):
    print(('  OK   ' if cond else '  FAIL ') + msg)
    if not cond:
        FAIL.append(msg)


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=ROOT, **kw)

    def log_message(self, *a):
        pass


def serve():
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(('127.0.0.1', PORT), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def check_manifest(app):
    print('== %s manifest' % app)
    path = os.path.join(ROOT, app, 'manifest.json')
    try:
        man = json.load(open(path, encoding='utf-8'))
    except Exception as e:
        check(False, '%s manifest.json 파싱 실패: %s' % (app, e))
        return
    check(True, '%s manifest.json 문법' % app)
    for k in ('name', 'short_name', 'start_url', 'display', 'theme_color', 'background_color', 'icons'):
        check(k in man, '%s manifest 필수 필드: %s' % (app, k))
    check(man.get('display') == 'standalone', '%s display=standalone' % app)
    check(len(man.get('name', '')) <= 45, '%s 이름 길이 %d자' % (app, len(man.get('name', ''))))
    for icon in man.get('icons', []):
        p = os.path.join(ROOT, app, icon['src'])
        size = png_size(p)
        ok = size is not None and '%dx%d' % size == icon['sizes']
        check(ok, '%s %s 실제 %s' % (app, icon['src'], size))


def check_app(browser, app):
    print('== %s 브라우저 동작' % app)
    url = 'http://127.0.0.1:%d/%s/' % (PORT, app)
    ctx = browser.new_context(viewport={'width': 390, 'height': 844},
                             device_scale_factor=2, has_touch=True,
                             user_agent=('Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 '
                                         '(KHTML, like Gecko) Chrome/124 Mobile Safari/537.36'))
    page = ctx.new_page()
    errors, external, requests = [], [], []

    page.on('console', lambda m: errors.append('%s: %s' % (m.type, m.text)) if m.type == 'error' else None)
    page.on('pageerror', lambda e: errors.append('pageerror: %s' % e))
    page.on('request', lambda r: (requests.append(r.url),
                                  external.append(r.url) if not r.url.startswith('http://127.0.0.1:%d' % PORT) else None))

    page.goto(url, wait_until='load')
    page.wait_for_timeout(1200)

    check(not errors, '%s 콘솔 에러 0 (발견: %d)' % (app, len(errors)))
    for e in errors[:6]:
        print('        ', e)
    check(not [u for u in external if not u.startswith('http://127.0.0.1')],
          '%s 외부 오리진 요청 0 (발견: %d)' % (app, len([u for u in external if not u.startswith('http://127.0.0.1')])))

    # 서비스 워커
    try:
        sw = page.evaluate("""() => navigator.serviceWorker.getRegistrations().then(r => r.length)""")
    except Exception as e:
        sw = -1
    check(sw >= 1, '%s 서비스워커 등록됨 (regs=%s)' % (app, sw))
    page.wait_for_timeout(800)

    # 오프라인 재방문
    ctx.set_offline(True)
    try:
        page.reload(wait_until='load')
        page.wait_for_timeout(700)
        body = page.inner_text('body')
        ok = len(body) > 40
        check(ok, '%s 오프라인 상태에서 화면 표시 (%d자)' % (app, len(body)))
    except Exception as e:
        check(False, '%s 오프라인 새로고침 실패: %s' % (app, e))
    ctx.set_offline(False)

    # 폭 검사 (여러 뷰포트)
    for w in (320, 360, 390):
        ctx2 = browser.new_context(viewport={'width': w, 'height': 800}, has_touch=True)
        p2 = ctx2.new_page()
        p2.goto(url, wait_until='load')
        p2.wait_for_timeout(500)
        res = p2.evaluate("""() => ({
            doc: document.documentElement.scrollWidth,
            win: window.innerWidth,
            over: Array.from(document.querySelectorAll('body *'))
                    .filter(el => el.getBoundingClientRect().right > window.innerWidth + 1.5)
                    .slice(0, 4)
                    .map(el => el.tagName + '.' + (el.className || '') + ' right=' + Math.round(el.getBoundingClientRect().right))
        })""")
        check(res['doc'] <= res['win'] + 1,
              '%s %dpx 가로 오버플로 없음 (doc=%d, win=%d)' % (app, w, res['doc'], res['win']))
        if res['over']:
            print('        넘친 요소:', res['over'])
        ctx2.close()

    ctx.close()
    return requests


def main():
    httpd = serve()
    with sync_playwright() as p:
        exe = os.environ.get('PW_CHROMIUM_EXEC')
        browser = p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()
        for app in ('shift-calendar', 'electric-calc'):
            check_manifest(app)
            check_app(browser, app)
        browser.close()
    httpd.shutdown()
    print('\n=== 결과: %s ===' % ('전부 통과' if not FAIL else '실패 %d건' % len(FAIL)))
    for f in FAIL:
        print(' -', f)
    sys.exit(1 if FAIL else 0)


if __name__ == '__main__':
    main()
