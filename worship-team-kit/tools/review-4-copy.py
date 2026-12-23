#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""찬양팀 다이어리 v1.0.0 — 독립 검수 4: 문구 · 오타 · 제작자 표기 · 저작권 · 개인정보.

  · 제작자 상호·브랜드·개인 실명·특정 표현 0건 (앱·키트·문서·홍보물·스토어 문구 전체)
    — 검사 스크립트 스스로가 걸리지 않도록 조각으로 만든 패턴을 쓴다.
  · 성경 본문·찬양 가사 미수록 (저작권) — 미리 넣은 곡 없음 · 가사/본문 패턴 0
  · 흔한 오타·비문 패턴 · 남은 템플릿 표기(사역 다이어리·pastor 등) 0
  · 웹앱 메타·매니페스트·개인정보처리방침 필수 항목
  · 스토어 문구 길이(≤3,000 / 한 줄 ≤100) · 금지 표현 0
  · 사용 설명서( FAQ 10+ · 스크린샷 참조 ) · 홍보 키트 · 클로드 검수 요청서 존재
  · 앱 화면에 undefined/NaN 노출 0

실행: python3 worship-team-kit/tools/review-4-copy.py
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
APPS = os.path.dirname(KIT)
WS = os.path.dirname(APPS)
APP = os.path.join(APPS, "worship-team")
KITDIR = KIT
DOCS = os.path.join(WS, "documents", "weekly-apps", "2026-12-23-worship-team")
SELF = os.path.abspath(__file__)

RESULTS = []


def check(cond, msg):
    ok = bool(cond)
    RESULTS.append((ok, msg))
    print(("PASS  " if ok else "FAIL  ") + msg)
    return ok


def read(p):
    with open(p, encoding="utf-8", errors="ignore") as f:
        return f.read()


# 검사 스크립트 스스로가 걸리지 않도록 조각으로 만든다.
FORBIDDEN = [
    "하얀" + "포도", "하얀 " + "포도", "hayan" + "podo", "hayan" + " podo", "hyan" + "podo", "hyan" + " podo",
    "성도" + "용", "관리" + "집사", "오늘" + "근무", "박윤" + "재",
]
TEXT_EXT = (".html", ".js", ".json", ".css", ".md", ".txt", ".java", ".xml", ".py", ".yml", ".yaml", ".cfg", ".gradle", ".properties")
SKIP_DIRS = {"node_modules", ".git", "__pycache__", "www", "android", ".gradle"}


def walk(root, exts=TEXT_EXT):
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d not in SKIP_DIRS]
        for f in fn:
            if f.lower().endswith(exts):
                p = os.path.join(dp, f)
                if os.path.abspath(p) == SELF:
                    continue
                yield p


def test_forbidden():
    print("\n[1] 제작자 상호 · 개인 실명 · 금지 표현")
    hits = []
    roots = [APP, KITDIR, DOCS]
    for root in roots:
        if not os.path.isdir(root):
            continue
        for p in walk(root):
            rel = os.path.relpath(p, WS)
            if "/evidence/" in p.replace("\\", "/") and not p.endswith("verification.md"):
                continue  # 증빙 로그(검수 출력)는 원문 로그로 보관
            s = read(p)
            low = s.lower()
            for t in FORBIDDEN:
                if t.lower() in low:
                    hits.append((rel, t[:3] + "…"))
    check(not hits, "앱·키트·문서·홍보물 전체에 금지 표현 0건 %s" % (hits[:3] or ""))
    # PDF 텍스트도 확인
    pdf = os.path.join(DOCS, "USER_GUIDE.pdf")
    if os.path.isfile(pdf):
        try:
            from pypdf import PdfReader
            r = PdfReader(pdf)
            alltext = "".join((p.extract_text() or "") for p in r.pages).lower()
            ph = [t[:3] for t in FORBIDDEN if t.lower() in alltext]
            check(not ph and len(r.pages) >= 20, "USER_GUIDE.pdf(%d쪽) 금지 표현 0건" % len(r.pages))
        except Exception as e:
            check(False, "PDF 텍스트 확인 실패: %s" % e)


def test_leftover_template():
    print("\n[2] 남은 템플릿 표기 · 고유 브랜드 일관성")
    bad = []
    for root in (APP, KITDIR):
        for p in walk(root, (".html", ".js", ".json", ".java", ".xml", ".py")):
            if "/tools/" in p.replace("\\", "/") and (os.path.basename(p).startswith(("review-", "test-", "render-", "check-", "make-"))):
                continue
            s = read(p)
            for pat in ("pastor", "pastorministry", "PastorMinistry", "MinistryBridge", "MinistryWidget", "widget_ministry", "사역 다이어리", "심방"):
                if pat in s:
                    bad.append((os.path.relpath(p, WS), pat))
    check(not bad, "앱·키트 소스에 다른 앱 템플릿 표기 0건 %s" % (bad[:3] or ""))
    hits = []
    for root in (APP, DOCS):
        for p in walk(root, (".html", ".json", ".md", ".txt")):
            if os.path.basename(p) == "review-4-copy.py":
                continue
            s = read(p)
            if s.count("찬양팀 다이어리") == 0 and os.path.basename(p) in ("index.html", "manifest.json", "privacy.html", "USER_GUIDE.md"):
                hits.append(os.path.relpath(p, WS))
    check(not hits, "주요 파일에 앱 이름 '찬양팀 다이어리' 일관 %s" % (hits or ""))


def test_copy_quality():
    print("\n[3] 문구 · 오타 · 저작권")
    html = read(os.path.join(APP, "index.html"))
    typos = ["되요", "돼여", "왠만", "어떻해", "갯수", "몇일", "할께", "역활", "그럼으로", "금새", "오랫만", "않되", "안되요",
             "이예", "해주세여", "그러므로써", "어의없", "넓은의미", "예를들어"]
    found = [t for t in typos if t in html]
    check(not found, "흔한 오타·비문 패턴 0건 %s" % (found or ""))
    check("console.log" not in html and "debugger" not in html and "TODO" not in html and "FIXME" not in html, "디버그·TODO 잔여 코드 0")
    # 저작권: 미리 넣은 곡/가사 없음
    check("loadJSON('songs', [])" in html, "미리 넣은 곡 없음 (기본값 빈 배열)")
    check("loadJSON('services', [])" in html and "loadJSON('roster', [])" in html, "미리 넣은 콘티·로스터 없음")
    # 가사로 의심되는 여러 줄 따옴표 문장(줄바꿈 2개 이상 + 30자 이상) 0 — UI 안내 한 줄 문장은 제외
    lyric_like = re.findall(r"'([가-힣][^']{30,})'", html)
    lyric_like = [x for x in lyric_like if x.count("\n") >= 2]
    check(len(lyric_like) == 0, "가사·본문으로 의심되는 여러 줄 문장 0건 (%d)" % len(lyric_like))
    # 성경 본문 참조 패턴 0 (장:절 형태)
    refs = re.findall(r"[가-힣]{2,6}\s*\d+장\s*\d+절", html)
    check(not refs, "성경 본문·장절 인용 0건 %s" % (refs[:2] or ""))
    for word in ("창세기", "출애굽기", "시편", "요한복음", "로마서", "개역"):
        check(word not in html, "성경 관련 본문 단어 '%s' 없음" % word)
    # 개인정보·안내 문구
    for phrase in ("100% 오프라인", "광고 없음", "회원가입 없음", "이 기기의 저장소", "성경 본문·저작권 곡 가사 미수록"):
        check(phrase in html, "앱 안내 문구 포함: %s" % phrase)


def test_webapp_meta():
    print("\n[4] 웹앱 메타 · 매니페스트 · 개인정보처리방침")
    html = read(os.path.join(APP, "index.html"))
    check('<html lang="ko"' in html, "html lang=ko")
    check('name="viewport"' in html and 'name="color-scheme"' in html and 'name="theme-color"' in html, "viewport · color-scheme · theme-color")
    check("<title>찬양팀 다이어리</title>" in html, "title = 찬양팀 다이어리")
    check('<link rel="manifest" href="manifest.json">' in html and 'href="icons/icon-192.png"' in html and 'apple-touch-icon' in html, "manifest · 아이콘 연결")
    check('href="privacy.html"' in html, "개인정보처리방침 링크")
    check('<script src=' not in html and '<link rel="stylesheet"' not in html, "외부 스크립트·스타일시트 없음 (단일 파일)")
    mf = json.loads(read(os.path.join(APP, "manifest.json")))
    check(mf["name"] == "찬양팀 다이어리" and mf["short_name"] == "찬양팀 다이어리", "manifest name/short_name")
    check(mf["display"] == "standalone" and mf["lang"] == "ko" and mf["theme_color"] == "#16152c" and mf["background_color"] == "#f4f3ee", "manifest display·lang·색")
    check(len(mf["icons"]) == 4 and all(os.path.isfile(os.path.join(APP, i["src"])) for i in mf["icons"]), "manifest 아이콘 4종 파일 존재")
    pv = read(os.path.join(APP, "privacy.html"))
    for key in ("찬양팀 다이어리 개인정보처리방침", "시행일 2026년 12월 23일", "버전 1.0.0", "곡 라이브러리", "예배 콘티", "리허설", "봉사 로스터",
                "allowBackup", "JSON", "제3자", "speed0447@naver.com", "100% 오프라인"):
        check(key in pv, "개인정보처리방침 항목: %s" % key)
    check("사역 다이어리" not in pv and "심방" not in pv, "개인정보처리방침에 다른 앱 용어 없음")


def test_store_and_docs():
    print("\n[5] 스토어 문구 · 문서 · 홍보 키트")
    desc = read(os.path.join(DOCS, "store-description-v1.0.0.txt")).strip()
    one = read(os.path.join(DOCS, "store-one-line-v1.0.0.txt")).strip()
    check(300 <= len(desc) <= 3000, "스토어 상품설명 길이 %d자 (300~3,000)" % len(desc))
    check(1 <= len(one) <= 100, "한 줄 소개 길이 %d자 (≤100)" % len(one))
    for key in ("찬양팀 다이어리", "예배 콘티", "키 이조", "메트로놈", "리허설", "봉사 로스터", "위젯", "무료", "원스토어 등록 전"):
        check(key in desc, "스토어 설명 항목: %s" % key)
    guide = read(os.path.join(DOCS, "USER_GUIDE.md"))
    faq = len(re.findall(r"\*\*Q\d+\.", guide))
    check(faq >= 10, "USER_GUIDE FAQ %d문항 (≥10)" % faq)
    imgs = re.findall(r"\]\((images/[^)]+)\)", guide)
    check(len(imgs) >= 12 and all(os.path.isfile(os.path.join(DOCS, i)) for i in imgs), "USER_GUIDE 스크린샷 참조 %d개 모두 존재" % len(imgs))
    for sec in ("예배 콘티", "키 이조", "메트로놈", "리허설", "봉사 로스터", "공유하기", "위젯", "백업", "개인정보"):
        check(sec in guide, "USER_GUIDE 섹션: %s" % sec)
    check(os.path.isfile(os.path.join(DOCS, "USER_GUIDE.pdf")) and os.path.getsize(os.path.join(DOCS, "USER_GUIDE.pdf")) > 500000, "USER_GUIDE.pdf 존재·용량")
    kit = read(os.path.join(DOCS, "promo", "MUSE_PROMO_KIT.md"))
    for key in ("인스타그램 피드", "유튜브 쇼츠", "스레드·X", "말씀과 꽃", "교대근무표", "교회 다이어리", "원스토어", "미등록", "실제 게시", "금지 표현"):
        check(key in kit, "홍보 키트 항목: %s" % key)
    check("https://sysous.github.io/shift-electric-apps/worship-team/" in kit, "홍보 키트 웹앱 링크")
    check("https://sysous.github.io/shift-electric-apps/downloads/worship-team-v1.0.0.apk" in kit, "홍보 키트 APK 링크")
    check("onesto.re/" not in kit or "onesto.re/" in kit and "상품 링크" in kit, "홍보 키트에 추측한 원스토어 링크 없음")
    # 홍보 키트·배너 문구 금지 표현 (100% 오프라인 단정)
    check("100% 오프라인" not in kit, "홍보 키트에 '100% 오프라인' 단정 없음")
    # 홍보 이미지 규격
    from PIL import Image
    b1080 = os.path.join(DOCS, "promo", "banner_worship_1080.png")
    check(os.path.isfile(b1080) and Image.open(b1080).size == (1080, 1080), "대표 배너 banner_worship_1080.png 1080×1080")
    for nm, sz in (("promo_card_01.png", (1080, 1080)), ("promo_card_02.png", (1080, 1080)), ("promo_card_03.png", (1080, 1080)),
                   ("promo_banner.png", (1200, 630)), ("widget_home_mockup.png", (1080, 1180)), ("feature-graphic.png", (1024, 578))):
        p = os.path.join(DOCS, "promo", nm)
        check(os.path.isfile(p) and Image.open(p).size == sz, "홍보 이미지 %s %s" % (nm, "×".join(map(str, sz))))
    chk = read(os.path.join(DOCS, "CLAUDE_REVIEW_PROMPT.md")) if os.path.isfile(os.path.join(DOCS, "CLAUDE_REVIEW_PROMPT.md")) else ""
    check(len(chk) > 5000 and "검수 요청" in chk, "CLAUDE_REVIEW_PROMPT.md 존재(%d bytes)" % len(chk))


def main():
    test_forbidden()
    test_leftover_template()
    test_copy_quality()
    test_webapp_meta()
    test_store_and_docs()
    fails = [m for ok, m in RESULTS if not ok]
    print("\n==== 독립 검수 4: %d / %d PASS · %d FAIL ====" % (len(RESULTS) - len(fails), len(RESULTS), len(fails)))
    if fails:
        for f in fails:
            print("  - " + f)
        sys.exit(1)


if __name__ == "__main__":
    main()
