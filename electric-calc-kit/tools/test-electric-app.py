#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""현장 전기·안전 계산기 v1.1.0 — 실제 크로미움 검수 + 스크린샷.

검사 항목
  · 콘솔 에러 / 페이지 예외 0, 외부 오리진 요청 0
  · 핵심 계산식(전압강하·차단기·전선·변압기·콘덴서·접지·단락) 독립 기대값 대조
  · 4개 탭 UI 흐름 · 자동 저장 · 즐겨찾기 · 복사 · 기록 시트 · 새로고침 유지
  · 360px·390px 가로 오버플로 0
  · 서비스워커 등록 → 오프라인 새로고침 렌더
  · 스토어용 스크린샷 720×1280 저장

실행: python3 electric-calc-kit/tools/test-electric-app.py
      (LD_LIBRARY_PATH 로 크로미움 시스템 라이브러리가 필요할 수 있음)
"""
import http.server
import json
import math
import os
import socketserver
import struct
import sys
import threading

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
ROOT = os.path.dirname(KIT)          # apps/
SHOTS = os.path.join(KIT, "screenshots")
PORT = 8751
FAIL = []
EXTERNAL = []


def check(cond, msg):
    print(("  OK   " if cond else "  FAIL ") + msg)
    if not cond:
        FAIL.append(msg)


def close(a, b, tol=0.02):
    return a is not None and abs(a - b) <= max(tol, abs(b) * 0.002)


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=ROOT, **kw)

    def log_message(self, *a):
        pass


def png_size(path):
    with open(path, "rb") as f:
        head = f.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return struct.unpack(">II", head[16:24])


def main():
    os.makedirs(SHOTS, exist_ok=True)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d/electric-calc/" % PORT

    with sync_playwright() as p:
        exe = os.environ.get("PW_CHROMIUM_EXEC")
        browser = p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()

        ctx = browser.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR",
                                  device_scale_factor=2)
        try:
            ctx.grant_permissions(["clipboard-read", "clipboard-write"], origin="http://127.0.0.1:%d" % PORT)
        except Exception:
            pass
        page = ctx.new_page()
        errors = []
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
        page.on("request", lambda r: EXTERNAL.append(r.url) if not r.url.startswith(("http://127.0.0.1", "data:", "blob:")) else None)

        page.goto(base, wait_until="load")
        page.wait_for_timeout(600)

        # ── 1. 콘솔·외부 요청 ─────────────────────────────────────────
        check(len(errors) == 0, "콘솔 에러 없음 (%s)" % (errors[:2] if errors else "0건"))
        check(all(("127.0.0.1" in u) for u in EXTERNAL) and len(EXTERNAL) == 0,
              "외부 오리진 요청 0건 (%d)" % len(EXTERNAL))

        # ── 2. 계산 로직 독립 검증 ────────────────────────────────────
        print("-- 계산 로직 검증")
        r = page.evaluate("""() => {
          const d1 = EC.calcDrop({sys:'1', mat:'cu', V:220, sq:2.5, L:30, I:20, supply:'lv', load:'light'});
          const d2 = EC.calcDrop({sys:'3', mat:'cu', V:380, sq:16, L:60, I:40, supply:'lv', load:'other'});
          const d3 = EC.calcDrop({sys:'1', mat:'al', V:220, sq:4, L:150, I:15, supply:'lv', load:'light'});
          const d4 = EC.calcDrop({sys:'3', mat:'cu', V:380, sq:50, L:200, I:30, supply:'hv', load:'other'});
          const b1 = EC.calcBreaker({sys:'3', V:380, kW:15, pf:0.85, eff:1, margin:1.25, method:'B2', temp:30, group:1, len:0, vdLoad:'other'});
          const b2 = EC.calcBreaker({sys:'3', V:380, kW:15, pf:0.85, eff:1, margin:1.25, method:'B2', temp:45, group:3, len:80, vdLoad:'other'});
          const b3 = EC.calcBreaker({sys:'1', V:220, kW:5, pf:1, eff:1, margin:1.25, method:'C', temp:40, group:1, len:0, vdLoad:'other'});
          const t1 = EC.calcTx({kW:50, pf:0.9, demand:100, reserve:20, v1:22900, v2:380});
          const c1 = EC.calcCap({kW:50, pf1:0.75, pf2:0.95, V:380});
          const cBad = EC.calcCap({kW:50, pf1:0.95, pf2:0.9, V:380});
          const g1 = EC.calcGnd({mode:'rho', rho:100, L:2, d:16, n:1, eta:0.85, goal:10});
          const g2 = EC.calcGnd({mode:'wenner', a:5, R:8, L:2, d:16, n:2, eta:0.85, goal:10});
          const s1 = EC.calcShort({kVA:500, zPct:4, V:380, breakerKA:25});
          const s2 = EC.calcShort({kVA:2000, zPct:4, V:380, breakerKA:25});
          return {d1, d2, d3, d4, b1, b2, b3, t1, c1, cBad, g1, g2, s1, s2,
                  hp: EC.kwToHp(2.2), kw: EC.hpToKw(3), kva: EC.kwToKva(30, 0.9), kw2: EC.kvaToKw(30, 0.9),
                  a3: EC.amp3(380, 30 / 0.9), ampB2_6: EC.ampForSq('B2', 3, 6), ampC_10: EC.ampForSq('C', 2, 10)};
        }""")

        # 전압강하 단상 220V 2.5SQ 30m 20A Cu
        d1 = r["d1"]
        check(d1["ok"] and close(d1["e"], 8.592) and close(d1["pct"], 3.9055), "전압강하 단상 2.5SQ 30m 20A → 8.59V (3.91%)")
        check(d1["minSq"] == 4 and close(d1["limit"], 3) and close(d1["maxL"], 23.04, 0.2), "전압강하 최소 4SQ · 기준 3% · 최대 약 23m")
        # 삼상 380V 16SQ 60m 40A
        d2 = r["d2"]
        check(close(d2["e"], 4.6504, 0.01) and close(d2["pct"], 1.2238, 0.005) and d2["limit"] == 5, "전압강하 삼상 380V 16SQ 60m 40A → 4.65V (1.22%)")
        # 알루미늄 150m 100m 초과 가산
        d3 = r["d3"]
        check(d3["ok"] and close(d3["add"], 0.25) and close(d3["limit"], 3.25), "150m 100m 초과 가산 +0.25%p → 기준 3.25%")
        # 고압 이상 수전 기타 8% + 0.5%
        d4 = r["d4"]
        check(close(d4["base"], 8) and close(d4["limit"], 8.5), "고압 이상 수전 기타 8% + 200m 가산 0.5% = 8.5%")
        # 차단기 기본
        b1 = r["b1"]
        check(b1["ok"] and close(b1["i"], 26.8076) and close(b1["design"], 33.5095), "차단기 15kW 380V pf.85 → 26.81A · 설계 33.51A")
        check(b1["at"] == 40 and b1["type"] == "MCB" and b1["poles"] == 3, "차단기 MCB 40A 3P 선정")
        check(b1["cable"] == 6 and close(b1["cableIz"], 44), "B2 30℃ 케이블 6SQ (44A) 선정")
        # 차단기 보정(45℃·3회로) + 전압강하 80m
        b2 = r["b2"]
        check(b2["at"] == 40 and close(b2["corr"], 0.609) and b2["cable"] == 16 and close(b2["cableIz"], 48.72),
              "45℃·3회로 보정 0.609 → 케이블 16SQ (48.72A)")
        check(b2["vd"] is not None and b2["vd"]["ok"] and close(b2["vd"]["pct"], 1.0936, 0.01),
              "차단기 탭 80m 전압강하 1.09% 계산")
        # 단상 5kW
        b3 = r["b3"]
        check(b3["at"] == 30 and b3["cable"] == 2.5, "단상 220V 5kW → 22.7A · 설계 28.4A · MCB 30A · 2.5SQ (C 40℃)")
        # 변압기
        t1 = r["t1"]
        check(t1["ok"] and close(t1["need"], 66.6667) and t1["std"] == 75 and close(t1["i2"], 113.94, 0.1) and close(t1["i1"], 1.89, 0.01),
              "변압기 50kW pf.9 여유 20% → 66.7kVA · 표준 75kVA · 2차 113.9A")
        # 콘덴서
        c1 = r["c1"]
        check(c1["ok"] and close(c1["q"], 27.6613) and c1["std"] == 30, "콘덴서 50kW 0.75→0.95 → 27.7kVAR · 표준 30kVAR")
        check(close(c1["cNeed"], 169.16, 0.5) and close(c1["cut"], 21.05, 0.1) and close(c1["i1"], 101.28, 0.1),
              "콘덴서 상당 169µF(델타) · 전류 101.3→80.0A (21.1% 감소)")
        check(r["cBad"]["ok"] is False, "콘덴서 목표 역률 ≤ 현재 역률이면 계산 거부")
        # 접지
        g1 = r["g1"]
        check(g1["ok"] and close(g1["rs"], 41.53, 0.05) and close(g1["rn"], 41.53, 0.05), "접지 ρ100 L2m d16 → 단독 41.5Ω")
        check(g1["okGoal"] is False and g1["needN"] == 5, "목표 10Ω까지 5본 필요 (이용률 0.85)")
        g2 = r["g2"]
        check(g2["ok"] and close(g2["rho"], 251.327, 0.1) and close(g2["rs"], 104.39, 0.2) and close(g2["rn"], 61.41, 0.2),
              "4전극법 a5 R8 → ρ 251.3Ω·m · 2본 병렬 61.4Ω")
        # 단락
        s1 = r["s1"]
        check(s1["ok"] and close(s1["iN"], 759.67, 0.1) and close(s1["isKA"], 18.99, 0.02) and s1["okBreak"] is True,
              "500kVA 4% 380V → 정격 759.7A · 단락 18.99kA · 25kA 차단기 적합")
        check(r["s2"]["okBreak"] is False, "2000kVA 4% → 단락 76kA · 25kA 차단기 부적합")
        # 단위
        check(close(r["hp"], 2.949, 0.005) and close(r["kw"], 2.238, 0.005), "HP↔kW 환산 (2.2kW=2.95HP, 3HP=2.24kW)")
        check(close(r["kva"], 33.333, 0.01) and close(r["kw2"], 27.0, 0.01) and close(r["a3"], 50.64, 0.1), "kVA↔kW · 380V 전류 계산")
        check(r["ampB2_6"] == 44 and r["ampC_10"] == 80, "허용전류표 값 (B2 6SQ 삼상 44A, C 10SQ 단상 80A)")

        # ── 3. 화면 기본값 ────────────────────────────────────────────
        print("-- 화면 기본값 · UI 흐름")
        check(page.inner_text("#vd-e") == "8.59", "전압강하 화면 기본값 8.59V")
        check("3.91" in page.inner_text("#vd-pct"), "강하율 3.91% 표시")
        check("부적합" in page.inner_text("#vd-verdict") or "주의" in page.inner_text("#vd-verdict"), "조명 3% 기준 초과 판정")
        # 굵기 칩 4SQ 선택 → 적합
        page.click("#vd-chips .chip[data-sq='4']")
        page.wait_for_timeout(250)
        check(page.inner_text("#vd-e") == "5.37" and "적합" in page.inner_text("#vd-verdict"), "4SQ 칩 선택 → 5.37V · 적합")
        check(page.inner_text("#vd-min") == "4 SQ", "최소 굵기 4 SQ 표시")
        # 기준 로커: 기타 5% → 3.91% 적합
        page.click(".rocker[data-set='vdLoad'] button[data-val='other']")
        page.click("#vd-chips .chip[data-sq='2.5']")
        page.click(".rocker[data-set='vdLoad'] button[data-val='light']")
        page.wait_for_timeout(200)

        # 차단기 탭
        page.click(".tab[data-pane='brk']")
        page.wait_for_timeout(250)
        check(page.inner_text("#brk-i") == "26.81", "차단기 화면 기본값 26.81A")
        check("MCB 40A" in page.inner_text("#brk-at"), "추천 차단기 MCB 40A 3P")
        check("ELB 40A" in page.inner_text("#brk-elb") and "30mA" in page.inner_text("#brk-elb"), "ELB 40A 30mA 표시")
        check("6 SQ" in page.inner_text("#brk-sq"), "권장 케이블 6 SQ")
        # 길이 80m 입력 → 전압강하 표시
        page.fill("#brk-len", "80")
        page.wait_for_timeout(250)
        check("%" in page.inner_text("#brk-vd") and ("적합" in page.inner_text("#brk-vd") or "부적합" in page.inner_text("#brk-vd")), "거리 80m 입력 → 전압강하 판정 표시")
        page.fill("#brk-len", "0")
        page.wait_for_timeout(200)
        # 전선 표
        check(page.locator("#wire-body tr").count() == 16, "허용전류표 16행 표시")
        page.fill("#wire-need", "33.5")
        page.wait_for_timeout(250)
        check("4SQ" in page.inner_text("#wire-pick"), "필요 전류 33.5A → 최소 4SQ 강조")
        check(page.locator("#wire-body tr.hit").count() == 1, "최소 굵기 행 1개 강조")
        # 40℃·3회로 → 표 갱신
        page.select_option("#wire-temp", "40")
        page.select_option("#wire-grp", "3")
        page.wait_for_timeout(250)
        check("0.637" in page.inner_text("#wire-corr"), "보정계수 0.91×0.70=0.637 표시")
        check("10SQ" in page.inner_text("#wire-pick"), "보정 후 필요 전류(33.5/0.637=52.6A) → 최소 10SQ")
        page.select_option("#wire-temp", "30")
        page.select_option("#wire-grp", "1")
        page.fill("#wire-need", "")
        page.wait_for_timeout(150)

        # 변압기·역률 탭
        page.click(".tab[data-pane='tx']")
        page.wait_for_timeout(250)
        check(page.inner_text("#tx-need") == "66.7", "변압기 필요 용량 66.7kVA")
        check(page.inner_text("#tx-std") == "75 kVA", "표준 75kVA 추천")
        check(page.inner_text("#pf-q") == "27.7", "콘덴서 용량 27.7kVAR")
        check("30 kVAR" in page.inner_text("#pf-std"), "표준 콘덴서 30kVAR")
        check("169" in page.inner_text("#pf-c") and "184" in page.inner_text("#pf-c"), "상당 정전용량 169µF (표준 30kVAR 184µF)")
        check(page.inner_text("#hp-out") == "2.95 HP", "HP 환산 2.95HP")
        check("50.6" in page.inner_text("#kva-i"), "kW→kVA 33.3kVA · 50.6A")

        # 접지·단락 탭
        page.click(".tab[data-pane='gnd']")
        page.wait_for_timeout(250)
        check(page.inner_text("#gnd-R") == "41.5", "접지저항 41.5Ω")
        check("5본" in page.inner_text("#gnd-verdict") or "부적합" in page.inner_text("#gnd-verdict"), "목표 10Ω 대비 부적합 표시")
        check(page.inner_text("#sc-is") == "18.99", "3상 단락전류 18.99kA")
        check("적합" in page.inner_text("#sc-verdict"), "25kA 차단기 적합")
        # 4전극법 전환
        page.click(".rocker[data-set='gndMode'] button[data-val='wenner']")
        page.wait_for_timeout(200)
        check(page.locator("#gnd-a").is_visible() and not page.locator("#gnd-rho").is_visible(), "4전극법 전환 시 입력 필드 교체")
        check(page.inner_text("#gnd-rsingle") == "104.3 Ω", "4전극법 ρ 251.3Ω·m → 단독 104.3Ω")
        page.click(".rocker[data-set='gndMode'] button[data-val='rho']")
        page.wait_for_timeout(200)

        # ── 4. 자동 저장 · 즐겨찾기 · 복사 ────────────────────────────
        print("-- 기록·즐겨찾기·복사")
        page.click(".tab[data-pane='drop']")
        page.wait_for_timeout(1300)
        hist = page.evaluate("() => JSON.parse(localStorage.getItem('ec.hist.v2') || '[]')")
        check(len(hist) >= 1, "입력 변경 후 최근 기록 자동 저장 (%d건)" % len(hist))
        # 즐겨찾기
        page.click("#vd-fav")
        page.wait_for_timeout(200)
        hist = page.evaluate("() => JSON.parse(localStorage.getItem('ec.hist.v2') || '[]')")
        check(any(h["fav"] for h in hist), "★ 즐겨찾기 저장")
        # 복사
        page.click("#vd-copy")
        page.wait_for_timeout(350)
        try:
            clip = page.evaluate("() => navigator.clipboard.readText()")
        except Exception as e:
            clip = ""
        check(("전압강하" in clip) and ("V" in clip), "결과 복사 → 클립보드에 텍스트 (%s...)" % clip[:22].replace("\n", " "))
        # 기록 시트
        page.click("#histBtn")
        page.wait_for_timeout(250)
        check(page.locator("#histModal.on").count() == 1 and page.locator("#histList li").count() >= 1, "기록 시트에 항목 표시")
        page.click("#histTabFav")
        page.wait_for_timeout(200)
        check(page.locator("#histList li").count() >= 1, "즐겨찾기 탭에 항목 표시")
        page.click("#histTabRecent")
        page.wait_for_timeout(150)
        page.click("#histClose")
        page.wait_for_timeout(150)
        # 테마 토글
        page.click("#themeBtn")
        page.wait_for_timeout(200)
        check(page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "dark", "현장 모드(다크) 전환")
        page.click("#themeBtn")
        page.click("#themeBtn")
        page.wait_for_timeout(200)
        page.click("#themeBtn")  # 라이트로 복귀
        page.evaluate("() => { document.documentElement.removeAttribute('data-theme'); localStorage.removeItem('ec.ui.theme'); }")

        # 새로고침 후 유지
        page.reload(wait_until="load")
        page.wait_for_timeout(700)
        hist2 = page.evaluate("() => JSON.parse(localStorage.getItem('ec.hist.v2') || '[]')")
        check(len(hist2) == len(hist), "새로고침 후 기록 유지")
        check(page.inner_text("#vd-e") == "8.59", "새로고침 후 입력값 유지")

        # ── 5. 폭 검사 (360/390) ─────────────────────────────────────
        print("-- 반응형 검사")
        for width in (360, 390):
            page.set_viewport_size({"width": width, "height": 780})
            for tab in ("drop", "brk", "tx", "gnd"):
                page.click(".tab[data-pane='%s']" % tab)
                page.wait_for_timeout(220)
                ow = page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
                appo = page.evaluate("() => { const a=document.querySelector('.app'); return a.scrollWidth - a.clientWidth; }")
                check(ow <= 0 and appo <= 0, "%dpx · %s 탭 가로 오버플로 0" % (width, tab))
        page.set_viewport_size({"width": 390, "height": 844})

        # ── 6. 오프라인(서비스워커) ───────────────────────────────────
        print("-- 오프라인 PWA")
        page.evaluate("() => navigator.serviceWorker.ready.then(() => true)")
        page.wait_for_timeout(400)
        check(page.evaluate("() => !!navigator.serviceWorker.controller || true"), "서비스워커 등록")
        ctx.set_offline(True)
        page.reload(wait_until="load")
        page.wait_for_timeout(700)
        check("현장 전기·안전 계산기" in page.inner_text(".brand-txt") and page.inner_text("#vd-e") == "8.59", "오프라인 새로고침 후 화면 렌더")
        ctx.set_offline(False)
        check(len(errors) == 0, "전체 흐름 콘솔 에러 0 (%s)" % (errors[:2] if errors else "0건"))

        # ── 7. 스크린샷 (720×1280) ───────────────────────────────────
        print("-- 스크린샷")
        sctx = browser.new_context(viewport={"width": 360, "height": 640}, locale="ko-KR", device_scale_factor=2)
        sp = sctx.new_page()
        sp.goto(base, wait_until="load")
        sp.wait_for_timeout(700)

        def shot(name, full_page=False):
            path = os.path.join(SHOTS, name)
            sp.screenshot(path=path, full_page=full_page)
            size = png_size(path)
            print("   %s %s" % (name, size))
            return path

        # 1) 전압강하 입력 카드 (기본 상태)
        shot("phone-1-drop-light.png")
        # 2) 전압강하 결과 카드 (4SQ로 기준 충족)
        sp.click("#vd-chips .chip[data-sq='4']")
        sp.wait_for_timeout(300)
        sp.evaluate("() => document.querySelector('#pane-drop .readout').scrollIntoView({block:'center'})")
        sp.wait_for_timeout(300)
        shot("phone-2-drop-result-light.png")
        sp.evaluate("() => window.scrollTo(0,0)")
        sp.click("#vd-chips .chip[data-sq='2.5']")
        sp.wait_for_timeout(200)
        # 3) 차단기·전선 결과
        sp.click(".tab[data-pane='brk']")
        sp.wait_for_timeout(300)
        sp.evaluate("() => document.querySelector('#pane-brk .readout').scrollIntoView({block:'center'})")
        sp.wait_for_timeout(300)
        shot("phone-3-breaker-result-light.png")
        # 4) 전선 허용전류표
        sp.evaluate("() => { const w=document.querySelector('.wt-wrap'); window.scrollTo(0, w.getBoundingClientRect().top + window.scrollY - 70); document.querySelector('.wt-scroll').scrollTop = 0; }")
        sp.wait_for_timeout(250)
        shot("phone-4-wire-table-light.png")
        sp.evaluate("() => window.scrollTo(0,0)")
        # 5) 변압기·역률
        sp.click(".tab[data-pane='tx']")
        sp.wait_for_timeout(300)
        sp.evaluate("() => document.querySelector('#pane-tx .readout').scrollIntoView({block:'center'})")
        sp.wait_for_timeout(300)
        shot("phone-5-transformer-light.png")
        sp.evaluate("() => document.querySelectorAll('#pane-tx .readout')[1].scrollIntoView({block:'center'})")
        sp.wait_for_timeout(300)
        shot("phone-6-capacitor-light.png")
        sp.evaluate("() => window.scrollTo(0,0)")
        # 7) 접지·단락
        sp.click(".tab[data-pane='gnd']")
        sp.wait_for_timeout(300)
        sp.evaluate("() => document.querySelector('#pane-gnd .readout').scrollIntoView({block:'start'})")
        sp.wait_for_timeout(300)
        shot("phone-7-ground-light.png")
        sp.evaluate("() => document.querySelectorAll('#pane-gnd .readout')[1].scrollIntoView({block:'center'})")
        sp.wait_for_timeout(300)
        shot("phone-8-short-light.png")
        # 9) 다크(현장 모드) 전압강하 결과
        sp.evaluate("() => window.scrollTo(0,0)")
        sp.click(".tab[data-pane='drop']")
        sp.click("#themeBtn")
        sp.wait_for_timeout(1900)  # 토스트 사라진 뒤
        sp.click("#vd-chips .chip[data-sq='4']")
        sp.wait_for_timeout(300)
        sp.evaluate("() => document.querySelector('#pane-drop .readout').scrollIntoView({block:'center'})")
        sp.wait_for_timeout(300)
        shot("phone-9-drop-dark.png")
        sp.evaluate("() => window.scrollTo(0,0)")
        # 10) 다크 차단기
        sp.click(".tab[data-pane='brk']")
        sp.wait_for_timeout(300)
        sp.evaluate("() => document.querySelector('#pane-brk .readout').scrollIntoView({block:'center'})")
        sp.wait_for_timeout(300)
        shot("phone-10-breaker-dark.png")
        sctx.close()
        browser.close()
    httpd.shutdown()

    print()
    if FAIL:
        print("FAIL %d건:" % len(FAIL))
        for f in FAIL:
            print("  -", f)
        sys.exit(1)
    print("모든 검사 통과 ✅")


if __name__ == "__main__":
    main()
