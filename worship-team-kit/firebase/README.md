# 찬양팀 다이어리 · Firebase(Spark 무료) 팀 공유 설정 파일

| 파일 | 역할 | 상태 |
|---|---|---|
| `firestore.rules` | Firestore 보안 규칙 (배포 완료) | **배포됨** — `worship-team-diary` 프로젝트 |
| `firebase.json` | Firebase CLI 설정(규칙 배포용) | 참고용 |
| `google-services.json` | Android 앱(`com.parkyunjae.worshipteam`) 구성 파일 | 내려받아 보관 (현재 네이티브 FCM 미사용) |
| `functions/` | 향후 Blaze + Cloud Functions FCM 푸시용 코드 | **미배포** (사용자 동의 시에만 사용) |

- 실제 웹 설정은 `../../worship-team/firebase-config.js` 에 있습니다.
- 규칙을 고친 뒤 배포: `firebase deploy --only firestore:rules --project worship-team-diary`
  (또는 콘솔 → Firestore → 규칙 탭에 붙여넣고 게시)
- 상세 문서: `documents/app-upgrades/worship-team-v1.1.0/FIREBASE_SETUP.md`
