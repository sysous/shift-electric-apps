/*
  찬양팀 다이어리 v1.2.1 — Firebase 프로젝트 연결 설정 (실제 값)

  프로젝트: worship-team-diary (Spark 무료 요금제 · asia-northeast3 서울)
  이 파일은 앱(웹앱/안드로이드 웹뷰)이 읽는 공개 클라이언트 설정입니다.
  - Firebase 웹 구성(apiKey 등)은 비밀 값이 아니며, 실제 접근 통제는
    Firestore 보안 규칙(apps/worship-team-kit/firebase/firestore.rules)과
    Authentication(익명 로그인)으로 합니다.
  - 이 파일이 없으면 앱은 v1.0.0처럼 100% 오프라인 "혼자 쓰기" 모드로만 동작합니다.
  - 서비스 계정 키·비밀번호·결제 정보는 절대 여기에 넣지 마세요.
*/
window.WT_FIREBASE_CONFIG = {
  firebaseConfig: {
    apiKey: 'AIzaSyDn-VXDIE8Ds-6C5qdsDLxnk3l3pww2zjE',
    authDomain: 'worship-team-diary.firebaseapp.com',
    projectId: 'worship-team-diary',
    storageBucket: 'worship-team-diary.firebasestorage.app',
    messagingSenderId: '187736195894',
    appId: '1:187736195894:web:10c340916e9a52bc44e997'
  }
  // 향후 Blaze + FCM 푸시를 붙일 때만 아래에 vapidKey 를 추가합니다(지금 Spark 모드에서는 사용 안 함).
  // vapidKey: ''
};
