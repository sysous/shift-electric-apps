/*
  찬양팀 다이어리 v1.1.0 — Firebase 설정 템플릿 (예시)

  이 파일을 복사해 같은 폴더에 `firebase-config.js` 라는 이름으로 저장하고
  Firebase 콘솔 → 프로젝트 설정 → 내 앱(웹 앱) → SDK 설정 및 구성의 실제 값을 넣으세요.
  (index.html 은 `firebase-config.js` 만 읽습니다. 이 example 파일은 읽지 않습니다.)

  실제 서비스의 firebase-config.js 는 이미 이 저장소에 포함되어 있습니다.
  이 파일은 새 Firebase 프로젝트로 옮길 때 참고용 템플릿입니다.
*/
window.WT_FIREBASE_CONFIG = {
  firebaseConfig: {
    apiKey: 'YOUR_API_KEY',
    authDomain: 'YOUR_PROJECT.firebaseapp.com',
    projectId: 'YOUR_PROJECT',
    storageBucket: 'YOUR_PROJECT.firebasestorage.app',
    messagingSenderId: 'YOUR_SENDER_ID',
    appId: 'YOUR_APP_ID'
  }
  // 향후 Blaze + Cloud Functions(FCM) 푸시를 붙일 때만:
  // vapidKey: 'YOUR_WEB_PUSH_CERTIFICATE_PUBLIC_KEY'
};
