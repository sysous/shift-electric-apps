# 실수령달력 v2.1.0 — 원스토어 업데이트 대기 세트 (2026-12-17 준비)

> **상태: 검증 대기 중. 아직 원스토어에 올리지 않았습니다.**
> 기존 v2.0.0 검증요청(2026-12-16 14:30:29 KST)이 **진행 중**이라, 사용자가 고른 대로
> **검증이 끝난 뒤** 이 세트로 업데이트를 제출합니다. 기존 검증은 **취소하지 않았습니다.**

## 대상 상품 (절대 새 상품 만들지 말 것)
| 항목 | 값 |
|---|---|
| 상품명(그대로 유지) | 실수령달력 · 공수·일당 수입 장부와 미수금 관리 |
| Android AID | **OA01015156** (전체 0001015156) |
| 패키지명 | com.silsuryeong.calendar |
| 판매자 | 하얀포도 / sysous |
| 가격 / 등급 | 무료 / 전체이용가(3+) / 광고·인앱결제 없음 |

## 파일
```
apk/01-SilsuryeongCalendar.apk   v2.1.0 (versionCode 7) 90,921 B
  SHA-256 78aae0c9df0aa17ed84d0fab8df27cb32577954639e92cc875487b3d61e0272e
images/icon-512.png              512×512
images/feature-graphic-1024x578.png
images/store-01-달력홈.png        1080×1920
images/store-02-기록입력.png
images/store-03-공제계산.png
images/store-04-미수금.png
images/store-05-월별요약.png
images/store-06-데이터안전.png
images/store-07-연간리포트.png
images/store-08-목표달성률.png    ← v2.1.0 신규 기능(이번 달 목표)
text/붙여넣기-텍스트.txt          한줄소개·상세설명·키워드·업데이트노트 원문
privacy/privacy.html             2026-12-17 배포본(v2.1.0 표기, 목표 금액 저장 항목 반영)
privacy/패키지동봉-구버전-privacy.html  참고용(사용하지 않음 — 라이브 페이지가 더 충실)
```

## 검증 통과 후 제출 순서 (콘솔)
1. `dev.onestore.net` → Apps → 상품현황 → **0001015156** → Android 상품관리
2. **판매정보**: 상품제목 유지 / 한줄소개·상품설명·키워드를 `text/붙여넣기-텍스트.txt` 값으로 교체
   - 상품설명 2,710자 (한도 3,000자)
   - 개인정보처리방침 URL: `https://sysous.github.io/shift-electric-apps/silsuryeong-calendar/privacy.html`
     (2026-12-17 갱신·HTTP 200 확인)
3. **판매정보 이미지**: 대표 이미지 1장 교체, 스크린샷 8장 교체(기존 5장 삭제 후 새 8장 업로드)
   - 신규 기능을 앞세우려면 `store-08-목표달성률.png`을 두 번째 자리로 올려도 됨
4. **신규 바이너리** → `파일 업데이트`(기존 바이너리 업데이트) → `apk/01-SilsuryeongCalendar.apk` 업로드
   - 앱 서명: **앱 서명 사용 안 함(직접 서명)** — 기존과 동일 릴리스 키(CN=Haru App Lab)
   - 콘솔이 versionCode 7 / 2.1.0 / 권한 0개로 인식하는지 확인
5. **검증 히스토리/검증요청**: 배포 옵션 **즉시 적용**, 검증 참고사항에 아래 요약 입력 후 검증요청
   > v2.1.0 업데이트입니다. 이번 달 목표 실수령액 기능 추가(달성률·남은 금액·하루 평균 필요액). 신규 권한·수집 정보 없음(권한 0개), 광고·결제 SDK 없음, 기록은 기기 내부 저장. 목표 금액도 기기 내부에만 저장되며 개인정보처리방침에 반영했습니다.
6. 접수 후 **검증요청 완료 화면 캡처** + 접수 메일(`[ONEconsole] 앱 검증요청 접수안내`) 확인

## 검증 결과 별 대응
- **승인** → 위 1~6 진행(즉시 적용이면 승인 시 자동 배포)
- **반려** → 콘솔 검증 히스토리에 사유가 남음. 문구·이미지 문제면 위 2~3만 수정해 재요청,
  바이너리 문제면 APK 재빌드 필요

## 검토 근거 (2026-12-17)
- 서명: v2.0.0 APK와 **동일 인증서**(`C=KR, O=Haru App Lab, CN=Haru App Lab`, serial 7C2E979C76CFDF21,
  SHA-256 `7A:68:B3:EF:…:6B:42`). v1(JAR, 8개 엔트리 다이제스트 일치) + v2(0x7109871a) + v3(0xf05368c0)
- 매니페스트: versionCode 6→7, versionName 2.0.0→2.1.0 **외 변경 없음**, 권한 0개, minSdk 26 / targetSdk 35
- ZIP 항목 중 `AndroidManifest.xml`·`classes.dex`만 변경(리소스·아이콘 동일)
- 코드 diff: `Store.monthlyTarget`(JSON 저장·복원), `Store.goalProgress()`(달성률·남은 금액·하루 평균),
  달력 목표 카드, 설정 목표 항목, 목표 입력 다이얼로그(200/300/400만 칩), 삭제 실행취소
- 외부 SDK(광고·결제·네트워크·Firebase) 흔적 0, `Entitlement.canUse()` 전 기능 true
