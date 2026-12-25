# 찬양팀 다이어리 · Firebase(Spark 무료) 팀 공유 설정 파일

| 파일 | 역할 | 상태 |
|---|---|---|
| `firestore.rules` | Firestore 보안 규칙 (v2.0.1: `teamFields()` 에 `closing` 추가 · `dataUrl` 정규식 `base64,[A-Za-z0-9+/=]+$` 강화 · v2.0.0 `notices` · v1.2.0 `scoreSheets`·`notifications` 포함) | **게시·검증 완료(2026-12-25 08:59 KST)** — `worship-team-diary` 콘솔에 v2.0.1 게시, `test-firestore-rules.py` **68/68 PASS · 0 FAIL** (`documents/app-upgrades/conti-diary-v2.0.1/evidence/rules-test-results.txt`). 직전 라이브는 v2.0.0(07:16 KST · 60/60 PASS). |
| `firebase.json` | Firebase CLI 설정(규칙 배포용) | 참고용 |
| `google-services.json` | Android 앱(`com.parkyunjae.worshipteam`) 구성 파일 | 내려받아 보관 (현재 네이티브 FCM 미사용) |
| `functions/` | 향후 Blaze + Cloud Functions FCM 푸시용 코드 | **미배포** (사용자 동의 시에만 사용) |

- 실제 웹 설정은 `../../worship-team/firebase-config.js` 에 있습니다.
- 규칙을 고친 뒤 배포: `firebase deploy --only firestore:rules --project worship-team-diary`
  (또는 콘솔 → Firestore → 규칙 탭에 붙여넣고 게시)
- 상세 문서: `documents/app-upgrades/worship-team-v1.1.0/FIREBASE_SETUP.md`

## v1.2.0 추가 규칙 (악보 OCR · 팀 공유 악보 · 수정 알림)

- `teams/{teamId}/scoreSheets/{songId}` — 곡당 악보 1장(압축 JPEG/WebP base64 ≤ 900,000자 ≈ 675KB).
  - 읽기: 팀원(`isMember`), 생성: 팀원 + `createdBy == auth.uid` + `version == 1`,
    수정: 팀원 + `updatedBy == auth.uid` + `createdBy` 유지 + `version == resource.version + 1`, 삭제: 팀원.
- `teams/{teamId}/notifications/{notifId}` — 악보 수정 알림(`kind == 'sheet'`).
  - 읽기/생성: 팀원 + `actorUid == auth.uid` + 필드·길이 검증, 수정 불가, 삭제: 작성자 또는 리더.
- 게시 후 검증: `python3 apps/worship-team-kit/tools/test-firestore-rules.py` (외부인 403 · 팀원 200 · 위조/크기 초과 차단).

## v2.0.0 추가 규칙 (팀 공지 `notices`)

- `teams/{teamId}/notices/{noticeId}` — 팀원 누구나 올리기·수정·삭제.
  - 허용 필드 13개: `id, title, body, author, pinned, createdAt, updatedAt, createdBy, createdByName, updatedBy, updatedByName, updatedAtMs, createdAtMs`
  - 생성/수정 모두 `createdBy`/`updatedBy` 검증, 제목 ≤ 80자·본문 ≤ 2000자, `pinned`는 bool, 수정 시 `createdBy` 유지.
  - 검증 결과: 2026-12-25 `test-firestore-rules.py` **60/60 PASS** (`documents/app-upgrades/conti-diary-v2.0.0/evidence/rules-test-results.txt`).
- 주의(2026-12-24): Firestore 규칙의 `string.matches()` 는 **문자열 전체 일치**다. `dataUrl` 검증은 `'^data:image/(jpeg|png|webp);base64,.*'` 처럼 `.*` 를 붙여야 실제 base64 data URL 이 통과한다(접두사만 있는 정규식은 403).

## v2.0.1 수정 규칙 (클로드 교차검수 C2·C5 반영 · 2026-12-25 08:59 KST 게시·68/68 검증 완료)

- `teams/{teamId}` `teamFields()` 에 `closing` (bool, 선택) 추가 — 리더가 팀 해산 전에 `closing: true` 를 기록해 팀원 기기가 로컬 기록을 지우지 않고 연결만 해제하게 한다.
  - update 조건에 `request.resource.data.get('closing', false) is bool` 추가. 리더만 변경 가능(기존 `isOwner`).
- `teams/{teamId}/scoreSheets/{songId}` `validScoreSheet` 의 dataUrl 정규식을 `'^data:image/(jpeg|png|webp);base64,[A-Za-z0-9+/=]+$'` 로 강화 — 따옴표·공백·태그가 섞인 XSS용 dataUrl 차단.
- `test-firestore-rules.py` 추가 검증 8건: closing 기록(리더 200 · 팀원 403 · 타입 위반 403 · false 되돌리기 200 · 팀원 읽기 200), 따옴표 섞인 dataUrl 생성/교체 차단(403), 공백·개행 섞인 dataUrl 교체 차단(403). 기존 notices 15건 포함 총 **68건**.
- 결과 저장 경로: `documents/app-upgrades/conti-diary-v2.0.1/evidence/rules-test-results.txt` — 게시 후 실행 결과 **68 / 68 PASS · 0 FAIL** (2026-12-25 09:00 KST).
- 게시 증빙: `documents/app-upgrades/conti-diary-v2.0.1/screenshots/firestore-rules-published-v201.png` (콘솔 타임라인 「오늘 8:59 오전」, Spark 무료 $0/월).
