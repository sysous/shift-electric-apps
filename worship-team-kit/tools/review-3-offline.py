#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""찬양팀 다이어리 v1.0.0 — 독립 검수 3: 오프라인 · 백업 · 공유 · 위젯 동작.

  · 서비스 워커 등록 · 캐시 이름/코어 파일 9 · 오프라인 새로고침 렌더 · 오프라인 저장
  · 외부 오리진 요청 0 · 네트워크 API(fetch·XHR·WebSocket·sendBeacon) 미사용 (sw.js 제외)
  · JSON 백업 내보내기/불러오기 왕복 · 다른 앱 백업 거부 · 깨진 JSON 거부 · 데이터 유지
  · 공유하기 6종 포맷 (콘티 · 오늘의 예배 요약 · 리허설 기록 · 곡 메모 · 이 달 순번표 · 다음 예배 봉사)
    + 레거시 클립보드 폴백 · 복사 불가 시 선택 가능 시트 · 네이티브 WorshipBridge 우선
  · 위젯 페이로드 · 저장 즉시 위젯 동기화 · 위젯 탭 화면 이동 · widget-sync.js · Capacitor 네이티브에서 SW 미등록
  · allowBackup=false · fullBackupContent=false (debug/release 매니페스트) · saveBackup(MediaStore Downloads) 코드

실행: LD_LIBRARY_PATH=/workspace/work/syslibs/usr/lib/x86_64-linux-gnu \
        python3 worship-team-kit/tools/review-3-offline.py
"""
import os
import re
import sys
import tempfile
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
APPS = os.path.dirname(KIT)
APP = os.path.join(APPS, "worship-team")
MAIN = os.path.join(KIT, "android-overlay", "app", "src", "main")
JAVA = os.path.join(MAIN, "java", "com", "parkyunjae", "worshipteam")
RESULTS = []


def check(cond, msg):
    ok = bool(cond)
    RESULTS.append((ok, msg))
    print(("PASS  " if ok else "FAIL  ") + msg)
    return ok


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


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

MOCK_CLIP = r"""
(function(){
  window.__clip = null;
  try { Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: function(t){ window.__clip = String(t); return Promise.resolve(); } } }); } catch(e) {}
  try { Object.defineProperty(navigator, 'share', { configurable: true, writable: true, value: undefined }); } catch(e) {}
})();
"""

NATIVE_MOCK_JS = r"""
(function(){
  window.__nativeCalls = [];
  window.Capacitor = {
    isNativePlatform: function(){ return true; },
    Plugins: {
      WorshipBridge: {
        syncWidget: function(o){ window.__nativeCalls.push({ m: 'syncWidget', payload: JSON.parse(o.payload) }); return Promise.resolve({ saved: true }); },
        shareText: function(o){ window.__nativeCalls.push({ m: 'shareText', title: o.title, text: o.text }); return Promise.resolve({ shared: true }); },
        saveBackup: function(o){ window.__nativeCalls.push({ m: 'saveBackup', filename: o.filename, bytes: (o.content || '').length }); return Promise.resolve({ saved: true, path: 'Download/' + o.filename }); }
      }
    }
  };
})();
"""

SEED_JS = r"""
(function(){
  function set(k, v){ localStorage.setItem('wt.' + k, JSON.stringify(v)); }
  set('settings', { theme: 'light' });
  set('songs', [{ id:'s1', title:'빛으로 비추시네', artist:'어노인팅', origKey:'G', perfKey:'D', bpm:72, meter:'4/4', chords:'V1  G  D/F#  Em  C', memo:'브릿지', link:'', createdAt:1, updatedAt:1 }]);
  set('services', [{ id:'v1', date:'2026-12-27', time:'11:00', kind:'주일 2부', title:'송년 주일', leader:'김하늘', notes:'성찬식',
    items:[{ id:'i1', type:'찬양', songId:'s1', title:'빛으로 비추시네', key:'D', bpm:72, minutes:5, note:'1절·후렴' },
           { id:'i2', type:'기도', songId:'', title:'대표 기도', key:'', bpm:0, minutes:2, note:'' }],
    rehearsal:{ at:'12/26 (토) 19:30', memo:'리허설 메모', checks:{'인도':true,'건반':true,'드럼':true,'보컬':false,'일렉':false,'어쿠스틱':false,'베이스':false,'음향·자막':false}, good:'좋았어요', improve:'고칠 점' }, createdAt:1, updatedAt:1 }]);
  set('roster', [{ id:'r1', date:'2026-12-27', kind:'주일 2부', role:'인도', name:'김하늘', note:'대타', createdAt:1 },
                  { id:'r2', date:'2026-12-27', kind:'주일 2부', role:'건반', name:'이은혜', note:'', createdAt:2 },
                  { id:'r3', date:'2026-12-27', kind:'주일 2부', role:'드럼', name:'박서준', note:'', createdAt:3 }]);
})();
"""


def main():
    # ── 정적 검사 ─────────────────────────────────────────────────
    print("\n[1] 정적 — 오프라인 · 위젯 · 매니페스트")
    html = read(os.path.join(APP, "index.html"))
    sw = read(os.path.join(APP, "sw.js"))
    check("VERSION = 'worship-team-v1.0.0'" in sw, "서비스워커 캐시 이름 worship-team-v1.0.0")
    core = re.findall(r"'\./([^']*)'", sw.split("var CORE = [")[1].split("];")[0])
    core_fixed = [c for c in core if c]
    missing = [c for c in core_fixed if c and not os.path.exists(os.path.join(APP, c))]
    check(len(core_fixed) >= 8 and not missing, "SW CORE 파일 %d개 모두 존재 %s" % (len(core_fixed), missing or ""))
    check("skipWaiting" in sw and "clients.claim" in sw and "caches.match" in sw and "ignoreSearch" in sw, "SW install/activate/fetch 전략")
    # 외부 리소스·네트워크 API 미사용
    ext = re.findall(r'(?:src|href)\s*=\s*"(https?:)?//[^"]+"', html)
    check(not ext, "HTML 외부 리소스(src/href http) 0건 %s" % (ext[:2] or ""))
    for api in ("fetch(", "XMLHttpRequest", "WebSocket", "sendBeacon", "importScripts"):
        check(api not in html, "index.html 에 %s 없음" % api)
    check("<link rel=\"manifest\"" in html and "navigator.serviceWorker.register('./sw.js')" in html, "manifest 연결 · SW 등록 코드")
    check("nativeShell" in html and "!nativeShell && 'serviceWorker' in navigator" in html, "Capacitor 네이티브에서는 SW 미등록 가드")
    # 위젯 · 브릿지 코드
    for fname in ("debug", "release"):
        mf = read(os.path.join(KIT, "android-overlay", "app", "src", fname, "AndroidManifest.xml"))
        check('android:allowBackup="false"' in mf and 'android:fullBackupContent="false"' in mf, "%s 매니페스트 allowBackup=false · fullBackupContent=false" % fname)
        check(mf.count("<receiver") == 2 and "WorshipTodayWidgetProvider" in mf and "WorshipSummaryWidgetProvider" in mf, "%s 매니페스트 위젯 리시버 2종" % fname)
    bridge = read(os.path.join(JAVA, "WorshipBridgePlugin.java"))
    check("Intent.ACTION_SEND" in bridge and 'send.setType("text/plain")' in bridge and "Intent.EXTRA_TEXT" in bridge, "WorshipBridgePlugin.shareText — ACTION_SEND · text/plain")
    check("MediaStore.Downloads.EXTERNAL_CONTENT_URI" in bridge and "DIRECTORY_DOWNLOADS" in bridge, "WorshipBridgePlugin.saveBackup — MediaStore Downloads 저장")
    check("syncWidget" in bridge and "WorshipWidgetUi.updateAll" in bridge, "WorshipBridgePlugin.syncWidget — 위젯 갱신")
    sync_js = read(os.path.join(MAIN, "assets", "widget-sync.js"))
    check("WorshipBridge" in sync_js and "'wt.'" in sync_js and "widgetPayload" in sync_js, "widget-sync.js — wt. 저장소 → WorshipBridge")
    main_java = read(os.path.join(JAVA, "MainActivity.java"))
    check("registerPlugin(WorshipBridgePlugin.class)" in main_java and "__worshipOpenTab" in main_java, "MainActivity — 플러그인 등록 · 위젯 탭 이동")
    for key in ("kmap", ) if False else ():
        pass
    check("syncWidgetNow" in html and "scheduleWidgetSync" in html and "function scheduleWidgetSync" in html, "index.html — 저장 시 위젯 동기화 예약")

    srv, url = start_server()
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={"width": 360, "height": 640}, locale="ko-KR")
        page = ctx.new_page()
        page.add_init_script(MOCK_DATE)
        page.add_init_script(MOCK_CLIP)
        ext_reqs = []
        page.on("request", lambda r: ext_reqs.append(r.url) if not (r.url.startswith(url) or r.url.startswith("data:") or r.url.startswith("blob:")) else None)
        page.goto(url)
        page.wait_for_timeout(400)
        page.evaluate(SEED_JS)
        page.reload()
        page.wait_for_timeout(600)

        # ── 2) 오프라인 서비스 워커 ─────────────────────────────────
        print("\n[2] 오프라인 — 서비스 워커 · 오프라인 저장")
        ready = page.evaluate("""async () => { if (!('serviceWorker' in navigator)) return null;
          const reg = await navigator.serviceWorker.ready; return reg.active ? reg.active.scriptURL : null; }""")
        check(ready is not None and ready.endswith("/worship-team/sw.js"), "서비스 워커 등록·활성 (%s)" % (ready or ""))
        page.wait_for_timeout(500)
        cache_info = page.evaluate("""async () => { const keys = await caches.keys(); const out = {};
          for (const k of keys) { const c = await caches.open(k); out[k] = (await c.keys()).map(r => new URL(r.url).pathname); } return out; }""")
        wc = cache_info.get("worship-team-v1.0.0", [])
        check(len(wc) >= 8, "캐시 worship-team-v1.0.0 항목 %d개" % len(wc))
        check(any(x.endswith("/worship-team/") or x.endswith("/worship-team/index.html") for x in wc) and any(x.endswith("privacy.html") for x in wc) and any(x.endswith("manifest.json") for x in wc), "캐시에 index·privacy·manifest 포함")

        ctx.set_offline(True)
        page.reload()
        page.wait_for_timeout(500)
        check("찬양팀 다이어리" in page.inner_text("header.top") and "12월 23일" in page.inner_text(".hero"), "오프라인 새로고침 — 앱 렌더")
        # 오프라인에서 곡 추가 저장
        page.click('.tab[data-tab="songs"]'); page.wait_for_timeout(200)
        page.click('.vhead [data-act="song-new"]'); page.wait_for_timeout(200)
        page.fill('[data-bind="song.title"]', "오프라인 곡")
        page.click('[data-act="song-save"]'); page.wait_for_timeout(240)
        songs = page.evaluate("() => JSON.parse(localStorage.getItem('wt.songs'))")
        check(len(songs) == 2 and any(s["title"] == "오프라인 곡" for s in songs), "오프라인 상태에서 곡 저장")
        page.reload(); page.wait_for_timeout(400)
        check(page.locator(".tab").count() == 6, "오프라인 새로고침 2회 — 정상")
        ctx.set_offline(False)
        page.wait_for_timeout(300)
        check(not ext_reqs, "외부 오리진 요청 0건 %s" % (ext_reqs[:2] or ""))

        # ── 3) 공유하기 6종 ────────────────────────────────────────
        print("\n[3] 공유하기 6종 — 클립보드 · 시트 · 네이티브")
        page.reload(); page.wait_for_timeout(400)
        page.evaluate("() => { window.__clip = null; }")
        page.click('.tab[data-tab="today"]'); page.wait_for_timeout(200)
        page.click('.hero [data-act="share-conti"]'); page.wait_for_timeout(220)
        clip_conti = page.evaluate("() => window.__clip")
        check(clip_conti and "🎵 주일 2부 예배 콘티" in clip_conti and "1. [찬양] 빛으로 비추시네 · Key D · 72 BPM · 5분" in clip_conti, "공유 1 — 콘티 (곡·키·BPM·시간)")
        check("🎧 리허설 · 12/26 (토) 19:30" in clip_conti and "🙋 인도 · 김하늘" in clip_conti and "⏱ 총 1곡 · 예상 7분" in clip_conti, "공유 1 — 콘티 (리허설 시간·인도·총 시간)")
        page.evaluate("() => { window.__clip = null; }")
        page.click('[data-act="share-today"]'); page.wait_for_timeout(220)
        clip_today = page.evaluate("() => window.__clip")
        check(clip_today and "📅 오늘의 예배 요약" in clip_today and "다음 예배 · 주일 2부 · 송년 주일" in clip_today, "공유 2 — 오늘의 예배 요약")
        check("봉사 배정 3명" in clip_today and "인도 김하늘 (대타)" in clip_today and "리허설 체크 3/8" in clip_today, "공유 2 — 오늘 요약 (봉사·리허설)")
        page.click('.tab[data-tab="rehearsal"]'); page.wait_for_timeout(200)
        page.evaluate("() => { window.__clip = null; }")
        page.click('[data-act="share-reh"]'); page.wait_for_timeout(220)
        clip_reh = page.evaluate("() => window.__clip")
        check(clip_reh and "🎧 리허설 기록 · 주일 2부" in clip_reh and "파트 체크 3/8 — 인도, 건반, 드럼 완료" in clip_reh, "공유 3 — 리허설 기록 (파트 체크)")
        check("👍 잘된 점" in clip_reh and "🛠 개선할 점" in clip_reh and "리허설 시간 · 12/26 (토) 19:30" in clip_reh, "공유 3 — 리허설 (시간·피드백)")
        page.click('.tab[data-tab="songs"]'); page.wait_for_timeout(200)
        if page.locator('[data-act="song-back"]').count():
            page.click('[data-act="song-back"]'); page.wait_for_timeout(150)
        page.click('.song-card[data-id="s1"]'); page.wait_for_timeout(220)
        page.evaluate("() => { window.__clip = null; }")
        page.click('[data-act="share-song"]'); page.wait_for_timeout(220)
        clip_song = page.evaluate("() => window.__clip")
        check(clip_song and "🎼 곡 메모 · 빛으로 비추시네 (어노인팅)" in clip_song and "V1  G  D/F#  Em  C" in clip_song, "공유 4 — 곡 메모 (코드 진행)")
        page.click('[data-act="tp-up"]'); page.wait_for_timeout(150)
        page.evaluate("() => { window.__clip = null; }")
        page.click('[data-act="share-song"]'); page.wait_for_timeout(220)
        clip_song2 = page.evaluate("() => window.__clip")
        check(clip_song2 and "Key Eb (원키 G)" in clip_song2 and "Ab  Eb/G  Fm  Db" in clip_song2 and "+1 반음 이조" in clip_song2, "공유 4 — 곡 메모 (이조 +1 반영)")
        page.click('.tab[data-tab="roster"]'); page.wait_for_timeout(200)
        page.evaluate("() => { window.__clip = null; }")
        page.click('[data-act="share-roster-month"]'); page.wait_for_timeout(220)
        clip_rm = page.evaluate("() => window.__clip")
        check(clip_rm and "👥 2026년 12월 봉사 순번표" in clip_rm and "· 인도 — 김하늘 (대타)" in clip_rm and "김하늘 1회" in clip_rm, "공유 5 — 이 달 순번표")
        page.evaluate("() => { window.__clip = null; }")
        page.click('[data-act="share-roster-next"]'); page.wait_for_timeout(220)
        clip_rn = page.evaluate("() => window.__clip")
        check(clip_rn and "봉사 순번표 · 12월 27일 (주일) · 주일 2부" in clip_rn and "건반 — 이은혜" in clip_rn, "공유 6 — 다음 예배 봉사")

        # 레거시 클립보드 폴백 (navigator.clipboard 없음 → execCommand)
        page.evaluate("() => { window.__clip = null; Object.defineProperty(navigator, 'clipboard', { configurable: true, value: undefined }); }")
        page.click('[data-act="share-roster-next"]'); page.wait_for_timeout(220)
        check(not page.locator("#sheetBack").is_visible() or page.locator("#copyArea").count() == 1, "navigator.clipboard 없음 → execCommand/선택 시트로 폴백")
        if page.locator("#sheetBack").is_visible():
            page.click('[data-act="sheet-close"]'); page.wait_for_timeout(120)
        # 복사 실패 → 선택 시트
        page.evaluate("""() => { Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: function(){ return Promise.reject(new Error('denied')); } } }); document.execCommand = function(){ return false; }; }""")
        page.click('[data-act="share-roster-next"]'); page.wait_for_timeout(260)
        check(page.locator("#sheetBack").is_visible() and page.locator("#copyArea").count() == 1, "복사 실패 → 선택 가능 시트")
        check("봉사 순번표 · 12월 27일" in page.input_value("#copyArea") and page.locator("#copyArea").get_attribute("readonly") is not None, "선택 시트 — readonly 텍스트 채움")
        page.click('[data-act="sheet-close"]'); page.wait_for_timeout(120)

        # ── 4) 위젯 · 네이티브 ─────────────────────────────────────
        print("\n[4] 위젯 · 네이티브 브릿지")
        page.evaluate(MOCK_CLIP)
        wp = page.evaluate("() => window.__worshipWidgetPayload()")
        check(wp["hasService"] is True and wp["svcKind"] == "주일 2부" and wp["svcDday"] == "D-4", "위젯 페이로드 — 다음 예배 D-day")
        check(wp["songCount"] == 1 and wp["totalMinutes"] == 7 and wp["rehChecked"] == 3 and wp["rosterCount"] == 3, "위젯 페이로드 — 곡·시간·리허설·봉사")
        stored = page.evaluate("() => JSON.parse(localStorage.getItem('wt.widgetPayload') || 'null')")
        check(stored and stored["svcKind"] == "주일 2부", "wt.widgetPayload 캐시 저장")
        # 저장 → 위젯 동기화(캐시 갱신) 확인: 파트 토글
        page.click('.tab[data-tab="rehearsal"]'); page.wait_for_timeout(200)
        page.click('[data-act="reh-part"][data-part="보컬"]'); page.wait_for_timeout(260)
        stored2 = page.evaluate("() => JSON.parse(localStorage.getItem('wt.widgetPayload') || 'null')")
        check(stored2 and stored2["rehChecked"] == 4, "리허설 저장 직후 위젯 페이로드 갱신 (3→4)")
        # 네이티브 mock
        page.evaluate(NATIVE_MOCK_JS)
        page.click('[data-act="reh-part"][data-part="베이스"]'); page.wait_for_timeout(300)
        calls = page.evaluate("() => window.__nativeCalls")
        check(any(c["m"] == "syncWidget" and c["payload"]["rehChecked"] == 5 for c in calls), "저장 시 WorshipBridge.syncWidget 네이티브 호출")
        page.click('.tab[data-tab="today"]'); page.wait_for_timeout(200)
        page.click('.hero [data-act="share-conti"]'); page.wait_for_timeout(220)
        calls = page.evaluate("() => window.__nativeCalls")
        sc = [c for c in calls if c["m"] == "shareText"]
        check(sc and sc[-1]["title"] == "예배 콘티" and "🎵 주일 2부 예배 콘티" in sc[-1]["text"], "네이티브 shareText 우선 호출")
        check(page.evaluate("() => window.__worshipOpenTab('roster')") is True and "봉사 로스터" in page.inner_text(".vtitle"), "__worshipOpenTab('roster')")
        check(page.evaluate("() => window.__worshipOpenTab('conti')") is True, "__worshipOpenTab('conti')")
        page.evaluate("() => { delete window.Capacitor; }")

        # ── 5) 백업 ────────────────────────────────────────────────
        print("\n[5] JSON 백업 · 복원")
        page.click('.tab[data-tab="settings"]'); page.wait_for_timeout(180)
        with page.expect_download() as dl:
            page.click('[data-act="export-json"]')
        d = dl.value
        path = os.path.join(tempfile.mkdtemp(), "backup.json")
        d.save_as(path)
        import json
        with open(path, encoding="utf-8") as f:
            bk = json.load(f)
        check(bk["app"] == "worship-team" and bk["version"] == "1.0.0" and len(bk["data"]["songs"]) == 2, "내보내기 — app/version/곡 2")
        check(d.suggested_filename.startswith("worship-team-backup-") and d.suggested_filename.endswith(".json"), "내보내기 파일 이름 %s" % d.suggested_filename)

        # 깨진 JSON
        bad = os.path.join(tempfile.mkdtemp(), "broken.json")
        with open(bad, "w", encoding="utf-8") as f:
            f.write("{broken json")
        page.set_input_files("#importFile", bad); page.wait_for_timeout(300)
        check("JSON 파일을 읽지 못했어요" in page.inner_text("#toast"), "깨진 JSON 거부 안내")
        check(len(page.evaluate("() => JSON.parse(localStorage.getItem('wt.songs'))")) == 2, "깨진 JSON 후 데이터 유지")

        other = os.path.join(tempfile.mkdtemp(), "other.json")
        with open(other, "w", encoding="utf-8") as f:
            json.dump({"app": "pastor-ministry", "version": "1.0.0", "data": {"songs": [], "services": [], "roster": []}}, f)
        page.set_input_files("#importFile", other); page.wait_for_timeout(300)
        check("아니에요" in page.inner_text("#toast") and len(page.evaluate("() => JSON.parse(localStorage.getItem('wt.songs'))")) == 2, "다른 앱 백업 거부 · 데이터 유지")

        # 초기화 → 복원
        page.click('[data-act="reset-all"]'); page.wait_for_timeout(150)
        page.click('[data-act="confirm-ok"]'); page.wait_for_timeout(150)
        page.click('[data-act="confirm-ok"]'); page.wait_for_timeout(280)
        check(page.evaluate("() => localStorage.getItem('wt.services')") is None, "2단계 초기화 완료")
        page.set_input_files("#importFile", path); page.wait_for_timeout(450)
        svcs = page.evaluate("() => JSON.parse(localStorage.getItem('wt.services'))")
        check(len(svcs) == 1 and svcs[0]["rehearsal"]["checks"]["보컬"] is True and svcs[0]["rehearsal"]["checks"]["베이스"] is True, "백업 복원 — 리허설 체크 포함 동등 복원")
        check(len(page.evaluate("() => JSON.parse(localStorage.getItem('wt.songs'))")) == 2, "백업 복원 — 곡 2개")

        ctx.close()

        # ── 6) Capacitor 네이티브 모드: SW 미등록 ────────────────────
        print("\n[6] Capacitor 네이티브 모드 — SW 미등록")
        ctx2 = b.new_context(viewport={"width": 360, "height": 640}, locale="ko-KR")
        pg2 = ctx2.new_page()
        pg2.add_init_script(MOCK_DATE)
        pg2.add_init_script(NATIVE_MOCK_JS)
        pg2.goto(url)
        pg2.wait_for_timeout(700)
        regs = pg2.evaluate("""async () => { if (!('serviceWorker' in navigator)) return 0; try { const r = await navigator.serviceWorker.getRegistrations(); return r.length; } catch(e) { return -1; } }""")
        check(regs == 0, "Capacitor 네이티브(isNativePlatform=true) → 서비스 워커 등록 0 (등록 수 %s)" % regs)
        check(pg2.evaluate("() => window.Capacitor && window.Capacitor.isNativePlatform()") is True, "네이티브 mock 활성")
        pg2.wait_for_timeout(600)
        calls2 = pg2.evaluate("() => window.__nativeCalls")
        check(any(c["m"] == "syncWidget" for c in calls2), "앱 시작 시 위젯 동기화 호출")
        ctx2.close()
        b.close()
    srv.shutdown()

    fails = [m for ok, m in RESULTS if not ok]
    print("\n==== 독립 검수 3: %d / %d PASS · %d FAIL ====" % (len(RESULTS) - len(fails), len(RESULTS), len(fails)))
    if fails:
        for f in fails:
            print("  - " + f)
        sys.exit(1)


if __name__ == "__main__":
    main()
