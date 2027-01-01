# 앱 모음 (PWA) — 교대근무표 · 전기 계산기

피클 앱을 거치지 않고 **누구나 폰 브라우저로 열어 '홈 화면에 추가'만 하면 설치되는** 독립 웹앱(PWA) 두 개입니다.
같은 저장소가 GitHub Pages 로 그대로 배포되므로, 링크만 보내면 상대방 폰에서 바로 쓸 수 있습니다.

## 지금 열리는 주소 (배포 완료)

| 무엇 | 주소 |
|---|---|
| 앱 안내(첫 화면) | https://sysous.github.io/shift-electric-apps/ |
| 주·야·비 교대근무표 | https://sysous.github.io/shift-electric-apps/shift-calendar/ |
| 현장 전기·안전 계산기 | https://sysous.github.io/shift-electric-apps/electric-calc/ |
| 말씀 암송·QT 노트 | https://sysous.github.io/shift-electric-apps/bible-qt/ |
| 개인정보처리방침 | https://sysous.github.io/shift-electric-apps/playstore-launch-kit/privacy.html |
| 안드로이드 설치 파일(.apk) | https://sysous.github.io/shift-electric-apps/downloads/app-debug-v1.3.2.apk |
| **원스토어 업로드용 APK(서명본)** | https://sysous.github.io/shift-electric-apps/onestore-launch-kit/build/app-release-v1.3.2.apk |

## 설치 방법 (상대방에게 보낼 안내문)

**안드로이드(크롬)**
1. 위 주소를 크롬으로 연다
2. 오른쪽 위 ⋮ → **홈 화면에 추가** (또는 화면 아래 '설치' 배너)
3. 바탕화면에 생긴 아이콘을 누르면 주소창 없이 앱처럼 열린다 → **인터넷이 없어도 동작**

**아이폰(사파리)**
1. 사파리로 연다 (크롬 아님, 사파리여야 함)
2. 아래 공유 버튼 → **홈 화면에 추가**
3. 아이콘을 누르면 앱처럼 열린다


## 2026-12-18 추가 — 졸업까지 (학점·졸업요건 관리)

| 무엇 | 주소/경로 |
|---|---|
| 웹앱(PWA) | https://sysous.github.io/shift-electric-apps/grad-credit/ |
| APK(서명본) | https://sysous.github.io/shift-electric-apps/downloads/grad-credit-v1.1.0.apk |
| 개인정보처리방침 | https://sysous.github.io/shift-electric-apps/grad-credit/privacy.html |
| 웹앱 소스 | `grad-credit/` |
| 빌드 키트 | `grad-credit-kit/` (Capacitor · 아이콘 · splash · tools) |

- 패키지 `com.parkyunjae.gradtracker`, **v1.1.0(versionCode 2)**, 원스토어 AID `OA01015291`(v1.0.0으로 검증요청 · v1.1.0은 사용자 확인 후 업데이트 제출).
- **홈 화면 위젯 3종**: 진행률(2×2) · 평점 요약(4×1) · 요건(4×2). 웹앱이 `GradWidget.sync` 로 요약 JSON 을 보내면 네이티브가 `SharedPreferences("grad_widget")` 에 저장하고 위젯을 바로 다시 그립니다.
- 빌드 대상 전환: 저장소 루트 **`.artifact-target`** 값이 `grad-credit`이면 `scripts/build-grad-apk.sh`가 실행됩니다. 교대근무표 빌드로 돌아가려면 값을 `shift-calendar`로 바꾸세요(워크플로는 APK 1개만 업로드할 수 있어 이 파일로 대상을 고릅니다).
- 검수: `python3 grad-credit-kit/tools/test-grad-app.py` (크로미움 실제 렌더·그래프·위젯 payload·오프라인·오버플로 검사 + 스크린샷 생성)
- 위젯 검사: `python3 grad-credit-kit/tools/check-widgets.py` (RemoteViews 금지 태그·리소스·리시버) — 빌드 스크립트가 gradle 전에 자동 실행
- 위젯 미리보기: `python3 grad-credit-kit/tools/render-widget-previews.py`
- 그래픽: `python3 grad-credit-kit/tools/render-assets.py`, `render-promo.py`, `render-android-icons.py`, `make-manual-pdf.py`

## 2026-12-19 추가 — 현장 전기·안전 계산기 v1.1.0

| 무엇 | 주소/경로 |
|---|---|
| 웹앱(PWA) | https://sysous.github.io/shift-electric-apps/electric-calc/ |
| APK(서명본) | https://sysous.github.io/shift-electric-apps/downloads/electric-calc-v1.1.0.apk |
| 개인정보처리방침 | https://sysous.github.io/shift-electric-apps/electric-calc/privacy.html |
| 웹앱 소스 | `electric-calc/` |
| 빌드 키트 | `electric-calc-kit/` (Capacitor · 아이콘 · splash · 검수 도구) |

- 패키지 `com.parkyunjae.electriccalc`, **v1.1.0(versionCode 1)**. 원스토어 미제출(사용자 확인 후 업로드).
- 4개 탭: **전압강하**(KEC 232.3.9, 100m 초과 가산) · **차단기·전선**(MCB/MCCB/ELB, IEC 60364-5-52 허용전류표·온도/집합 보정) · **변압기·역률**(표준 용량, 콘덴서 kVAR·µF, 단위 변환) · **접지·단락**(봉 접지저항·4전극법·병렬, 변압기 %Z 단락전류).
- 최근 기록 자동 저장(60건) · ★ 즐겨찾기 · 결과 복사 · 라이트/다크(현장 모드) · 100% 오프라인(PWA 서비스워커, 외부 요청 0).
- 빌드 대상 전환: `.artifact-target` 이 `electric-calc`이면 `scripts/build-electric-apk.sh` 실행.
- 검수: `python3 electric-calc-kit/tools/test-electric-app.py` (계산식 독립 검증 · UI 흐름 · 자동 저장/복사 · 반응형 · 오프라인 + 스크린샷 10장)

## 2026-12-23 추가 — 현장 전기·안전 계산기 v1.2.0

| 무엇 | 주소/경로 |
|---|---|
| 웹앱(PWA) | https://sysous.github.io/shift-electric-apps/electric-calc/ |
| APK(서명본) | https://sysous.github.io/shift-electric-apps/downloads/electric-calc-v1.2.0.apk |
| 개인정보처리방침 | https://sysous.github.io/shift-electric-apps/electric-calc/privacy.html |
| 웹앱 소스 | `electric-calc/` |
| 빌드 키트 | `electric-calc-kit/` (Capacitor · 아이콘 · splash) |
| 업그레이드 문서·검수 | `documents/app-upgrades/electric-calc-v1.2.0/` |

- 패키지 `com.parkyunjae.electriccalc`, **v1.2.0(versionCode 3)** — v1.1.0 기록·키(`ec.hist.v2` 60건, `ec.in.*`, `ec.ui.*`) 100% 호환. 원스토어 미등록(사용자 확인 후 업로드).
- 신규 5탭: **전선·배관**(HFIX/CV/TFR-CV/IV 허용전류 + 주위온도·집합 보정, CD/HI 최소 규격 추천) · **절연·콘덴서**(KEC 132.1 절연저항 판정, 부하별 역률 콘덴서 kVA) · **전동기**(정격전류·직입/Y-Δ/인버터 기동전류·THR 정정·차단기) · **분전반**(라벨·회로·사진 메모, IndexedDB 기기 내부 저장, JSON 백업/복원) · **설비점검**(수변전 31항목·비상발전기 21항목 체크리스트, 이력·보고 복사, 검증된 한국어 YouTube 링크).
- UI: 슬레이트·엠버 현장 테마, 라이트/고대비 다크, 44px+ 터치, **한 손 큰 버튼 모드**(하단 고정 탭바).
- 검수: `documents/app-upgrades/electric-calc-v1.2.0/` (독립 검수 ①~⑤ + Claude 교차검수).

## 2026-12-28 추가 — 현장 전기·안전 계산기 v1.3.0

| 무엇 | 주소/경로 |
|---|---|
| 웹앱(PWA) | https://sysous.github.io/shift-electric-apps/electric-calc/ |
| APK(서명본) | https://sysous.github.io/shift-electric-apps/downloads/electric-calc-v1.3.0.apk |
| 개인정보처리방침 | https://sysous.github.io/shift-electric-apps/electric-calc/privacy.html |
| 웹앱 소스 | `electric-calc/` |
| 빌드 키트 | `electric-calc-kit/` (Capacitor · 아이콘 · splash) |
| 업그레이드 문서·검수 | `documents/app-upgrades/electric-calc-v1.3.0/` |

- 패키지 `com.parkyunjae.electriccalc`, **v1.3.0(versionCode 4)** — v1.2.0 기록·키 100% 호환, 원스토어 `OA01015359` 업데이트 검증요청.
- 신규 3탭: **제어반**(모터 FLC → EOCR 모델·정정·D/O-TIME → MC 주·Δ·Y → MCCB → ELB → 케이블 → 전압강하) · **시퀀스**(시운전 체크리스트 37항목·4단계, 불합격 메모·결과 복사·자동 저장) · **현장공구**(3상 불평형률, 전선관 점유율, 보호도체 PE, KEC 절연저항·접지·ELB 빠른 표).
- Android 한글 입력 개선(`captureInput: false`) · `sw.js` 캐시 `electric-calc-v1.3.0` · 360px 점검일·점검자 1열 전체 폭(달력 아이콘 겹침 수정).
- APK: 4,290,336 B · SHA-256 `74089748fdd40d7743a5c7f0ca3f729a5dbe0d19fe87cf61c0a3fd861fcc18d7` · 동일 서명 인증서 `3F:F3:CC:67:…:91:14` · GitHub Actions run 52200242336.

## 2026-12-20 추가 — 말씀 암송·QT 노트 v1.1.0

| 무엇 | 주소/경로 |
|---|---|
| 웹앱(PWA) | https://sysous.github.io/shift-electric-apps/bible-qt/ |
| APK(서명본) | https://sysous.github.io/shift-electric-apps/downloads/bible-qt-v1.1.0.apk |
| 개인정보처리방침 | https://sysous.github.io/shift-electric-apps/bible-qt/privacy.html |
| 웹앱 소스 | `bible-qt/` |
| 빌드 키트 | `bible-qt-kit/` (Capacitor · 아이콘 · splash · 검수/홍보 도구) |

- 패키지 `com.parkyunjae.bibleqt`, **v1.1.0(versionCode 1)**. 원스토어 미제출(사용자 확인 후 업로드).
- 5개 탭: **오늘**(오늘의 말씀·QT 요약·이번 주·일독 미니) · **QT**(5단계 관찰·묵상·적용·기도·감사 / 4단계 간단 노트, 지난 날 노트) · **암송**(빈칸 가리기 4단계·플래시카드·4지선다 퀴즈) · **일독**(성경 66권 1,189장 진도표, 6개월/1년/2년 목표, 오늘의 분량) · **기록**(달력·검색·태그·내 말씀·JSON 백업/복원·테마).
- 성경 본문: **개역한글(저작권 만료) 24구절 내장**. 사용자 말씀 추가·검색·태그 지원, 모든 기록은 기기 안에만 저장.
- 빌드 대상 전환: `.artifact-target` 이 `bible-qt`이면 `scripts/build-bible-apk.sh` 실행.
- 검수: `python3 bible-qt-kit/tools/test-bible-app.py` (기능 흐름 · 백업/복원 · 반응형 360/390 · 오프라인 PWA + 스크린샷 12장)

## 2026-12-21 추가 — 교회 다이어리 v1.1.0

| 무엇 | 주소/경로 |
|---|---|
| 웹앱(PWA) | https://sysous.github.io/shift-electric-apps/church-diary/ |
| APK(서명본) | https://sysous.github.io/shift-electric-apps/downloads/church-diary-v1.1.0.apk |
| 개인정보처리방침 | https://sysous.github.io/shift-electric-apps/church-diary/privacy.html |
| 웹앱 소스 | `church-diary/` |
| 빌드 키트 | `church-diary-kit/` (Capacitor · 아이콘 · splash · 위젯 리소스 · 검수/홍보 도구) |

- 패키지 `com.parkyunjae.churchdiary`, **v1.1.0(versionCode 2)**, 고정 개인 서명키(교대근무표·졸업까지와 동일 인증서).
- 6개 탭: **오늘**(날짜·절기·오늘 할 일 카드·QT·감사 3가지·이번 주 설교·일독·기도·다가오는 절기) · **달력**(2027년 절기·공휴일 24일·주일 교회력 52주·설교/QT/기도/할 일 배지·날짜 상세) · **설교**(제목·본문·설교자·핵심 메시지 3줄·적용 한 걸음·실천 체크·검색·공유하기) · **QT·기도**(본문·묵상·감사 3가지·기도제목 응답 체크/응답일·공유하기) · **할 일**(To-Do — 날짜/상시·카테고리 사역·봉사/말씀·기도/일상·★중요·완료 체크·수정/삭제·필터·완료 일괄 정리) · **일독**(성경 66권 1,189장 진행률·오늘의 제안·권별 장 체크·진행 현황 공유하기).
- v1.1.0 추가: **안드로이드 홈 화면 위젯 2종**(오늘·할 일 4×2 / 말씀·일독 요약 4×1, `DiaryTodayWidgetProvider`·`DiarySummaryWidgetProvider`), **공유하기**(카카오톡 등 — Android `Intent.ACTION_SEND` 브릿지 `ChurchDiaryBridge.shareText`, 웹은 `navigator.share` → 클립보드 복사 폴백).
- 100% 오프라인, `localStorage` 자동 저장, 미색 페이퍼 라이트/딥 네이비 다크 테마, JSON 전체 백업/복원(할 일 포함), 성경 본문 미수록(저작권 안전).
- 검수: `python3 church-diary-kit/tools/test-church-app.py` (기능 흐름 · 할 일 · 공유 · 위젯 브릿지 · 백업/복원 · 반응형 360/390 가로 오버플로 0 · 오프라인 서비스워커 · 실제 앱 스크린샷 720×1280 13장) · `python3 church-diary-kit/tools/check-widgets.py`
- 그래픽: `python3 church-diary-kit/tools/render-assets.py`, `render-promo.py`, `render-widget-previews.py`, `make-manual-pdf.py`

## 2026-12-22 추가 — 사역 다이어리 v1.0.0 (교역자·리더 사역 앱, 교회 다이어리 패밀리 2호)

| 무엇 | 주소/경로 |
|---|---|
| 웹앱(PWA) | https://sysous.github.io/shift-electric-apps/pastor-ministry/ |
| APK(서명본) | https://sysous.github.io/shift-electric-apps/downloads/pastor-ministry-v1.0.0.apk |
| 개인정보처리방침 | https://sysous.github.io/shift-electric-apps/pastor-ministry/privacy.html |
| 웹앱 소스 | `pastor-ministry/` |
| 빌드 키트 | `pastor-ministry-kit/` (Capacitor · 아이콘 · splash · 위젯 리소스 · 검수/홍보 도구) |

- 패키지 `com.parkyunjae.pastorministry`, **v1.0.0(versionCode 1)**, 고정 개인 서명키(교대근무표·졸업까지·교회 다이어리와 동일 인증서).
- 6개 탭: **오늘**(날짜·절기·다가오는 심방 D-day·오늘의 사역 할 일·사역 현황·중보기도 요약·빠른 공유) · **심방·양육**(심방 기록 — 대상·유형[병원/가정/새가족/전화/상담]·날짜·본문/권면·기도제목·후속 방문일·검색·필터·수정·삭제 + 양육/제자훈련 진도 체크) · **셀·순모임**(그룹·구성원·모임 출석 한 줄에 한 사람·결석 메모·나눔·기도제목·지난 기도제목 불러오기·최근 4모임 출석률/연속 결석·공유하기) · **연간 사역**(2027 교회력·공휴일 24일·절기 24개·주일 교회력 52주 + 교회/부서 일정 등록·필터·D-day) · **기도·할 일**(중보기도 응답 체크·응답일 자동 + 사역 To-Do 설교준비/심방/행정/양육/부서·★중요·마감일·완료 정리) · **설정·백업**(테마·JSON 백업/복원·전체 요약 복사·2단계 초기화·개인정보처리방침).
- **안드로이드 홈 화면 위젯 2종**(오늘의 사역·심방·할 일 4×2 / 사역 요약 4×1, `MinistryTodayWidgetProvider`·`MinistrySummaryWidgetProvider`), **공유하기 4종**(심방 기록·셀 모임 나눔·오늘의 사역 요약·중보기도 — Android `Intent.ACTION_SEND` 브릿지 `MinistryBridge.shareText`, 웹은 `navigator.share` → 클립보드 폴백).
- 100% 오프라인, `localStorage` 자동 저장, 미색 페이퍼 라이트/딥 네이비 다크 테마, 성경 본문 미수록(장·절 참조만). 원스토어 미제출(사용자 확인 대기).
- 검수: `python3 pastor-ministry-kit/tools/test-pastor-app.py` (기능 흐름 · 4종 공유 · 위젯 브릿지 · 백업/복원 · 반응형 360/390 가로 오버플로 0 · 오프라인 서비스워커 · 실제 앱 스크린샷 720×1280 16장) · `python3 pastor-ministry-kit/tools/check-widgets.py`
- 그래픽: `python3 pastor-ministry-kit/tools/render-assets.py`, `render-promo.py`, `render-widget-previews.py`, `make-manual-pdf.py`

## 2026-12-23 추가 — 찬양팀 다이어리 v1.0.0 (찬양팀·예배봉사자 앱, 교회 다이어리 패밀리 3호)

| 무엇 | 주소/경로 |
|---|---|
| 웹앱(PWA) | https://sysous.github.io/shift-electric-apps/worship-team/ |
| APK(서명본) | https://sysous.github.io/shift-electric-apps/downloads/worship-team-v1.0.0.apk |
| 개인정보처리방침 | https://sysous.github.io/shift-electric-apps/worship-team/privacy.html |
| 웹앱 소스 | `worship-team/` |
| 빌드 키트 | `worship-team-kit/` (Capacitor · 아이콘 · splash · 위젯 리소스 · 검수/홍보 도구) |

- 패키지 `com.parkyunjae.worshipteam`, **v1.0.0(versionCode 1)**, 고정 개인 서명키(교대근무표·교회 다이어리와 동일 인증서).
- 6개 탭: **오늘**(날짜·다음 예배 D-day·콘티 미리보기·다가오는 예배·리허설 준비·최근 곡) · **콘티**(예배별 순서 — 찬양·기도·봉독·봉헌·말씀·축도·광고, 순서 이동·삭제, 예상 총 소요시간 합산) · **곡**(곡 라이브러리 — 원키·인도키·BPM·박자·코드 진행·참고 메모·링크, **키 이조 도우미**(±반음 실시간 코드 변환, 슬래시·괄호 코드 지원), **메트로놈**(Web Audio, BPM ±5, 박자 선택)) · **리허설**(파트 8종 체크리스트·리허설 시간·메모·잘된 점/개선할 점·지난 피드백) · **로스터**(예배별 담당자 배치·대타 메모·월간 봉사 횟수 요약·공유) · **설정·백업**(테마·JSON 백업/복원·2단계 초기화·개인정보처리방침).
- **안드로이드 홈 화면 위젯 2종**(오늘의 예배 4×2 / 예배 요약 4×1, `WorshipTodayWidgetProvider`·`WorshipSummaryWidgetProvider`), **공유하기 6종**(콘티·오늘의 예배 요약·리허설 기록·곡 메모·이 달 순번표·다음 예배 봉사 — Android `Intent.ACTION_SEND` 브릿지 `WorshipBridge.shareText`, 웹은 `navigator.share` → 클립보드 폴백 → 선택 시트).
- 100% 오프라인, `localStorage` 자동 저장, 라이트/다크 테마(바이올렛 악센트), 성경 본문·저작권 가사 미수록(곡 메타데이터·사용자 메모만). 원스토어 미제출(사용자 확인 대기).
- 검수: `python3 worship-team-kit/tools/test-worship-app.py` · `python3 worship-team-kit/tools/check-widgets.py` · `review-1-data.py`~`review-4-copy.py` · `documents/weekly-apps/2026-12-23-worship-team/verify_deliverables.py --live`
- 그래픽: `python3 worship-team-kit/tools/render-assets.py`, `render-promo.py`, `render-widget-previews.py`, `make-manual-pdf.py`

## 2026-12-24 추가 — 다음세대 다이어리 v1.0.0 (주일학교 교사 앱, 교회 다이어리 패밀리 4호)

| 무엇 | 주소/경로 |
|---|---|
| 웹앱(PWA) | https://sysous.github.io/shift-electric-apps/nextgen-diary/ |
| APK(서명본) | https://sysous.github.io/shift-electric-apps/downloads/nextgen-diary-v1.0.0.apk |
| 개인정보처리방침 | https://sysous.github.io/shift-electric-apps/nextgen-diary/privacy.html |
| 웹앱 소스 | `nextgen-diary/` |
| 빌드 키트 | `nextgen-diary-kit/` (Capacitor · 아이콘 · splash · 검수/홍보 도구) |

- 패키지 `com.parkyunjae.nextgendiary`, **v1.0.0(versionCode 1)**, 고정 개인 서명키(교대근무표·교회 다이어리와 동일 인증서).
- 5개 탭 + 설정: **오늘**(날짜·다음 주일 D-day·우리 반 출석 현황·이번 주 공과·학생 기도제목·다가오는 행사) · **출석**(반 선택·날짜 이동·원터치 출석/결석/지각·결석 연락 메모·전원 출석·월 출석률·출석/결석 공유) · **공과**(제목·성경 본문 참조·핵심 포인트·적용 질문·준비물·메모, 반별 필터) · **기도**(학생별 기도제목·응답 표시·응답일 자동·응답 메모·필터) · **행사**(수련회·행사 체크리스트 — 준비물/역할/진행·담당·진행률·공유) · **설정**(테마 3종·JSON 백업/복원·전체 요약 공유·기록 지우기·방침).
- **공유하기 6종**(오늘 요약·출석 요약·결석 연락·공과·기도제목·행사 체크리스트, Android `Intent.ACTION_SEND` 브릿지 `NextgenBridge.shareText`, 웹은 `navigator.share` → 클립보드 폴백 → 선택 시트), **JSON 백업 저장** `NextgenBridge.saveBackup`(MediaStore Downloads).
- 100% 오프라인, `localStorage` 자동 저장, 라이트(미색·화이트)/다크(딥 그린) 테마, 산세리프 현대 디자인, 성경 본문 미수록(장·절 참조만), `allowBackup=false`. 원스토어는 클로드 검수 후 접수(미수신 시 미제출).
- 검수: `python3 nextgen-diary-kit/tools/test-nextgen-app.py` · `review-independent.py` · `documents/weekly-apps/2026-12-24-nextgen-diary/verify_deliverables.py --live`
- 그래픽: `python3 nextgen-diary-kit/tools/render-assets.py`, `render-promo.py`, `make-manual-pdf.py`

## 2026-12-25 추가 — 통독·기도 다이어리 v1.0.0 (만년형 성경일독·기도수첩, 교회 다이어리 패밀리 5호)

| 무엇 | 주소/경로 |
|---|---|
| 웹앱(PWA) | https://sysous.github.io/shift-electric-apps/bible-journal/ |
| APK(서명본) | https://sysous.github.io/shift-electric-apps/downloads/bible-journal-v1.0.0.apk |
| 개인정보처리방침 | https://sysous.github.io/shift-electric-apps/bible-journal/privacy.html |
| 웹앱 소스 | `bible-journal/` |
| 빌드 키트 | `bible-journal-kit/` (Capacitor · 아이콘 · splash · 검수/홍보 도구) |

- 패키지 `com.parkyunjae.biblejournal`, **v1.0.0(versionCode 1)**, 고정 개인 서명키(교대근무표·교회 다이어리와 동일 인증서).
- 4개 탭 + 설정: **오늘**(오늘 읽을 말씀 N장 원터치 체크·이어서 읽기·연속 통독일·진행 중 중보기도) · **통독표**(성경 66권 1,189장 = 구약 39권 929장 + 신약 27권 260장, 책별 진도·장 번호 그리드·검색·구약/신약·안 읽은 책만·회독) · **기도**(중보기도 — 대상·분류 7종·메모·시작일·상태 기도중/응답됨/보류, 응답 기록 타임라인, 필터·검색) · **통계**(전체·구약·신약 진도, 최근 7일·월별 읽은 장, 분류별 응답률, 읽기 목표 3·4·5장/직접 → 완독 예정일) · **설정**(테마 3종·회독 관리·JSON 백업/복원·공유 4종·예시 데이터·초기화·방침).
- **공유하기 4종**(오늘 진도·중보기도·응답 기록·전체 요약, Android `Intent.ACTION_SEND` 브릿지 `BibleBridge.shareText`, 웹은 `navigator.share` → 클립보드 폴백 → 선택 시트), **JSON 백업 저장** `BibleBridge.saveBackup`(MediaStore Downloads).
- 100% 오프라인, `localStorage` 자동 저장, 라이트(미색 페이퍼·딥 인디고 `#2d4a7c`)/다크 테마, 산세리프 현대 디자인, 성경 본문 미수록(책 이름·약어·장 수만), `allowBackup=false`. 원스토어 등록·뮤즈 전달·미니앱 스토어 제출은 사용자 최종 허락 대기.
- 검수: `python3 bible-journal-kit/tools/test-bible-journal-app.py` · `review-independent.py`
- 그래픽: `python3 bible-journal-kit/tools/render-assets.py`, `render-promo.py`, `make-manual-pdf.py`

## 2026-12-26 추가 — 수변전설비 실무 점검 v1.0.3 (전기시설관리 실무 시리즈 2호 · 2027-01-01 갱신)

- **v1.0.3(versionCode 4 · 2027-01-01)**: claude.ai 코드 검수(61/100) 지적 전면 수정 — 치명 C1~C5·중요 I1~I10·권장 반영. ① 탭을 다시 열어도 아코디언·토글·스위치·삭제 확인이 한 번만 동작하도록 `v.onclick` 단일 바인딩(C1) ② 자동 저장된 일지에도 메모·측정값·사진 변경을 즉시 동기화하고, 사진 삭제는 어떤 일지·임시본도 참조하지 않을 때만(C2) ③ 임시 저장을 날짜별 맵(`byDate`)으로 바꿔 과거 날짜를 열어도 오늘 입력 보존 + 자정 넘김 시 오늘 날짜로 자동 전환(C3) ④ 전체 초기화 중 `pagehide`/`visibilitychange`의 `saveDraft` 차단, 일지 삭제·JSON 가져오기 시 임시본 정리와 `loadState`(C4) ⑤ `tr-8`·`sf-5` 절연저항 측정 절차에 **단락접지 통제 해제 → 측정 → 방전 → 즉시 재접지** 보강(C5) ⑥ 가져온 JSON 레코드 전면 검증·`esc` 이스케이프·카운트 재계산(XSS 0, I1) ⑦ `store()`·`idbPut` 실패 시 토스트 경고·실패 배지(I2·I3) ⑧ `sw.js` 파일별 캐시·실패 로그·`index.html` 실패 시 옛 캐시 유지·새 캐시 준비 후 옛 캐시 삭제·`skipWaiting`(I4) ⑨ `me-4`에 PT비 보완(배율 = CT비 × PT비, CT 100/5 × PT 13,200/110 = 2,400배, I5) ⑩ `sf-1`·`sf-2`에서 저압용 비접촉 검전기(HIOKI 3480급) 영상 제거·고압 검전기/절연방호구/활선작업 영상으로 교체, `in-2` 피뢰기 영상·`lv-4` 불평형·최대수요 영상 교체(oEmbed 200 확인, I6·I7) ⑪ "90cm 내외" → "90cm(접근한계거리)"(I8), Android WebView에서는 인쇄 버튼을 숨기고 텍스트 요약 안내(I9), Android 9 이하 백업 저장 위치 안내 정정(I10) ⑫ 대응 화면 발전기 앱 잔여 문구 제거, 터치 영역 44px 이상(사진 삭제 ✕ 포함), `--ink3` 대비 강화, 다이얼로그 `aria-labelledby`·포커스·Esc, 점검자 이름 보존, 4년 보존 안내, 퓨즈 3상 교체 검토, PT 명판 표기 정정. SW 캐시 `substation-v1.0.3`(34항목), privacy v1.0.3. 앱 테스트·연속 동작 회귀 5종·SW 검증 전부 PASS.
- **v1.0.2(versionCode 3 · 2027-01-01)**: 책 v1.9 최신 기준과 문구 일치(결선 표기 Δ-Y·비유자격자 300cm·접지 기준 조항별 정리·원인 제거·절연 확인 전 재투입 금지·"유자격자" 통일·정기검사 시기·직무고시 기록 4년 보존 등 데이터 26곳 갱신), 법정 기준 줄바꿈 표시와 피뢰기 예외(가~라) 안내 추가, `sw.js` 캐시 `substation-v1.0.2`(CORE 쉼표 누락 수정), privacy v1.0.2.
- **v1.0.1(versionCode 2)**: 교체 5 + 신규 10 = **부위 사진 24컷**(MOF·전력량계·몰드변압기·보호계전기·유입변압기·VCB·큐비클 내부·호흡기·열화상·진상용 콘덴서·ACB·절연유·환기팬·접지저항계·절연저항계), `sf-3` **정전·복전 절차 흐름도(제319조) 도해**, 책 원고 v1.1(70쪽·그림 7-1 교체), 권한·문구·SW 캐시 `substation-v1.0.1` 갱신. 미니앱은 유튜브 링크를 정적 `<a href>`(138개)로 전환.

| 무엇 | 주소/경로 |
|---|---|
| 웹앱(PWA) | https://sysous.github.io/shift-electric-apps/substation/ |
| APK(서명본) | https://sysous.github.io/shift-electric-apps/downloads/substation-v1.0.3.apk |
| 개인정보처리방침 | https://sysous.github.io/shift-electric-apps/substation/privacy.html |
| 웹앱 소스 | `substation/` |
| 빌드 키트 | `substation-kit/` (Capacitor · 아이콘 · splash · Android 브릿지 `SubstationBridge`) |

- 패키지 `com.parkyunjae.substation`, **v1.0.3(versionCode 4)**, 고정 개인 서명키(교대근무표·교회 다이어리와 동일 인증서), **`captureInput: false`**(안드로이드 WebView 한글 입력 문제 대응).
- 5탭: **점검**(일간 7·주간 5·월간 6·분기 6·반기·연간 9 = 33항목, 정상/이상/N/A + 측정값·메모·사진) · **가이드**(7분류 42항목: 계통 이해·수전 방식 / 인입구·피뢰·개폐기 / 계기용변성기·계량 / 변압기 / 차단기·보호계전기 / 저압 배전반·역률 / 안전·법정 관리, 부위 사진 24컷 + 정전·복전 절차 흐름도(제319조), 기준값 빠른표 15개, 법정 기준 5개) · **대응**(고장·트립 13개) · **일지**(기록·날짜 필터·JSON 백업/복원·텍스트 요약·시스템 공유) · **설정**(시리즈 로드맵 1~12호).
- **공유·백업**: Android `Intent.ACTION_SEND` 브릿지 `SubstationBridge.shareText`, 웹은 `navigator.share` → 클립보드 폴백, `SubstationBridge.saveBackup`(MediaStore Downloads).
- 100% 오프라인, `localStorage` 자동 저장, 라이트(딥 슬레이트·잉크 `#0E1726`)/다크 테마, 강조색 앰버·골드, 산세리프 현대 디자인, `allowBackup=false`, 제작자 표기 0건.
- 검수·검증 기록: `documents/facility-series/02-substation/VERIFICATION.md` · `REVIEWS.md`
- 원스토어 `OA01016163` 판매중(2026-12-28 17:18 승인) · v1.0.2(versionCode 3) 업데이트 검증요청 접수(2027-01-01) · **v1.0.3(versionCode 4)은 빌드·검증 완료, 업데이트 제출은 사용자 최종 허락 대기** · 피클 미니앱 스토어는 v1.0.1 기준.

## 2026-12-27 추가 — UPS·정류기반·축전지 실무 점검 v1.0.0 (전기시설관리 실무 시리즈 3호)

- **v1.0.0(versionCode 1)**: 부위 사진 16컷, 도해 2종(`ups-double-conversion-bypass.png` UPS 이중변환·바이패스 흐름도 · `battery-outage-restore.png` 정전·복전·축전지 방전/복구 흐름도), SW 캐시 `upsbattery-v1.0.0`.

| 무엇 | 주소/경로 |
|---|---|
| 웹앱(PWA) | https://sysous.github.io/shift-electric-apps/upsbattery/ |
| APK(서명본) | https://sysous.github.io/shift-electric-apps/downloads/upsbattery-v1.0.0.apk |
| 개인정보처리방침 | https://sysous.github.io/shift-electric-apps/upsbattery/privacy.html |
| 웹앱 소스 | `upsbattery/` |
| 빌드 키트 | `upsbattery-kit/` (Capacitor · 아이콘 · splash · Android 브릿지 `UpsBatteryBridge`) |

- 패키지 `com.parkyunjae.upsbattery`, **v1.0.0(versionCode 1)**, 고정 개인 서명키(교대근무표·교회 다이어리와 동일 인증서), **`captureInput: false`**(안드로이드 WebView 한글 입력 문제 대응).
- 5탭: **점검**(일간 7·주간 5·월간 6·분기 7·반기·연간 9 = 34항목, 정상/이상/N/A + 측정값·메모·사진) · **가이드**(6분류 37항목: 계통 이해·방식·용량 / UPS 본체·인버터·바이패스 / 정류기반·DC 전원 계통 / 축전지 뱅크·셀 점검 / 측정·진단·안전 / 유지관리·교체·기록, 부위 사진 16컷 + 도해 2종, 기준값 빠른표 19개, 법정 기준 6개, 용어집) · **대응**(고장 대응 14개) · **일지**(기록·날짜 필터·JSON 백업/복원·텍스트 요약·시스템 공유) · **설정**(시리즈 로드맵 1~12호).
- **공유·백업**: Android `Intent.ACTION_SEND` 브릿지 `UpsBatteryBridge.shareText`, 웹은 `navigator.share` → 클립보드 폴백, `UpsBatteryBridge.saveBackup`(MediaStore Downloads).
- **검증된 한국어 YouTube 111개**(oEmbed HTTP 200 111/111) → 책 QR 111/111 OpenCV 2중 디코드.
- 인터넷 없이 동작, `localStorage` 자동 저장, 라이트(딥 슬레이트·잉크 `#0E1726`)/다크 테마, 강조색 앰버·골드, 산세리프 현대 디자인, `allowBackup=false`, 제작자 표기 0건.
- 검수·검증 기록: `documents/facility-series/03-ups-battery/VERIFICATION.md` · `REVIEWS.md`
- 원스토어 신규 등록·검증요청 접수 완료(2026-12-29 12:05 KST · AID `OA01016441`) · 뮤즈 `@haruapplab` 홍보 전달은 주간 한도 초기화(12-29 23:44) 이후 · 피클 미니앱 스토어 최종 제출은 사용자 확인 대기.

## 2026-12-28 추가 — 분전반·MCCB·ELB·차단기 실무 점검 v1.0.0 (전기시설관리 실무 시리즈 4호)

- **v1.0.0(versionCode 1)**: 부위 사진 16컷, 도해 3종(`panel-distribution-singleline.png` 분전반 계통·구성 단선도 · `breaker-trip-diagnosis.png` 차단기 트립 진단 흐름도 · `shutdown-restore-sequence.png` 정전·복전 순서도), SW 캐시 `panel-breaker-v1.0.0`. (로컬 브랜치 `panel-breaker-v1.0.0-local` — 아직 push 전)

| 무엇 | 주소/경로 |
|---|---|
| 웹앱 소스(PWA) | `panel-breaker/` |
| 빌드 키트 | `panel-breaker-kit/` (Capacitor · 아이콘 · splash · Android 브릿지 `PanelBreakerBridge`) |

- 패키지 `com.parkyunjae.panelbreaker`, **v1.0.0(versionCode 1)**, 고정 개인 서명키(교대근무표·교회 다이어리와 동일 인증서), **`captureInput: false`**.
- 5탭: **점검**(일간 7·주간 5·월간 6·분기 7·반기·연간 9 = 34항목, 정상/이상/N/A + 측정값·메모·사진) · **가이드**(6분류 39항목: 분전반 계통 이해·차단기 종류 / 분전반 외함·부스바·중성선·접지·배선 / 차단기 본체 / 누전·절연·접지·열화상 측정 / 안전·정전·복전·LOTO / 법정 점검·기록·유지관리, 부위 사진 16컷 + 도해 3종, 기준값 빠른표 19개, 법정 기준 7개) · **대응**(고장 대응 14개) · **일지**(기록·날짜 필터·JSON 백업/복원·텍스트 요약·시스템 공유) · **설정**(시리즈 로드맵 1~12호).
- **공유·백업**: Android `Intent.ACTION_SEND` 브릿지 `PanelBreakerBridge.shareText`, 웹은 `navigator.share` → 클립보드 폴백, `PanelBreakerBridge.saveBackup`(MediaStore Downloads).
- 인터넷 없이 동작, `localStorage` 자동 저장, 라이트(딥 슬레이트·잉크 `#0E1726`)/다크 테마, 강조색 앰버·골드, 산세리프 현대 디자인, `allowBackup=false`, 제작자 표기 0건.
- 검수·검증 기록: `documents/facility-series/04-panel-breaker/VERIFICATION.md` · `REVIEWS.md`
- 원스토어 신규 등록·검증요청 접수 완료(2026-12-29 12:05 KST · AID `OA01016441`) · 뮤즈 `@haruapplab` 홍보 전달은 주간 한도 초기화(12-29 23:44) 이후 · 피클 미니앱 스토어 최종 제출은 사용자 확인 대기.

## 폴더

```
apps/                       ← 이 폴더 전체가 저장소 루트
├─ index.html               두 앱으로 가는 안내 페이지
├─ shift-calendar/          주·야·비 교대근무표 (index.html, manifest.json, sw.js, icons/)
├─ electric-calc/           현장 전기·안전 계산기 (index.html, manifest.json, sw.js, privacy.html, icons/)
├─ electric-calc-kit/       전기 계산기 안드로이드 빌드 키트·검수 도구
├─ grad-credit/             졸업까지 · 학점·졸업요건 관리 (index.html, manifest.json, sw.js, privacy.html, icons/)
├─ grad-credit-kit/         졸업까지 안드로이드 빌드 키트·홈 위젯·검수/홍보 도구
├─ bible-qt/                말씀 암송·QT 노트 (index.html, manifest.json, sw.js, privacy.html, icons/)
├─ bible-qt-kit/            말씀 암송·QT 노트 안드로이드 빌드 키트·검수/홍보 도구
├─ church-diary/            교회 다이어리 (index.html, manifest.json, sw.js, privacy.html, icons/)
├─ church-diary-kit/        교회 다이어리 안드로이드 빌드 키트·검수/홍보 도구
├─ pastor-ministry/         사역 다이어리 · 교역자·리더 사역 앱 (index.html, manifest.json, sw.js, privacy.html, icons/)
├─ pastor-ministry-kit/     사역 다이어리 안드로이드 빌드 키트·검수/홍보 도구
├─ worship-team/            찬양팀 다이어리 · 찬양팀·예배봉사자 앱 (index.html, manifest.json, sw.js, privacy.html, icons/)
├─ worship-team-kit/        찬양팀 다이어리 안드로이드 빌드 키트·검수/홍보 도구
├─ nextgen-diary/           다음세대 다이어리 · 주일학교 교사 앱 (index.html, manifest.json, sw.js, privacy.html, icons/)
├─ nextgen-diary-kit/       다음세대 다이어리 안드로이드 빌드 키트·검수/홍보 도구
├─ bible-journal/           통독·기도 다이어리 · 만년형 성경일독·기도수첩 (index.html, manifest.json, sw.js, privacy.html, icons/)
├─ bible-journal-kit/       통독·기도 다이어리 안드로이드 빌드 키트·검수/홍보 도구
├─ substation/              수변전설비 실무 점검 · 전기시설관리 실무 시리즈 2호 (index.html, manifest.json, sw.js, privacy.html, icons/, photos/)
├─ upsbattery/              UPS·정류기반·축전지 실무 점검 · 전기시설관리 실무 시리즈 3호 (index.html, manifest.json, sw.js, privacy.html, icons/, photos/, 도해 2종)
├─ substation-kit/          수변전설비 실무 점검 안드로이드 빌드 키트 (Capacitor · 아이콘 · splash · SubstationBridge)
├─ upsbattery-kit/          UPS·정류기반·축전지 실무 점검 안드로이드 빌드 키트 (Capacitor · 아이콘 · splash · UpsBatteryBridge)
├─ panel-breaker/           분전반·MCCB·ELB·차단기 실무 점검 · 전기시설관리 실무 시리즈 4호 (index.html, manifest.json, sw.js, privacy.html, icons/, photos/, 도해 3종)
├─ panel-breaker-kit/       분전반·MCCB·ELB·차단기 실무 점검 안드로이드 빌드 키트 (Capacitor · 아이콘 · splash · PanelBreakerBridge)
├─ grounding-spd/           접지·피뢰·SPD 실무 점검 · 전기시설관리 실무 시리즈 5호 (index.html, manifest.json, sw.js, privacy.html, icons/, photos/, 도해 4종)
├─ grounding-spd-kit/       접지·피뢰·SPD 실무 점검 안드로이드 빌드 키트 (Capacitor · 아이콘 · splash · GroundingSpdBridge)
├─ power-factor/           역률 개선·진상용 콘덴서 실무 점검 · 전기시설관리 실무 시리즈 6호 (index.html, manifest.json, sw.js, privacy.html, icons/, photos/, 도해 4종) — 2026-12-30 웹앱·APK 배포, 원스토어 검증요청 접수(AID OA01016599)
├─ power-factor-kit/       역률 개선·진상용 콘덴서 실무 점검 안드로이드 빌드 키트 (Capacitor · 아이콘 · splash · PowerFactorBridge)
├─ playstore-launch-kit/    안드로이드 .apk/.aab 빌드 + 스토어 등록 준비물
├─ onestore-launch-kit/     **원스토어 출시 준비물** (문구·이미지·서명된 APK·가입 안내)
├─ scripts/                 build-apk.sh · build-aab.sh · build-electric-apk.sh · build-bible-apk.sh · build-church-apk.sh · build-pastor-apk.sh · build-worship-apk.sh · build-nextgen-apk.sh · build-bible-journal-apk.sh · build-substation-apk.sh · build-upsbattery-apk.sh · build-panel-breaker-apk.sh · build-grounding-spd-apk.sh · build-power-factor-apk.sh (Actions 가 실행하는 빌드)
├─ .github/workflows/       build-apk.yml (APK 자동 빌드 · 원본은 playstore-launch-kit/github-workflow/)
├─ .nojekyll                GitHub Pages 가 파일을 그대로 서빙하도록
└─ README.md                이 문서
```

## 2026-12-29 추가 — 접지·피뢰·SPD 실무 점검 v1.0.0 (전기시설관리 실무 시리즈 5호)

- **v1.0.0(versionCode 1)**: 부위 사진 16컷, 도해 4종(`grounding-system-singleline.png` 접지시스템 구성·계통 단선도 · `grounding-resistance-3pole.png` 3극법 전위강하법 측정 배치도 · `lightning-protection-system.png` 피뢰시스템 구성·보호범위 · `spd-installation-levels.png` SPD 타입 1·2·3 설치 위치와 보호협조), SW 캐시 `grounding-spd-v1.0.0`. (2026-12-29 main 배포 완료 · APK `downloads/grounding-spd-v1.0.0.apk` · 원스토어 AID `OA01016441` 검증요청 접수)

| 무엇 | 주소/경로 |
|---|---|
| 웹앱(PWA) | https://sysous.github.io/shift-electric-apps/grounding-spd/ |
| APK(서명본) | https://sysous.github.io/shift-electric-apps/downloads/grounding-spd-v1.0.0.apk |
| 개인정보처리방침 | https://sysous.github.io/shift-electric-apps/grounding-spd/privacy.html |
| 웹앱 소스(PWA) | `grounding-spd/` |
| 빌드 키트 | `grounding-spd-kit/` (Capacitor · 아이콘 · splash · Android 브릿지 `GroundingSpdBridge`) |

- 패키지 `com.parkyunjae.groundingspd`, **v1.0.0(versionCode 1)**, 고정 개인 서명키(교대근무표·교회 다이어리와 동일 인증서), **`captureInput: false`**.
- 5탭: **점검**(일간 7·주간 5·월간 6·분기 7·반기·연간 9 = 34항목, 정상/이상/N/A + 측정값·메모·사진) · **가이드**(6분류 40항목: 접지 기초·목적·구분·계통 / 접지극·접지도체·등전위본딩 시공 / 접지저항 측정·판정 / 피뢰설비 — 수뢰부·인하도선·접지극·피뢰기 / SPD(서지보호장치) — 선정·설치·점검 / 안전·법정 점검·기록 관리, 부위 사진 16컷 + 도해 4종, 기준값 빠른표 22개, 법정 기준 7개) · **대응**(고장 대응 14개) · **일지**(기록·날짜 필터·JSON 백업/복원·텍스트 요약·시스템 공유) · **설정**(시리즈 로드맵 1~12호).
- **공유·백업**: Android `Intent.ACTION_SEND` 브릿지 `GroundingSpdBridge.shareText`, 웹은 `navigator.share` → 클립보드 폴백, `GroundingSpdBridge.saveBackup`(MediaStore Downloads).
- 인터넷 없이 동작, `localStorage` 자동 저장, 라이트(딥 슬레이트·잉크 `#0E1726`)/다크 테마, 강조색 앰버·골드, 산세리프 현대 디자인, `allowBackup=false`, 제작자 표기 0건.
- 검수·검증 기록: `documents/facility-series/05-grounding-spd/VERIFICATION.md` · `REVIEWS.md`
- 원스토어 신규 등록·검증요청 접수 완료(2026-12-29 12:05 KST · AID `OA01016441`) · 뮤즈 `@haruapplab` 홍보 전달은 주간 한도 초기화(12-29 23:44) 이후 · 피클 미니앱 스토어 최종 제출은 사용자 확인 대기.

## 공통 원칙

- **외부 CDN·폰트·분석 도구 0개.** 모든 화면이 저장소 안 파일만으로 그려집니다(오프라인 보장).
- **서버 없음.** 근무표·계산 내역은 브라우저 `localStorage` 에만 저장됩니다.
- **회원가입·광고 없음.**
- 한국어 UI, 라이트/다크 모드 자동, 360px 폰 폭까지 넘침 없음.

## 고칠 때

1. 각 앱의 `index.html` 수정
2. `sw.js` 의 `VERSION` 문자열을 올리기 (`shift-calendar-v1.0.0` → `v1.0.1`)
3. 커밋·푸시 → Pages 는 1분 안에, APK 는 Actions 가 3~6분 안에 새로 만듭니다
4. 이미 설치한 사용자는 앱을 두 번 열면 새 버전으로 바뀝니다(서비스 워커 갱신)

아이콘·스토어 그래픽을 다시 만들려면:

```bash
pip install playwright pillow && playwright install chromium
python3 playstore-launch-kit/tools/render-assets.py
```


---

## 전기시설관리 실무 시리즈 6호 — 역률 개선·진상용 콘덴서 실무 점검 (2026-12-30 배포·원스토어 검증요청 접수)

- **상태**: 2026-12-30 `main` push·GitHub Pages 배포·APK 배포 완료. 원스토어 **AID `OA01016599`(`0001016599`) 검증요청 접수(2026. 12. 30. 오후 2:35:46 KST) · 검증요청/등록중**(승인 전 `onesto.re` 링크 안내 금지) · IARC 3+ · 무료 · 즉시 적용. 뮤즈 게시는 안 함.
- **v1.0.0(versionCode 1)**: 부위 사진 16컷, 도해 4종(`power-factor-triangle.png` 전력삼각형과 역률 개선 원리 · `capacitor-bank-singleline.png` 콘덴서 뱅크 구성·결선 단선도 · `series-reactor-harmonic.png` 직렬리액터 리액턴스비와 공진 차수 · `capacitor-safety-discharge.png` 정전·방전·검전·단락접지 절차), 현장 계산기 4종(필요 kvar · 직렬리액터 6%/13% · 정전용량/정격전류 · 역률 요금 가감), SW 캐시 `power-factor-v1.0.0`.
- 콘텐츠: 가이드 40항목(6분류) · 주기별 점검표 34 · 고장·이상 대응 14 · 기준값 24 · 법정 기준 7 · 용어 39 · 검증 영상 162(앱 정적 링크 99).
- 책 원고: `documents/facility-series/06-power-factor-capacitor/역률_개선_진상용_콘덴서_실무점검가이드_원고_v1.0.pdf` (A4 69쪽 · QR 162).
- 피클 미니앱: `mini-apps/power-factor/` · 미니앱 ID `d218f912-d0ce-45e5-9480-19415815035e` · 스토어 초안만 저장(최종 제출 안 함).

| 항목 | 내용 |
|---|---|
| 웹앱(PWA) | https://sysous.github.io/shift-electric-apps/power-factor/ |
| APK | https://sysous.github.io/shift-electric-apps/downloads/power-factor-v1.0.0.apk · `downloads/power-factor-v1.0.0.apk` · 6,685,372B · SHA-256 `db33d3ccf86841fff7547f5aa5607485c09a028a00b369761e6edf45dafea6b3` · versionCode 1 / 1.0.0 · captureInput:false |
| 원스토어 | AID `OA01016599` (`0001016599`) · 검증요청/등록중 · IARC 3+ · 무료 · 즉시 적용 · 2026-12-30 14:35:46 KST 접수 |
| 개인정보처리방침 | `power-factor/privacy.html` |
| 웹앱 소스(PWA) | `power-factor/` |
| 빌드 키트 | `power-factor-kit/` (Capacitor · 아이콘 · splash · Android 브릿지 `PowerFactorBridge`) |
| 검수·검증 기록 | `documents/facility-series/06-power-factor-capacitor/VERIFICATION.md` · `REVIEWS.md` |
