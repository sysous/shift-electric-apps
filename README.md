# 앱 모음 (PWA) — 교대근무표 · 전기 계산기

피클 앱을 거치지 않고 **누구나 폰 브라우저로 열어 '홈 화면에 추가'만 하면 설치되는** 독립 웹앱(PWA) 두 개입니다.
같은 저장소가 GitHub Pages 로 그대로 배포되므로, 링크만 보내면 상대방 폰에서 바로 쓸 수 있습니다.

## 지금 열리는 주소 (배포 완료)

| 무엇 | 주소 |
|---|---|
| 앱 안내(첫 화면) | https://sysous.github.io/shift-electric-apps/ |
| 주·야·비 교대근무표 | https://sysous.github.io/shift-electric-apps/shift-calendar/ |
| 현장 전기·안전 계산기 | https://sysous.github.io/shift-electric-apps/electric-calc/ |
| 개인정보처리방침 | https://sysous.github.io/shift-electric-apps/playstore-launch-kit/privacy.html |
| 안드로이드 설치 파일(.apk) | https://sysous.github.io/shift-electric-apps/downloads/app-debug-v1.2.3.apk |
| **원스토어 업로드용 APK(서명본)** | https://sysous.github.io/shift-electric-apps/onestore-launch-kit/build/app-release-v1.2.3.apk |

## 설치 방법 (상대방에게 보낼 안내문)

**안드로이드(크롬)**
1. 위 주소를 크롬으로 연다
2. 오른쪽 위 ⋮ → **홈 화면에 추가** (또는 화면 아래 '설치' 배너)
3. 바탕화면에 생긴 아이콘을 누르면 주소창 없이 앱처럼 열린다 → **인터넷이 없어도 동작**

**아이폰(사파리)**
1. 사파리로 연다 (크롬 아님, 사파리여야 함)
2. 아래 공유 버튼 → **홈 화면에 추가**
3. 아이콘을 누르면 앱처럼 열린다

## 폴더

```
apps/                       ← 이 폴더 전체가 저장소 루트
├─ index.html               두 앱으로 가는 안내 페이지
├─ shift-calendar/          주·야·비 교대근무표 (index.html, manifest.json, sw.js, icons/)
├─ electric-calc/           현장 전기·안전 계산기 (index.html, manifest.json, sw.js, icons/)
├─ playstore-launch-kit/    안드로이드 .apk/.aab 빌드 + 스토어 등록 준비물
├─ onestore-launch-kit/     **원스토어 출시 준비물** (문구·이미지·서명된 APK·가입 안내)
├─ scripts/                 build-apk.sh · build-aab.sh (Actions 가 실행하는 빌드)
├─ .github/workflows/       build-apk.yml (APK 자동 빌드 · 원본은 playstore-launch-kit/github-workflow/)
├─ .nojekyll                GitHub Pages 가 파일을 그대로 서빙하도록
└─ README.md                이 문서
```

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
