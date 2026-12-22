#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""사역 다이어리 v1.0.0 — 독립 검수 4: 문구 · 오타 · 제작자 표기 · 성경 저작권 · 개인정보 안내.

  · 제작자 상호·브랜드명 표기 0건 — 앱·문서·홍보·스토어 문구 전체
  · 성경 본문 문장 수록 0건 (장·절 참조만) · 안내 문구에 '성경 본문 미수록' 명시
  · 개인정보처리방침 문구 정확성 (수집 0 · 로컬 저장 · 외부 전송 없음 · 공유/백업/권한/삭제/제3자)
  · 한국어 흔한 오타 패턴 0건 · 필수 기능 명칭·탭·유형·카테고리 일관성
  · 스토어 문구 길이(설명 ≤ 3,000자 · 한 줄 ≤ 100자)와 필수 요소
  · USER_GUIDE FAQ 10+ · 실물/PDF 반영 포인트 · 스크린샷 연결
  · MUSE_PROMO_KIT 필수 섹션 · 금지 표현·주의 안내

실행: python3 pastor-ministry-kit/tools/review-4-copy.py
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
APPS = os.path.dirname(KIT)
APP = os.path.join(APPS, "pastor-ministry")
DOCS = os.path.normpath(os.path.join(APPS, "..", "documents", "weekly-apps", "2026-12-22-pastor-ministry"))
RESULTS = []


def check(cond, msg):
    ok = bool(cond)
    RESULTS.append((ok, msg))
    print(("PASS  " if ok else "FAIL  ") + msg)
    return ok


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def text_files():
    files = []
    for base in (APP, KIT):
        for dp, dn, fn in os.walk(base):
            dn[:] = [d for d in dn if d not in ("node_modules", "__pycache__", "www", "android", "icons", "screenshots", "promo", "graphics", "drawable-nodpi", "mipmap-hdpi", "mipmap-mdpi", "mipmap-xhdpi", "mipmap-xxhdpi", "mipmap-xxxhdpi")]
            for f in fn:
                if f.endswith((".html", ".json", ".js", ".java", ".xml", ".md", ".txt", ".py")):
                    files.append(os.path.join(dp, f))
    for dp, dn, fn in os.walk(DOCS):
        dn[:] = [d for d in dn if d not in ("images", "promo", "evidence")]
        for f in fn:
            if f.endswith((".md", ".txt", ".py")):
                files.append(os.path.join(dp, f))
    files += [os.path.join(APPS, "index.html"), os.path.join(APPS, "README.md")]
    return files


def main():
    print("== 검수 4: 문구 · 오타 · 제작자 표기 · 성경 · 개인정보 (독립) ==")
    files = text_files()
    check(len(files) >= 30, "검사 대상 텍스트 파일 %d개" % len(files))

    # 1) 제작자 상호 0건 (조각으로 조립해 검사 스스로가 걸리지 않게)
    forbidden = ["하얀" + "포도", "하얀 " + "포도", "hayan" + "podo", "hayan " + "podo", "hyan" + "podo", "hyan " + "podo", "hyan" + " podo"]
    hits = []
    for p in files:
        if p.endswith("review-4-copy.py") or p.endswith("verify_deliverables.py"):
            continue
        low = read(p).lower()
        for tok in forbidden:
            if tok.lower() in low:
                hits.append((os.path.relpath(p, APPS), tok))
    check(not hits, "제작자 상호·브랜드명 표기 0건 (%s)" % hits[:5])
    # 'PODO' 대문자 단독 단어도 0건
    podo_hits = [os.path.relpath(p, APPS) for p in files if not (p.endswith("review-4-copy.py") or p.endswith("verify_deliverables.py")) and re.search(r"\bPODO\b", read(p), re.I) and "PODO" in read(p)]
    check(not podo_hits, "영문 브랜드 대문자 표기 0건 (%s)" % podo_hits[:3])

    # 2) 성경 본문 문장 0건
    verses = ["태초에 하나님이 천지를 창조하시니라", "여호와는 나의 목자시니 내게 부족함이 없으리로다",
              "수고하고 무거운 짐 진 자들아", "내게 능력 주시는 자 안에서", "하나님이 세상을 이처럼 사랑하사",
              "주 예수를 믿으라 그리하면", "복 있는 사람은 악인들의 꾀를", "가라사대"]
    vhits = []
    for p in files:
        if p.endswith("review-4-copy.py") or p.endswith("verify_deliverables.py"):
            continue
        src = read(p)
        for v in verses:
            if v in src:
                vhits.append((os.path.relpath(p, APPS), v))
    check(not vhits, "성경 본문 문장 수록 0건 (%s)" % vhits[:3])
    app = read(os.path.join(APP, "index.html"))
    check("성경 본문" in app and "미수록" in app, "앱 설정·안내에 '성경 본문 미수록(장·절 참조만)' 명시")
    check("본문 구절" not in app or "장·절 참조" in app, "본문은 장·절 참조 안내로 일관")

    # 3) 개인정보처리방침 정확성
    priv = read(os.path.join(APP, "privacy.html"))
    priv_need = [
        ("시행일 2026년 12월 22일", "시행일 2026-12-22"),
        ("버전 1.0.0", "버전 1.0.0"),
        ("어떠한 개인정보도 수집하지 않습니다", "개인정보 수집 0 명시"),
        ("기기 안(브라우저 로컬 저장소)", "기기 안 로컬 저장소 저장 명시"),
        ("외부로 전송되지 않으며", "외부 전송 없음 명시"),
        ("광고·분석·결제·소셜 로그인", "광고·분석·결제 미사용 명시"),
        ("성경 본문은 저작권 보호를 위해 싣지 않으며", "성경 본문 미수록 사유"),
        ("홈 화면 위젯에 표시할 요약 값", "위젯 값 로컬 보관 명시"),
        ("allowBackup", "안드로이드 자동 백업 차단 명시"),
        ("암호화되지 않은 일반 텍스트", "백업 파일 비암호화 안내"),
        ("공유하기", "공유하기 동작 안내"),
        ("사용자가 직접 선택한 메신저 앱", "공유는 사용자 선택만"),
        ("JSON 파일로 내보내기", "백업 파일 안내"),
        ("안전하게 보관해 주세요", "백업 파일 주의 안내"),
        ("카메라, 위치, 연락처, 마이크", "권한 미요청 안내"),
        ("모든 기록 지우기", "기록 삭제 안내"),
        ("제3자(성도·셀원)의 정보", "제3자 정보 안내"),
        ("speed0447@naver.com", "문의 이메일"),
        ("심방 기록", "저장 항목: 심방 기록"),
        ("셀·순모임", "저장 항목: 셀·순모임"),
        ("중보기도", "저장 항목: 중보기도"),
    ]
    for needle, label in priv_need:
        check(needle in priv, "개인정보처리방침 — %s" % label)
    check('href="privacy.html"' in app and "개인정보처리방침" in app, "앱 설정에서 개인정보처리방침 링크")
    check("회원가입 없음" in priv and "서버 전송 없음" in priv and "100% 오프라인" in priv, "방침 상단 요약 칩 (회원가입·서버 전송 없음·100% 오프라인)")

    # 4) 오타 패턴
    typos = ["되요", "안되요", "할께요", "금새", "역활", "오랫만", "몇일", "설겆이", "웬지", "어떻해", "그러므로써", "되서", "있읍니다", "하겟습니다", "그럼니다", "봇다", "같에"]
    thits = []
    for p in files:
        if p.endswith("review-4-copy.py") or p.endswith("verify_deliverables.py"):
            continue
        src = read(p)
        for t in typos:
            if t in src:
                for m in re.finditer(t, src):
                    thits.append((os.path.relpath(p, APPS), t, src[max(0, m.start() - 12):m.start() + 14].replace("\n", " ")))
    check(not thits, "한국어 흔한 오타 패턴 0건 (%s)" % thits[:4])
    # 이중 공백(줄바꿈 제외) — 한국어 문장 내부 연속 공백 2칸 이상
    dbl = []
    for p in files:
        if p.endswith((".py", ".json", ".xml", ".java")):
            continue
        for line in read(p).splitlines():
            if re.search(r"[가-힣]  +[가-힣]", line):
                dbl.append((os.path.relpath(p, APPS), line.strip()[:50]))
    check(not dbl, "한국어 문장 내부 이중 공백 0건 (%s)" % dbl[:4])

    # 5) 필수 명칭·탭·유형·카테고리 일관성
    for need in ["오늘", "심방·양육", "셀·모임", "연간 사역", "기도·할일", "설정"]:
        check(need in app, "탭 라벨 '%s' 존재" % need)
    for t in ("병원", "가정", "새가족", "전화", "상담"):
        check("'%s'" % t in app, "심방 유형 '%s'" % t)
    for c in ("설교준비", "심방", "행정", "양육", "부서"):
        check("'%s'" % c in app, "할 일 카테고리 '%s'" % c)
    for kw in ("후속 방문일", "후속 완료", "양육 진도", "결석 메모", "지난 모임 기도제목 불러오기", "관심 필요", "교회·부서", "2027 교회력", "응답일", "JSON", "홈 화면 위젯", "카카오톡"):
        check(kw in app, "앱 문구 '%s' 존재" % kw)
    check("<title>사역 다이어리</title>" in app and "2027 MINISTRY DIARY" in app, "앱 제목·브랜드 = 사역 다이어리")
    check("교회 다이어리" in app and "패밀리" in app, "앱 안내에 교회 다이어리 패밀리 라인업 언급")
    # 다른 앱 이름이 잘못 들어가지 않았는지 (예: 교회 다이어리 제목)
    check("교회 다이어리</title>" not in app and "<h1>교회 다이어리" not in app, "앱 제목이 1호 이름으로 남아 있지 않음")

    # 6) 스토어 문구
    one = read(os.path.join(DOCS, "store-one-line-v1.0.0.txt")).strip()
    desc = read(os.path.join(DOCS, "store-description-v1.0.0.txt")).strip()
    check(len(one) <= 100 and "사역 다이어리" in one, "한 줄 소개 ≤ 100자 (%d자)" % len(one))
    check(len(desc) <= 3000, "상품 설명 ≤ 3,000자 (%d자)" % len(desc))
    for kw in ["심방", "양육", "셀", "순모임", "2027", "중보기도", "할 일", "홈 화면 위젯", "카카오톡", "오프라인", "개인정보", "성경 본문", "교회 다이어리", "onesto.re/0001015552", "실물·PDF", "2호", "무료", "privacy.html", "pastor-ministry/"]:
        check(kw in desc, "스토어 설명 필수 요소: '%s'" % kw)
    for kw in ["등록 전", "등록·제출은 사용자 확인 후"]:
        check(kw in desc, "스토어 설명 상태 표기: '%s' (미등록·제출 X)" % kw)

    # 7) USER_GUIDE
    guide = read(os.path.join(DOCS, "USER_GUIDE.md"))
    faqs = re.findall(r"\*\*Q\d+\.", guide)
    check(len(faqs) >= 10, "USER_GUIDE FAQ 10+ (%d개)" % len(faqs))
    imgs = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", guide)
    check(len(imgs) >= 10, "USER_GUIDE 스크린샷 연결 ≥ 10 (%d개)" % len(imgs))
    missing_img = [i for i in imgs if not os.path.isfile(os.path.join(DOCS, i))]
    check(not missing_img, "USER_GUIDE 이미지 경로 모두 존재 (누락 %s)" % missing_img)
    for kw in ["향후 실물 · PDF", "반영 포인트", "심방 후속", "한 줄에 한 사람", "벤치마킹", "타사", "개인정보"]:
        check(kw in guide, "USER_GUIDE 필수 항목: '%s'" % kw)
    check("MochiJelly" in guide and "처치로그" in guide and "브랜치스" in guide, "USER_GUIDE 벤치마킹 출처 표기")

    # 8) MUSE_PROMO_KIT
    promo = read(os.path.join(DOCS, "promo", "MUSE_PROMO_KIT.md"))
    for kw in ["타깃", "USP", "한 줄 카피", "상세 소개글", "블로그 글 2편", "숏폼 40초 대본", "카드뉴스 5장", "해시태그", "지켜 주세요", "발행 체크리스트", "교회 다이어리", "onesto.re/0001015552", "실물·PDF", "2호", "무료 연동 앱", "미등록"]:
        check(kw in promo, "MUSE_PROMO_KIT 필수 항목: '%s'" % kw)
    check("promo_banner.png" in promo and "promo_card_01.png" in promo and "widget_home_mockup.png" in promo, "홍보 키트 자산 목록")
    check("성경 본문" in promo and "금지" in promo, "홍보 키트 금지 사항 (성경 본문·제작자 표기)")

    passed = sum(1 for ok, _ in RESULTS if ok)
    failed = [m for ok, m in RESULTS if not ok and m]
    print("\n검수 4 결과: %d / %d PASS, %d FAIL" % (passed, len(RESULTS), len(failed)))
    if failed:
        for m in failed:
            print("  -", m)
        sys.exit(1)
    print("검수 4 전체 통과 ✅")


if __name__ == "__main__":
    main()
