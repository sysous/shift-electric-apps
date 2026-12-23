#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""찬양팀 다이어리 v1.0.0 — 독립 검수 2: UI · 레이아웃 · 반응형 · 접근성.

  · 320 / 360 / 390 / 768px: 모든 탭 · 콘티 상세 · 곡 상세(이조) · 폼 · 시트 · 목록의 가로 오버플로 0
  · 라이트/다크 모드 모두 확인 · prefers-color-scheme: auto 가 기기 다크 설정을 따름
  · 하단 탭 라벨 6개가 잘리지 않음 (scrollWidth ≤ clientWidth)
  · 접근성: 모든 버튼이 이름(text/aria-label)을 가짐 · 입력칸에 placeholder/aria-label/연결 라벨
  · 터치 크기: 하단 탭 ≥ 44px · 주 버튼 ≥ 44px · 일반 버튼 ≥ 38px · 입력칸 ≥ 40px · 파트 버튼 ≥ 44px
  · 색 대비(WCAG 2.1) — 라이트/다크 토큰 쌍 계산
  · 스크린샷 16장 이상 720×1280 확인 (test-worship-app.py 산출물)

실행: LD_LIBRARY_PATH=/workspace/work/syslibs/usr/lib/x86_64-linux-gnu \
        python3 worship-team-kit/tools/review-2-ui.py
"""
import os
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from PIL import Image
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
APPS = os.path.dirname(KIT)
SHOTS = os.path.join(KIT, "screenshots")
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
    handler = partial(QuietHandler, directory=APPS)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, "http://127.0.0.1:%d/worship-team/" % port


MOCK_DATE = r"""
(function(){
  var _Date = Date;
  var FIXED = new _Date('2026-12-23T09:30:00+09:00').getTime();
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

SEED_JS = r"""
(function(){
  function set(k, v){ localStorage.setItem('wt.' + k, JSON.stringify(v)); }
  function emptyChecks(o){ var c = {}; ['인도','보컬','일렉','어쿠스틱','건반','베이스','드럼','음향·자막'].forEach(function(p){ c[p] = !!o[p]; }); return c; }
  set('settings', { theme: 'light' });
  set('songs', [
    { id:'s1', title:'빛으로 비추시네', artist:'어노인팅', origKey:'G', perfKey:'D', bpm:72, meter:'4/4', chords:'V1  G  D/F#  Em  C\nCoro  C  G  Am  F', memo:'2절 후 브릿지 한 번 더', link:'https://example.com/sheet', createdAt:1, updatedAt:4 },
    { id:'s2', title:'주 은혜임을', artist:'마커스', origKey:'G', perfKey:'G', bpm:68, meter:'4/4', chords:'V  G  D  Em  C', memo:'', link:'', createdAt:2, updatedAt:3 },
    { id:'s3', title:'오신 주', artist:'WELOVE', origKey:'A', perfKey:'A', bpm:76, meter:'3/4', chords:'V  A  E  F#m  D', memo:'', link:'', createdAt:3, updatedAt:2 },
    { id:'s4', title:'은혜의 물결', artist:'소진영', origKey:'E', perfKey:'E', bpm:80, meter:'4/4', chords:'V  E  B  C#m  A', memo:'', link:'', createdAt:4, updatedAt:1 }
  ]);
  set('services', [
    { id:'v1', date:'2026-12-27', time:'11:00', kind:'주일 2부', title:'송년 주일 · 성탄 감사', leader:'김하늘', notes:'성찬식 · 청년부 찬양',
      items:[
        { id:'i1', type:'찬양', songId:'s1', title:'빛으로 비추시네', key:'D', bpm:72, minutes:5, note:'1절·후렴 반복' },
        { id:'i2', type:'기도', songId:'', title:'대표 기도', key:'', bpm:0, minutes:2, note:'' },
        { id:'i3', type:'찬양', songId:'s2', title:'주 은혜임을', key:'G', bpm:68, minutes:5, note:'' },
        { id:'i4', type:'말씀', songId:'', title:'말씀 선포', key:'', bpm:0, minutes:25, note:'' }
      ],
      rehearsal:{ at:'12/26 (토) 19:30', memo:'2절 앞 브릿지에서 인도 신호 · 드럼 필인 줄이기', checks: emptyChecks({ '인도':true, '건반':true, '드럼':true }), good:'1곡 인도와 밴드 호흡이 좋았어요', improve:'3곡 전주 시 반반주 볼륨 조금 낮추기' },
      createdAt:1, updatedAt:2 },
    { id:'v2', date:'2026-12-30', time:'19:30', kind:'수요 예배', title:'연말 감사 수요 예배', leader:'이은혜', notes:'',
      items:[
        { id:'i5', type:'찬양', songId:'s2', title:'주 은혜임을', key:'G', bpm:68, minutes:5, note:'' },
        { id:'i6', type:'말씀', songId:'', title:'수요 말씀', key:'', bpm:0, minutes:25, note:'' }
      ],
      rehearsal:{ at:'', memo:'', checks: emptyChecks({}), good:'', improve:'' }, createdAt:2, updatedAt:3 }
  ]);
  set('roster', [
    { id:'r1', date:'2026-12-27', kind:'주일 2부', role:'인도', name:'김하늘', note:'대타', createdAt:1 },
    { id:'r2', date:'2026-12-27', kind:'주일 2부', role:'건반', name:'이은혜', note:'', createdAt:2 },
    { id:'r3', date:'2026-12-27', kind:'주일 2부', role:'드럼', name:'박서준', note:'', createdAt:3 },
    { id:'r4', date:'2026-12-30', kind:'수요 예배', role:'인도', name:'김하늘', note:'', createdAt:4 }
  ]);
})();
"""

OVERFLOW_JS = """() => {
  const w = window.innerWidth;
  const doc = document.documentElement;
  let bad = [];
  for (const el of document.querySelectorAll('body *')) {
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
      if (!clipped) bad.push((el.tagName + '.' + (typeof el.className === 'string' ? el.className : '')).slice(0, 60));
    }
  }
  return { sw: doc.scrollWidth, bw: document.body.scrollWidth, w: w, bad: bad.slice(0, 5) };
}"""


def overflow_ok(page):
    info = page.evaluate(OVERFLOW_JS)
    return info["sw"] <= info["w"] and info["bw"] <= info["w"] and not info["bad"], info


def hex_to_rgb(h):
    h = h.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def luminance(rgb):
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (f(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = luminance(hex_to_rgb(a)), luminance(hex_to_rgb(b))
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def main():
    srv, url = start_server()
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={"width": 360, "height": 640}, device_scale_factor=2, locale="ko-KR")
        page = ctx.new_page()
        page.add_init_script(MOCK_DATE)
        page.goto(url)
        page.evaluate(SEED_JS)
        page.reload()
        page.wait_for_timeout(450)

        # ── 1) 뷰포트별 오버플로 ─────────────────────────────────────
        for wpx in (320, 360, 390, 768):
            page.set_viewport_size({"width": wpx, "height": 720})
            page.wait_for_timeout(180)
            bad = []
            for t in ("today", "conti", "songs", "rehearsal", "roster", "settings"):
                page.click('.tab[data-tab="%s"]' % t)
                page.wait_for_timeout(200)
                okk, info = overflow_ok(page)
                if not okk:
                    bad.append((t, info["bad"] or info["sw"]))
            check(not bad, "%dpx 모든 탭 가로 오버플로 0 %s" % (wpx, bad[:1] if bad else ""))
            if wpx in (320, 360):
                # 콘티 상세 · 곡 상세 · 폼 · 시트
                page.click('.tab[data-tab="conti"]'); page.wait_for_timeout(180)
                if page.locator('[data-act="conti-back"]').count():
                    page.click('[data-act="conti-back"]'); page.wait_for_timeout(180)
                page.click('.sv-row[data-id="v1"]'); page.wait_for_timeout(240)
                okk, info = overflow_ok(page)
                check(okk, "%dpx 콘티 상세 오버플로 0 %s" % (wpx, info["bad"][:1] if not okk else ""))
                page.click('[data-act="svc-new"]') if False else None
                page.click('.tab[data-tab="songs"]'); page.wait_for_timeout(180)
                if page.locator('[data-act="song-back"]').count():
                    page.click('[data-act="song-back"]'); page.wait_for_timeout(160)
                page.click('.song-card[data-id="s1"]'); page.wait_for_timeout(220)
                page.click('[data-act="tp-up"]'); page.wait_for_timeout(150)
                okk, info = overflow_ok(page)
                check(okk, "%dpx 곡 상세(이조 +1) 오버플로 0 %s" % (wpx, info["bad"][:1] if not okk else ""))
                page.click('[data-act="song-edit"]'); page.wait_for_timeout(200)
                okk, info = overflow_ok(page)
                check(okk, "%dpx 곡 수정 폼 오버플로 0 %s" % (wpx, info["bad"][:1] if not okk else ""))
                page.click('[data-act="song-cancel"]'); page.wait_for_timeout(150)
                page.click('.tab[data-tab="settings"]'); page.wait_for_timeout(180)
                page.click('[data-act="widget-help"]'); page.wait_for_timeout(200)
                okk, info = overflow_ok(page)
                check(okk, "%dpx 시트(위젯 도움말) 오버플로 0 %s" % (wpx, info["bad"][:1] if not okk else ""))
                page.click('[data-act="sheet-close"]'); page.wait_for_timeout(120)

        page.set_viewport_size({"width": 360, "height": 640})
        page.wait_for_timeout(150)

        # ── 2) 테마 · 다크 ───────────────────────────────────────────
        page.click('.tab[data-tab="settings"]'); page.wait_for_timeout(150)
        page.click('[data-act="set-theme"][data-theme="dark"]'); page.wait_for_timeout(200)
        bad = []
        for t in ("today", "conti", "songs", "rehearsal", "roster", "settings"):
            page.click('.tab[data-tab="%s"]' % t); page.wait_for_timeout(180)
            okk, info = overflow_ok(page)
            if not okk:
                bad.append(t)
        check(not bad, "360px 다크 모든 탭 가로 오버플로 0 %s" % (bad or ""))
        dark_bg = page.evaluate("() => getComputedStyle(document.documentElement).getPropertyValue('--paper').trim()")
        check(dark_bg == "#0c0c15", "다크 테마 --paper 적용 (%s)" % dark_bg)
        page.click('.tab[data-tab="settings"]'); page.wait_for_timeout(150)
        page.click('[data-act="set-theme"][data-theme="light"]'); page.wait_for_timeout(180)

        # prefers-color-scheme: auto
        page.click('[data-act="set-theme"][data-theme="auto"]'); page.wait_for_timeout(160)
        page.emulate_media(color_scheme="dark"); page.wait_for_timeout(200)
        auto_paper = page.evaluate("() => getComputedStyle(document.documentElement).getPropertyValue('--paper').trim()")
        check(auto_paper == "#0c0c15", "auto 테마 — 기기 다크 설정을 따름 (%s)" % auto_paper)
        page.emulate_media(color_scheme="light"); page.wait_for_timeout(180)
        auto_paper2 = page.evaluate("() => getComputedStyle(document.documentElement).getPropertyValue('--paper').trim()")
        check(auto_paper2 == "#f4f3ee", "auto 테마 — 기기 라이트 설정을 따름 (%s)" % auto_paper2)
        page.click('[data-act="set-theme"][data-theme="light"]'); page.wait_for_timeout(160)

        # ── 3) 하단 탭 라벨 잘림 ─────────────────────────────────────
        for wpx in (320, 360):
            page.set_viewport_size({"width": wpx, "height": 640}); page.wait_for_timeout(150)
            clipped = page.evaluate("""() => Array.from(document.querySelectorAll('.tab span')).filter(s => s.scrollWidth > s.clientWidth + 1).map(s => s.textContent)""")
            check(not clipped, "%dpx 하단 탭 라벨 6개 잘림 없음 %s" % (wpx, clipped or ""))

        # ── 4) 터치 크기 ─────────────────────────────────────────────
        page.set_viewport_size({"width": 360, "height": 640}); page.wait_for_timeout(150)
        page.click('.tab[data-tab="today"]'); page.wait_for_timeout(180)
        th = page.evaluate("() => Math.min(...Array.from(document.querySelectorAll('.tab')).map(b => b.getBoundingClientRect().height))")
        check(th >= 44, "하단 탭 높이 ≥ 44px (%.0f)" % th)
        hh = page.evaluate("() => Math.min(...Array.from(document.querySelectorAll('.hero-actions .btn')).map(b => b.getBoundingClientRect().height))")
        check(hh >= 44, "히어로 주 버튼 높이 ≥ 44px (%.0f)" % hh)
        ib = page.evaluate("() => Math.min(...Array.from(document.querySelectorAll('header.top .icon-btn')).map(b => b.getBoundingClientRect().height))")
        check(ib >= 44, "상단 아이콘 버튼 높이 ≥ 44px (%.0f)" % ib)
        page.click('.tab[data-tab="rehearsal"]'); page.wait_for_timeout(200)
        pb = page.evaluate("() => Math.min(...Array.from(document.querySelectorAll('.part-btn')).map(b => b.getBoundingClientRect().height))")
        check(pb >= 44, "리허설 파트 버튼 높이 ≥ 44px (%.0f)" % pb)
        page.click('.tab[data-tab="songs"]'); page.wait_for_timeout(200)
        page.click('.song-card[data-id="s1"]'); page.wait_for_timeout(200)
        tp = page.evaluate("() => Math.min(...Array.from(document.querySelectorAll('.tp-btns button')).map(b => b.getBoundingClientRect().height))")
        check(tp >= 40, "이조 ± 버튼 높이 ≥ 40px (%.0f)" % tp)
        mb = page.evaluate("() => Math.min(...Array.from(document.querySelectorAll('.metro-ctl .btn')).map(b => b.getBoundingClientRect().height))")
        check(mb >= 44, "메트로놈 시작 버튼 높이 ≥ 44px (%.0f)" % mb)
        page.click('.tab[data-tab="settings"]'); page.wait_for_timeout(200)
        gen_btn = page.evaluate("() => Math.min(...Array.from(document.querySelectorAll('.btn')).filter(b => b.getBoundingClientRect().height > 0).map(b => b.getBoundingClientRect().height))")
        check(gen_btn >= 38, "일반 버튼 최소 높이 ≥ 38px (%.0f)" % gen_btn)
        ins = page.evaluate("() => Math.min(...Array.from(document.querySelectorAll('.search-wrap input, input[type=text], input[type=date], input[type=time], input[type=number], textarea')).filter(b => b.getBoundingClientRect().height > 0).map(b => b.getBoundingClientRect().height))")
        check(ins >= 40, "입력칸 최소 높이 ≥ 40px (%.0f)" % ins)

        # ── 5) 접근성 이름 ───────────────────────────────────────────
        unnamed = []
        for t in ("today", "conti", "songs", "rehearsal", "roster", "settings"):
            page.click('.tab[data-tab="%s"]' % t); page.wait_for_timeout(180)
            got = page.evaluate("""() => Array.from(document.querySelectorAll('button')).filter(b => {
              const r = b.getBoundingClientRect(); if (r.width === 0 || r.height === 0) return false;
              const txt = (b.innerText || '').trim(); const al = b.getAttribute('aria-label') || ''; return !txt && !al;
            }).map(b => (b.dataset.act || b.className || 'button')).slice(0, 5)""")
            unnamed.extend([(t, x) for x in got])
        check(not unnamed, "모든 버튼이 접근성 이름(텍스트/aria-label)을 가짐 %s" % (unnamed[:3] if unnamed else ""))
        # 입력칸 접근성
        page.click('.tab[data-tab="songs"]'); page.wait_for_timeout(180)
        if page.locator('[data-act="song-back"]').count():
            page.click('[data-act="song-back"]'); page.wait_for_timeout(150)
        page.click('.vhead [data-act="song-new"]'); page.wait_for_timeout(200)
        no_label = page.evaluate("""() => Array.from(document.querySelectorAll('input, select, textarea')).filter(el => {
          const r = el.getBoundingClientRect(); if (r.width === 0 || r.height === 0) return false;
          if (el.getAttribute('aria-label') || el.getAttribute('placeholder')) return false;
          if (el.closest('label') && (el.closest('label').innerText || '').trim()) return false;
          return true;
        }).map(el => el.tagName + ':' + (el.dataset.bind || el.dataset.change || '')).slice(0, 5)""")
        check(not no_label, "입력칸이 라벨/placeholder/aria-label 을 가짐 %s" % (no_label or ""))
        page.click('[data-act="song-cancel"]'); page.wait_for_timeout(150)

        # ── 6) 색 대비 ───────────────────────────────────────────────
        def tokens():
            return page.evaluate("""() => { const cs = getComputedStyle(document.documentElement);
              const g = n => cs.getPropertyValue('--' + n).trim();
              return { card: g('card'), card2: g('card-2'), paper: g('paper'), ink: g('ink'), ink2: g('ink-2'), ink3: g('ink-3'),
                       violet: g('violet'), amber: g('amber'), blue: g('blue'), red: g('red'), teal: g('teal'), primaryBg: g('primary-bg'), primaryFg: g('primary-fg') }; }""")

        for theme in ("light", "dark"):
            page.click('.tab[data-tab="settings"]'); page.wait_for_timeout(120)
            page.click('[data-act="set-theme"][data-theme="%s"]' % theme); page.wait_for_timeout(180)
            tk = tokens()
            for key, label, th in (("ink", "본문 잉크", 7.0), ("ink2", "보조 잉크", 4.5), ("ink3", "뮤트 잉크", 4.5),
                                   ("violet", "바이올렛 악센트", 4.5), ("amber", "앰버 악센트", 4.5),
                                   ("blue", "블루 악센트", 4.5), ("red", "레드 악센트", 4.5), ("teal", "틸 악센트", 4.5)):
                c = contrast(tk[key], tk["card"])
                check(c >= th, "%s 모드 — %s 대비 %.2f (≥ %.1f)" % ("라이트" if theme == "light" else "다크", label, c, th))
            c2 = contrast(tk["primaryFg"], tk["primaryBg"])
            check(c2 >= 4.5, "%s 모드 — 주 버튼 흰 글자 대비 %.2f" % ("라이트" if theme == "light" else "다크", c2))
            c3 = contrast(tk["ink2"], tk["card2"])
            check(c3 >= 4.5, "%s 모드 — 보조 잉크 on 카드2 대비 %.2f" % ("라이트" if theme == "light" else "다크", c3))
        page.click('[data-act="set-theme"][data-theme="light"]'); page.wait_for_timeout(150)

        # ── 7) 스크린샷 규격 ─────────────────────────────────────────
        files = sorted(f for f in os.listdir(SHOTS) if f.startswith("phone-") and f.endswith(".png"))
        ok_sizes = all(Image.open(os.path.join(SHOTS, f)).size == (720, 1280) for f in files)
        check(len(files) >= 16 and ok_sizes, "스크린샷 %d장 · 모두 720×1280" % len(files))

        ctx.close()
        b.close()
    srv.shutdown()

    fails = [m for ok, m in RESULTS if not ok]
    print("\n==== 독립 검수 2: %d / %d PASS · %d FAIL ====" % (len(RESULTS) - len(fails), len(RESULTS), len(fails)))
    if fails:
        for f in fails:
            print("  - " + f)
        sys.exit(1)


if __name__ == "__main__":
    main()
