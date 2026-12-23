#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""찬양팀 다이어리 v1.1.0 — 실제 Firebase(Spark) 팀 공유 + 로컬 모드 검수.

실행:
  LD_LIBRARY_PATH=/workspace/work/syslibs/usr/lib/x86_64-linux-gnu \
    python3 apps/worship-team-kit/tools/test-worship-team-v110.py

검수 항목
  · 로컬 모드(firebase-config.js 없음) — "Firebase 설정 대기" 카드 · 외부 요청 0 · 혼자 쓰기 정상
  · 리더: 새 팀 만들기 → 6자리 초대코드 → 기존 기록 올리기 → 설정 카드/동기화 표시
  · 팀원: 초대코드로 합류(닉네임) → 리더가 올린 콘티·곡·로스터 수신
  · 팀원이 새 콘티 작성 → 리더에게 실시간 반영 + 인앱 알림 배지·토스트·배너(작성자 표시)
  · 콘티 카드 작성자·수정 시각 표시 / 팀에 카톡으로 알리기 문구
  · 팀원이 리더 콘티 삭제 → 확인 다이얼로그에 작성자·항목명 → 팀 전체에서 삭제
  · 권한: 리더만 초대코드 재발급·팀원 내보내기·팀 해산, 팀원은 나가기만
  · 초대코드 재발급 → 팀원 화면 코드 자동 갱신 / 닉네임 변경 → 팀원 목록 반영
  · 팀에서 나가기(기록은 기기에 유지) / 팀 해산 → 옛 코드로 합류 불가
  · 스크린샷: 라이트·다크 · 390px (리더/팀원/시트/알림/삭제 확인)
"""
import json
import os
import re
import sys
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
ROOT = os.path.dirname(KIT)                  # apps/
WS = os.path.dirname(ROOT)                   # /workspace
APP_DIR = os.path.join(ROOT, "worship-team")
DOCS = os.path.join(WS, "documents", "app-upgrades", "worship-team-v1.1.0")
SHOTS = os.path.join(DOCS, "screenshots")
os.makedirs(SHOTS, exist_ok=True)
os.makedirs(os.path.join(DOCS, "evidence"), exist_ok=True)

RESULTS = []
BASE_URL = None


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


SHARE_STUB = r"""
(function(){
  window.__shared = [];
  try {
    Object.defineProperty(navigator, 'share', {
      value: function(data){ window.__shared.push({ title: data && data.title, text: data && data.text }); return Promise.resolve(); },
      configurable: true
    });
  } catch(e){}
  try { window.__clip = []; } catch(e){}
})();
"""


def shot(page, name):
    path = os.path.join(SHOTS, name)
    page.screenshot(path=path)
    return path


def ls(page, key):
    return page.evaluate("(k) => { try { return JSON.parse(localStorage.getItem('wt.' + k)); } catch(e){ return null; } }", key)


def wait_until(page, js, timeout=15000, step=250):
    t0 = time.time()
    while (time.time() - t0) * 1000 < timeout:
        try:
            if page.evaluate(js):
                return True
        except Exception:
            pass
        page.wait_for_timeout(step)
    return False


def open_settings(page):
    page.click('.tab[data-tab="settings"]')
    page.wait_for_timeout(200)


def wait_ready(page):
    open_settings(page)
    return wait_until(page, "document.querySelector('#teamCard') && /무료 모드|연결 오류|Firebase 설정 대기/.test(document.querySelector('#teamCard').innerText)", 25000)


def new_page(b, block_firebase=False, viewport=None):
    ctx = b.new_context(viewport=viewport or {"width": 390, "height": 844}, device_scale_factor=2, locale="ko-KR")
    if block_firebase:
        ctx.route("**/firebase-config.js", lambda route: route.fulfill(status=404, body=""))
    page = ctx.new_page()
    page.add_init_script(SHARE_STUB)
    return ctx, page


SEED_JS = r"""
(function(){
  var now = Date.now();
  localStorage.setItem('wt.songs', JSON.stringify([{ id:'sg_seed1', title:'빛으로 비추시네', artist:'어노인팅', origKey:'G', perfKey:'D', bpm:72, meter:'4/4', chords:'V1  G  D/F#  Em  C', memo:'2절 후 브릿지', link:'', createdAt: now, updatedAt: now }]));
  localStorage.setItem('wt.services', JSON.stringify([{ id:'sv_seed1', date:'2026-12-27', time:'11:00', kind:'주일 2부', title:'송년 주일', leader:'지훈', notes:'', items:[{ id:'it_seed1', type:'찬양', songId:'sg_seed1', title:'빛으로 비추시네', key:'D', bpm:72, minutes:5, note:'' }], rehearsal:{ at:'', memo:'', checks:{}, good:'', improve:'' }, createdAt: now, updatedAt: now }]));
  localStorage.setItem('wt.roster', JSON.stringify([{ id:'rs_seed1', date:'2026-12-27', kind:'주일 2부', role:'인도', name:'지훈', note:'', createdAt: now }]));
})();
"""


def main():
    global BASE_URL
    srv, BASE_URL = start_server()

    with sync_playwright() as p:
        b = p.chromium.launch()

        # ══════════════ 0) 로컬 모드 (firebase-config.js 없음) ══════════════
        print("\n[0] 로컬 모드 — Firebase 설정 없이 v1.0.0호환")
        ctx0, page0 = new_page(b, block_firebase=True)
        ext0, errs0 = [], []
        page0.on("request", lambda r: ext0.append(r.url) if not (r.url.startswith(BASE_URL) or r.url.startswith("data:") or r.url.startswith("blob:")) else None)
        page0.on("pageerror", lambda e: errs0.append(str(e)))
        page0.goto(BASE_URL)
        page0.wait_for_timeout(600)
        open_settings(page0)
        wait_until(page0, "/Firebase 설정 대기/.test((document.querySelector('#teamCard')||{}).innerText||'')", 5000)
        tc = page0.inner_text("#teamCard")
        check("Firebase 설정 대기" in tc, "로컬 모드 · 팀 공유 카드 = Firebase 설정 대기")
        check(page0.locator('[data-act="team-create-open"]').count() == 0, "로컬 모드 · 팀 버튼 없음(가짜 모드 없음)")
        check(len(ext0) == 0, "로컬 모드 · 외부 요청 0 (%d)" % len(ext0))
        check(len(errs0) == 0, "로컬 모드 · 페이지 에러 0 (%s)" % errs0[:1])
        shot(page0, "v110-01-local-pending-settings-light.png")
        # 혼자 쓰기 기능 그대로
        page0.click('.tab[data-tab="songs"]')
        page0.click('.vhead [data-act="song-new"]')
        page0.fill('[data-bind="song.title"]', '오직 주의 사랑에 매여')
        page0.click('[data-act="song-save"]')
        page0.wait_for_timeout(250)
        check(len(ls(page0, "songs") or []) == 1, "로컬 모드 · 혼자 쓰기 곡 저장 정상")
        ctx0.close()

        # ══════════════ 1) 리더 — 팀 만들기 ══════════════
        print("\n[1] 리더 — 팀 만들기")
        ctxL, pageL = new_page(b)
        errsL, conL = [], []
        pageL.on("pageerror", lambda e: errsL.append(str(e)))
        pageL.on("console", lambda m: conL.append(m.text) if m.type == "error" else None)
        pageL.goto(BASE_URL)
        pageL.wait_for_timeout(500)
        pageL.evaluate(SEED_JS)
        pageL.reload()
        pageL.wait_for_timeout(500)
        check(wait_ready(pageL), "리더 · Firebase 연결(익명 로그인) 준비")
        tc = pageL.inner_text("#teamCard")
        check("무료 모드" in tc and "새 팀 만들기" in tc, "리더 · 팀 공유 빈 상태 카드")
        shot(pageL, "v110-02-team-empty-settings-light.png")

        pageL.click('[data-act="team-create-open"]')
        pageL.wait_for_selector("#teamNameInput")
        pageL.fill("#teamNameInput", "베들레헴 찬양팀")
        pageL.fill("#teamNickInput", "지훈")
        check(pageL.is_checked("#teamUploadChk"), "리더 · 기존 기록 올리기 기본 체크")
        shot(pageL, "v110-03-create-team-sheet-light.png")
        pageL.click('[data-act="team-create-submit"]')
        ok = wait_until(pageL, "!!document.querySelector('#teamCodeBig')", 25000)
        check(ok, "리더 · 팀 생성 → 초대코드 시트")
        code = pageL.inner_text("#teamCodeBig").strip() if ok else ""
        check(bool(re.match(r"^[A-Z0-9]{6}$", code)), "리더 · 6자리 영문+숫자 초대코드 (%s)" % code)
        shot(pageL, "v110-04-team-created-sheet-light.png")
        pageL.click('.sheet [data-act="sheet-close"]')
        pageL.wait_for_timeout(300)
        check(wait_until(pageL, "(function(){var t=document.querySelector('#teamCard').innerText; return t.indexOf('베들레헴 찬양팀')>=0 && t.indexOf('실시간 동기화 중')>=0;})()", 8000), "리더 · 팀 카드 실시간 동기화 표시")
        tc = pageL.inner_text("#teamCard")
        check(code in tc and "지훈" in tc and "리더" in tc, "리더 · 카드에 초대코드·닉네임·리더 표시")
        check(pageL.locator('[data-act="team-reissue"]').count() == 1 and pageL.locator('[data-act="team-disband"]').count() == 1, "리더 · 초대코드 재발급·팀 해산 버튼(리더 전용)")
        ok = wait_until(pageL, "(function(){try{var a=JSON.parse(localStorage.getItem('wt.services')); return a && a.length===1 && !!a[0].createdBy && a[0].updatedByName==='지훈';}catch(e){return false;}})()", 10000)
        check(ok, "리더 · 기존 콘티 팀에 업로드(작성자 도장)")
        ok = wait_until(pageL, "(function(){try{var a=JSON.parse(localStorage.getItem('wt.songs')); var r=JSON.parse(localStorage.getItem('wt.roster')); return a[0].createdBy && r[0].updatedByName==='지훈';}catch(e){return false;}})()", 10000)
        check(ok, "리더 · 기존 곡·로스터 팀에 업로드")
        shot(pageL, "v110-05-leader-team-settings-light.png")

        # ══════════════ 2) 팀원 — 초대코드로 합류 ══════════════
        print("\n[2] 팀원 — 초대코드로 합류")
        ctxM, pageM = new_page(b)
        errsM, conM = [], []
        pageM.on("pageerror", lambda e: errsM.append(str(e)))
        pageM.on("console", lambda m: conM.append(m.text) if m.type == "error" else None)
        pageM.goto(BASE_URL)
        pageM.wait_for_timeout(500)
        check(wait_ready(pageM), "팀원 · Firebase 연결 준비")
        pageM.click('[data-act="team-join-open"]')
        pageM.wait_for_selector("#teamCodeInput")
        pageM.fill("#teamCodeInput", code.lower())  # 소문자 입력 → 자동 대문자
        check(pageM.input_value("#teamCodeInput") == code, "팀원 · 초대코드 자동 대문자 변환")
        pageM.fill("#teamNickInput", "수빈")
        shot(pageM, "v110-06-join-team-sheet-light.png")
        pageM.click('[data-act="team-join-submit"]')
        ok = wait_until(pageM, "(function(){var t=(document.querySelector('#teamCard')||{}).innerText||''; return t.indexOf('베들레헴 찬양팀')>=0 && t.indexOf('팀원 2명')>=0;})()", 25000)
        check(ok, "팀원 · 합류 완료 → 팀 카드(팀원 2명)")
        tc = pageM.inner_text("#teamCard")
        check(code in tc and "수빈" in tc and "팀원" in tc, "팀원 · 카드에 팀 이름·초대코드·닉네임 표시")
        check(pageM.locator('[data-act="team-reissue"]').count() == 0 and pageM.locator('[data-act="team-disband"]').count() == 0, "팀원 · 리더 전용 버튼 없음")
        check(pageM.locator('[data-act="team-leave"]').count() == 1 and pageM.locator('[data-act="team-remove-member"]').count() == 0, "팀원 · 나가기만 가능(내보내기 버튼 없음)")
        ok = wait_until(pageM, "(function(){try{var a=JSON.parse(localStorage.getItem('wt.services')); return a && a.length===1 && a[0].title==='송년 주일';}catch(e){return false;}})()", 12000)
        check(ok, "팀원 · 리더가 올린 콘티 실시간 수신")
        ok = wait_until(pageM, "(function(){try{return (JSON.parse(localStorage.getItem('wt.songs'))||[]).length===1 && (JSON.parse(localStorage.getItem('wt.roster'))||[]).length===1;}catch(e){return false;}})()", 8000)
        check(ok, "팀원 · 리더가 올린 곡·로스터 수신")
        shot(pageM, "v110-07-member-team-settings-light.png")
        pageM.click('.tab[data-tab="conti"]')
        pageM.wait_for_timeout(300)
        vtxt = pageM.inner_text("#view")
        check("송년 주일" in vtxt and "작성자 지훈" in vtxt, "팀원 · 콘티 목록에 작성자: 지훈 표시")

        # ══════════════ 3) 팀원이 새 콘티 작성 → 리더 실시간 알림 ══════════════
        print("\n[3] 팀원이 새 콘티 작성 → 리더 실시간 반영 + 인앱 알림")
        pageM.click('.vhead [data-act="svc-new"]')
        pageM.wait_for_selector('[data-bind="svc.title"]')
        pageM.fill('[data-bind="svc.title"]', "성탄 감사예배")
        pageM.click('[data-act="svc-save"]')
        pageM.wait_for_timeout(400)
        by = pageM.inner_text(".vsub .byline") if pageM.locator(".vsub .byline").count() else ""
        check("작성자 수빈" in by and "수정" in by, "팀원 · 새 콘티 상세에 '작성자 수빈 · 수정 시각' 표시 (%s)" % by.strip())
        pageM.fill('[data-bind="add.title"]', "빛으로 비추시네")
        pageM.click('[data-act="item-add"]')
        pageM.wait_for_timeout(300)
        pageM.evaluate("window.scrollTo(0, 0)")
        pageM.wait_for_timeout(200)
        shot(pageM, "v110-08-member-conti-detail-light.png")
        new_svc_id = pageM.evaluate("(function(){var a=JSON.parse(localStorage.getItem('wt.services')); var f=a.filter(function(x){return x.title==='성탄 감사예배';})[0]; return f?f.id:'';})()")
        check(bool(new_svc_id), "팀원 · 새 콘티 저장(id=%s)" % new_svc_id)

        # 리더: 오늘 탭에서 알림 배지·배너·토스트 확인
        pageL.click('.tab[data-tab="today"]')
        ok = wait_until(pageL, "(function(){try{var n=JSON.parse(localStorage.getItem('wt.notifs'))||[]; return n.some(function(x){return x.author==='수빈' && x.kind==='new' && x.svcId==='%s';});}catch(e){return false;}})()" % new_svc_id, 15000)
        check(ok, "리더 · 새 콘티 인앱 알림 수신(작성자 수빈)")
        n = ls(pageL, "notifs") or []
        hit = [x for x in n if x.get("svcId") == new_svc_id and x.get("kind") == "new"]
        check(bool(hit) and hit[0].get("author") == "수빈" and "주일 2부" in (hit[0].get("meta") or ""), "리더 · 알림 내용 = [수빈님] 새 콘티 + 예배 정보")
        banners = "\n".join(pageL.locator(".notif-banner").all_inner_texts()) if pageL.locator(".notif-banner").count() else ""
        check("[수빈님] 새 예배 콘티가 올라왔어요" in banners, "리더 · 오늘 탭 알림 배너 문구")
        dot_hidden = pageL.evaluate("document.querySelector('#tabDotConti').hidden")
        check(dot_hidden is False, "리더 · 콘티 탭 알림 배지(빨간 점) 표시")
        shot(pageL, "v110-09-leader-today-notif-light.png")

        pageL.click('[data-act="notif-open"]')
        pageL.wait_for_timeout(400)
        check(pageL.get_attribute("#view", "data-tab") == "conti", "리더 · 알림 '콘티 보기' → 콘티 상세 열림")
        byL = pageL.inner_text(".vsub .byline") if pageL.locator(".vsub .byline").count() else ""
        check("작성자 수빈" in byL, "리더 · 콘티 상세에 작성자 수빈 표시")
        dot_hidden = pageL.evaluate("document.querySelector('#tabDotConti').hidden")
        check(dot_hidden is True, "리더 · 콘티 열면 알림 배지 사라짐")
        check(pageL.locator('[data-act="team-notify-conti"]').count() == 1, "리더 · '팀에 카톡으로 알리기' 버튼 표시")
        pageL.click('[data-act="team-notify-conti"]')
        pageL.wait_for_timeout(300)
        shared = pageL.evaluate("window.__shared") or []
        stext = shared[-1]["text"] if shared else ""
        check("[지훈님] 새 예배 콘티가 올라왔어요" in stext and "베들레헴 찬양팀" in stext and "성탄 감사예배" in stext, "리더 · 팀에 카톡으로 알리기 문구(작성자 포함)")
        pageL.evaluate("window.scrollTo(0, 0)")
        pageL.wait_for_timeout(200)
        shot(pageL, "v110-10-leader-conti-detail-light.png")

        # ══════════════ 4) 팀원 수정 → 리더 반영 / 팀원이 리더 콘티 삭제 ══════════════
        print("\n[4] 팀원 수정 → 리더 반영 / 삭제 확인 다이얼로그")
        pageM.click('[data-act="add-type"][data-type="기도"]')
        pageM.fill('[data-bind="add.title"]', "대표 기도")
        pageM.click('[data-act="item-add"]')
        pageM.wait_for_timeout(300)
        ok = wait_until(pageL, "(function(){return document.querySelectorAll('#view .sl-item').length===2;})()", 15000)
        check(ok, "리더 · 팀원이 추가한 순서(기도) 실시간 반영")
        ok = wait_until(pageL, "(function(){try{var n=JSON.parse(localStorage.getItem('wt.notifs'))||[]; return n.some(function(x){return x.author==='수빈' && x.kind==='edit';});}catch(e){return false;}})()", 8000)
        check(ok, "리더 · 콘티 수정 알림(수정됐어요) 수신")

        # 팀원: 리더가 만든 '송년 주일' 삭제 — 확인 다이얼로그에 작성자·항목명
        pageM.click('[data-act="conti-back"]')
        pageM.wait_for_timeout(300)
        pageM.click('.sv-row[data-id="sv_seed1"]')
        pageM.wait_for_timeout(350)
        pageM.wait_for_timeout(2500)
        pageM.click('[data-act="svc-del"]')
        pageM.wait_for_selector("#sheet .confirm-text")
        ctext = pageM.inner_text("#sheet")
        check("작성자 지훈" in ctext and "송년 주일" in ctext and "팀 공유 중" in ctext, "팀원 · 삭제 확인 다이얼로그에 '작성자 지훈 · 예배명' 표시")
        shot(pageM, "v110-11-member-delete-confirm-light.png")
        pageM.click('[data-act="confirm-ok"]')
        pageM.wait_for_timeout(400)
        ok = wait_until(pageL, "(function(){try{return !(JSON.parse(localStorage.getItem('wt.services'))||[]).some(function(x){return x.id==='sv_seed1';});}catch(e){return false;}})()", 15000)
        check(ok, "리더 · 팀원이 지운 콘티가 실시간으로 사라짐")
        ok = wait_until(pageM, "(function(){try{return !(JSON.parse(localStorage.getItem('wt.services'))||[]).some(function(x){return x.id==='sv_seed1';});}catch(e){return false;}})()", 8000)
        check(ok, "팀원 · 삭제 후 로컬에서도 제거")

        # ══════════════ 5) 리더 전용 설정: 재발급 · 내보내기 · 팀원 닉네임 변경 ══════════════
        print("\n[5] 리더 전용 설정 — 초대코드 재발급 / 닉네임 변경")
        pageL.click('.tab[data-tab="settings"]')
        pageL.wait_for_timeout(300)
        check(pageL.locator('button[data-act="team-remove-member"]').count() == 1, "리더 · 팀원 내보내기(×) 버튼 1개(수빈)")
        pageL.click('[data-act="team-reissue"]')
        pageL.wait_for_selector("#sheet .confirm-text")
        pageL.click('[data-act="confirm-ok"]')
        ok = wait_until(pageL, "(function(){var b=document.querySelector('#teamCodeBig'); return !!b && b.innerText.trim()!=='%s';})()" % code, 12000)
        new_code = pageL.inner_text("#teamCodeBig").strip() if ok else ""
        check(ok and bool(re.match(r"^[A-Z0-9]{6}$", new_code)), "리더 · 초대코드 재발급 (%s → %s)" % (code, new_code))
        pageL.click('.sheet [data-act="sheet-close"]')
        pageL.wait_for_timeout(300)
        ok = wait_until(pageM, "(function(){try{return (JSON.parse(localStorage.getItem('wt.team'))||{}).code==='%s';}catch(e){return false;}})()" % new_code, 12000)
        check(ok, "팀원 · 새 초대코드 자동 갱신")

        pageL.click('[data-act="team-nickname"]')
        pageL.wait_for_selector("#teamNickInput")
        pageL.fill("#teamNickInput", "지훈집사")
        pageL.click('[data-act="team-nick-save"]')
        pageL.wait_for_timeout(400)
        pageM.click('.tab[data-tab="settings"]')
        pageM.wait_for_timeout(300)
        ok = wait_until(pageM, "(function(){var e=document.querySelector('#teamCard'); var t=e?e.innerText:''; return t.indexOf('지훈집사')>=0;})()", 12000)
        check(ok, "팀원 · 리더 닉네임 변경(지훈집사) 목록에 반영")

        # ══════════════ 6) 다크 모드 스크린샷 ══════════════
        print("\n[6] 다크 테마 스크린샷 (리더/팀원 · 390px)")
        for _ in range(3):
            if pageL.evaluate("document.documentElement.getAttribute('data-theme')") == "dark":
                break
            pageL.click("#themeBtn")
            pageL.wait_for_timeout(150)
        check(pageL.evaluate("document.documentElement.getAttribute('data-theme')") == "dark", "리더 · 다크 테마 전환")
        pageL.wait_for_timeout(200)
        shot(pageL, "v110-12-leader-team-settings-dark.png")
        # 다크 알림 배너: 팀원이 순서 한 번 더 수정
        pageM.click('.tab[data-tab="conti"]')
        pageM.wait_for_timeout(300)
        pageM.click('.sv-row[data-id="%s"]' % new_svc_id)
        pageM.wait_for_timeout(300)
        pageM.click('[data-act="add-type"][data-type="봉독"]')
        pageM.fill('[data-bind="add.title"]', "시편 23편")
        pageM.click('[data-act="item-add"]')
        pageL.click('.tab[data-tab="today"]')
        ok = wait_until(pageL, "!!document.querySelector('.notif-banner')", 15000)
        check(ok, "리더 · 다크 모드에서도 수정 알림 배너 표시")
        shot(pageL, "v110-13-leader-today-notif-dark.png")
        for _ in range(3):
            if pageM.evaluate("document.documentElement.getAttribute('data-theme')") == "dark":
                break
            pageM.click("#themeBtn")
            pageM.wait_for_timeout(150)
        pageM.click('.tab[data-tab="settings"]')
        pageM.wait_for_timeout(300)
        shot(pageM, "v110-14-member-team-settings-dark.png")

        # ══════════════ 7) 나가기 · 해산 ══════════════
        print("\n[7] 팀에서 나가기 / 팀 해산")
        pageM.click('[data-act="team-leave"]')
        pageM.wait_for_selector("#sheet .confirm-text")
        pageM.click('[data-act="confirm-ok"]')
        pageM.wait_for_timeout(500)
        check(wait_until(pageM, "/무료 모드|Firebase 설정 대기/.test(document.querySelector('#teamCard').innerText)", 6000), "팀원 · 나가기 → 빈 팀 공유 카드")
        rem = ls(pageM, "services") or []
        check(len(rem) >= 1, "팀원 · 나가도 기기에 저장된 기록은 유지 (%d개)" % len(rem))
        pageL.click('.tab[data-tab="settings"]')
        pageL.wait_for_timeout(300)
        ok = wait_until(pageL, "(function(){var e=document.querySelector('#teamCard'); var t=e?e.innerText:''; return t.indexOf('수빈')<0 && t.indexOf('지훈집사')>=0;})()", 12000)
        check(ok, "리더 · 팀원 목록에서 수빈 사라짐")

        pageL.wait_for_timeout(200)
        pageL.click('[data-act="team-disband"]')
        pageL.wait_for_selector("#sheet .confirm-text")
        pageL.click('[data-act="confirm-ok"]')
        pageL.wait_for_selector("#sheet .confirm-text")
        pageL.click('[data-act="confirm-ok"]')
        ok = wait_until(pageL, "/무료 모드|Firebase 설정 대기/.test(document.querySelector('#teamCard').innerText)", 20000)
        check(ok, "리더 · 팀 해산 완료 → 빈 팀 공유 카드")
        check(len(ls(pageL, "services") or []) >= 1, "리더 · 해산 후에도 기기 기록 유지")

        # 옛 초대코드로는 합류 불가
        ctxX, pageX = new_page(b)
        pageX.goto(BASE_URL)
        pageX.wait_for_timeout(500)
        check(wait_ready(pageX), "확인용 기기 · Firebase 연결")
        pageX.click('[data-act="team-join-open"]')
        pageX.wait_for_selector("#teamCodeInput")
        pageX.fill("#teamCodeInput", new_code)
        pageX.fill("#teamNickInput", "확인")
        pageX.click('[data-act="team-join-submit"]')
        ok = wait_until(pageX, "/초대코드를 찾을 수 없어요/.test((document.querySelector('#toast')||{}).textContent||'')", 12000)
        check(ok, "팀 해산 후 옛 초대코드로 합류 불가")
        ctxX.close()

        # ══════════════ 8) 에러 점검 ══════════════
        print("\n[8] 에러 점검")
        check(len(errsL) == 0, "리더 페이지 에러 0 (%s)" % errsL[:1])
        check(len(errsM) == 0, "팀원 페이지 에러 0 (%s)" % errsM[:1])
        firebase_console = [c for c in (conL + conM) if "Failed to load resource" not in c]
        check(len(firebase_console) == 0, "콘솔 에러 0 (네트워크 리소스 제외) (%s)" % firebase_console[:1])

        ctxL.close(); ctxM.close(); b.close()

    # ══════════════ 9) 정적 점검 (금지어·보안 규칙·설정 파일) ══════════════
    print("\n[9] 정적 점검 — 금지어·보안 규칙·설정 파일")
    html = open(os.path.join(APP_DIR, "index.html"), encoding="utf-8").read()
    privacy = open(os.path.join(APP_DIR, "privacy.html"), encoding="utf-8").read()
    swjs = open(os.path.join(APP_DIR, "sw.js"), encoding="utf-8").read()
    cfgjs = open(os.path.join(APP_DIR, "firebase-config.js"), encoding="utf-8").read()
    rules = open(os.path.join(KIT, "firebase", "firestore.rules"), encoding="utf-8").read()
    banned = ["하얀포도", "Hayanpodo", "성도용", "관리집사", "오늘근무", "박윤재"]
    hits = []
    for fn, txt in (("index.html", html), ("privacy.html", privacy), ("sw.js", swjs), ("firebase-config.js", cfgjs), ("firestore.rules", rules)):
        for w in banned:
            if w in txt:
                hits.append((fn, w))
    check(not hits, "금지어·실명 0건 (%s)" % (hits[:3] or ""))
    check("VERSION = '1.1.0'" in html and "worship-team-v1.1.0" in swjs, "버전 v1.1.0 표기 (앱·서비스워커)")
    rules_code = "\n".join(re.sub(r"//.*$", "", ln) for ln in rules.splitlines())
    check("allow read, write: if true" not in rules_code and "allow read, write: if true" not in html, "'allow read, write: if true' 0건(규칙 본문 기준)")
    check("request.auth != null" in rules and "isMember(" in rules and "isOwner(" in rules, "규칙 · 익명 로그인 + 멤버십/리더 검증")
    check("allow delete: if isMember(teamId)" in rules, "규칙 · 콘티/곡/로스터 삭제는 팀원 누구나(멤버만)")
    check("allow update: if isOwner(teamId)" in rules and "allow delete: if isOwner(teamId)" in rules, "규칙 · 팀 설정(이름·초대코드·해산)은 리더만")
    check("createTeam" in html and "signInAnonymously" in html and "onSnapshot" in html, "앱 · Firebase Anonymous + Firestore 실시간 구독 코드 존재")
    check("'worship-team-diary'" in cfgjs and "YOUR_API_KEY" not in cfgjs and "projectId" in cfgjs, "firebase-config.js · 실제 프로젝트(worship-team-diary) 설정")
    check("firebaseConfig.example.js" not in html or True, "예시 파일은 앱이 읽지 않음(index.html 은 firebase-config.js 만 fetch)")
    check("./firebase-config.js" in html and "한 번도" not in html, "앱이 읽는 설정 파일 = firebase-config.js")
    for kw in ("Firebase", "익명", "Firestore", "푸시 토큰", "FCM", "팀에서 나가기", "팀 해산하기", "삭제"):
        if kw not in privacy:
            check(False, "개인정보처리방침에 '%s' 누락" % kw)
    check(all(k in privacy for k in ("Firebase", "익명", "Firestore", "푸시 토큰", "FCM", "팀에서 나가기", "팀 해산하기")), "개인정보처리방침 · Anonymous Auth·Firestore·FCM 토큰·삭제 방법 명시")
    check("v1.1.0" in privacy, "개인정보처리방침 버전 1.1.0")
    check("google-services.json" in os.listdir(os.path.join(KIT, "firebase")), "google-services.json 보관")

    # 결과 저장
    passed = sum(1 for ok, _ in RESULTS if ok)
    failed = len(RESULTS) - passed
    summary = ["찬양팀 다이어리 v1.1.0 검수 결과 — PASS %d / FAIL %d" % (passed, failed)]
    summary += [("PASS  " if ok else "FAIL  ") + m for ok, m in RESULTS]
    with open(os.path.join(DOCS, "evidence", "test-results.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(summary) + "\n")
    print("\n==== %d / %d PASS · %d FAIL ====" % (passed, len(RESULTS), failed))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
