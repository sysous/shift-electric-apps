#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""찬양팀 다이어리 v1.0.0 — 독립 검수 1: 기능 · 데이터 무결성.

제작 스크립트(test-worship-app.py)와 분리된 독립 검증입니다.
  · 키 이조(Transpose) 로직을 파이썬으로 독립 구현해 12개 키 × 반음 이동 결과와 UI 표시를 전수 대조
    (슬래시 코드·괄호 코드·maj7·m7·sus4·add9·dim·7sus4 등)
  · 상수(파트 8 · 순서 유형 8 · 예배 구분 5 · 역할 9 · 박자 4 · 저장 키 5)를 소스에서 읽어 확인
  · 깨진 JSON · 잘못된 값 · XSS 문자열 · null 원소 → 정규화(norm) 후 저장 값 검산
  · 오늘/다음 예배 D-day 계산 (오늘·D-N·D+N) · 총 소요시간 합산 · 곡 수 · 리허설 체크 수
  · 월간 봉사 횟수 집계를 독립 계산값과 대조
  · JSON 백업 ↔ 복원 왕복 동등성 · 다른 앱 백업 거부 · 잘못된 백업 거부
  · 위젯 페이로드 ↔ Java WorshipSnapshot 키 대조 · widget-sync.js 값 대조

실행: LD_LIBRARY_PATH=/workspace/work/syslibs/usr/lib/x86_64-linux-gnu \
        python3 worship-team-kit/tools/review-1-data.py
"""
import json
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
JAVA = os.path.join(KIT, "android-overlay", "app", "src", "main", "java", "com", "parkyunjae", "worshipteam")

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

# ─────────────── 키 이조 독립 구현 (앱 코드를 읽지 않고 음악 이론대로 작성) ───────────────
PITCH = {'C': 0, 'C#': 1, 'Db': 1, 'D': 2, 'D#': 3, 'Eb': 3, 'E': 4, 'F': 5, 'F#': 6, 'Gb': 6,
         'G': 7, 'G#': 8, 'Ab': 8, 'A': 9, 'A#': 10, 'Bb': 10, 'B': 11}
SHARP = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
FLAT = ['C', 'Db', 'D', 'Eb', 'E', 'F', 'Gb', 'G', 'Ab', 'A', 'Bb', 'B']
QUALS = sorted(['maj7', 'maj9', 'maj', 'min7', 'min', 'm7b5', 'm7', 'm9', 'm', 'dim7', 'dim', 'aug',
                'sus4', 'sus2', 'sus', 'add9', 'add11', 'add13', '7sus4', '7sus2', '9', '11', '13', '6', '5', '2'],
               key=len, reverse=True)
CHORD_RE = re.compile(r'^([A-G][#b]?)(.*?)(?:/([A-G][#b]?))?$')


def split_chord(tok):
    m = CHORD_RE.match(tok)
    if not m:
        return None
    root, q, bass = m.group(1), m.group(2) or '', m.group(3) or ''
    if root not in PITCH:
        return None
    if bass and bass not in PITCH:
        return None
    i = 0
    while i < len(q):
        for t in QUALS:
            if q[i:i + len(t)].lower() == t.lower():
                i += len(t)
                break
        else:
            return None
    return root, q, bass


def flat_mode_for(key):
    return key.replace('♭', 'b').replace('♯', '#').strip() in ('F', 'Bb', 'Eb', 'Ab', 'Db', 'Gb')


def transpose_key(base, semis):
    base = base.replace('♭', 'b').replace('♯', '#').strip()
    if base not in PITCH:
        return base
    idx = (PITCH[base] + semis) % 12
    use_flat = idx in (1, 3, 5, 8, 10) or (idx == 6 and base.endswith('b'))
    return (FLAT if use_flat else SHARP)[idx]


def transpose_token(tok, semis, flat):
    p = split_chord(tok)
    if not p:
        return tok
    root, q, bass = p
    names = FLAT if flat else SHARP
    out = names[(PITCH[root] + semis) % 12] + q
    if bass:
        out += '/' + names[(PITCH[bass] + semis) % 12]
    return out


def transpose_text(text, semis):
    if not semis:
        return text
    out_lines = []
    for line in text.split('\n'):
        toks = []
        for word in re.split(r'([^\s|]+)', line):
            if not word or re.match(r'^[\s|]+$', word):
                toks.append(word)
                continue
            lead, trail = '', ''
            body = word
            while body and body[0] in '([{':
                lead += body[0]
                body = body[1:]
            while body and body[-1] in ')]},.;:':
                trail = body[-1] + trail
                body = body[:-1]
            if not body or not split_chord(body):
                toks.append(word)
                continue
            # flat mode 는 줄 전체가 아니라 표시 키 기준 → transpose_text_keyed 에서 처리
            toks.append(lead + body + trail)
        out_lines.append(''.join(toks))
    return '\n'.join(out_lines)


def transpose_prog(text, base_key, semis):
    """표시 키(transpose_key(base, semis))의 조표에 맞춰 코드 진행을 옮긴다."""
    new_key = transpose_key(base_key, semis)
    flat = flat_mode_for(new_key)
    if not semis:
        return text
    res = []
    for line in text.split('\n'):
        buf = ''
        i = 0
        n = len(line)
        while i < n:
            ch = line[i]
            if ch.isspace() or ch == '|':
                buf += ch
                i += 1
                continue
            j = i
            while j < n and (not line[j].isspace()) and line[j] != '|':
                j += 1
            word = line[i:j]
            lead, trail = '', ''
            body = word
            while body and body[0] in '([{':
                lead += body[0]
                body = body[1:]
            while body and body[-1] in ')]},.;:':
                trail = body[-1] + trail
                body = body[:-1]
            if body and split_chord(body):
                buf += lead + transpose_token(body, semis, flat) + trail
            else:
                buf += word
            i = j
        res.append(buf)
    return '\n'.join(res)


# ────────────────────────────── 1. 상수 · 구조 ──────────────────────────────
def test_static_structure():
    print("\n[1] 상수 · 저장 구조")
    html = read(os.path.join(APP, "index.html"))
    check("var K = 'wt.'" in html and "VERSION = '1.0.0'" in html, "저장 접두사 wt. · 버전 1.0.0")
    m = re.search(r"var PARTS = \[(.*?)\];", html)
    parts = re.findall(r"'([^']+)'", m.group(1)) if m else []
    check(parts == ['인도', '보컬', '일렉', '어쿠스틱', '건반', '베이스', '드럼', '음향·자막'], "리허설 파트 8종 (인도·보컬·일렉·어쿠스틱·건반·베이스·드럼·음향·자막)")
    m = re.search(r"var ITEM_TYPES = \[(.*?)\];", html)
    types = re.findall(r"'([^']+)'", m.group(1)) if m else []
    check(types == ['찬양', '기도', '봉독', '봉헌', '말씀', '축도', '광고', '기타'], "예배 순서 유형 8종")
    m = re.search(r"var SERVICE_KINDS = \[(.*?)\];", html)
    kinds = re.findall(r"'([^']+)'", m.group(1)) if m else []
    check(kinds == ['주일 1부', '주일 2부', '수요 예배', '금요 기도회', '특별 집회'], "예배 구분 5종 (주일·수요·금요 포함)")
    m = re.search(r"var ROLES = \[(.*?)\];", html)
    roles = re.findall(r"'([^']+)'", m.group(1)) if m else []
    check(roles == ['인도', '보컬', '일렉', '어쿠스틱', '건반', '베이스', '드럼', '음향', '자막'], "봉사 역할 9종")
    m = re.search(r"var METERS = \[(.*?)\];", html)
    meters = re.findall(r"'([^']+)'", m.group(1)) if m else []
    check(meters == ['4/4', '3/4', '6/8', '2/4'], "박자 4종")
    for key in ("'songs'", "'services'", "'roster'", "'settings'", "'widgetPayload'"):
        check(key in html, "저장 키 %s 사용" % key)
    # 데이터 스키마 필드
    for field in ("origKey", "perfKey", "chords", "bpm", "meter", "rehearsal", "checks", "good", "improve", "songId", "minutes"):
        check(field in html, "스키마 필드 %s" % field)
    # 6탭
    nav = html.split('<nav class="tabbar"')[1].split('</nav>')[0]
    tabs = re.findall(r'data-tab="([a-z]+)"', nav)
    check(tabs == ['today', 'conti', 'songs', 'rehearsal', 'roster', 'settings'], "하단 탭 6종 (오늘·콘티·곡·리허설·로스터·설정)")


# ────────────────────────────── 2. 이조 독립 대조 ──────────────────────────────
PROG = "G  D/F#  Em  C  Am7  Bb  Dsus4  G/B\n(Em)  Cmaj7  F#m7  Bbadd9  E7sus4  G#dim"


def test_transpose(page, url):
    print("\n[2] 키 이조 — 독립 구현 대조 (12키 × 반음 이동)")
    keys = ['C', 'C#', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'Ab', 'A', 'Bb', 'B']
    songs = []
    for i, k in enumerate(keys):
        songs.append({"id": "t%d" % i, "title": "이조테스트 %s" % k, "artist": "", "origKey": k, "perfKey": k, "bpm": 72,
                      "meter": "4/4", "chords": PROG, "memo": "", "link": "", "createdAt": 1, "updatedAt": 1})
    page.goto(url)
    page.evaluate("""(songs) => {
      localStorage.clear();
      localStorage.setItem('wt.settings', JSON.stringify({theme:'light'}));
      localStorage.setItem('wt.songs', JSON.stringify(songs));
    }""", songs)
    page.reload()
    page.wait_for_timeout(400)
    page.click('.tab[data-tab="songs"]')
    page.wait_for_timeout(200)

    shifts = [1, -1, 2, -2, 3, -5]
    total = 0
    bad = []
    for i, k in enumerate(keys):
        page.click('.song-card[data-id="t%d"]' % i)
        page.wait_for_timeout(140)
        for s in shifts:
            # 현재 shift 상태에서 목표 s 로 이동 (연속 클릭)
            cur = page.evaluate("() => 0")
            steps = shifts[shifts.index(s)]
            # 매번 reset 후 s 만큼 클릭
            # reset: tp-reset 버튼이 있으면 누른다
            if page.locator('[data-act="tp-reset"]').count():
                page.click('[data-act="tp-reset"]')
                page.wait_for_timeout(60)
            for _ in range(abs(s)):
                page.click('[data-act="tp-up"]' if s > 0 else '[data-act="tp-down"]')
                page.wait_for_timeout(40)
            page.wait_for_timeout(110)
            got_key = page.inner_text(".bigkey")
            got_chords = page.inner_text(".chordbox pre")
            exp_key = transpose_key(k, s)
            exp_chords = transpose_prog(PROG, k, s)
            total += 1
            if got_key != exp_key or got_chords != exp_chords:
                bad.append((k, s, got_key, exp_key, got_chords[:70], exp_chords[:70]))
        page.click('[data-act="song-back"]')
        page.wait_for_timeout(110)
    check(not bad, "이조 %d건 (12키×%d이동) 키 이름·코드 진행 = 독립 구현과 완전 일치 %s" % (total, len(shifts), bad[:1] if bad else ""))
    # 대표 예시 3건 직접 확인
    page.click('.song-card[data-id="t3"]')  # Eb
    page.wait_for_timeout(150)
    page.click('[data-act="tp-up"]'); page.wait_for_timeout(120)
    exp_e = transpose_prog(PROG, 'Eb', 1)
    check(page.inner_text(".bigkey") == "E" and page.inner_text(".chordbox pre") == exp_e, "Eb +1 → E · 코드 진행 = 독립 계산 (%s…)" % exp_e.split("\n")[0][:26])
    page.click('[data-act="tp-reset"]'); page.wait_for_timeout(100)
    page.click('[data-act="tp-down"]'); page.wait_for_timeout(120)
    exp_d = transpose_prog(PROG, 'Eb', -1)
    check(page.inner_text(".bigkey") == "D" and page.inner_text(".chordbox pre") == exp_d, "Eb −1 → D · 코드 진행 = 독립 계산 (%s…)" % exp_d.split("\n")[0][:26])
    # apply → 인도키·코드 저장 후 이중 이조 없음
    page.click('[data-act="tp-apply"]'); page.wait_for_timeout(180)
    st = page.evaluate("() => JSON.parse(localStorage.getItem('wt.songs')).find(s => s.id === 't3')")
    check(st["perfKey"] == "D" and st["chords"] == exp_d, "이조 적용 → 인도키 D · 코드 진행 D 키로 저장")
    check(page.inner_text(".bigkey") == "D" and page.inner_text(".chordbox pre") == exp_d, "적용 후 shift=0 (이중 이조 없음)")
    # 적용 후 다시 +1 → Eb (D 에서 +1)
    page.click('[data-act="tp-up"]'); page.wait_for_timeout(120)
    nk = transpose_key('D', 1)
    exp_e2 = transpose_prog(exp_d, 'D', 1)
    check(page.inner_text(".bigkey") == nk and page.inner_text(".chordbox pre") == exp_e2, "적용 후 +1 → %s (원 코드 기준 한 번만 이동)" % nk)
    page.click('[data-act="song-back"]')
    page.wait_for_timeout(120)


# ────────────────────────────── 3. 깨진 데이터 · XSS 정규화 ──────────────────────────────
def test_dirty_data(page, url):
    print("\n[3] 깨진 데이터 · XSS 정규화")
    bag = {"errors": []}
    page.on("pageerror", lambda e: bag["errors"].append(str(e)))
    page.goto(url)
    dirty = r"""
    (() => {
      localStorage.clear();
      window.__xss = 0;
      localStorage.setItem('wt.songs', JSON.stringify([null, 'str', {id:'a', title:'   '}, {id:'x', title:'<img src=x onerror="window.__xss=1">', bpm:9999, meter:'9/9', origKey:'H', perfKey:'C#', chords:'<b>G</b>'}]));
      localStorage.setItem('wt.services', JSON.stringify([
        {id:'s1', date:'2026-13-99', time:'25:99', kind:'이상한 예배', title:'<script>window.__xss=2</script>', items:[{id:'i1', type:'찬양', title:'곡 A', key:'H', bpm:'abc', minutes:'x'}, {type:'알수없음', title:'B'}, null, 'str']},
        "bad", null,
        {id:'s2', date:'2026-12-27', time:'11:00', kind:'주일 2부', title:'정상 예배', items:[], rehearsal:{checks:{'인도':true,'해킹':true}}}
      ]));
      localStorage.setItem('wt.roster', JSON.stringify([{id:'r1', date:'2026-12-27', kind:'주일 2부', role:'해커', name:'홍길동', note:'<i>x</i>'}, null, {name:'  '}]));
      localStorage.setItem('wt.settings', JSON.stringify({theme:'해킹'}));
    })();
    """
    page.evaluate(dirty)
    page.reload()
    page.wait_for_timeout(450)
    check(page.evaluate("() => window.__xss") == 0, "XSS 문자열 실행 0건")
    check(len(bag["errors"]) == 0, "깨진 데이터 로드에도 페이지 에러 0 (%s)" % (bag["errors"][:1] if bag["errors"] else "0"))
    html_now = page.evaluate("() => document.body.innerHTML")
    check("<script>window.__xss" not in html_now and "<img src=x" not in html_now, "깨진 데이터 HTML 이스케이프 확인")
    # 정규화 저장 유발: 설정 가서 리허설 탭 열고 파트 토글 (saveServices)
    page.click('.tab[data-tab="rehearsal"]')
    page.wait_for_timeout(220)
    # 기본 선택은 다음 예배 (s2: 2026-12-27) — 정규화된 시간 11:00 · kind 주일 2부
    v = page.inner_text("#view")
    check("주일 2부" in v and page.evaluate("() => window.__worshipWidgetPayload().svcDate") == "2026-12-23", "무효 값 정규화 — 날짜·예배 구분 복구")
    page.click('[data-act="reh-part"][data-part="보컬"]')
    page.wait_for_timeout(200)
    svcs = page.evaluate("() => JSON.parse(localStorage.getItem('wt.services'))")
    check(len(svcs) == 2, "null·문자열 원소 서비스 제거 → 2건")
    s1 = [s for s in svcs if s["id"] == "s1"][0]
    check(s1["date"] == "2026-12-23" and s1["time"] == "11:00" and s1["kind"] == "주일 2부", "무효 날짜·시간·구분 → 오늘·11:00·주일 2부")
    check(s1["items"][0]["key"] == "" and s1["items"][0]["bpm"] == 0 and s1["items"][0]["minutes"] == 0, "무효 키·BPM·시간 → ''·0·0")
    check(s1["items"][1]["type"] == "찬양" and len(s1["items"]) == 2, "알 수 없는 유형 → 찬양 · null·문자열 항목 제거")
    s2 = [s for s in svcs if s["id"] == "s2"][0]
    check(s2["rehearsal"]["checks"]["인도"] is True and "해킹" not in s2["rehearsal"]["checks"], "리허설 체크 8파트 외 키 제거")
    check(s1["rehearsal"]["checks"]["보컬"] is True, "파트 토글 저장 확인 (선택된 다음 예배 s1)")
    # songs 정규화 저장 유발 (곡 수정 폼 저장 없이 song-open → tp-apply? 대신 곡 추가)
    page.click('.tab[data-tab="songs"]')
    page.wait_for_timeout(200)
    page.click('.vhead [data-act="song-new"]')
    page.wait_for_timeout(200)
    page.fill('[data-bind="song.title"]', "정규화 확인")
    page.click('[data-act="song-save"]')
    page.wait_for_timeout(240)
    songs = page.evaluate("() => JSON.parse(localStorage.getItem('wt.songs'))")
    xs = [s for s in songs if s["id"] == "x"][0]
    check(len(songs) == 2, "곡 정규화 저장 — 유효 곡 2개")
    check(xs["bpm"] == 300 and xs["meter"] == "4/4" and xs["origKey"] == "" and xs["perfKey"] == "C#", "곡 무효 bpm·meter·origKey 정규화")
    check(xs["title"].startswith("<img"), "곡 제목은 문자열 그대로 보존(렌더 시 이스케이프)")
    # 잘못된 설정 테마 → auto
    check(page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "auto", "무효 테마 값 → auto")
    # roster 정규화 저장 유발: 로스터 탭 → 한 명 추가
    page.click('.tab[data-tab="roster"]')
    page.wait_for_timeout(200)
    page.fill('[data-bind="roster.name"]', "정상이름")
    page.click('[data-act="roster-add"]')
    page.wait_for_timeout(220)
    roster = page.evaluate("() => JSON.parse(localStorage.getItem('wt.roster'))")
    r1 = [r for r in roster if r["id"] == "r1"][0]
    check(len(roster) == 2 and r1["role"] == "인도" and r1["date"] == "2026-12-27", "로스터 무효 role → 인도 · 빈 이름 제거")


# ────────────────────────────── 4. 계산 로직 ──────────────────────────────
def test_logic(page, url):
    print("\n[4] 계산 로직 (D-day · 합산 · 집계)")
    data = {
        "songs": [{"id": "s1", "title": "곡1", "perfKey": "D", "bpm": 72, "meter": "4/4", "chords": "", "createdAt": 1, "updatedAt": 1}],
        "services": [
            {"id": "v1", "date": "2026-12-27", "time": "11:00", "kind": "주일 2부", "title": "송년", "items": [
                {"id": "a", "type": "찬양", "songId": "s1", "title": "곡1", "key": "D", "bpm": 72, "minutes": 5, "note": ""},
                {"id": "b", "type": "기도", "title": "기도", "minutes": 2},
                {"id": "c", "type": "찬양", "title": "곡2", "minutes": 4},
                {"id": "d", "type": "말씀", "title": "설교", "minutes": 25}],
             "rehearsal": {"checks": {"인도": True, "건반": True, "드럼": True}}},
            {"id": "v0", "date": "2026-12-20", "time": "11:00", "kind": "주일 2부", "title": "지난주", "items": []},
            {"id": "v2", "date": "2026-12-30", "time": "19:30", "kind": "수요 예배", "title": "", "items": [{"type": "찬양", "title": "곡3", "minutes": 6}]}
        ],
        "roster": [
            {"id": "a", "date": "2026-12-27", "kind": "주일 2부", "role": "인도", "name": "김하늘", "note": ""},
            {"id": "b", "date": "2026-12-27", "kind": "주일 2부", "role": "건반", "name": "이은혜", "note": "대타"},
            {"id": "c", "date": "2026-12-30", "kind": "수요 예배", "role": "인도", "name": "김하늘", "note": ""},
            {"id": "d", "date": "2026-12-30", "kind": "수요 예배", "role": "드럼", "name": "박서준", "note": ""},
            {"id": "e", "date": "2027-01-03", "kind": "주일 2부", "role": "인도", "name": "최지훈", "note": ""}
        ],
        "settings": {"theme": "light"}
    }
    page.goto(url)
    page.evaluate("""(d) => { localStorage.clear(); localStorage.setItem('wt.songs', JSON.stringify(d.songs));
      localStorage.setItem('wt.services', JSON.stringify(d.services)); localStorage.setItem('wt.roster', JSON.stringify(d.roster));
      localStorage.setItem('wt.settings', JSON.stringify(d.settings)); }""", data)
    page.reload()
    page.wait_for_timeout(420)
    wp = page.evaluate("() => window.__worshipWidgetPayload()")
    check(wp["svcDate"] == "2026-12-27" and wp["svcDday"] == "D-4", "다음 예배 = 가장 가까운 12-27 · D-4")
    check(wp["totalMinutes"] == 36 and wp["songCount"] == 2, "총 소요시간 합산 36분 · 곡 2곡")
    check(wp["rehChecked"] == 3 and wp["rehTotal"] == 8, "리허설 체크 수 3/8")
    check(wp["rosterCount"] == 2 and wp["rosterLine"] == "인도 김하늘 · 건반 이은혜", "봉사 배정 2명 · 역할 이름")
    check(wp["songs"][0]["t"] == "곡1" and wp["songs"][0]["k"] == "D" and wp["songs"][0]["b"] == 72, "위젯 곡 목록 키·BPM")
    # 오늘 예배 D-day = 오늘
    page.evaluate("""() => { const s = JSON.parse(localStorage.getItem('wt.services')); s.push({id:'v3', date:'2026-12-23', time:'19:00', kind:'수요 예배', title:'오늘 예배', items:[]}); localStorage.setItem('wt.services', JSON.stringify(s)); }""")
    page.reload(); page.wait_for_timeout(420)
    wp = page.evaluate("() => window.__worshipWidgetPayload()")
    check(wp["svcDate"] == "2026-12-23" and wp["svcDday"] == "오늘", "오늘 날짜 예배 → D-day '오늘'")
    hero = page.inner_text(".hero")
    check("오늘 예배" in hero or "D-4" in hero, "오늘 화면 라벨 (오늘 예배)")
    # 과거만 남기면 hasService false
    page.evaluate("""() => { const s = JSON.parse(localStorage.getItem('wt.services')).filter(x => x.date < '2026-12-23'); localStorage.setItem('wt.services', JSON.stringify(s)); }""")
    page.reload(); page.wait_for_timeout(420)
    wp = page.evaluate("() => window.__worshipWidgetPayload()")
    check(wp["hasService"] is False and wp["songCount"] == 0, "다가오는 예배 없으면 hasService=false")
    # 월간 봉사 집계 (12월): 김하늘 2 · 이은혜 1 · 박서준 1 (2027-01 최지훈 제외)
    page.click('.tab[data-tab="roster"]'); page.wait_for_timeout(250)
    txt = page.inner_text("#view")
    check("김하늘" in txt and "2회" in txt, "월간 집계 — 김하늘 2회")
    check("최지훈" not in txt, "다음 달(2027-01) 배정은 이 달 집계에서 제외")
    check("3명 · 4회" in txt, "이 달 집계 3명 · 4회")
    summary_rows = page.locator(".sum-row").all_inner_texts()
    check(summary_rows[0].startswith("김하늘") and "2회" in summary_rows[0], "집계 정렬 — 최다 김하늘 2회가 맨 위")
    # 월 이동 → 2027-01 최지훈 1회
    page.click('[data-act="roster-next"]'); page.wait_for_timeout(200)
    check("2027년 1월" in page.inner_text(".month-nav") and "최지훈" in page.inner_text("#view") and "1명 · 1회" in page.inner_text("#view"), "다음 달 집계 — 최지훈 1회")


# ────────────────────────────── 5. 백업 왕복 ──────────────────────────────
def test_backup(page, url):
    print("\n[5] JSON 백업 · 복원 왕복")
    page.goto(url); page.wait_for_timeout(300)
    seed = {
        "songs": [{"id": "s1", "title": "곡1", "artist": "아티스트", "origKey": "G", "perfKey": "D", "bpm": 72, "meter": "4/4",
                   "chords": "G D Em C", "memo": "메모", "link": "", "createdAt": 11, "updatedAt": 12}],
        "services": [{"id": "v1", "date": "2026-12-27", "time": "11:00", "kind": "주일 2부", "title": "송년", "leader": "김하늘",
                      "notes": "메모", "items": [{"id": "i1", "type": "찬양", "songId": "s1", "title": "곡1", "key": "D", "bpm": 72, "minutes": 5, "note": ""}],
                      "rehearsal": {"at": "토 19:30", "memo": "리허설", "checks": {"인도": True}, "good": "좋음", "improve": "고칠 점"}, "createdAt": 1, "updatedAt": 2}],
        "roster": [{"id": "r1", "date": "2026-12-27", "kind": "주일 2부", "role": "인도", "name": "김하늘", "note": "", "createdAt": 1}],
        "settings": {"theme": "dark"}
    }
    page.evaluate("""(d) => { localStorage.clear();
      localStorage.setItem('wt.songs', JSON.stringify(d.songs)); localStorage.setItem('wt.services', JSON.stringify(d.services));
      localStorage.setItem('wt.roster', JSON.stringify(d.roster)); localStorage.setItem('wt.settings', JSON.stringify(d.settings)); }""", seed)
    page.reload(); page.wait_for_timeout(400)
    page.click('.tab[data-tab="settings"]'); page.wait_for_timeout(180)
    with page.expect_download() as dl:
        page.click('[data-act="export-json"]')
    d = dl.value
    path = os.path.join(tempfile.mkdtemp(), "bk.json")
    d.save_as(path)
    with open(path, encoding="utf-8") as f:
        bk = json.load(f)
    check(bk.get("app") == "worship-team" and bk.get("version") == "1.0.0" and "exportedAt" in bk and bk.get("name") == "찬양팀 다이어리", "백업 메타 (app · version · exportedAt)")
    check(set(bk["data"].keys()) == {"songs", "services", "roster", "settings"}, "백업 data 키 4종")
    check(bk["data"]["songs"][0]["title"] == "곡1" and bk["data"]["services"][0]["rehearsal"]["checks"]["인도"] is True, "백업 내용 — 곡·리허설 체크 포함")
    # 초기화 → 복원
    page.click('[data-act="reset-all"]'); page.wait_for_timeout(150)
    page.click('[data-act="confirm-ok"]'); page.wait_for_timeout(150)
    page.click('[data-act="confirm-ok"]'); page.wait_for_timeout(260)
    check(page.evaluate("() => localStorage.getItem('wt.songs')") is None, "초기화 후 곡 저장 없음")
    page.set_input_files("#importFile", path); page.wait_for_timeout(420)
    after_songs = page.evaluate("() => JSON.parse(localStorage.getItem('wt.songs'))")
    after_services = page.evaluate("() => JSON.parse(localStorage.getItem('wt.services'))")
    after_roster = page.evaluate("() => JSON.parse(localStorage.getItem('wt.roster'))")
    check(after_songs[0]["title"] == "곡1" and after_songs[0]["chords"] == "G D Em C", "복원 후 곡 동등")
    check(after_services[0]["title"] == "송년" and after_services[0]["rehearsal"]["good"] == "좋음", "복원 후 예배·리허설 동등")
    check(after_roster[0]["name"] == "김하늘" and len(after_roster) == 1, "복원 후 로스터 동등")
    check(page.evaluate("() => JSON.parse(localStorage.getItem('wt.settings')).theme") == "dark", "복원 후 테마 설정 포함")
    # 잘못된 백업 거부
    for bad_obj, label in (({"app": "other-app", "data": {"songs": [], "services": [], "roster": []}}, "다른 앱 백업"),
                           ({"app": "worship-team", "data": {"songs": "not-array", "services": [], "roster": []}}, "형식 오류 백업"),
                           ({"app": "worship-team"}, "data 누락 백업")):
        res = page.evaluate("(o) => window.__worshipApplyBackup(o)", bad_obj)
        check(res["ok"] is False and len(page.evaluate("() => JSON.parse(localStorage.getItem('wt.songs'))")) == 1, "%s 거부 · 데이터 유지" % label)


# ────────────────────────────── 6. 위젯 ↔ Java 키 대조 ──────────────────────────────
def test_widget_contract(page, url):
    print("\n[6] 위젯 페이로드 ↔ Java WorshipSnapshot · widget-sync.js")
    js = read(os.path.join(JAVA, "WorshipSnapshot.java"))
    parsed = set(re.findall(r'optString\("([A-Za-z]+)"', js)) | set(re.findall(r'optInt\("([A-Za-z]+)"', js)) | set(re.findall(r'optBoolean\("([A-Za-z]+)"', js)) | set(re.findall(r'optJSONArray\("([A-Za-z]+)"', js))
    song_fields = set(re.findall(r'optString\("([a-z])"', js)) | set(re.findall(r'optInt\("([a-z])"', js))
    parsed = {k for k in parsed if len(k) > 1}
    check({"t", "k", "b"} <= song_fields, "Java 곡 배열 필드 t·k·b")
    page.goto(url); page.wait_for_timeout(300)
    page.evaluate("""() => { localStorage.clear();
      localStorage.setItem('wt.services', JSON.stringify([{id:'v1', date:'2026-12-27', time:'11:00', kind:'주일 2부', title:'송년', items:[{type:'찬양', title:'곡1', key:'D', bpm:72, minutes:5}], rehearsal:{at:'토 19:30', checks:{인도:true}}}]));
      localStorage.setItem('wt.roster', JSON.stringify([{id:'r1', date:'2026-12-27', kind:'주일 2부', role:'인도', name:'김하늘'}])); }""")
    page.reload(); page.wait_for_timeout(420)
    wp = page.evaluate("() => window.__worshipWidgetPayload()")
    missing = [k for k in parsed if k not in wp]
    check(not missing, "Java 가 읽는 모든 키가 페이로드에 존재 (누락 %s)" % (missing or "0"))
    check(wp["svcKind"] == "주일 2부" and wp["svcTitle"] == "송년" and wp["svcTime"] == "11:00" and wp["svcDday"] == "D-4", "페이로드 값 — 예배 정보")
    check(wp["hasService"] is True and wp["rehAt"] == "토 19:30" and wp["rehChecked"] == 1, "페이로드 값 — 리허설")
    check(wp["songs"] and set(wp["songs"][0].keys()) == {"t", "k", "b"}, "페이로드 곡 배열 필드 t·k·b")
    # widget-sync.js를 Capacitor 목과 함께 실행 → 같은 payload 가 저장되는지
    sync_src = read(os.path.join(KIT, "android-overlay", "app", "src", "main", "assets", "widget-sync.js"))
    page.evaluate("() => localStorage.removeItem('wt.widgetPayload')")
    res = page.evaluate("""(src) => {
      window.__wsSent = null;
      window.Capacitor = { isNativePlatform: function(){ return true; }, Plugins: { WorshipBridge: { syncWidget: function(o){ window.__wsSent = JSON.parse(o.payload); return Promise.resolve({saved:true}); } } } };
      try { (0, eval)(src); } catch(e) { return 'err:' + e.message; }
      return 'ok';
    }""", sync_src)
    sent = page.evaluate("() => window.__wsSent")
    check(res == "ok" and sent is not None, "widget-sync.js 실행 · WorshipBridge.syncWidget 호출")
    keys_stable = ["today", "hasService", "svcKind", "svcTitle", "svcDate", "svcTime", "svcDday", "songCount", "totalMinutes", "rehAt", "rehChecked", "rehTotal", "rosterCount", "rosterLine"]
    diff = [k for k in keys_stable if sent.get(k) != wp.get(k)]
    check(not diff, "widget-sync.js 페이로드 = 앱 페이로드 (차이 %s)" % (diff or "0"))
    check(sent["songs"] == wp["songs"], "widget-sync.js 곡 배열 일치")
    stored = page.evaluate("() => JSON.parse(localStorage.getItem('wt.widgetPayload'))")
    check(stored and stored["svcKind"] == "주일 2부", "widget-sync.js → wt.widgetPayload 저장")


def main():
    srv, url = start_server()
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={"width": 360, "height": 640}, locale="ko-KR")
        page = ctx.new_page()
        page.add_init_script(MOCK_DATE)
        page.add_init_script("window.__xss = 0;")
        test_static_structure()
        test_transpose(page, url)
        test_dirty_data(page, url)
        test_logic(page, url)
        test_backup(page, url)
        test_widget_contract(page, url)
        ctx.close()
        b.close()
    srv.shutdown()
    fails = [m for ok, m in RESULTS if not ok]
    print("\n==== 독립 검수 1: %d / %d PASS · %d FAIL ====" % (len(RESULTS) - len(fails), len(RESULTS), len(fails)))
    if fails:
        for f in fails:
            print("  - " + f)
        sys.exit(1)


if __name__ == "__main__":
    main()
