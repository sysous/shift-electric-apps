# 찬양팀 다이어리 · Firebase(Spark 무료) 팀 공유 설정 파일

| 파일 | 역할 | 상태 |
|---|---|---|
| `firestore.rules` | Firestore 보안 규칙 (v2.1.2: **운영자 서버 새 팀 생성 차단 `teams.allow create: if false`** · v2.0.1: `teamFields()` 에 `closing` 추가 · `dataUrl` 정규식 `base64,[A-Za-z0-9+/=]+$` 강화 · v2.0.0 `notices` · v1.2.0 `scoreSheets`·`notifications` 포함) | **로컬 수정 완료(v2.1.2) · 실서버 게시 대기(승인 후)** — 라이브는 v2.0.1(2026-12-25 08:59 KST 게시 · `test-firestore-rules.py` 68/68 PASS). v2.1.2는 로컬 평가 검증 **75/75 PASS** (`documents/app-upgrades/conti-diary-v2.1.2/evidence/rules-local-test-results.txt`) · 게시 전까지 운영자 서버 팀 생성 차단은 앱 UI(관리자 접힘 옵션 제거)에만 적용됨. |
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

## v2.1.2 수정 규칙 (클로드 교차검수 C1 반영 · 2026-12-25 **로컬 준비 · 게시 대기**)

- `teams/{teamId}` 의 `allow create` 를 **`if false`** 로 변경 — 운영자 프로젝트(`worship-team-diary`)에 새 팀을 누구도 만들 수 없다.
  - 기존 `7HMJAU` 팀의 get/list/update/delete 와 members · services · songs · scoreSheets · notifications · notices · roster · tokens 규칙은 **그대로**.
  - `inviteCodes` 의 `create` 는 기존 그대로 `teamExists && 팀 ownerUid == auth.uid && 팀 code == code` 를 요구하므로 기존 팀 리더의 코드 재발급 외에는 타인이 만들 수 없다.
  - 앱 내장 `FIRESTORE_RULES_TEXT`(다른 교회가 자기 Firebase에 붙여넣는 규칙)는 **create 허용을 유지**한다 — 다른 교회는 자기 Firebase에서 팀을 만들어야 하므로 이 파일만 바꾼다.
- **게시 필수(승인 후)**: Firebase 콘솔 → `worship-team-diary` → Firestore → 규칙 탭에 `firestore.rules` 전문을 붙여넣고 「게시」. 게시 전에는 앱 UI 차단(관리자 접힘 옵션 제거)만 적용된 상태다.
- 로컬 검증: `documents/app-upgrades/conti-diary-v2.1.2/test-firestore-rules-local.py` → **75/75 PASS** (운영자 규칙 파일을 실제로 읽어 `teams` create 거부, 기존 팀 read/update/delete·members·services·songs·scoreSheets·notices 정상, 변경 전 규칙 대조·앱 내장 규칙 create 허용 대조). 실서버 게시 후에는 기존 `test-firestore-rules.py` 를 그대로 다시 실행해 확인한다.


## v2.1.13 초안 추가 규칙 (팀 공용 필기 `teamAnnotations` · **로컬 초안 · 게시 안 함**)

- `teams/{teamId}/teamAnnotations/{songId}` — 곡당 1문서(문서 ID = songId). 앱의 「팀 동기화」 버튼을 눌렀을 때만 읽고 쓴다(실시간 구독 없음).
  - 허용 필드 10개: `songId, strokes, sheetRef, version, updatedBy, updatedByName, updatedAt, createdBy, createdAt` (+ `createdByName`) — `sheetRef` = 업로드 당시 악보 version:updatedAt 문자열(≤80자), 악보가 교체되면 앱이 「⚠ 이전 악보 기준」 표시
- update 시 `createdBy` · `createdAt` · `version == resource.version + 1` 유지 검증
  - `strokes` = 정규화(0..1) 획 좌표 JSON 문자열, 2자 이상 ~ **200,000자 이하**(용량 폭주 방지)
  - create: `version == 1` · `createdBy == auth.uid` · `updatedBy == auth.uid` / update: `createdBy` 유지 · `version == resource.version + 1` / delete: 팀원 누구나
- **배포 전 규칙 반영 필요**: 현재 운영자 서버(`worship-team-diary`) 라이브 규칙에는 이 컬렉션이 없다. 게시 전까지 팀 필기 올리기는 `permission-denied` 로 거부되며, 앱은 「팀 서버 규칙이 아직 새 버전이 아닐 수 있어요」 안내를 보여 준다.
- 앱 내장 `FIRESTORE_RULES_TEXT`(다른 교회가 자기 Firebase에 붙여넣는 규칙)에도 같은 블록을 넣어 두었다.
- 실서버 게시는 사용자 승인 전까지 하지 않는다. 로컬 초안 검증은 `documents/app-upgrades/worship-team-cycle-2026-12-29/v2.1.13/evidence/` 참고.
