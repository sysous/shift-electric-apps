#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""교대근무표 v1.5.0 첫 화면 리뉴얼 · 공유(캡쳐 PNG) 검수 — 실제 크로미움(Playwright).

검사 항목
  1) v1.4.2 저장 데이터(sc.*) 그대로 호환 · 첫 화면 리뉴얼 구성(헤더/달력/배지/음력/공휴일/선택일/메모바/FAB/탭바)
  2) 월 이동(스와이프 · 달 선택) · 하루 수정/메모 · 월별 메모 · 요약 · 할 일 · 메뉴 · OCR 화면 · 온보딩/초기화
  3) 공유: 공유 시트 → 캡쳐 옵션 → 1080px PNG 생성(스티커/메모/라벨 토글, 동료 근무) · 링크(요약 글)
  4) 390×844 · 360×800 · 320×800 · 6주 달(2027.05) · 다크 모드: 가로 넘침 0 · 터치 영역 ≥44px · JS 에러 0
스크린샷/PNG 는 checks/ 폴더에 저장한다.
"""
import argparse
import base64
import http.server
import json
import os
import socketserver
import struct
import threading

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
APPS = os.path.dirname(KIT)
WS = os.path.dirname(APPS)
OUT = os.path.join(WS, 'handoffs', '📅-교대근무표-v1-5-0-첫-화면-리뉴얼', 'checks')
PORT = 8744
fails = []
SHOTS = True

REF_SHIFTS = {
    '2026-11-29': '주', '2026-11-30': '주',
    '2026-12-01': '야', '2026-12-02': '비', '2026-12-03': '야', '2026-12-04': '비',
    '2026-12-05': '주', '2026-12-06': '주', '2026-12-07': '주', '2026-12-08': '야',
    '2026-12-09': '비', '2026-12-10': '주', '2026-12-11': '주', '2026-12-12': '야',
    '2026-12-13': '비', '2026-12-14': '야', '2026-12-15': '비', '2026-12-16': '주',
    '2026-12-17': '야', '2026-12-18': '비', '2026-12-19': '주', '2026-12-20': '주',
    '2026-12-21': '야', '2026-12-22': '비', '2026-12-23': '야', '2026-12-24': '비',
    '2026-12-25': '주', '2026-12-26': '주', '2026-12-27': '주', '2026-12-28': '주',
    '2026-12-29': '야', '2026-12-30': '비', '2026-12-31': '주',
    '2027-01-01': '주', '2027-01-02': '비',
}
SEED = {
    'sc.seen': '1',
    'sc.cfg': json.dumps({'cycle': '주주야비', 'start': '2026-12-01', 'offset': 0}),
    'sc.team': 'B',
    'sc.ocr.name': '박윤재',
    'sc.m.2026-12-22': '3층 배전반 점검',
    'sc.m.2026-12-24': '야간 인수인계',
    'sc.mm.2026-12': '25일 성탄절 주간 근무 · 연말 정산',
}
for _k, _v in REF_SHIFTS.items():
    SEED['sc.d.' + _k] = _v

FIXED_JS = """(() => {
  const BASE = new Date('2026-12-23T09:30:00+09:00').getTime();
  const _Date = Date, T0 = _Date.now();
  const now = () => BASE + (_Date.now() - T0);
  class D extends _Date {
    constructor(...a) { if (a.length === 0) super(now()); else super(...a); }
    static now() { return now(); }
  }
  window.Date = D;
})();"""

SWIPE_JS = """(args) => {
  const el = document.querySelector(args.sel);
  if (!el) return 'no-element';
  const r = el.getBoundingClientRect();
  const x0 = r.left + r.width / 2, y0 = r.top + r.height / 2;
  const mk = (type, x, y) => {
    const t = new Touch({identifier: 7, target: el, clientX: x, clientY: y});
    const act = type === 'touchend' ? [] : [t];
    return new TouchEvent(type, {bubbles: true, cancelable: true, touches: act, targetTouches: act, changedTouches: [t]});
  };
  el.dispatchEvent(mk('touchstart', x0, y0));
  el.dispatchEvent(mk('touchmove', x0 + args.dx / 2, y0 + args.dy / 2));
  el.dispatchEvent(mk('touchend', x0 + args.dx, y0 + args.dy));
  return 'ok';
}"""


def ok(cond, msg):
    print(('  OK   ' if cond else '  FAIL ') + msg)
    if not cond:
        fails.append(msg)


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=APPS, **kw)

    def log_message(self, *a):
        pass


def png_info(path):
    with open(path, 'rb') as f:
        head = f.read(24)
    if head[:8] != b'\x89PNG\r\n\x1a\n':
        return None
    return struct.unpack('>II', head[16:24])


def shot(page, name):
    if SHOTS:
        try:
            page.evaluate("() => { const t = document.getElementById('toast'); if (t) t.classList.remove('on'); }")
        except Exception:
            pass
        page.wait_for_timeout(60)
        page.screenshot(path=os.path.join(OUT, name))
        print('   shot:', name)


def save_capture(page, name):
    cap = page.evaluate("""() => window.__lastCapture ? {
        w: window.__lastCapture.width, h: window.__lastCapture.height,
        fn: window.__lastCapture.filename, url: window.__lastCapture.dataUrl } : null""")
    if not cap:
        return None
    p = os.path.join(OUT, name)
    with open(p, 'wb') as f:
        f.write(base64.b64decode(cap['url'].split(',', 1)[1]))
    return {'w': cap['w'], 'h': cap['h'], 'fn': cap['fn'], 'path': p, 'bytes': os.path.getsize(p),
            'png': png_info(p)}


def seed(page, url, seed_data):
    page.goto(url, wait_until='load')
    page.evaluate("(seed) => { localStorage.clear(); for (const k in seed) localStorage.setItem(k, seed[k]); }", seed_data)
    page.reload(wait_until='load')
    page.wait_for_timeout(600)


def cell(page, key):
    return page.get_attribute('.day[data-key="%s"]' % key, 'data-code')


def main():
    global SHOTS
    ap = argparse.ArgumentParser()
    ap.add_argument('--no-shots', action='store_true')
    args = ap.parse_args()
    SHOTS = not args.no_shots
    os.makedirs(OUT, exist_ok=True)

    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(('127.0.0.1', PORT), H)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = 'http://127.0.0.1:%d/shift-calendar/' % PORT

    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                            has_touch=True, is_mobile=True,
                            permissions=['clipboard-read', 'clipboard-write'],
                            user_agent=('Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 '
                                        '(KHTML, like Gecko) Chrome/124 Mobile Safari/537.36'))
        ctx.add_init_script(FIXED_JS)
        page = ctx.new_page()
        errs, reqs = [], []
        page.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
        page.on('console', lambda m: errs.append('console ' + m.type + ': ' + m.text) if m.type == 'error' else None)
        page.on('request', lambda r: reqs.append(r.url) if not r.url.startswith('http://127.0.0.1:%d' % PORT) else None)

        print('== 1) v1.4.2 데이터로 첫 화면 (390×844, 2026-12-23)')
        seed(page, url, SEED)
        ok(page.locator('#grid .day').count() == 35, '2026년 12월 그리드 35칸 (5주)')
        ok(page.inner_text('#ymText') == '2026. 12', '헤더 연월 = 2026. 12')
        ok(page.locator('.hdr .hbtn').count() == 4, '헤더 아이콘 버튼 4개 (≡·메모·공유·요약)')
        ok(page.locator('#tabbar button').count() == 5, '하단 탭 5개')
        ok('on' in (page.get_attribute('#tabbar button[data-tab="cal"]', 'class') or ''), '달력 탭 활성')
        ok(page.locator('.wdays span').all_inner_texts() == ['일', '월', '화', '수', '목', '금', '토'], '요일 헤더 일~토')
        ok(cell(page, '2026-12-01') == '야' and cell(page, '2026-12-22') == '비' and cell(page, '2026-12-25') == '주',
           '기존 sc.d.* 근무값 유지 (1일 야, 22일 비, 25일 주)')
        ok(page.evaluate("() => !!localStorage.getItem('sc.cfg') && !!localStorage.getItem('sc.team') && !!localStorage.getItem('sc.ocr.name')"),
           '기존 저장 키(sc.cfg·sc.team·sc.ocr.name) 그대로 남음')
        ok(page.locator('#grid .day.out').count() > 0, '인접 월 날짜 흐림 칸 존재')
        ok(page.get_attribute('.day[data-key="2026-12-23"]', 'class').find('sel') >= 0, '오늘(23일)이 선택일로 강조')
        ok(page.inner_text('.day[data-key="2026-12-09"] .lunar') == '11.1' and
           page.inner_text('.day[data-key="2026-12-23"] .lunar') == '11.15', '음력 11.1(9일)·11.15(23일)')
        ok(page.inner_text('.day[data-key="2026-12-25"] .holname') == '성탄절' and
           page.inner_text('.day[data-key="2027-01-01"] .holname') == '1월1일', '공휴일 리본 (25 성탄절 · 1 1월1일)')
        styles = page.evaluate("""() => {
          const g = (sel) => { const el = document.querySelector(sel); if (!el) return null; const s = getComputedStyle(el);
            return {bg:s.backgroundColor, color:s.color, br:s.borderRadius, w:el.getBoundingClientRect().width, h:el.getBoundingClientRect().height}; };
          return { ju:g('.day[data-key="2026-12-05"] .badge'), ya:g('.day[data-key="2026-12-01"] .badge'),
                   bi:g('.day[data-key="2026-12-02"] .badge'), selBg:g('.day[data-key="2026-12-23"]') };
        }""")
        ok(styles['ju']['bg'] == 'rgb(255, 214, 0)' and styles['ju']['color'] == 'rgb(17, 24, 39)' and
           styles['ju']['br'] == '999px', '주 : 노란 원(#FFD600) + 진한 글자')
        ok(styles['ya']['bg'] == 'rgb(51, 53, 58)' and styles['ya']['color'] == 'rgb(255, 255, 255)',
           '야 : 다크 차콜 원(#33353A) + 흰 글자')
        ok(styles['bi']['bg'] == 'rgba(0, 0, 0, 0)' and styles['bi']['color'] == 'rgb(229, 72, 77)',
           '비 : 원 없이 붉은 글씨(#E5484D)')
        ok(styles['selBg']['bg'] == 'rgb(232, 242, 255)', '선택일 연한 하늘색 배경')
        ok(page.locator('.day[data-key="2026-12-22"] .mdot').count() == 1, '메모 있는 날 표시 점')
        ok(page.locator('#mmemoTxt').is_visible() and '성탄절' in page.inner_text('#mmemoTxt'), '월별 메모 바에 저장된 메모 표시')
        ok(page.locator('#fab').is_visible(), '파란 원형 FAB 표시')

        lay = page.evaluate("""() => {
          const r = (s) => { const el = document.querySelector(s); if (!el) return null; const b = el.getBoundingClientRect(); return {w:b.width, h:b.height, top:b.top, bottom:b.bottom}; };
          const hb = Array.from(document.querySelectorAll('.hbtn')).map(el => el.getBoundingClientRect().width);
          const tb = Array.from(document.querySelectorAll('#tabbar button')).map(el => Math.round(el.getBoundingClientRect().height));
          return { doc:document.documentElement.scrollWidth, win:window.innerWidth, inner:window.innerHeight,
                   grid:r('#grid'), memo:r('#mmemoBar'), tab:r('#tabbar'), day:r('.day'), hb:Math.min(...hb), tb:Math.min(...tb) };
        }""")
        ok(lay['doc'] <= lay['win'], '390px 가로 넘침 없음 (doc=%d)' % lay['doc'])
        ok(abs(lay['grid']['bottom'] - lay['memo']['top']) < 1.5, '달력이 화면을 꽉 채움 (grid.bottom=%d, memo.top=%d)' % (lay['grid']['bottom'], lay['memo']['top']))
        ok(lay['day']['w'] >= 44 and lay['day']['h'] >= 44, '날짜 칸 ≥44px (%.1f×%.1f)' % (lay['day']['w'], lay['day']['h']))
        ok(lay['hb'] >= 44, '헤더 버튼 ≥44px (%.1f)' % lay['hb'])
        ok(lay['tb'] >= 44, '탭 버튼 높이 ≥44px (%d)' % lay['tb'])
        ok(not page.evaluate("() => document.documentElement.scrollHeight > window.innerHeight + 1"), '첫 화면 세로 스크롤 없음')
        shot(page, 'after-main-390x844.png')

        print('== 2) 스와이프 달 이동 (v1.4.2 유지)')
        page.evaluate(SWIPE_JS, {'sel': '#grid .day[data-key="2026-12-15"]', 'dx': -90, 'dy': 4})
        page.wait_for_timeout(250)
        ok(page.inner_text('#ymText') == '2027. 01', '왼쪽 스와이프 → 다음 달 2027. 01 (%s)' % page.inner_text('#ymText'))
        ok(page.locator('.day[data-key="2027-01-01"]').count() == 1 and cell(page, '2027-01-01') == '주', '그리드가 2027년 1월로 바뀜')
        ok(page.locator('.day.sel').count() == 0, '다른 달에서는 선택 해제')
        page.evaluate(SWIPE_JS, {'sel': '#grid .day[data-key="2027-01-15"]', 'dx': 90, 'dy': 0})
        page.wait_for_timeout(250)
        ok(page.inner_text('#ymText') == '2026. 12' and page.get_attribute('.day.sel', 'data-key') == '2026-12-23',
           '오른쪽 스와이프 → 12월 복귀 + 오늘 다시 선택')
        page.evaluate(SWIPE_JS, {'sel': '#grid .day[data-key="2026-12-15"]', 'dx': -20, 'dy': 0})
        page.evaluate(SWIPE_JS, {'sel': '#grid .day[data-key="2026-12-15"]', 'dx': -90, 'dy': 90})
        page.wait_for_timeout(200)
        ok(page.inner_text('#ymText') == '2026. 12', '짧은 이동·대각선은 달을 바꾸지 않음')
        page.wait_for_timeout(500)  # 스와이프 직후 400ms 클릭 가드가 지나길 기다린다

        print('== 3) 날짜 편집 · 메모 · 원래대로')
        page.click('.day[data-key="2026-12-20"]')
        page.wait_for_timeout(450)
        ok(page.locator('#sheet.on').count() == 1, '날짜 시트 열림')
        ok(page.get_attribute('.day[data-key="2026-12-20"]', 'class').find('sel') >= 0, '누른 날이 선택일로 강조')
        page.click('#opts .opt[data-code="휴"]')
        page.fill('#memoBox', '연차')
        page.dispatch_event('#memoBox', 'change')
        page.click('#sheetDone')
        page.wait_for_timeout(300)
        ok(cell(page, '2026-12-20') == '휴', '20일을 휴무로 변경')
        page.reload(wait_until='load')
        page.wait_for_timeout(400)
        ok(cell(page, '2026-12-20') == '휴', '새로고침 후에도 유지')
        page.click('.day[data-key="2026-12-20"]')
        page.wait_for_timeout(300)
        page.click('#clearDay')
        page.click('#sheetDone')
        page.wait_for_timeout(300)
        ok(cell(page, '2026-12-20') == '비', '원래대로 → 패턴값(비) 복원 (실제 %s)' % cell(page, '2026-12-20'))
        page.click('.day[data-key="2026-12-20"]')
        page.wait_for_timeout(300)
        page.evaluate(SWIPE_JS, {'sel': '#sheet', 'dx': -80, 'dy': 0})
        page.wait_for_timeout(250)
        ok(page.inner_text('#sheetTitle') == '12월 21일', '시트 왼쪽 스와이프 → 다음 날 (21일)')
        page.click('#sheetDone')

        print('== 4) 월별 메모 시트 · 메모 탭')
        page.click('#mmemoBar')
        page.wait_for_timeout(300)
        ok(page.locator('#mmemoSheet.on').count() == 1, '월별 메모 시트 열림')
        page.fill('#mmemoBox', '25일 성탄절 주간 근무 · 연말 정산 · 29일 야간')
        page.click('#mmemoSave')
        page.wait_for_timeout(250)
        ok('연말 정산' in page.inner_text('#mmemoTxt'), '월별 메모 저장 → 바로 아래 바에 표시')
        page.click('#tabbar button[data-tab="memo"]')
        page.wait_for_timeout(250)
        ok(page.locator('#scrMemo.on').count() == 1 and '연말 정산' in page.input_value('#memoTabBox'), '메모 탭에 월별 메모 표시')
        ok(page.locator('#memoList button').count() >= 2 and '3층 배전반' in page.inner_text('#memoList'), '일별 메모 목록 표시')
        shot(page, 'after-memo-tab-390x844.png')
        page.click('#tabbar button[data-tab="cal"]')

        print('== 5) 요약 시트 · 달 선택')
        page.click('#statsBtn')
        page.wait_for_timeout(300)
        ok(page.locator('#statsSheet.on').count() == 1, '요약 시트 열림')
        ok(page.inner_text('#nextOffD') == '내일' and '야간' in page.inner_text('#todayChip'), '다음 비번 내일 · 오늘 야간 근무 칩')
        st = page.inner_text('#stats').replace('\n', ' ')
        ok('주간' in st and '야간' in st, '이 달 집계 표시 (%s)' % st[:40])
        page.click('#statsClose')
        page.wait_for_timeout(200)
        page.click('#ymBtn')
        page.wait_for_timeout(300)
        ok(page.locator('#monthSheet.on').count() == 1, '달 선택 시트 열림')
        page.click('#mpNext')
        page.wait_for_timeout(200)
        ok(page.inner_text('#ymText') == '2027. 01', '달 선택 › → 2027. 01')
        page.click('#mpToday')
        page.wait_for_timeout(200)
        ok(page.inner_text('#ymText') == '2026. 12', '오늘로 돌아오기')

        print('== 6) 공유 시트 · 캡쳐 옵션 · PNG 생성')
        page.click('#shareBtn')
        page.wait_for_timeout(320)
        ok(page.locator('#shareSheet.on').count() == 1, '공유 시트 열림')
        ok(page.locator('#shareLinkRow').is_visible() and page.locator('#shareCaptureRow').is_visible() and page.locator('#shareTeamRow').is_visible(),
           '링크로 보내기 · 캡쳐로 보내기 · 동료 근무표 3행')
        shot(page, 'after-share-sheet-390x844.png')
        page.click('#shareCaptureRow')
        page.wait_for_timeout(320)
        ok(page.locator('#capSheet.on').count() == 1, '캡쳐 옵션 시트 열림')
        ok(page.get_attribute('#capSticker', 'aria-checked') == 'true' and page.get_attribute('#capMemo', 'aria-checked') == 'false',
           '스티커 포함 기본 ON · 메모 포함 기본 OFF')
        ok(page.inner_text('#capLabelVal') == '기본', '라벨 기본값 = 기본')
        shot(page, 'after-capture-options-390x844.png')
        page.click('#capMeBtn')
        page.wait_for_timeout(450)
        ok(page.locator('#capPrevSheet.on').count() == 1, '브라우저: 캡쳐 미리보기 시트 열림')
        cap1 = save_capture(page, 'after-capture-default-2026-12.png')
        ok(cap1 is not None and cap1['w'] == 1080 and cap1['png'] == (1080, cap1['h']), 'PNG 1080px 폭 (%s×%s, %d bytes)' % (cap1['w'], cap1['h'], cap1['bytes']))
        ok(cap1['fn'] == '교대근무표_2026-12.png', '파일명 %s' % cap1['fn'])
        shot(page, 'after-capture-preview-390x844.png')
        page.click('#capPrevClose')
        page.wait_for_timeout(250)

        page.click('#shareBtn'); page.wait_for_timeout(250)
        page.click('#shareCaptureRow'); page.wait_for_timeout(250)
        page.click('#capMemo'); page.click('#capSticker')
        page.wait_for_timeout(150)
        ok(page.get_attribute('#capMemo', 'aria-checked') == 'true' and page.get_attribute('#capSticker', 'aria-checked') == 'false',
           '메모 ON · 스티커 OFF 토글')
        page.click('#capMeBtn'); page.wait_for_timeout(450)
        cap2 = save_capture(page, 'after-capture-memo-nosticker-2026-12.png')
        ok(cap2 and cap2['w'] == 1080 and cap2['h'] > cap1['h'], '메모 포함 PNG 생성 (높이 %s → %s)' % (cap1['h'], cap2['h']))
        page.click('#capPrevClose'); page.wait_for_timeout(250)

        page.click('#shareBtn'); page.wait_for_timeout(250)
        page.click('#shareCaptureRow'); page.wait_for_timeout(250)
        page.click('#capMemo'); page.click('#capSticker')   # 되돌리기: 스티커 ON 메모 OFF
        page.click('#capLabelRow'); page.wait_for_timeout(120)
        ok(page.inner_text('#capLabelVal') == '이름', '라벨 → 이름')
        page.click('#capMeBtn'); page.wait_for_timeout(450)
        cap3 = save_capture(page, 'after-capture-label-name-2026-12.png')
        ok(cap3 and cap3['w'] == 1080, '라벨=이름 PNG 생성')
        page.click('#capPrevClose'); page.wait_for_timeout(250)
        page.evaluate("() => { document.querySelectorAll('#capLabelRow').forEach(function(){}) }")

        print('== 7) 링크로 보내기 (요약 글)')
        page.evaluate("""() => { Object.defineProperty(navigator, 'share', { configurable: true, value: (d) => { window.__shared = d; return Promise.resolve(); } }); }""")
        page.click('#tabbar button[data-tab="team"]')
        page.wait_for_timeout(300)
        ok(page.locator('#scrTeam.on').count() == 1, '공유·동료 탭 열림')
        page.click('#teamLink')
        page.wait_for_timeout(250)
        stext = page.evaluate("() => window.__shared && window.__shared.text || ''")
        ok('2026년 12월 교대근무표' in stext and '주 ' in stext and 'shift-calendar' in stext, '공유 요약 글 내용 (%s)' % stext.replace('\n', ' / ')[:80])
        shot(page, 'after-team-tab-390x844.png')

        print('== 8) 동료 근무표 추가 · 동료 캡쳐')
        page.click('#colAddBtn')
        page.wait_for_timeout(320)
        ok(page.locator('#colleagueSheet.on').count() == 1, '동료 추가 시트 열림')
        page.fill('#colName', '김동료')
        page.click('#colPatterns [data-colcycle="주야비휴"]')
        page.fill('#colStart', '2026-12-01')
        page.dispatch_event('#colStart', 'change')
        page.click('#colCodes [data-colcode="주"]')
        page.click('#colSave')
        page.wait_for_timeout(320)
        ok('김동료' in page.inner_text('#teamList'), '동료 목록에 김동료 표시')
        page.click('#shareBtn'); page.wait_for_timeout(250)
        page.click('#shareCaptureRow'); page.wait_for_timeout(250)
        page.click('#capLabelRow'); page.click('#capLabelRow'); page.wait_for_timeout(120)  # 이름 → 없음 → 기본
        ok(page.inner_text('#capLabelVal') == '기본', '라벨 되돌림 = 기본')
        page.click('#capTeamBtn'); page.wait_for_timeout(320)
        ok(page.locator('#colPickSheet.on').count() == 1 and '김동료' in page.inner_text('#colPickList'), '동료 근무 선택 시트에 저장된 동료 표시')
        page.click('#colPickList [data-colpick]')
        page.wait_for_timeout(450)
        cap4 = save_capture(page, 'after-capture-colleague-kim-2026-12.png')
        ok(cap4 and cap4['w'] == 1080 and '김동료' in cap4['fn'], '동료 근무 PNG 생성 (%s, %dx%d)' % (cap4['fn'], cap4['w'], cap4['h']))
        page.click('#capPrevClose'); page.wait_for_timeout(250)

        print('== 9) 도구 탭 · 테마(다크) · 메뉴 · 할 일 · OCR · FAB')
        page.click('#tabbar button[data-tab="tools"]')
        page.wait_for_timeout(280)
        ok(page.locator('#scrTools.on').count() == 1 and '주·주·야·비' in page.inner_text('#patCardDesc'), '도구 탭에 현재 패턴 표시')
        shot(page, 'after-tools-tab-390x844.png')
        page.click('#toolPattern'); page.wait_for_timeout(320)
        ok(page.locator('#setSheet.on').count() == 1, '패턴 설정 시트 열림 (기존 기능 유지)')
        page.click('#setClose'); page.wait_for_timeout(250)
        page.click('#themeRock [data-theme-set="dark"]'); page.wait_for_timeout(200)
        ok(page.evaluate("() => document.documentElement.getAttribute('data-theme')") == 'dark', '다크 테마 적용')
        page.click('#tabbar button[data-tab="cal"]'); page.wait_for_timeout(250)
        shot(page, 'after-main-dark-390x844.png')
        page.click('#tabbar button[data-tab="tools"]'); page.wait_for_timeout(200)
        page.click('#themeRock [data-theme-set="light"]'); page.wait_for_timeout(200)
        page.click('#tabbar button[data-tab="cal"]'); page.wait_for_timeout(200)

        page.click('#tabbar button[data-tab="todo"]'); page.wait_for_timeout(250)
        page.fill('#todoInput', '야간 점검')
        page.click('#todoForm button[type="submit"]'); page.wait_for_timeout(200)
        ok('야간 점검' in page.inner_text('#todoList'), '할 일 추가')
        page.click('#todoList li:last-child .chk'); page.wait_for_timeout(150)
        ok('on' in (page.get_attribute('#todoList li:last-child .chk', 'class') or ''), '할 일 완료 표시')
        shot(page, 'after-todo-tab-390x844.png')

        page.click('#tabbar button[data-tab="cal"]'); page.wait_for_timeout(200)
        page.click('#menuBtn'); page.wait_for_timeout(320)
        ok(page.locator('#drawer.on').count() == 1, '≡ 메뉴 서랍 열림')
        shot(page, 'after-menu-drawer-390x844.png')
        page.click('#menuWidget'); page.wait_for_timeout(320)
        ok(page.locator('#widgetSheet.on').count() == 1, '메뉴 → 위젯 안내 시트')
        page.click('#widgetClose'); page.wait_for_timeout(200)

        page.click('#fab'); page.wait_for_timeout(320)
        ok(page.locator('#ocrScreen.on').count() == 1, 'FAB → 사진 OCR 화면 (기존 기능 유지)')
        shot(page, 'after-ocr-screen-390x844.png')
        page.click('#ocrClose'); page.wait_for_timeout(200)
        ok(page.evaluate("() => typeof window.__shiftOcr.classify === 'function' && window.__shiftOcr.classify('비') === '비'"),
           'OCR 판별 함수 정상')

        print('== 10) 6주 달(2027. 05) · 360/320 폭')
        page.click('#ymBtn'); page.wait_for_timeout(250)
        for _ in range(5):
            page.click('#mpNext'); page.wait_for_timeout(80)
        page.click('#monthClose'); page.wait_for_timeout(250)
        ok(page.inner_text('#ymText') == '2027. 05' and page.locator('#grid .day').count() == 42, '2027년 5월 = 6주 42칸')
        lay6 = page.evaluate("""() => { const g=document.querySelector('#grid').getBoundingClientRect(); const m=document.querySelector('#mmemoBar').getBoundingClientRect(); const d=document.querySelector('.day').getBoundingClientRect(); return {gb:g.bottom, mt:m.top, ch:d.height}; }""")
        ok(abs(lay6['gb'] - lay6['mt']) < 1.5 and lay6['ch'] >= 70, '6주 달도 화면을 꽉 채움 (칸 높이 %.1f)' % lay6['ch'])
        shot(page, 'after-main-6rows-2027-05.png')
        page.click('#ymBtn'); page.wait_for_timeout(200); page.click('#mpToday'); page.wait_for_timeout(200)

        for (w, h, name) in [(360, 800, 'after-main-360x800.png'), (320, 800, 'after-main-320x800.png')]:
            c2 = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, has_touch=True, is_mobile=True,
                               user_agent='Mozilla/5.0 (Linux; Android 14; SM-A520) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Mobile Safari/537.36')
            c2.add_init_script(FIXED_JS)
            p2 = c2.new_page()
            e2 = []
            p2.on('pageerror', lambda e: e2.append(str(e)))
            seed(p2, url, SEED)
            m = p2.evaluate("""() => ({doc:document.documentElement.scrollWidth, win:window.innerWidth,
                over: Array.from(document.querySelectorAll('body *')).filter(el => el.getBoundingClientRect().right > window.innerWidth + 1.5).slice(0,3).map(el => el.className || el.tagName),
                day: (function(){const r=document.querySelector('.day').getBoundingClientRect(); return {w:r.width,h:r.height};})(),
                hb: Math.min(...Array.from(document.querySelectorAll('.hbtn')).map(el => el.getBoundingClientRect().width)),
                grid: document.querySelector('#grid').getBoundingClientRect().bottom, memo: document.querySelector('#mmemoBar').getBoundingClientRect().top})""")
            ok(m['doc'] <= m['win'] and not m['over'], '%dpx 가로 넘침 없음 (doc=%d, over=%s)' % (w, m['doc'], m['over']))
            ok(m['day']['w'] >= 44 and m['hb'] >= 44, '%dpx 터치 영역 ≥44px (칸 %.1f, 헤더 %.1f)' % (w, m['day']['w'], m['hb']))
            ok(abs(m['grid'] - m['memo']) < 1.5, '%dpx 달력이 화면을 꽉 채움' % w)
            ok(not e2, '%dpx JS 에러 0' % w)
            shot(p2, name)
            # 공휴일 리본이 잘리지 않는지(성탄절 글자 폭)
            hw = p2.evaluate("""() => { const e=document.querySelector('.day[data-key="2026-12-25"] .holname'); return {sw:e.scrollWidth, cw:e.clientWidth, txt:e.textContent}; }""")
            ok(hw['sw'] <= hw['cw'] + 1, '%dpx 공휴일 리본 글자 잘림 없음 (%s %d/%d)' % (w, hw['txt'], hw['sw'], hw['cw']))
            c2.close()

        print('== 11) 첫 실행 온보딩 · 패턴 적용 · 모든 기록 지우기')
        c3 = b.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True)
        c3.add_init_script(FIXED_JS)
        p3 = c3.new_page()
        e3 = []
        p3.on('pageerror', lambda e: e3.append(str(e)))
        p3.goto(url, wait_until='load'); p3.wait_for_timeout(500)
        ok(p3.locator('#onboard.on').count() == 1, '첫 실행에 온보딩 표시')
        p3.fill('#obStart', '2026-12-01'); p3.dispatch_event('#obStart', 'change')
        p3.click('.patcard[data-cycle="주주야비"]'); p3.click('.chipbtn[data-code="주"]'); p3.click('#obGo')
        p3.wait_for_timeout(400)
        ok(not p3.locator('#onboard.on').count() and cell(p3, '2026-12-04') == '비' and cell(p3, '2026-12-05') == '주',
           '온보딩 패턴(주주야비) 적용 → 4일 비, 5일 주')
        p3.click('#menuBtn'); p3.wait_for_timeout(300)
        p3.click('#patOpen'); p3.wait_for_timeout(350)
        p3.click('#setReset'); p3.wait_for_timeout(150)
        ok('정말' in p3.inner_text('#setReset'), '모든 기록 지우기 1차 확인')
        p3.click('#setReset'); p3.wait_for_timeout(400)
        ok(p3.locator('#onboard.on').count() == 1, '지우면 온보딩이 다시 뜬다')
        left = p3.evaluate("() => Object.keys(localStorage).filter(k => k.indexOf('sc.') === 0).length")
        ok(left == 0, 'localStorage sc.* 키 0개 (남은 %d)' % left)
        p3.click('#obSkip'); p3.wait_for_timeout(300)
        ok(not e3, '온보딩 흐름 JS 에러 0')
        c3.close()

        ok(not errs, '메인 흐름 JS/콘솔 에러 0 (발견 %d)' % len(errs))
        for e in errs[:6]:
            print('        ', e)
        ok(not reqs, '외부 요청 0 (발견 %d)' % len(reqs))
        for r in reqs[:4]:
            print('        ', r)
        ctx.close()
        b.close()
    httpd.shutdown()
    print('\n=== %s ===' % ('전부 통과' if not fails else '실패 %d건' % len(fails)))
    for f in fails:
        print(' -', f)
    raise SystemExit(1 if fails else 0)


if __name__ == '__main__':
    main()
