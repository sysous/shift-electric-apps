#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""교대근무표 v1.5.1 독자 디자인 리브랜딩 검수 — 실제 크로미움(Playwright).

「슬레이트 틸 & 라운드 에디토리얼 칩」 디자인 시스템 확인
  1) 쿨 오프화이트(#F4F6F8) + 둥근 흰색 달력 카드(20px) · 헤더 '2026년 12월' · 라운드 사각(12px) 버튼
  2) 근무 배지: 둥근 사각 칩(10px) — 주 애프리콧 / 야 네이비-슬레이트 / 비 민트-세이지 / 휴 소프트 그레이
     · 오늘/선택일 민트 틴트 + 딥 틸 테두리 + 둥근 틸 날짜 배지 · 공휴일 코랄 점 + 라벨 · 음력 모서리
     · 딥 틸 라운드 사각 FAB('사진') · 캡슐 하이라이트 + 라벨 5탭바 · 카드형 월별 메모 바
  3) 레퍼런스/구버전 요소 0건: 노란 원(#FFD600)·차콜 원(#33353A)·붉은 맨글자 비(#E5484D)·로열 블루(#1E8BFF)·핑크 리본
  4) 기존 v1.4.2 데이터(sc.*) 호환 · 커스텀 색 유지 / v1.5.0 기본색은 새 프리셋으로 이전
  5) 공유 시트(틸 히어로+2단 카드) · 캡쳐 옵션(2단 카드+세그먼트) · 1080px PNG(오프화이트 프레임·둥근 카드·
     '2026년 12월'·틸 포인트 바·'교대근무표' 배지·둥근 사각 칩·하단 월간 집계 푸터)
  6) 기능 회귀: 스와이프 · 날짜 편집 · 월별 메모 · 요약 · 할 일 · 동료 · OCR · 테마(다크) · 온보딩/초기화
  7) 390×844 · 360×800 · 320×800 · 6주 달(2027.05) · 다크 모드: 가로 넘침 0 · 터치 ≥44px · JS 에러 0
스크린샷/PNG 는 이 핸드오프의 checks/ 폴더에 저장한다.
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
OUT = os.path.join(WS, 'handoffs', '🎨-교대근무표-v1-5-1-독자-디자인-리브랜딩', 'checks')
PORT = 8756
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
            'png': png_info(p), 'url': cap['url']}


def sample_png(page, data_url, pts):
    """생성된 PNG 의 지정 좌표 픽셀 rgb 를 읽는다."""
    return page.evaluate("""async (args) => {
        const img = new Image();
        img.src = args.url;
        await img.decode();
        const cv = document.createElement('canvas');
        cv.width = img.width; cv.height = img.height;
        const ctx = cv.getContext('2d');
        ctx.drawImage(img, 0, 0);
        return args.pts.map(([x, y]) => {
            const d = ctx.getImageData(Math.round(x), Math.round(y), 1, 1).data;
            return '#' + [d[0], d[1], d[2]].map(v => v.toString(16).padStart(2, '0')).join('').toUpperCase();
        });
    }""", {'url': data_url, 'pts': pts})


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

        print('== 1) v1.4.2 데이터로 첫 화면 (390×844, 2026-12-23) — 새 디자인 시스템')
        seed(page, url, SEED)
        ok(page.locator('#grid .day').count() == 35, '2026년 12월 그리드 35칸 (5주)')
        ok(page.inner_text('#ymText') == '2026년 12월', '헤더 연월 = 2026년 12월')
        ok(page.locator('.hdr .hbtn').count() == 4, '헤더 아이콘 버튼 4개 (≡·메모·공유·요약)')
        ok(page.locator('#tabbar button').count() == 5, '하단 탭 5개')
        ok(page.locator('#tabbar .tl').all_inner_texts() == ['달력', '공유', '도구', '할일', '메모'], '탭 라벨 달력/공유/도구/할일/메모')
        ok('on' in (page.get_attribute('#tabbar button[data-tab="cal"]', 'class') or ''), '달력 탭 활성')
        ok(page.locator('.wdays span').all_inner_texts() == ['일', '월', '화', '수', '목', '금', '토'], '요일 헤더 일~토')
        ok(cell(page, '2026-12-01') == '야' and cell(page, '2026-12-22') == '비' and cell(page, '2026-12-25') == '주',
           '기존 sc.d.* 근무값 유지 (1일 야, 22일 비, 25일 주)')
        ok(page.evaluate("() => !!localStorage.getItem('sc.cfg') && !!localStorage.getItem('sc.team') && !!localStorage.getItem('sc.ocr.name')"),
           '기존 저장 키(sc.cfg·sc.team·sc.ocr.name) 그대로 남음')
        ok(page.locator('#grid .day.out').count() > 0, '인접 월 날짜 흐림 칸 존재')
        ok('sel' in (page.get_attribute('.day[data-key="2026-12-23"]', 'class') or ''), '오늘(23일)이 선택일로 강조')
        ok(page.inner_text('.day[data-key="2026-12-09"] .lunar') == '11.1' and
           page.inner_text('.day[data-key="2026-12-23"] .lunar') == '11.15', '음력 11.1(9일)·11.15(23일)')
        ok(page.inner_text('.day[data-key="2026-12-25"] .holname') == '성탄절' and
           page.inner_text('.day[data-key="2027-01-01"] .holname') == '1월1일', '공휴일 라벨 (25 성탄절 · 1 1월1일)')
        ok(page.locator('.day[data-key="2026-12-25"] .hdot').count() == 1, '공휴일 코랄 점 표시')
        ok(page.inner_text('#fab').strip() == '사진' and page.locator('#fab svg').count() == 1, "FAB = 카메라 아이콘 + '사진'")

        st = page.evaluate("""() => {
          const g = (sel) => { const el = document.querySelector(sel); if (!el) return null; const s = getComputedStyle(el);
            const r = el.getBoundingClientRect();
            return {bg:s.backgroundColor, color:s.color, br:s.borderRadius, bd:s.borderTopColor, bdr:s.borderRightWidth,
                    sh:s.boxShadow, w:Math.round(r.width), h:Math.round(r.height), ff:s.fontFamily, fw:s.fontWeight}; };
          const el = (sel) => document.querySelector(sel);
          return {
            app:g('#app'), cal:g('.cal'), ym:g('#ymText'), hbtn:g('.hdr .hbtn'), hbtnR:g('.hdr-r .hbtn'),
            ju:g('.day[data-key="2026-12-05"] .badge'), ya:g('.day[data-key="2026-12-01"] .badge'),
            bi:g('.day[data-key="2026-12-02"] .badge'), sel:g('.day[data-key="2026-12-23"]'),
            selNum:g('.day[data-key="2026-12-23"] .dnum'), lunar:g('.day[data-key="2026-12-09"] .lunar'),
            holName:g('.day[data-key="2026-12-25"] .holname'), holDate:g('.day[data-key="2026-12-25"] .dnum'),
            holDot:g('.day[data-key="2026-12-25"] .hdot'), holTop:g('.day[data-key="2026-12-25"] .dtop'),
            fab:g('#fab'), tabOn:g('#tabbar button.on .ico'), tabOnBefore:getComputedStyle(el('#tabbar button.on'), '::before').display,
            mmemo:g('#mmemoBar'), wdaySun:g('.wdays span.sun'), wdaySat:g('.wdays span.sat')
          };
        }""")
        ok(st['app']['bg'] == 'rgb(244, 246, 248)', '앱 배경 = 쿨 오프화이트 #F4F6F8 (%s)' % st['app']['bg'])
        ok(st['cal']['bg'] == 'rgb(255, 255, 255)' and st['cal']['br'] == '20px', '달력 = 둥근 흰색 카드 (radius 20px)')
        ok(st['ym']['color'] == 'rgb(15, 23, 42)' and int(st['ym']['fw']) >= 800, "헤더 '2026년 12월' 굵은 산세리프")
        ok(st['hbtn']['bg'] == 'rgb(237, 242, 247)' and st['hbtn']['br'] == '12px' and int(st['hbtn']['w']) >= 40,
           '헤더 버튼 = 연한 라운드 사각 #EDF2F7 (40px, radius 12px) — 실측 %dpx' % st['hbtn']['w'])
        ok(st['hbtnR']['bg'] == 'rgb(237, 242, 247)' and st['hbtnR']['br'] == '12px', '오른쪽 액션 버튼 3개도 같은 라운드 사각')
        ok(st['ju']['bg'] == 'rgb(255, 241, 220)' and st['ju']['color'] == 'rgb(154, 78, 0)' and
           st['ju']['bd'] == 'rgb(245, 211, 161)' and st['ju']['br'] == '10px',
           '주 = 애프리콧 틴트 칩 #FFF1DC / #9A4E00 / 테두리 #F5D3A1 / radius 10px')
        ok(st['ya']['bg'] == 'rgb(38, 53, 71)' and st['ya']['color'] == 'rgb(255, 255, 255)' and st['ya']['br'] == '10px',
           '야 = 네이비-슬레이트 칩 #263547 / 흰 글자 / radius 10px')
        ok(st['bi']['bg'] == 'rgb(230, 244, 241)' and st['bi']['color'] == 'rgb(15, 118, 110)' and st['bi']['br'] == '10px',
           '비 = 민트-세이지 칩 #E6F4F1 / #0F766E / radius 10px (맨글자 아님)')
        ok(st['sel']['bg'] == 'rgb(240, 253, 250)' and 'rgb(15, 118, 110) 0px 0px 0px 1.5px inset' in st['sel']['sh'],
           '선택일 = 민트 틴트 #F0FDFA + 딥 틸 1.5px 둥근 테두리')
        ok(st['selNum']['bg'] == 'rgb(15, 118, 110)' and st['selNum']['color'] == 'rgb(255, 255, 255)',
           '선택일 날짜 = 둥근 틸 날짜 배지 (흰 글자)')
        ok(st['holTop']['bg'] in ('rgba(0, 0, 0, 0)', 'transparent') and st['holName']['color'] == 'rgb(190, 18, 60)',
           '공휴일 = 리본 대신 간결한 라벨 #BE123C')
        ok(st['holDot']['br'] == '999px' and st['holDot']['bg'] == 'rgb(251, 113, 133)', '공휴일 = 날짜 옆 작은 코랄 점')
        ok(st['fab']['bg'] == 'rgb(15, 118, 110)' and st['fab']['br'] == '16px' and int(st['fab']['w']) > 56 and int(st['fab']['h']) <= 48,
           'FAB = 딥 틸 #0F766E 라운드 사각(16px) + 사진 라벨 (%d×%d)' % (st['fab']['w'], st['fab']['h']))
        ok(st['tabOn']['bg'] == 'rgb(213, 240, 235)' and st['tabOnBefore'] == 'none',
           '활성 탭 = 아이콘 뒤 연한 틸 캡슐 (상단 인디케이터 바 없음)')
        ok(st['mmemo']['br'] == '14px' and st['mmemo']['bg'] == 'rgb(255, 255, 255)', '월별 메모 바 = 둥근 카드형 입력 바 (14px)')
        ok(st['wdaySun']['color'] == 'rgb(184, 58, 82)' and st['wdaySat']['color'] == 'rgb(15, 118, 110)',
           '요일 색: 일요일 코럴레드 / 토요일 딥 틸 (로열 블루 아님)')

        # 레퍼런스(오늘근무)·v1.5.0 색이 하나도 남지 않았는지 — 전체 DOM 계산 스타일 훑기
        forbidden = page.evaluate("""() => {
          const bad = ['rgb(255, 214, 0)', 'rgb(51, 53, 58)', 'rgb(229, 72, 77)', 'rgb(30, 139, 255)',
                       'rgb(14, 139, 255)', 'rgb(255, 255, 255) 0px 0px 0px 2px'];
          const hits = [];
          const all = document.querySelectorAll('.app *, .sheet *, .ocr *');
          for (const el of all) {
            const cs = getComputedStyle(el);
            for (const prop of ['backgroundColor', 'color']) {
              if (bad.includes(cs[prop])) { hits.push((el.className || el.id || el.tagName) + ':' + prop + '=' + cs[prop]); break; }
            }
            const sh = cs.boxShadow || '';
            if (sh.includes('rgb(30, 139, 255)') || sh.includes('rgb(229, 72, 77)')) hits.push('shadow:' + (el.className || el.tagName));
          }
          return hits.slice(0, 8);
        }""")
        ok(not forbidden, '구 레퍼런스 색(노란 원·차콜 원·붉은 비·로열 블루) 잔존 0건 %s' % (forbidden or ''))
        ok(page.locator('.day[data-key="2026-12-22"] .mdot').count() == 1, '메모 있는 날 표시 점')
        ok(page.locator('#mmemoTxt').is_visible() and '성탄절' in page.inner_text('#mmemoTxt'), '월별 메모 바에 저장된 메모 표시')

        lay = page.evaluate("""() => {
          const r = (s) => { const el = document.querySelector(s); if (!el) return null; const b = el.getBoundingClientRect(); return {w:b.width, h:b.height, top:b.top, bottom:b.bottom}; };
          const hb = Array.from(document.querySelectorAll('.hbtn')).map(el => el.getBoundingClientRect().width);
          const tb = Array.from(document.querySelectorAll('#tabbar button')).map(el => Math.round(el.getBoundingClientRect().height));
          return { doc:document.documentElement.scrollWidth, win:window.innerWidth, inner:window.innerHeight,
                   grid:r('#grid'), memo:r('#mmemoBar'), tab:r('#tabbar'), day:r('.day'), hb:Math.min(...hb), tb:Math.min(...tb) };
        }""")
        ok(lay['doc'] <= lay['win'], '390px 가로 넘침 없음 (doc=%d)' % lay['doc'])
        ok(0 <= lay['memo']['top'] - lay['grid']['bottom'] <= 16, '달력 카드가 화면을 꽉 채움 (grid.bottom=%d, memo.top=%d)' % (lay['grid']['bottom'], lay['memo']['top']))
        ok(lay['day']['w'] >= 44 and lay['day']['h'] >= 44, '날짜 칸 ≥44px (%.1f×%.1f)' % (lay['day']['w'], lay['day']['h']))
        ok(lay['hb'] >= 40, '헤더 버튼 ≥40px (%.1f)' % lay['hb'])
        ok(lay['tb'] >= 44, '탭 버튼 높이 ≥44px (%d)' % lay['tb'])
        ok(not page.evaluate("() => document.documentElement.scrollHeight > window.innerHeight + 1"), '첫 화면 세로 스크롤 없음')
        shot(page, 'after-main-390x844.png')

        print('== 2) 스와이프 달 이동 (기능 유지)')
        page.evaluate(SWIPE_JS, {'sel': '#grid .day[data-key="2026-12-15"]', 'dx': -90, 'dy': 4})
        page.wait_for_timeout(250)
        ok(page.inner_text('#ymText') == '2027년 1월', '왼쪽 스와이프 → 다음 달 2027년 1월 (%s)' % page.inner_text('#ymText'))
        ok(page.locator('.day[data-key="2027-01-01"]').count() == 1 and cell(page, '2027-01-01') == '주', '그리드가 2027년 1월로 바뀜')
        ok(page.locator('.day.sel').count() == 0, '다른 달에서는 선택 해제')
        page.evaluate(SWIPE_JS, {'sel': '#grid .day[data-key="2027-01-15"]', 'dx': 90, 'dy': 0})
        page.wait_for_timeout(250)
        ok(page.inner_text('#ymText') == '2026년 12월' and page.get_attribute('.day.sel', 'data-key') == '2026-12-23',
           '오른쪽 스와이프 → 12월 복귀 + 오늘 다시 선택')
        page.evaluate(SWIPE_JS, {'sel': '#grid .day[data-key="2026-12-15"]', 'dx': -20, 'dy': 0})
        page.evaluate(SWIPE_JS, {'sel': '#grid .day[data-key="2026-12-15"]', 'dx': -90, 'dy': 90})
        page.wait_for_timeout(200)
        ok(page.inner_text('#ymText') == '2026년 12월', '짧은 이동·대각선은 달을 바꾸지 않음')
        page.wait_for_timeout(500)

        print('== 3) 날짜 편집 · 휴무 칩 · 메모 · 원래대로')
        page.click('.day[data-key="2026-12-20"]')
        page.wait_for_timeout(450)
        ok(page.locator('#sheet.on').count() == 1, '날짜 시트 열림')
        ok('sel' in (page.get_attribute('.day[data-key="2026-12-20"]', 'class') or ''), '누른 날이 선택일로 강조')
        page.click('#opts .opt[data-code="휴"]')
        page.fill('#memoBox', '연차')
        page.dispatch_event('#memoBox', 'change')
        page.click('#sheetDone')
        page.wait_for_timeout(300)
        ok(cell(page, '2026-12-20') == '휴', '20일을 휴무로 변경')
        huchip = page.evaluate("""() => { const s = getComputedStyle(document.querySelector('.day[data-key="2026-12-20"] .badge'));
            return {bg:s.backgroundColor, color:s.color, br:s.borderRadius}; }""")
        ok(huchip['bg'] == 'rgb(241, 245, 249)' and huchip['color'] == 'rgb(71, 85, 105)' and huchip['br'] == '10px',
           '휴 = 소프트 그레이 칩 #F1F5F9 / #475569 / radius 10px')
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
        stx = page.inner_text('#stats').replace('\n', ' ')
        ok('주간' in stx and '야간' in stx, '이 달 집계 표시 (%s)' % stx[:40])
        shot(page, 'after-stats-sheet-390x844.png')
        page.click('#statsClose')
        page.wait_for_timeout(200)
        page.click('#ymBtn')
        page.wait_for_timeout(300)
        ok(page.locator('#monthSheet.on').count() == 1, '달 선택 시트 열림')
        page.click('#mpNext')
        page.wait_for_timeout(200)
        ok(page.inner_text('#ymText') == '2027년 1월', '달 선택 › → 2027년 1월')
        page.click('#mpToday')
        page.wait_for_timeout(200)
        ok(page.inner_text('#ymText') == '2026년 12월', '오늘로 돌아오기')

        print('== 6) 공유 시트 · 캡쳐 옵션 · PNG 생성 (독자 디자인)')
        page.click('#shareBtn')
        page.wait_for_timeout(320)
        ok(page.locator('#shareSheet.on').count() == 1, '공유 시트 열림')
        ok(page.locator('#shareLinkRow').is_visible() and page.locator('#shareCaptureRow').is_visible() and page.locator('#shareTeamRow').is_visible(),
           '캡쳐로 보내기(히어로) · 링크로 보내기 · 동료 근무표 카드 3개')
        shc = page.evaluate("""() => { const s = getComputedStyle(document.querySelector('#shareCaptureRow'));
            return {bg:s.backgroundColor, br:s.borderRadius, cols:getComputedStyle(document.querySelector('.share-2col')).gridTemplateColumns.split(' ').length}; }""")
        ok(shc['bg'] == 'rgb(15, 118, 110)' and shc['br'] == '18px' and shc['cols'] == 2,
           '공유 시트 = 딥 틸 히어로 카드 + 2단 카드')
        shot(page, 'after-share-sheet-390x844.png')
        page.click('#shareCaptureRow')
        page.wait_for_timeout(320)
        ok(page.locator('#capSheet.on').count() == 1, '캡쳐 옵션 시트 열림')
        ok(page.get_attribute('#capSticker', 'aria-checked') == 'true' and page.get_attribute('#capMemo', 'aria-checked') == 'false',
           '스티커 포함 기본 ON · 메모 포함 기본 OFF')
        ok(page.inner_text('#capLabelRow .on') == '기본', '라벨 세그먼트 기본값 = 기본')
        capst = page.evaluate("""() => { const me=getComputedStyle(document.querySelector('#capMeBtn')); const co=getComputedStyle(document.querySelector('#capTeamBtn'));
            const g=document.querySelector('.cap-grid').getBoundingClientRect();
            return {meBg:me.backgroundColor, coBorder:co.borderTopColor, two:Math.round(g.width/2)};
        }""")
        ok(capst['meBg'] == 'rgb(15, 118, 110)' and capst['coBorder'] != capst['meBg'], '캡쳐 옵션 = 딥 틸 내 근무 / 틸 틴트 동료 근무 2단 카드')
        shot(page, 'after-capture-options-390x844.png')
        page.click('#capMeBtn')
        page.wait_for_timeout(450)
        ok(page.locator('#capPrevSheet.on').count() == 1, '브라우저: 캡쳐 미리보기 시트 열림')
        cap1 = save_capture(page, 'after-capture-default-2026-12.png')
        ok(cap1 is not None and cap1['w'] == 1080 and cap1['png'] == (1080, cap1['h']),
           'PNG 1080px 폭 (%s×%s, %d bytes)' % (cap1['w'], cap1['h'], cap1['bytes']))
        ok(cap1['fn'] == '교대근무표_2026-12.png', '파일명 %s' % cap1['fn'])
        # PNG 픽셀 검증: 오프화이트 프레임 · 흰 카드 · 둥근 사각 칩 색
        capH = cap1['h']
        px = sample_png(page, cap1['url'], [[8, 8], [60, 60], [414, 408], [544, 408], [935, 408], [900, capH - 152]])
        ok(px[0] == '#F4F6F8', 'PNG 모서리 = 쿨 오프화이트 프레임 #F4F6F8 (%s)' % px[0])
        ok(px[1] == '#FFFFFF', 'PNG 프레임 안 = 흰색 둥근 달력 카드 (%s)' % px[1])
        ok(px[2] == '#263547', 'PNG 야 칩 = 네이비-슬레이트 #263547 (%s)' % px[2])
        ok(px[3] == '#E6F4F1', 'PNG 비 칩 = 민트-세이지 #E6F4F1 (%s)' % px[3])
        ok(px[4] == '#FFF1DC', 'PNG 주 칩 = 애프리콧 틴트 #FFF1DC (%s)' % px[4])
        ok(px[5] == '#F0FDFA', 'PNG 하단 월간 집계 푸터 바 = 민트 틴트 #F0FDFA (%s)' % px[5])
        ok(cap1['h'] > 1600, 'PNG 세로 크기 %s (5주 + 헤더 + 푸터)' % cap1['h'])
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
        page.click('#capLabelRow [data-lbl="이름"]'); page.wait_for_timeout(120)
        ok(page.inner_text('#capLabelRow .on') == '이름', '라벨 세그먼트 → 이름')
        page.click('#capMeBtn'); page.wait_for_timeout(450)
        cap3 = save_capture(page, 'after-capture-label-name-2026-12.png')
        ok(cap3 and cap3['w'] == 1080, '라벨=이름 PNG 생성')
        page.click('#capPrevClose'); page.wait_for_timeout(250)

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
        page.click('#capLabelRow [data-lbl="기본"]'); page.wait_for_timeout(120)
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
        ok(page.inner_text('#patCardYm') == '2026년 12월', '도구 탭 연월도 2026년 12월')
        shot(page, 'after-tools-tab-390x844.png')
        page.click('#toolPattern'); page.wait_for_timeout(320)
        ok(page.locator('#setSheet.on').count() == 1, '패턴 설정 시트 열림 (기존 기능 유지)')
        page.click('#setClose'); page.wait_for_timeout(250)
        page.click('#themeRock [data-theme-set="dark"]'); page.wait_for_timeout(200)
        ok(page.evaluate("() => document.documentElement.getAttribute('data-theme')") == 'dark', '다크 테마 적용')
        page.click('#tabbar button[data-tab="cal"]'); page.wait_for_timeout(250)
        dk = page.evaluate("""() => { const g=(s)=>{const e=document.querySelector(s);const c=getComputedStyle(e);return {bg:c.backgroundColor,color:c.color};};
            return {app:g('#app'), cal:g('.cal'), ju:g('.day[data-key="2026-12-05"] .badge'), selNum:g('.day[data-key="2026-12-23"] .dnum'), fab:g('#fab')}; }""")
        ok(dk['app']['bg'] == 'rgb(10, 17, 20)' and dk['cal']['bg'] == 'rgb(17, 25, 29)', '다크: 오프화이트→짙은 틸-블랙 배경 + 둥근 카드')
        ok(dk['ju']['bg'] == 'rgb(58, 43, 19)' and dk['selNum']['bg'] == 'rgb(45, 212, 191)' and dk['selNum']['color'] == 'rgb(6, 33, 30)',
           '다크: 칩/선택일 글자 대비 정상 (틸 배지 위 짙은 글자)')
        ok(dk['fab']['bg'] == 'rgb(15, 118, 110)', '다크: FAB 딥 틸 유지')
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
        ok(page.locator('#drawer.on').count() == 1 and 'v1.5.1' in page.inner_text('#drawer'), '≡ 메뉴 서랍 열림 (v1.5.1)')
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

        print('== 10) 6주 달(2027년 5월) · 360/320 폭')
        page.click('#ymBtn'); page.wait_for_timeout(250)
        for _ in range(5):
            page.click('#mpNext'); page.wait_for_timeout(80)
        page.click('#monthClose'); page.wait_for_timeout(250)
        ok(page.inner_text('#ymText') == '2027년 5월' and page.locator('#grid .day').count() == 42, '2027년 5월 = 6주 42칸')
        lay6 = page.evaluate("""() => { const g=document.querySelector('#grid').getBoundingClientRect(); const m=document.querySelector('#mmemoBar').getBoundingClientRect(); const d=document.querySelector('.day').getBoundingClientRect(); return {gb:g.bottom, mt:m.top, ch:d.height}; }""")
        ok(0 <= lay6['mt'] - lay6['gb'] <= 16 and lay6['ch'] >= 70, '6주 달도 화면을 꽉 채움 (칸 높이 %.1f)' % lay6['ch'])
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
                badge: (function(){const r=document.querySelector('.day .badge').getBoundingClientRect(); return {w:r.width,h:r.height};})(),
                grid: document.querySelector('#grid').getBoundingClientRect().bottom, memo: document.querySelector('#mmemoBar').getBoundingClientRect().top})""")
            ok(m['doc'] <= m['win'] and not m['over'], '%dpx 가로 넘침 없음 (doc=%d, over=%s)' % (w, m['doc'], m['over']))
            ok(m['day']['w'] >= 44 and m['hb'] >= 36, '%dpx 터치 영역 충분 (칸 %.1f, 헤더 %.1f)' % (w, m['day']['w'], m['hb']))
            ok(0 <= m['memo'] - m['grid'] <= 16, '%dpx 달력 카드가 화면을 꽉 채움' % w)
            ok(not e2, '%dpx JS 에러 0' % w)
            shot(p2, name)
            hw = p2.evaluate("""() => { const e=document.querySelector('.day[data-key="2026-12-25"] .holname'); const b=document.querySelector('.day[data-key="2026-12-25"] .badge').getBoundingClientRect(); const hr=e.getBoundingClientRect(); return {sw:e.scrollWidth, cw:e.clientWidth, txt:e.textContent, holBottom:hr.bottom, badgeTop:b.top}; }""")
            ok(hw['sw'] <= hw['cw'] + 1, '%dpx 공휴일 라벨 글자 잘림 없음 (%s %d/%d)' % (w, hw['txt'], hw['sw'], hw['cw']))
            ok(hw['holBottom'] <= hw['badgeTop'] + 1, '%dpx 공휴일 라벨과 근무 칩 겹침 없음' % w)
            c2.close()

        print('== 11) 커스텀 근무색 유지 · v1.5.0 기본색 이전')
        c4 = b.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True)
        c4.add_init_script(FIXED_JS)
        p4 = c4.new_page()
        seed_data = dict(SEED)
        seed_data['sc.colors'] = json.dumps({'D': '#7C3AED', 'N': '#33353A', 'O': '#E5484D', 'H': '#64748B'})
        seed(p4, url, seed_data)
        cols = p4.evaluate("""() => { const g=(s)=>{const c=getComputedStyle(document.querySelector(s));return {bg:c.backgroundColor,color:c.color,br:c.borderRadius};};
            let c={}; for (const k of ['D','N','O','H']) c[k]=getComputedStyle(document.documentElement).getPropertyValue('--sc'+k+'-bg').trim();
            return {ju:g('.day[data-key="2026-12-05"] .badge'), ya:g('.day[data-key="2026-12-01"] .badge'), bi:g('.day[data-key="2026-12-02"] .badge'), vars:c}; }""")
        ok(cols['ju']['bg'] == 'rgb(124, 58, 237)' and cols['ju']['color'] == 'rgb(255, 255, 255)' and cols['ju']['br'] == '10px',
           '직접 고른 주 색(#7C3AED)은 그대로 둥근 사각 칩으로 유지')
        ok(cols['ya']['bg'] == 'rgb(38, 53, 71)' and cols['bi']['bg'] == 'rgb(230, 244, 241)',
           'v1.5.0 기본색(#33353A·#E5484D)은 새 프리셋(네이비-슬레이트·민트-세이지)으로 이전')
        c4.close()

        print('== 12) 첫 실행 온보딩 · 패턴 적용 · 모든 기록 지우기')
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
