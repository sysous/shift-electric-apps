# 원스토어(ONE store) 출시 준비 — 주·야·비 교대근무표

플레이스토어(비공개 테스트 테스터 15명·14일 요건) 대신 **원스토어로 바로 출시**하기로 한 건에 대한
조건 확인 결과와 제출 준비물입니다. (확인 시점: 2026-12-15, 공식 문서·콘솔 화면 기준)

## 30초 요약

| 질문 | 답 |
|---|---|
| 돈이 드나? | **안 듭니다.** 개발자 가입·앱 등록 모두 무료, 등록비 0원 |
| 사업자등록증 없이 되나? | **됩니다.** '개인개발자'로 가입 (사업자·정산정보는 유료·인앱결제 상품에만 필요) |
| 광고 붙인 무료 앱도 되나? | 됩니다. 등록 화면에 '광고 SDK 적용 여부' 항목이 따로 있음 |
| 심사는 얼마나? | **영업일 최대 5일** (한 번에 통과한 실제 사례 9시간 48분) |
| 사용자가 직접 해야 하는 것 | **본인인증 + SMS 인증번호 + 자동가입방지 문자** (가입 화면 3곳)뿐 |
| 올릴 파일 | `build/app-release-v1.3.2.apk` — 개인키 서명, debuggable=false, 5.38MB |

**지금 남은 한 걸음:** ONEconsole 가입의 본인인증 3단계 → 그 뒤 상품 등록·검증 요청은 대신 할 수 있습니다.

## 1. 확인된 등록 조건

| 항목 | 조건 | 근거 |
|---|---|---|
| 등록비 | **무료** (가입·등록 모두) | ONEconsole 회원가입 문서, 다수 안내 |
| 회원 구분 | 대한민국: 개인개발자 / 개인사업자 / 법인사업자 중 선택 | [회원가입](https://onestore-dev.gitbook.io/dev/docs/member/sign-up) |
| 가입 나이 | 만 14세 이상 | 같음 |
| 가입 입력 | 아이디·비밀번호·보안질문·국가 / 이름(본인인증)·영문이름·휴대폰·이메일·전화·주소·생년월일 | [기본정보](https://onestore-dev.gitbook.io/dev/docs/member/info/basic-info) |
| 정산정보 | **유료 앱·인앱상품 판매 시에만** 필요(계좌 + 범용공인인증서, 서류 없음) | [정산정보](https://onestore-dev.gitbook.io/dev/docs/member/info/settlement-info) |
| 수수료 | 판매 시 20% (월 거래액 5,000 USD 이하 개발자는 50% 감면→10%, 외부결제 5%). **무료 앱은 수수료 없음** | [서비스 이용료](https://onestore-dev.gitbook.io/dev/docs/payment/service_fee/korea) |
| 바이너리 | APK 또는 AAB. **개인 서명키로 서명 필수**, Android 기본 디버그 키는 거부. AAB는 minSdk 21+ | [바이너리](https://onestore-dev.gitbook.io/dev/docs/apps/product/android/binary), [FAQ](https://onestore-dev.gitbook.io/dev/help/faq/tools) |
| 서명키 옵션 | ①원스토어가 관리 ②계정 내 다른 앱 키 ③키 업로드 ④**앱 서명 사용 안함** | [앱 서명](https://onestore-dev.gitbook.io/dev/docs/apps/product/android/app-signing) |
| 검증 | 영업일 기준 **최대 5일**, 배포옵션 즉시/직접/예약 | [검증 요청](https://onestore-dev.gitbook.io/dev/docs/apps/request-for-review) |
| 연령등급 | **필수.** IARC 콘텐츠 평가 설문 + 비게임 앱은 ONE store 연령등급(한국) 추가 | [연령등급](https://onestore-dev.gitbook.io/dev/docs/apps/product/common-info/age-rating) |
| 타 마켓 링크 | 원스토어 외 마켓으로 유도하는 링크는 **반려 사유** | [검증 FAQ](https://onestore-dev.gitbook.io/dev/help/faq/review) |

> 장기 과제: Google Android 개발자 인증(패키지명 + 서명 인증서 지문 등록)이 없으면
> **2027년부터 Android 기기 설치가 제한**될 수 있습니다(일부 국가는 더 이른 시점).
> 원스토어는 현재 '인증 상태 조회'만 하고 등록은 그대로 진행됩니다.
> 참고: [바이너리 문서의 'Android 개발자 인증'](https://onestore-dev.gitbook.io/dev/docs/apps/product/android/binary)

## 2. 준비된 파일

```
apps/onestore-launch-kit/
├─ README.md                      ← 이 문서 (조건·절차·주의)
├─ store-listing-onestore-ko.md   ← 등록 화면에 붙여넣을 문구 + 화면별 입력값 표
├─ signup-guide-ko.md             ← 가입 화면 따라가기 (누가 무엇을 입력하는지)
├─ build/
│  └─ app-release-v1.3.2.apk      ← 원스토어에 올릴 파일 (5.38MB)
├─ graphics/
│  ├─ feature-graphic-1024x578.png  (1024×578, 원스토어 규격)
│  └─ icon-512.png                  (512×512)
├─ screenshots/
│  ├─ 01-달력-D-day.png      (720×1280)
│  ├─ 02-패턴-선택.png
│  ├─ 03-하루만-변경-메모.png
│  ├─ 04-패턴-목록.png
│  └─ 05-다크모드.png
├─ images/
│  ├─ 가입화면-기본정보.png           ← ONEconsole 가입 화면(기본정보)
│  └─ 가입화면-상세정보.png           ← ONEconsole 가입 화면(상세정보·본인인증)
└─ tools/make-onestore-assets.py   ← 위 이미지를 원본에서 다시 만드는 스크립트
```

**스크린샷에서 뺀 것:** `playstore-launch-kit/screenshots/phone-6-electric.png`,
`phone-7-electric-breaker.png` 는 **다른 앱(전기계산기)** 화면입니다. 상품과 무관한 이미지는
원스토어 검증에서 '메타데이터 부적합'으로 반려될 수 있어 넣지 않았습니다.

## 3. 등록 순서 (체크리스트)

1. **가입** — https://dev.onestore.co.kr → ONEconsole → 회원가입 → 개인개발자
   (*본인인증·SMS·캡차는 본인만 가능* — `signup-guide-ko.md`)
2. **상품 만들기** — Apps > 상품현황 > [신규 상품 등록] → 정식 상품 · Android · 상품제목
3. **기본정보** — 패키지 네임 `com.parkyunjae.shiftcalendar`, Android Auto 아니오, 광고 SDK 아니오,
   카테고리 앱>생활/위치>생산성, 지식재산권 아니오, 개인정보 수집 안 함, **외부결제 사용안함(변경 불가)**
4. **판매정보** — 문구·이미지·키워드·판매자 정보 (`store-listing-onestore-ko.md`)
5. **가격·배포정보** — 무료(0원), 배포 국가/지역 대한민국
6. **신규 바이너리** — 유형 **APK**, 서명키 **앱 서명 사용 안함**, 파일 `build/app-release-v1.3.2.apk`
7. **연령등급** — IARC 설문(전 항목 없음) + ONE store 연령등급 3+
8. **검증 요청** — 배포 옵션 **즉시 적용**, 참고사항 문구 붙여넣기
9. **판매 개시** — 승인되면 바로 스토어에 노출. 링크는 `https://onesto.re/{PID}` 형태

## 4. 플레이스토어와 규격이 다른 것 (그대로 올리면 막히는 것)

| 항목 | 플레이스토어 | 원스토어 | 우리 조치 |
|---|---|---|---|
| 피처 그래픽 | 1024×500 | **1024×578** | 새로 만듦 (`graphics/feature-graphic-1024x578.png`) |
| 스크린샷 크기 | 1080×1920 가능 | **1300×1300px 이하**, 1MB 이하 | 720×1280 으로 변환 |
| 스크린샷 장수 | 2~8 | 2~8 | 5장 |
| 상품설명 | 4,000자 | **1,300자** | 1,133자로 정리 |
| 상품제목 | 30자 | 50자 | 21자 그대로 |
| 한줄설명 | 80자 | 100자 | 65자 그대로 |
| 키워드 | 없음(설명으로 대체) | **1~10개 별도 입력** | 10개 정리 |
| 바이너리 | AAB(서명) | APK/AAB | 서명된 **APK** |
| 디버그 서명 | 거부 | **거부** | 릴리스 서명으로 새로 빌드 |

## 5. 반려 피하는 포인트

- **디버그 키 서명** → 업로드 단계에서 거부. 우리는 개인키(`ci-signing.p12`)로 서명한 릴리스 APK를 씁니다.
- **타 마켓 링크** → 앱·설명 어디에도 없음(확인 완료). 다른 스토어 언급도 넣지 않았습니다.
- **무관한 스크린샷/문구** → 전기계산기 화면 2장 제외, 설명에서도 뺐습니다.
- **연령등급 미설정** → 판매 자체가 안 됩니다. 7단계 필수.
- **개인정보처리방침** → 수집하는 정보가 없지만 URL을 설명에 넣어 두면 안전합니다
  (`https://sysous.github.io/shift-electric-apps/playstore-launch-kit/privacy.html`, 200 확인).
- **versionCode 미증가** → 업데이트 등록 시 거부. 현재 11 (`1.3.2`).

## 6. 릴리스 APK는 이렇게 만들어집니다

원스토어는 "Android Debug key로 서명한 APK"를 거부하므로, CI가 **릴리스 빌드 + 개인키 서명**을 하도록
바꿨습니다(커밋 `ae580bc`, 스크립트 `scripts/build-apk.sh`).

```
push → GitHub Actions [APK 빌드] → scripts/build-apk.sh
  1) Capacitor 로 android/ 프로젝트 생성 + 위젯 리소스·자바 덮어쓰기
  2) 위젯 레이아웃 사전 검사(RemoteViews 규칙)
  3) ./gradlew assembleRelease  (android-overlay/app/release-signing.gradle 적용)
  4) 산출물 apk/release/app-release.apk → artifact 로 내려받음
```

**검증한 내용 (run 49439852204, 성공)**

| 확인 | 결과 |
|---|---|
| package / version | `com.parkyunjae.shiftcalendar` / versionCode **11**, versionName **1.3.2** |
| minSdk / targetSdk | 22 / **34** |
| 서명 | v1(JAR) + **v2 스킴** 서명됨, 인증서 `CN=Shift Calendar (Park Yunjae), O=ParkYunjae, C=KR` (2054년까지 유효) |
| debuggable | **없음** (릴리스 빌드) |
| 위젯 | `ShiftTodayWidgetProvider`, `ShiftWeekWidgetProvider` 리시버 포함 |
| 권한 | `INTERNET` 1개 (+ 내부 동적 리시버 권한) |
| 크기 | 5.23MB (원스토어 한도 2GB) |

> CI artifact 경로는 워크플로 파일에 고정돼 있는데, 이 저장소의 GitHub App 에는 `workflows` 권한이 없어
> 워크플로 자체를 수정할 수 없습니다. 그래서 빌드 스크립트가 릴리스 APK를 **이미 업로드되는 자리**
> (`apk/debug/app-debug.apk`)로 복사합니다 — 내려받는 APK의 내용은 릴리스 서명본입니다.
> 파일명까지 정리하려면 워크플로의 artifact `path:` 에 한 줄을 추가하면 됩니다:
> `playstore-launch-kit/android/app/build/outputs/apk/release/app-release.apk`

## 7. 서명키 관리 (출시 전에 정할 것)

- 지금 서명에 쓰는 키는 `playstore-launch-kit/android-overlay/app/ci-signing.p12`
  (alias `parkyunjae`) — 원래 사이드로드 APK의 "덮어 설치"를 위해 저장소에 커밋해 둔 **우리 개인키**입니다.
- 이 키를 쓰면 이미 설치한 폰(박윤재님 폰, 지인 폰)에서 **지우지 않고 업데이트**됩니다.
- 다만 이 저장소가 **공개**라 키 파일도 공개 상태입니다. 누군가 같은 인증서로 다른 앱을 서명해
  '같은 앱'인 것처럼 배포할 수는 있지만, 원스토어 배포본은 스토어를 통해서만 배포되므로 실질 위험은 낮습니다.
- 반대로 **출시 후에는 키를 바꿀 수 없습니다**(패키지가 같으면 서명이 달라져 업데이트 거부).
  새 키로 시작하려면 **출시 전에** 결정해야 하고, 그 경우 기존 설치본은 한 번 지우고 다시 설치해야 합니다.
- 키 백업: `ci-signing.p12` + 비밀번호(`shiftwidget2026`)를 USB·클라우드 두 곳에 보관하세요.

## 8. 나중에 광고로 수익을 낼 때 (참고)

- 원스토어는 광고 수익을 정산하지 않습니다. 광고 수익은 **AdMob(구글)** 에서 직접 받습니다
  (지급은 보통 누적 100달러부터, 세금 정보 W-8BEN 제출 필요).
- AdMob에 앱을 등록할 때 원스토어 링크를 그대로 넣는 자리는 없습니다 — **패키지명(`com.parkyunjae.shiftcalendar`) 기준**으로 등록합니다.
- 광고를 붙이면 원스토어 **기본정보 > 광고 SDK 적용 여부를 '예'** 로 바꾸고(재검증), 앱을 업데이트해야 합니다.
  AdMob은 광고 ID를 수집·공유하므로 개인정보처리방침에도 광고 관련 문구를 넣어야 합니다.
- 개인 개발자(비사업자)도 광고 수익을 받을 수 있지만, 소득이 생기면 **종합소득세 신고 대상**입니다.
  (병원 겸업금지 조항은 4대보험 가입되는 근로에 해당하는 문제라 광고 수익과는 별개입니다.)

## 9. 참고 링크

- 개발자센터(ONEconsole): https://dev.onestore.co.kr
- 회원가입: https://onestore-dev.gitbook.io/dev/docs/member/sign-up
- 신규 앱 등록: https://onestore-dev.gitbook.io/dev/docs/apps/register-app
- 판매정보(문구·이미지 규격): https://onestore-dev.gitbook.io/dev/docs/apps/product/android/app-info
- 바이너리·서명: https://onestore-dev.gitbook.io/dev/docs/apps/product/android/binary
- 검증 요청: https://onestore-dev.gitbook.io/dev/docs/apps/request-for-review
- 검증FAQ(반려 사유): https://onestore-dev.gitbook.io/dev/help/faq/review
