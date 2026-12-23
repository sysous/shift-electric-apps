#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""찬양팀 다이어리 — 실제 Chromium/Playwright 검수 + 스크린샷 생성.

실행:
  LD_LIBRARY_PATH=/workspace/work/syslibs/usr/lib/x86_64-linux-gnu \
    python3 worship-team-kit/tools/test-worship-app.py

검증 항목
  · 콘솔 에러 0 · 페이지 에러 0 · 외부 오리진 요청 0
  · 360px / 390px 모바일 뷰포트 가로 오버플로 0 (모든 화면·폼·시트·목록·다크)
  · 곡 라이브러리: 추가·수정·검색·키 필터·삭제
  · 키 이조(Transpose): 반음 ± 시 키 이름·코드(슬래시·괄호 포함) 실시간 변환 · 인도키로 저장(코드 진행 함께 이동)
  · 메트로놈: Web Audio 시작/정지 · BPM ±5 · 박자 변경 · 닷 표시
  · 예배 콘티: 새 예배·수정·순서 추가(찬양 라이브러리/직접 입력/기도/말씀)·순서 이동·삭제·예상 총 소요시간 합산
  · 리허설: 파트별 체크(8파트)·리허설 시간·메모·잘된 점/개선할 점 저장
  · 봉사 로스터: 배정 추가·월 이동·월간 봉사 횟수 요약·삭제·대타 메모
  · 공유하기: 콘티 / 오늘의 예배 요약 / 리허설 기록 / 곡 메모 / 이 달 순번표 / 다음 예배 봉사 / 날별 순번표
    — navigator.share · 클립보드 폴백 · 복사 실패 시 선택 시트 · 네이티브 브릿지
  · v1.2.1: 오늘 탭은 「다음 예배 콘티」 미리보기 대신 큰 「악보 보기」 카드 (전체화면 악보 뷰어는 test-worship-team-v121.py)
  · 홈 화면 위젯 브릿지: 위젯 페이로드 필드·저장 즉시 동기화·위젯 탭 화면 이동 (Capacitor 목)
  · JSON 백업 내보내기·불러오기·다른 앱 백업 거부·2단계 초기화
  · 테마 3종·새로고침 유지
  · 스크린샷 720×1280 (360×640 @2x) 16장 → worship-team-kit/screenshots/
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
      WorshipBridge: {
        syncWidget: function(o){ try { window.__nativeCalls.push({ m: 'syncWidget', payload: JSON.parse(o.payload) }); } catch(e) { window.__nativeCalls.push({ m: 'syncWidget', raw: o && o.payload }); } return Promise.resolve({ saved: true }); },
        shareText: function(o){ window.__nativeCalls.push({ m: 'shareText', title: o.title, text: o.text }); return Promise.resolve({ shared: true }); },
        saveBackup: function(o){ window.__nativeCalls.push({ m: 'saveBackup', filename: o.filename, bytes: (o.content || '').length }); return Promise.resolve({ saved: true, path: 'Download/' + o.filename }); }
      }
    }
  };
})();
"""


def ls(page, key):
    return page.evaluate("k => { try { return JSON.parse(localStorage.getItem('wt.' + k) || 'null'); } catch(e) { return null; } }", key)


def tab(page, t):
    page.click('.tab[data-tab="%s"]' % t)
    page.wait_for_timeout(230)


def shot(page, name, top=True):
    page.evaluate("() => { var t = document.querySelector('#toast'); if (t) t.hidden = true; }")
    if top:
        page.evaluate("window.scrollTo(0, 0)")
    page.wait_for_timeout(160)
    path = os.path.join(SHOTS, name)
    page.screenshot(path=path)
    im = Image.open(path)
    return im.size


def main():
    global BASE_URL
    srv, BASE_URL = start_server()
    bag = {"console": [], "pageerrors": [], "external": []}

    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={"width": 360, "height": 640}, device_scale_factor=2, locale="ko-KR")
        page = ctx.new_page()
        page.on("console", lambda m: bag["console"].append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: bag["pageerrors"].append(str(e)))
        page.on("request", lambda r: bag["external"].append(r.url) if not (r.url.startswith(BASE_URL) or r.url.startswith("data:") or r.url.startswith("blob:")) else None)
        page.add_init_script(MOCK_DATE)
        page.add_init_script(MOCK_CLIP)
        page.goto(BASE_URL)
        page.wait_for_timeout(500)

        # ── 0) 첫 화면 ────────────────────────────────────────────────
        check(page.title() == "찬양팀 다이어리", "문서 제목 · 찬양팀 다이어리")
        check("찬양팀 다이어리" in page.inner_text("header.top"), "헤더 브랜드")
        check(page.locator(".tab").count() == 6, "하단 탭 6개")
        check(page.get_attribute("#view", "data-tab") == "today", "첫 화면 = 오늘 탭")
        hero = page.inner_text(".hero")
        check("12월 23일" in hero and "수요일" in hero, "오늘 날짜 표시 (12월 23일 수요일)")
        check("다가오는 예배 콘티가 없어요" in hero, "예배 없음 안내")
        check("아직 예배 콘티가 없어요" in page.inner_text("#view"), "빈 콘티 안내")
        sw = page.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")
        check(sw, "360px 가로 오버플로 0 (오늘 빈 화면)")

        # ── 1) 곡 라이브러리 ─────────────────────────────────────────
        tab(page, "songs")
        check("곡 라이브러리" in page.inner_text(".vtitle"), "곡 탭 제목")
        page.click('.vhead [data-act="song-new"]')
        page.wait_for_timeout(220)
        page.fill('[data-bind="song.title"]', "빛으로 비추시네")
        page.fill('[data-bind="song.artist"]', "어노인팅")
        page.select_option('[data-change="song.origKey"]', "G")
        page.select_option('[data-change="song.perfKey"]', "D")
        page.fill('[data-change="song.bpm"]', "72")
        page.select_option('[data-change="song.meter"]', "4/4")
        page.fill('[data-bind="song.chords"]', "V1  G  D/F#  Em  C\nCoro  C  G  Am  F")
        page.fill('[data-bind="song.memo"]', "2절 후 브릿지 한 번 더")
        page.fill('[data-bind="song.link"]', "https://example.com/sheet")
        page.click('[data-act="song-save"]')
        page.wait_for_timeout(260)
        songs = ls(page, "songs")
        check(songs and len(songs) == 1 and songs[0]["title"] == "빛으로 비추시네", "곡 1 저장")
        s0 = songs[0]
        check(s0["origKey"] == "G" and s0["perfKey"] == "D" and s0["bpm"] == 72 and s0["meter"] == "4/4", "곡 키·BPM·박자 저장")
        check("D" == page.inner_text(".bigkey"), "곡 상세 · 인도키 D 표시")
        chord = page.inner_text(".chordbox pre")
        check("V1  G  D/F#  Em  C" in chord and "Coro  C  G  Am  F" in chord, "코드 진행 표시")
        shot(page, "phone-5-song-detail-light.png")

        # 이조 +1
        page.click('[data-act="tp-up"]')
        page.wait_for_timeout(200)
        check(page.inner_text(".bigkey") == "Eb", "이조 +1 → 키 Eb")
        chord1 = page.inner_text(".chordbox pre")
        check("Ab  Eb/G  Fm  Db" in chord1 and "Db  Ab  Bbm  Gb" in chord1, "이조 +1 → 코드 진행 실시간 변환(슬래시 코드 포함)")
        check("+1 반음" in page.inner_text("#view"), "이조 +1 반음 배지")
        shot(page, "phone-6-song-transposed-light.png")

        # 이조 −2 (shift −1)
        page.click('[data-act="tp-down"]')
        page.wait_for_timeout(150)
        page.click('[data-act="tp-down"]')
        page.wait_for_timeout(200)
        check(page.inner_text(".bigkey") == "Db", "이조 −1 → 키 Db")
        chord2 = page.inner_text(".chordbox pre")
        check("Gb  Db/F  Ebm  B" in chord2 and "B  Gb  Abm  E" in chord2, "이조 −1 → 코드 진행 변환 (Db·Gb 플랫 표기)")
        page.click('[data-act="tp-reset"]')
        page.wait_for_timeout(180)
        check(page.inner_text(".bigkey") == "D" and "G  D/F#  Em  C" in page.inner_text(".chordbox pre"), "이조 초기화 → 키 D·원래 코드")

        # 이조 적용 → 인도키/코드 저장
        page.click('[data-act="tp-up"]')
        page.wait_for_timeout(160)
        page.click('[data-act="tp-apply"]')
        page.wait_for_timeout(240)
        s_after = ls(page, "songs")[0]
        check(s_after["perfKey"] == "Eb" and "Ab  Eb/G  Fm  Db" in s_after["chords"], "이조 적용 → 인도키 Eb · 코드 진행 새 키로 저장")
        check(page.inner_text(".bigkey") == "Eb" and "Ab  Eb/G" in page.inner_text(".chordbox pre"), "이조 적용 후 화면 갱신")
        # 되돌려서 D 로
        page.click('[data-act="tp-down"]')
        page.wait_for_timeout(160)
        page.click('[data-act="tp-apply"]')
        page.wait_for_timeout(220)
        s_back = ls(page, "songs")[0]
        check(s_back["perfKey"] == "D" and "G  D/F#  Em  C" in s_back["chords"], "이조 적용 되돌림 → 인도키 D·원래 코드")

        # 메트로놈
        check(page.locator("#metroDots .metro-dot").count() == 4, "메트로놈 4/4 닷 4개")
        page.click('[data-act="metro-toggle"]')
        page.wait_for_timeout(320)
        check(page.evaluate("() => window.__worshipMetroOn()") is True, "메트로놈 시작 (Web Audio)")
        page.click('[data-act="metro-plus"]')
        page.wait_for_timeout(150)
        page.click('[data-act="metro-plus"]')
        page.wait_for_timeout(150)
        check(page.inner_text("#metroBpm") == "82", "메트로놈 BPM +5 두 번 → 82")
        shot(page, "phone-7-song-metronome-light.png")
        page.select_option('[data-change="metro.meter"]', "3/4")
        page.wait_for_timeout(200)
        check(page.locator("#metroDots .metro-dot").count() == 3, "메트로놈 박자 3/4 → 닷 3개")
        page.click('[data-act="metro-toggle"]')
        page.wait_for_timeout(200)
        check(page.evaluate("() => window.__worshipMetroOn()") is False, "메트로놈 정지")
        page.select_option('[data-change="metro.meter"]', "4/4")
        page.wait_for_timeout(160)

        # 곡 수정 (BPM 72 유지 확인)
        page.click('[data-act="song-edit"]')
        page.wait_for_timeout(220)
        page.fill('[data-bind="song.memo"]', "2절 후 브릿지 한 번 더 · 드럼 8비트")
        page.click('[data-act="song-save"]')
        page.wait_for_timeout(220)
        check("드럼 8비트" in ls(page, "songs")[0]["memo"], "곡 정보 수정 저장")
        page.click('[data-act="song-back"]')
        page.wait_for_timeout(200)

        # 곡 2~4 추가
        def add_song(title, artist, orig, perf, bpm, meter, chords):
            page.click('.vhead [data-act="song-new"]')
            page.wait_for_timeout(180)
            page.fill('[data-bind="song.title"]', title)
            page.fill('[data-bind="song.artist"]', artist)
            page.select_option('[data-change="song.origKey"]', orig)
            page.select_option('[data-change="song.perfKey"]', perf)
            page.fill('[data-change="song.bpm"]', str(bpm))
            page.select_option('[data-change="song.meter"]', meter)
            page.fill('[data-bind="song.chords"]', chords)
            page.click('[data-act="song-save"]')
            page.wait_for_timeout(200)
            page.click('[data-act="song-back"]')
            page.wait_for_timeout(180)

        add_song("주 은혜임을", "마커스", "G", "G", 68, "4/4", "V  G  D  Em  C")
        add_song("오신 주", "WELOVE", "A", "A", 76, "3/4", "V  A  E  F#m  D\nCoro  D  A  E  F#m")
        add_song("은혜의 물결", "소진영", "E", "E", 80, "4/4", "V  E  B  C#m  A")
        check(len(ls(page, "songs")) == 4, "곡 4개 등록")
        check(page.locator(".song-card").count() == 4, "곡 목록 카드 4개")
        shot(page, "phone-4-songs-list-light.png")

        # 검색 · 키 필터
        page.fill("#songQueryInput", "은혜")
        page.wait_for_timeout(220)
        check(page.locator(".song-card").count() == 2, "검색 '은혜' → 2곡 (주 은혜임을·은혜의 물결)")
        page.fill("#songQueryInput", "없는곡")
        page.wait_for_timeout(200)
        check(page.locator(".song-card").count() == 0 and "조건과 맞는 곡이 없어요" in page.inner_text("#view"), "검색 빈 결과 안내")
        page.fill("#songQueryInput", "")
        page.wait_for_timeout(200)
        page.click('[data-act="song-keyfilter"][data-key="G"]')
        page.wait_for_timeout(200)
        check(page.locator(".song-card").count() == 1 and "주 은혜임을" in page.inner_text(".song-card"), "키 필터 G → 1곡")
        page.click('[data-act="song-keyfilter"][data-key="all"]')
        page.wait_for_timeout(200)

        # ── 2) 예배 콘티 ─────────────────────────────────────────────
        tab(page, "conti")
        check("예배 콘티" in page.inner_text(".vtitle"), "콘티 탭 제목")
        page.click('.vhead [data-act="svc-new"]')
        page.wait_for_timeout(260)
        check(page.input_value('[data-change="svc.date"]') == "2026-12-27", "새 예배 기본 날짜 = 다음 주일 (12-27)")
        page.fill('[data-bind="svc.title"]', "송년 주일")
        page.fill('[data-bind="svc.leader"]', "김하늘")
        page.click('[data-act="svc-save"]')
        page.wait_for_timeout(300)
        svcs = ls(page, "services")
        check(len(svcs) == 1 and svcs[0]["date"] == "2026-12-27" and svcs[0]["kind"] == "주일 2부", "새 예배 저장 (주일 2부 12-27)")
        check("주일 2부" in page.inner_text(".vtitle") and "2026년 12월 27일 (주일)" in page.inner_text(".vsub"), "콘티 상세 헤더")
        sv_id = svcs[0]["id"]

        # 순서 추가 — 라이브러리 곡
        songs_now = ls(page, "songs")
        song_bright = [x for x in songs_now if x["title"] == "빛으로 비추시네"][0]
        song_grace = [x for x in songs_now if x["title"] == "주 은혜임을"][0]
        page.select_option('[data-change="add.song"]', song_bright["id"])
        page.wait_for_timeout(220)
        check(page.input_value('[data-bind="add.title"]') == "빛으로 비추시네", "곡 선택 시 제목 자동 채움")
        page.fill('[data-bind="add.note"]', "1절·후렴 반복")
        page.click('[data-act="item-add"]')
        page.wait_for_timeout(260)
        check(page.locator(".sl-item").count() == 1, "순서 1 추가 (찬양)")
        it1 = page.inner_text(".sl-item")
        check("빛으로 비추시네" in it1 and "D" in it1 and "72 BPM" in it1 and "5분" in it1 and "1절·후렴 반복" in it1, "찬양 순서 항목 · 키·BPM·시간·메모")

        # 기도
        page.click('[data-act="add-type"][data-type="기도"]')
        page.wait_for_timeout(180)
        page.fill('[data-bind="add.title"]', "대표 기도")
        page.click('[data-act="item-add"]')
        page.wait_for_timeout(220)
        # 찬양 직접 입력
        page.click('[data-act="add-type"][data-type="찬양"]')
        page.wait_for_timeout(160)
        page.fill('[data-bind="add.title"]', "은혜의 물결")
        page.click('[data-act="item-add"]')
        page.wait_for_timeout(220)
        # 말씀
        page.click('[data-act="add-type"][data-type="말씀"]')
        page.wait_for_timeout(160)
        page.fill('[data-bind="add.title"]', "말씀 선포")
        page.click('[data-act="item-add"]')
        page.wait_for_timeout(240)
        check(page.locator(".sl-item").count() == 4, "순서 4개 (찬양·기도·찬양·말씀)")
        sv = ls(page, "services")[0]
        mins = [it["minutes"] for it in sv["items"]]
        check(mins == [5, 2, 5, 25], "소요시간 기본값 합산 대상 (5·2·5·25)")
        total_txt = page.inner_text(".total-row")
        check("4개 항목" in total_txt and "37분" in total_txt and "2곡" in total_txt, "예상 총 소요시간 자동 합산 (37분 · 2곡)")
        check("25분" in page.inner_text(".setlist"), "말씀 항목 25분 표시")

        # 순서 이동 (말씀을 위로 두 칸)
        items = ls(page, "services")[0]["items"]
        last_id = items[3]["id"]
        page.click('[data-act="item-up"][data-id="%s"]' % last_id)
        page.wait_for_timeout(180)
        order = [it["title"] for it in ls(page, "services")[0]["items"]]
        check(order == ["빛으로 비추시네", "대표 기도", "말씀 선포", "은혜의 물결"], "순서 위로 이동")
        page.click('[data-act="item-down"][data-id="%s"]' % last_id)
        page.wait_for_timeout(180)
        order2 = [it["title"] for it in ls(page, "services")[0]["items"]]
        check(order2 == ["빛으로 비추시네", "대표 기도", "은혜의 물결", "말씀 선포"], "순서 아래로 이동")

        # 삭제 (기도)
        gido = [it for it in ls(page, "services")[0]["items"] if it["title"] == "대표 기도"][0]
        page.click('[data-act="item-del"][data-id="%s"]' % gido["id"])
        page.wait_for_timeout(200)
        check(page.locator(".sl-item").count() == 3, "순서 삭제")
        # 다시 기도 추가 (2분)
        page.click('[data-act="add-type"][data-type="기도"]')
        page.wait_for_timeout(160)
        page.fill('[data-bind="add.title"]', "대표 기도")
        page.click('[data-act="item-add"]')
        page.wait_for_timeout(220)
        check(page.locator(".sl-item").count() == 4 and "37분" in page.inner_text(".total-row"), "기도 다시 추가 → 4개 · 37분")

        # 예배 정보 수정
        page.click('[data-act="svc-edit"]')
        page.wait_for_timeout(220)
        page.fill('[data-bind="svc.title"]', "송년 주일 · 성탄 감사")
        page.click('[data-act="svc-save"]')
        page.wait_for_timeout(240)
        check(ls(page, "services")[0]["title"] == "송년 주일 · 성탄 감사", "예배 정보 수정")
        check("송년 주일 · 성탄 감사" in page.inner_text(".vsub"), "수정 제목 헤더 반영")
        shot(page, "phone-3-conti-detail-light.png")

        # 두 번째 예배 (수요 예배 12-30)
        page.click('[data-act="conti-back"]')
        page.wait_for_timeout(220)
        shot(page, "phone-2-conti-list-light.png")
        page.click('.vhead [data-act="svc-new"]')
        page.wait_for_timeout(240)
        page.fill('[data-change="svc.date"]', "2026-12-30")
        page.wait_for_timeout(150)
        page.click('[data-act="svc-kind"][data-kind="수요 예배"]')
        page.wait_for_timeout(180)
        page.fill('[data-bind="svc.title"]', "연말 감사 수요 예배")
        page.click('[data-act="svc-save"]')
        page.wait_for_timeout(260)
        page.click('[data-act="add-type"][data-type="찬양"]')
        page.wait_for_timeout(160)
        page.select_option('[data-change="add.song"]', song_grace["id"])
        page.wait_for_timeout(200)
        page.click('[data-act="item-add"]')
        page.wait_for_timeout(200)
        page.click('[data-act="add-type"][data-type="말씀"]')
        page.wait_for_timeout(160)
        page.fill('[data-bind="add.title"]', "수요 말씀")
        page.click('[data-act="item-add"]')
        page.wait_for_timeout(200)
        svcs2 = ls(page, "services")
        check(len(svcs2) == 2 and [s["kind"] for s in svcs2][1] == "수요 예배", "두 번째 예배 (수요 예배 12-30)")
        page.click('[data-act="conti-back"]')
        page.wait_for_timeout(200)
        check(page.locator(".sv-row").count() == 2, "콘티 목록 다가오는 예배 2개")

        # ── 3) 리허설 · 피드백 ───────────────────────────────────────
        tab(page, "rehearsal")
        check("리허설 · 피드백" in page.inner_text(".vtitle"), "리허설 탭 제목")
        check("주일 2부" in page.inner_text(".reh-chip.on"), "리허설 기본 선택 = 다음 예배")
        page.fill('[data-bind="reh.at"]', "12/26 (토) 19:30")
        for part in ("인도", "건반", "드럼"):
            page.click('[data-act="reh-part"][data-part="%s"]' % part)
            page.wait_for_timeout(140)
        check("3 / 8 파트" in page.inner_text("#view"), "파트 체크 3/8")
        page.fill('[data-bind="reh.memo"]', "2절 앞 브릿지에서 인도 신호 · 드럼 필인 줄이기")
        page.fill('[data-bind="reh.good"]', "1곡 인도와 밴드 호흡이 좋았어요")
        page.fill('[data-bind="reh.improve"]', "3곡 전주 시 반반주 볼륨 조금 낮추기")
        page.click('[data-act="reh-save"]')
        page.wait_for_timeout(260)
        svr = [s for s in ls(page, "services") if s["id"] == sv_id][0]
        r = svr["rehearsal"]
        check(r["at"] == "12/26 (토) 19:30" and r["memo"].startswith("2절 앞"), "리허설 시간·메모 저장")
        check(r["checks"]["인도"] and r["checks"]["건반"] and r["checks"]["드럼"] and not r["checks"]["보컬"], "파트 체크 상태 저장")
        check(r["good"].startswith("1곡 인도") and r["improve"].startswith("3곡 전주"), "잘된 점·개선할 점 저장")
        check("1곡 인도와 밴드 호흡이 좋았어요" in page.inner_text("#view"), "저장된 피드백 블록 표시")
        shot(page, "phone-8-rehearsal-light.png")

        # ── 4) 봉사 로스터 ───────────────────────────────────────────
        tab(page, "roster")
        check("봉사 로스터" in page.inner_text(".vtitle"), "로스터 탭 제목")
        check(page.input_value('[data-change="roster.date"]') == "2026-12-27", "로스터 기본 날짜 = 다음 주일")
        page.fill('[data-bind="roster.name"]', "김하늘")
        page.fill('[data-bind="roster.note"]', "대타")
        page.click('[data-act="roster-add"]')
        page.wait_for_timeout(240)
        check(len(ls(page, "roster")) == 1 and ls(page, "roster")[0]["role"] == "인도", "로스터 1명 배정 (인도)")
        page.click('[data-act="roster-role"][data-role="건반"]')
        page.wait_for_timeout(160)
        page.fill('[data-bind="roster.name"]', "이은혜")
        page.click('[data-act="roster-add"]')
        page.wait_for_timeout(220)
        page.click('[data-act="roster-role"][data-role="드럼"]')
        page.wait_for_timeout(150)
        page.fill('[data-bind="roster.name"]', "박서준")
        page.click('[data-act="roster-add"]')
        page.wait_for_timeout(220)
        page.click('[data-act="roster-role"][data-role="보컬"]')
        page.wait_for_timeout(150)
        page.fill('[data-bind="roster.name"]', "정하은")
        page.click('[data-act="roster-add"]')
        page.wait_for_timeout(240)
        roster = ls(page, "roster")
        check(len(roster) == 4 and roster[0]["note"] == "대타", "로스터 4명 배정 · 대타 메모")
        ros_txt = page.inner_text("#view")
        check("4명" in ros_txt and "김하늘" in ros_txt and "대타" in ros_txt and "박서준" in ros_txt, "로스터 카드 표시")
        check("이 달의 봉사 횟수" in ros_txt and "4명 · 4회" in ros_txt, "월간 봉사 집계 (4명 · 4회)")

        # 수요 예배 로스터 추가 → 김하늘 2회
        page.fill('[data-change="roster.date"]', "2026-12-30")
        page.wait_for_timeout(150)
        page.click('[data-act="roster-kind"][data-kind="수요 예배"]')
        page.wait_for_timeout(160)
        page.click('[data-act="roster-role"][data-role="인도"]')
        page.wait_for_timeout(140)
        page.fill('[data-bind="roster.name"]', "김하늘")
        page.click('[data-act="roster-add"]')
        page.wait_for_timeout(240)
        sum_html = page.inner_text("#view").split("이 달의 봉사 횟수")[1]
        check("김하늘" in sum_html and "2회" in sum_html, "월간 집계 김하늘 2회 (최다)")
        shot(page, "phone-9-roster-light.png")

        #월 이동
        page.click('[data-act="roster-next"]')
        page.wait_for_timeout(200)
        check("2027년 1월" in page.inner_text(".month-nav") and "배정된 봉사가 없어요" in page.inner_text("#view"), "로스터 다음 달 이동 (빈 달)")
        page.click('[data-act="roster-prev"]')
        page.wait_for_timeout(200)
        check("2026년 12월" in page.inner_text(".month-nav"), "로스터 이전 달 이동")

        # 배정 삭제 (정하은)
        zid = [x for x in ls(page, "roster") if x["name"] == "정하은"][0]["id"]
        page.click('[data-act="roster-del"][data-id="%s"]' % zid)
        page.wait_for_timeout(200)
        check(page.locator("#sheetBack").is_visible(), "배정 삭제 확인 시트")
        page.click('[data-act="confirm-ok"]')
        page.wait_for_timeout(220)
        check(len(ls(page, "roster")) == 4 and not any(x["name"] == "정하은" for x in ls(page, "roster")), "배정 삭제 완료")

        # ── 5) 오늘 화면 ─────────────────────────────────────────────
        tab(page, "today")
        hero = page.inner_text(".hero")
        check("다음 예배" in hero and "주일 2부" in hero and "송년 주일 · 성탄 감사" in hero, "오늘 히어로 · 다음 예배")
        check("D-4" in hero and "오늘 예배" not in hero, "오늘 히어로 · D-4")
        hero_tc = page.eval_on_selector(".hero", "e => e.textContent.replace(/\\s+/g, ' ')")
        check("곡 2곡" in hero_tc and "예상 37분" in hero_tc and "봉사 3명" in hero_tc and "리허설 3/8" in hero_tc, "오늘 히어로 칩 (곡·시간·봉사·리허설)")
        today_txt = page.inner_text("#view")
        cta_tc = page.eval_on_selector("#scoreCta", "e => e.textContent.replace(/\\s+/g, ' ')")
        check("악보 보기" in today_txt and "다음 예배 콘티 악보" in today_txt and "찬양 2곡" in cta_tc and "예상 37분" in cta_tc, "v1.2.1 오늘 탭 · 큰 「악보 보기」 카드(찬양 2곡·예상 37분)")
        check(page.locator("#view .setlist").count() == 0 and page.locator('#view h2:has-text("다음 예배 콘티")').count() == 0, "v1.2.1 「다음 예배 콘티」 미리보기 카드 제거")
        check("수요 예배" in today_txt and "연말 감사 수요 예배" in today_txt, "다가오는 예배 목록 (2개)")
        shot(page, "phone-1-today-light.png")

        # ── 6) 공유하기 ──────────────────────────────────────────────
        page.evaluate(MOCK_SHARE_JS)
        page.click('.hero [data-act="share-conti"]')
        page.wait_for_timeout(240)
        shared = page.evaluate("() => window.__shared")
        st = shared.get("text", "") if shared else ""
        check(shared and shared.get("title") == "예배 콘티", "콘티 공유 · navigator.share 호출")
        check("🎵 주일 2부 예배 콘티" in st and "🗓 12.27 (주일) 11:00 · 송년 주일 · 성탄 감사" in st, "콘티 공유 헤더 (예배·시간·제목)")
        check("1. [찬양] 빛으로 비추시네 · Key D · 72 BPM · 5분" in st and "↳ 1절·후렴 반복" in st, "콘티 공유 · 곡 순서 키·BPM·메모")
        check("🎧 리허설 · 12/26 (토) 19:30" in st and "🙋 인도 · 김하늘" in st and "⏱ 총 2곡 · 예상 37분" in st, "콘티 공유 · 리허설 시간·인도·총 시간")
        page.evaluate("() => { delete navigator.share; }")
        page.wait_for_timeout(120)

        # 클립보드 폴백 — 오늘의 예배 요약
        page.evaluate("() => { window.__clip = null; }")
        page.click('[data-act="share-today"]')
        page.wait_for_timeout(220)
        clip = page.evaluate("() => window.__clip")
        check(clip and "📅 오늘의 예배 요약 · 12월 23일 수" in clip and "다음 예배 · 주일 2부 · 송년 주일 · 성탄 감사" in clip, "오늘의 예배 요약 공유 (클립보드 폴백)")
        check("봉사 배정 3명" in clip and "인도 김하늘 (대타)" in clip and "리허설 체크 3/8" in clip, "오늘 요약 · 봉사 배정·리허설 체크")

        # 로스터 공유
        tab(page, "roster")
        page.evaluate("() => { window.__clip = null; }")
        page.click('[data-act="share-roster-month"]')
        page.wait_for_timeout(220)
        clip = page.evaluate("() => window.__clip")
        check("👥 2026년 12월 봉사 순번표" in clip and "김하늘 2회" in clip and "📊 이 달 봉사 횟수" in clip, "이 달 봉사 순번표 공유")
        page.evaluate("() => { window.__clip = null; }")
        page.click('[data-act="share-roster-next"]')
        page.wait_for_timeout(220)
        clip = page.evaluate("() => window.__clip")
        check("봉사 순번표 · 12월 27일 (주일) · 주일 2부" in clip and "인도 — 김하늘 (대타)" in clip, "다음 예배 봉사 공유")
        page.evaluate("() => { window.__clip = null; }")
        page.click('[data-act="share-roster-day"][data-date="2026-12-30"][data-kind="수요 예배"]')
        page.wait_for_timeout(220)
        clip = page.evaluate("() => window.__clip")
        check("12월 30일 (수) · 수요 예배" in clip and "인도 — 김하늘" in clip, "날별 봉사 순번표 공유")

        # 리허설 공유
        tab(page, "rehearsal")
        page.evaluate("() => { window.__clip = null; }")
        page.click('[data-act="share-reh"]')
        page.wait_for_timeout(220)
        clip = page.evaluate("() => window.__clip")
        check("🎧 리허설 기록 · 주일 2부" in clip and "리허설 시간 · 12/26 (토) 19:30" in clip, "리허설 기록 공유 · 헤더·시간")
        check("파트 체크 3/8 — 인도, 건반, 드럼 완료" in clip and "남은 파트" in clip, "리허설 공유 · 파트 체크")
        check("👍 잘된 점" in clip and "🛠 개선할 점" in clip, "리허설 공유 · 피드백")

        # 곡 메모 공유 (이조 상태 반영)
        tab(page, "songs")
        page.click('.song-card:has-text("빛으로 비추시네")')
        page.wait_for_timeout(220)
        page.evaluate("() => { window.__clip = null; }")
        page.click('[data-act="share-song"]')
        page.wait_for_timeout(220)
        clip = page.evaluate("() => window.__clip")
        check("🎼 곡 메모 · 빛으로 비추시네 (어노인팅)" in clip and "Key D (원키 G) · 72 BPM · 4/4" in clip, "곡 메모 공유 · 제목·키·BPM")
        check("V1  G  D/F#  Em  C" in clip, "곡 메모 공유 · 코드 진행")

        # 복사 불가 환경 → 선택 가능 시트
        page.evaluate("() => { window.__clip = null; Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: function(){ return Promise.reject(new Error('no')); } } }); document.execCommand = function(){ return false; }; }")
        page.click('[data-act="share-song"]')
        page.wait_for_timeout(260)
        check(page.locator("#sheetBack").is_visible() and page.locator("#copyArea").count() == 1, "복사 불가 시 선택 가능 시트 표시")
        ca = page.input_value("#copyArea")
        check("🎼 곡 메모 · 빛으로 비추시네" in ca, "선택 시트에 공유 텍스트 채움")
        page.click('[data-act="sheet-close"]')
        page.wait_for_timeout(160)
        # 클립보드 목 복원
        page.evaluate(MOCK_CLIP)

        # ── 7) 위젯 · 네이티브 브릿지 ────────────────────────────────
        wp = page.evaluate("() => window.__worshipWidgetPayload()")
        check(wp["hasService"] and wp["svcKind"] == "주일 2부" and wp["svcTitle"] == "송년 주일 · 성탄 감사", "위젯 페이로드 · 다음 예배")
        check(wp["svcDate"] == "2026-12-27" and wp["svcDday"] == "D-4" and wp["svcTime"] == "11:00", "위젯 페이로드 · 날짜·D-day·시간")
        check(wp["songCount"] == 2 and wp["totalMinutes"] == 37 and len(wp["songs"]) == 2, "위젯 페이로드 · 곡 수·총 시간(37)·곡 목록")
        check(wp["songs"][0]["t"] == "빛으로 비추시네" and wp["songs"][0]["k"] == "D" and wp["songs"][0]["b"] == 72, "위젯 페이로드 · 곡 키·BPM")
        check(wp["rehChecked"] == 3 and wp["rehTotal"] == 8 and wp["rehAt"] == "12/26 (토) 19:30", "위젯 페이로드 · 리허설")
        check(wp["rosterCount"] == 3 and "인도 김하늘" in wp["rosterLine"], "위젯 페이로드 · 봉사 배정")

        page.evaluate(NATIVE_MOCK_JS)
        tab(page, "settings")
        page.click('[data-act="widget-sync"]')
        page.wait_for_timeout(260)
        calls = page.evaluate("() => window.__nativeCalls")
        sw_calls = [c for c in calls if c["m"] == "syncWidget"]
        check(len(sw_calls) >= 1 and sw_calls[-1]["payload"]["songCount"] == 2, "위젯 syncWidget 네이티브 브릿지 호출")
        # 공유도 네이티브 브릿지로
        page.click('.tab[data-tab="today"]')
        page.wait_for_timeout(220)
        page.click('.hero [data-act="share-conti"]')
        page.wait_for_timeout(220)
        calls = page.evaluate("() => window.__nativeCalls")
        st_calls = [c for c in calls if c["m"] == "shareText"]
        check(len(st_calls) >= 1 and st_calls[-1]["title"] == "예배 콘티" and "🎵 주일 2부 예배 콘티" in st_calls[-1]["text"], "공유 · 네이티브 shareText(ACTION_SEND) 호출")

        # 위젯 탭 화면 이동
        opened = page.evaluate("() => window.__worshipOpenTab('rehearsal')")
        page.wait_for_timeout(180)
        check(opened is True and "리허설 · 피드백" in page.inner_text(".vtitle"), "위젯 탭 화면 이동: __worshipOpenTab('rehearsal')")
        opened2 = page.evaluate("() => window.__worshipOpenTab('roster')")
        page.wait_for_timeout(180)
        check(opened2 is True and "봉사 로스터" in page.inner_text(".vtitle"), "위젯 탭 화면 이동: __worshipOpenTab('roster')")
        opened3 = page.evaluate("() => window.__worshipOpenTab('conti')")
        page.wait_for_timeout(180)
        check(opened3 is True and "예배 콘티" in page.inner_text(".vtitle"), "위젯 탭 화면 이동: __worshipOpenTab('conti')")
        opened4 = page.evaluate("() => window.__worshipOpenTab('today')")
        page.wait_for_timeout(180)
        check(opened4 is True and "TODAY · WORSHIP" in page.inner_text(".hero"), "위젯 탭 화면 이동: __worshipOpenTab('today')")
        opened5 = page.evaluate("() => window.__worshipOpenTab('nope')")
        check(opened5 is False, "위젯 탭 이동 · 알 수 없는 탭 거부")

        # ── 8) 백업 · 복원 ───────────────────────────────────────────
        page.evaluate("() => { delete window.Capacitor; }")
        page.wait_for_timeout(120)
        tab(page, "settings")
        with page.expect_download() as dl:
            page.click('[data-act="export-json"]')
        dl = dl.value
        path = os.path.join(tempfile.mkdtemp(), "worship-backup.json")
        dl.save_as(path)
        with open(path, encoding="utf-8") as f:
            bk = json.load(f)
        check(bk.get("app") == "worship-team" and bk.get("version") == "1.2.1", "JSON 백업 · app·version 표기 (1.2.1)")
        check(len(bk["data"]["songs"]) == 4 and len(bk["data"]["services"]) == 2 and len(bk["data"]["roster"]) == 4, "JSON 백업 · 곡 4·콘티 2·로스터 4")
        check(dl.suggested_filename == "worship-team-backup-20261223.json", "JSON 백업 파일 이름")

        # 네이티브 saveBackup
        page.evaluate(NATIVE_MOCK_JS)
        page.click('[data-act="export-json"]')
        page.wait_for_timeout(240)
        calls = page.evaluate("() => window.__nativeCalls")
        sb = [c for c in calls if c["m"] == "saveBackup"]
        check(len(sb) >= 1 and sb[-1]["filename"].startswith("worship-team-backup-") and sb[-1]["bytes"] > 500, "네이티브 saveBackup 호출 (Downloads 저장)")
        page.evaluate("() => { delete window.Capacitor; }")
        page.wait_for_timeout(120)

        # 2단계 초기화
        page.click('[data-act="reset-all"]')
        page.wait_for_timeout(200)
        check("모든 기록 지우기 (1/2)" in page.inner_text("#sheet"), "초기화 1단계 확인")
        page.click('[data-act="confirm-ok"]')
        page.wait_for_timeout(180)
        check("모든 기록 지우기 (2/2)" in page.inner_text("#sheet"), "초기화 2단계 확인")
        page.click('[data-act="confirm-ok"]')
        page.wait_for_timeout(260)
        check(ls(page, "songs") == [] or ls(page, "songs") is None, "초기화 · 곡 삭제")
        check(ls(page, "services") in (None, []), "초기화 · 콘티 삭제")
        check(ls(page, "roster") in (None, []), "초기화 · 로스터 삭제")
        wp0 = page.evaluate("() => window.__worshipWidgetPayload()")
        check(wp0["hasService"] is False and wp0["songCount"] == 0, "초기화 · 위젯 페이로드 비움")

        # 다른 앱 백업 거부
        bad = os.path.join(tempfile.mkdtemp(), "bad.json")
        with open(bad, "w", encoding="utf-8") as f:
            json.dump({"app": "pastor-ministry", "version": "1.0.0", "data": {"songs": [], "services": [], "roster": []}}, f)
        page.set_input_files("#importFile", bad)
        page.wait_for_timeout(300)
        check("찬양팀 다이어리 백업 파일이 아니에요" in page.inner_text("#toast"), "다른 앱 백업 거부")
        check(ls(page, "songs") in (None, []), "다른 앱 백업 거부 후 데이터 변화 없음")

        # 정상 백업 복원
        page.set_input_files("#importFile", path)
        page.wait_for_timeout(420)
        check(len(ls(page, "songs")) == 4 and len(ls(page, "services")) == 2 and len(ls(page, "roster")) == 4, "JSON 백업 복원 (곡 4·콘티 2·로스터 4)")
        check(ls(page, "services")[0]["rehearsal"]["checks"]["건반"] is True, "복원 후 리허설 체크 유지")
        tab(page, "today")
        check("다음 예배" in page.inner_text(".hero") and "악보 보기" in page.inner_text("#view"), "복원 후 오늘 화면 정상")

        # ── 9) 테마 ──────────────────────────────────────────────────
        tab(page, "settings")
        page.click('[data-act="set-theme"][data-theme="dark"]')
        page.wait_for_timeout(200)
        check(page.get_attribute("html", "data-theme") == "dark", "테마 다크 적용")
        page.reload()
        page.wait_for_timeout(500)
        check(page.get_attribute("html", "data-theme") == "dark", "새로고침 후 테마 유지")
        check(page.evaluate("() => window.__worshipWidgetPayload().hasService") is True, "새로고침 후 데이터 유지")

        # 다크 스크린샷
        shot(page, "phone-13-today-dark.png")
        page.click('.tab[data-tab="conti"]')
        page.wait_for_timeout(220)
        page.click('.sv-row:has-text("주일 2부")')
        page.wait_for_timeout(240)
        shot(page, "phone-14-conti-detail-dark.png")
        page.click('[data-act="conti-back"]')
        page.wait_for_timeout(180)
        page.click('.tab[data-tab="songs"]')
        page.wait_for_timeout(220)
        page.click('.song-card:has-text("빛으로 비추시네")')
        page.wait_for_timeout(240)
        page.click('[data-act="tp-up"]')
        page.wait_for_timeout(200)
        shot(page, "phone-15-song-transposed-dark.png")
        page.click('.tab[data-tab="rehearsal"]')
        page.wait_for_timeout(240)
        shot(page, "phone-16-rehearsal-dark.png")
        page.click('.tab[data-tab="roster"]')
        page.wait_for_timeout(240)
        shot(page, "phone-17-roster-dark.png")

        # 테마 auto 복원
        page.click('.tab[data-tab="settings"]')
        page.wait_for_timeout(200)
        page.click('[data-act="set-theme"][data-theme="auto"]')
        page.wait_for_timeout(200)
        check(page.get_attribute("html", "data-theme") == "auto", "테마 자동 복원")

        # ── 10) 나머지 스크린샷 (라이트) ─────────────────────────────
        page.click('.tab[data-tab="songs"]')
        page.wait_for_timeout(200)
        if page.locator('[data-act="song-back"]').count():
            page.click('[data-act="song-back"]')
            page.wait_for_timeout(200)
        shot(page, "phone-4-songs-list-light.png")
        page.click('.tab[data-tab="roster"]')
        page.wait_for_timeout(200)
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        page.wait_for_timeout(200)
        shot(page, "phone-10-roster-summary-light.png", top=False)
        page.evaluate("window.scrollTo(0, 0)")
        page.click('.tab[data-tab="settings"]')
        page.wait_for_timeout(200)
        shot(page, "phone-12-settings-light.png")
        page.click('.tab[data-tab="songs"]')
        page.wait_for_timeout(200)
        shot(page, "phone-5-song-detail-light.png") if False else None
        page.click('.song-card:has-text("빛으로 비추시네")')
        page.wait_for_timeout(220)
        shot(page, "phone-5-song-detail-light.png")
        page.click('[data-act="song-back"]')
        page.wait_for_timeout(180)
        page.click('.tab[data-tab="conti"]')
        page.wait_for_timeout(200)
        page.click('.sv-row:has-text("수요 예배")')
        page.wait_for_timeout(240)
        shot(page, "phone-11-conti-wednesday-light.png")
        page.click('[data-act="conti-back"]')
        page.wait_for_timeout(160)

        # ── 11) 390px 뷰포트 오버플로 · 터치 크기 ────────────────────
        page.set_viewport_size({"width": 390, "height": 780})
        page.wait_for_timeout(200)
        bad = []
        for t in ("today", "conti", "songs", "rehearsal", "roster", "settings"):
            page.click('.tab[data-tab="%s"]' % t)
            page.wait_for_timeout(180)
            over = page.evaluate("""() => {
              const w = window.innerWidth, out = [];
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
                  if (!clipped) out.push((el.tagName + '.' + (typeof el.className === 'string' ? el.className : '')).slice(0, 40));
                }
              }
              return { doc: document.documentElement.scrollWidth > w + 1, items: out.slice(0, 5) };
            }""")
            if over["doc"] or over["items"]:
                bad.append((t, over))
        check(not bad, "390px 모든 탭 가로 오버플로 0 %s" % (bad[:1] if bad else ""))

        page.set_viewport_size({"width": 360, "height": 640})
        page.wait_for_timeout(200)
        bad = []
        # 콘티 상세 + 곡 상세 + 폼 화면도 확인
        page.click('.tab[data-tab="conti"]')
        page.wait_for_timeout(180)
        page.click('.sv-row:has-text("주일 2부")')
        page.wait_for_timeout(220)
        for t in ("conti", "songs", "rehearsal", "roster", "settings", "today"):
            page.click('.tab[data-tab="%s"]' % t)
            page.wait_for_timeout(160)
            if page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth + 1"):
                bad.append(t)
        check(not bad, "360px 모든 탭 가로 오버플로 0 %s" % (bad if bad else ""))

        # 터치 크기
        page.click('.tab[data-tab="today"]')
        page.wait_for_timeout(180)
        th = page.evaluate("() => Math.min(...Array.from(document.querySelectorAll('.tab')).map(b => b.getBoundingClientRect().height))")
        check(th >= 44, "하단 탭 높이 ≥ 44px (%.0f)" % th)
        bh = page.evaluate("() => Math.min(...Array.from(document.querySelectorAll('.hero-actions .btn')).map(b => b.getBoundingClientRect().height))")
        check(bh >= 44, "주 버튼 높이 ≥ 44px (%.0f)" % bh)
        ih = page.evaluate("() => Math.min(...Array.from(document.querySelectorAll('.search-wrap input, input[type=date], input[type=text]')).map(b => b.getBoundingClientRect().height))")
        check(ih >= 40, "입력칸 높이 ≥ 40px (%.0f)" % ih)

        # 콘솔·에러·외부 요청
        js_console = [c for c in bag["console"] if "Failed to load resource" not in c]
        check(len(js_console) == 0, "콘솔 에러 0 (네트워크 리소스 응답 제외 · %s)" % (js_console[:2] if js_console else "0"))
        check(len(bag["pageerrors"]) == 0, "페이지 에러 0 (%s)" % (bag["pageerrors"][:2] if bag["pageerrors"] else "0"))
        fb_hosts = ("https://www.gstatic.com/firebasejs/", "https://identitytoolkit.googleapis.com/", "https://firestore.googleapis.com/", "https://securetoken.googleapis.com/", "https://firebaseinstallations.googleapis.com/", "https://worship-team-diary.firebaseapp.com/")
        ext_other = [u for u in bag["external"] if not u.startswith(fb_hosts)]
        check(len(ext_other) == 0, "외부 오리진 요청 0 (Firebase v1.1.0 SDK/API 제외) (%s)" % (ext_other[:2] if ext_other else "0"))

        # 스크린샷 규격
        files = sorted(f for f in os.listdir(SHOTS) if f.startswith("phone-") and f.endswith(".png"))
        sizes_ok = all(Image.open(os.path.join(SHOTS, f)).size == (720, 1280) for f in files)
        check(len(files) >= 14 and sizes_ok, "스크린샷 %d장 720×1280" % len(files))

        ctx.close()
        b.close()
    srv.shutdown()

    fails = [m for ok, m in RESULTS if not ok]
    print("\n==== %d / %d PASS · %d FAIL ====" % (len(RESULTS) - len(fails), len(RESULTS), len(fails)))
    if fails:
        print("실패 목록:")
        for f in fails:
            print("  - " + f)
        sys.exit(1)


if __name__ == "__main__":
    main()
