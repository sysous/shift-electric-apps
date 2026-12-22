# 안드로이드 앱(.apk) 빌드 안내 — 주·야·비 교대근무표

이 폴더는 **웹앱(PWA)을 안드로이드 설치 파일로 감싸는** 준비물입니다.
웹앱 본체는 옆 폴더 `../shift-calendar/` 에 있고, 여기서는 그것을
[Capacitor](https://capacitorjs.com) 로 감싸 `.apk` / `.aab` 를 만듭니다.

```
playstore-launch-kit/
├─ package.json              Capacitor 패키지·스크립트
├─ capacitor.config.json      앱 ID·앱 이름·웹 자산 경로
├─ android-overlay/          안드로이드 프로젝트에 덮어쓸 파일(아이콘·스플래시·위젯·서명 설정)
│  ├─ app/src/main/…         mipmap-*/ic_launcher.png, drawable/splash.png, 위젯 리소스·자바
│  └─ app/src/debug|release/AndroidManifest.xml   위젯 리시버
├─ WIDGET.md                 홈 화면 위젯 안내(설치 방법·구조)
├─ graphics/                 스토어 아이콘·피처 그래픽
├─ store-listing-ko.md       스토어 등록 문구·데이터 보안 답변
├─ privacy.html              개인정보처리방침 (그대로 호스팅)
└─ tools/render-assets.py    아이콘·그래픽 다시 만들기(SVG→PNG)
```

---

## 방법 A — GitHub Actions 로 자동 빌드 (권장, 클릭 두 번)

워크플로 파일: 저장소의 `.github/workflows/build-apk.yml`
(같은 내용이 `github-workflow/build-apk.yml` 에도 있습니다. GitHub 웹에서 붙여 넣어 추가할 때 쓰세요.
빌드 명령 자체는 `../scripts/build-apk.sh` · `../scripts/build-aab.sh` 에 있습니다.)

1. GitHub 저장소 → **Actions** 탭 → 왼쪽에서 **「APK 빌드 (주·야·비 교대근무표)」** 선택
2. **Run workflow** → `main` → 초록색 **Run workflow** 버튼
3. 1~3분 뒤(첫 실행은 Gradle 내려받느라 5분쯤) 실행을 열면 아래쪽 **Artifacts** 에 `shift-calendar-apk` 가 있습니다 → 내려받으면 `app-debug.apk`

> 이미 만들어진 설치 파일(최신, 로그인 불필요): https://sysous.github.io/shift-electric-apps/downloads/app-debug-v1.5.1.apk
> (지인에게 이 링크만 보내도 폰에서 설치됩니다. Artifact 는 90일 뒤 사라지지만 Release 파일은 남습니다.)

> 푸시할 때마다 자동으로도 돕니다(`shift-calendar/`, `playstore-launch-kit/` 가 바뀌면).
> 이 APK 는 **디버그 서명**이라 카톡·드라이브·메일로 보내면 상대방 폰에 바로 설치됩니다(설정 → 출처를 알 수 없는 앱 허용 필요).

---

## 방법 B — 내 PC(Windows)에서 직접 빌드

준비물 (한 번만 설치)

| 도구 | 버전 | 링크 |
|---|---|---|
| Node.js | 20 LTS | https://nodejs.org/ko |
| JDK | 17 (Temurin) | https://adoptium.net/ |
| Android Studio | 최신 | https://developer.android.com/studio (SDK Manager 에서 Android 14/API 34 설치) |

명령 (PowerShell, 이 폴더에서)

```powershell
# 1) 패키지 설치
npm install

# 2) 웹앱을 www 로 복사
npm run www

# 3) 안드로이드 프로젝트 만들기 (최초 1회)
npm run android:add

# 4) 웹 자산 동기화
npm run android:sync

# 5) 아이콘·스플래시·위젯 리소스 덮어쓰기 (PowerShell)
Copy-Item -Recurse -Force .\android-overlay\app\src\main\* .\android\app\src\main\
# 위젯 리시버가 들어 있는 빌드 타입별 매니페스트 (manifest merge 로 합쳐짐)
New-Item -ItemType Directory -Force .\android\app\src\debug, .\android\app\src\release | Out-Null
Copy-Item -Recurse -Force .\android-overlay\app\src\debug\* .\android\app\src\debug\
Copy-Item -Recurse -Force .\android-overlay\app\src\release\* .\android\app\src\release\

# 6) APK 만들기
npm run apk
# 결과: android\app\build\outputs\apk\debug\app-debug.apk
```

> **1.4.0 부터 꼭 필요한 한 줄** — 사진으로 근무표 채우기(`ShiftOcrPlugin`)는 ML Kit 한국어 모델을 씁니다.
> `scripts/build-apk.sh` 는 이 의존성을 자동으로 넣지만, PC 에서 위 PowerShell 절차로 빌드한다면
> `android\app\build.gradle` 끝에 아래를 붙이세요(없으면 `cannot find symbol: KoreanTextRecognizerOptions` 로 실패).
>
> ```gradle
> dependencies {
>     implementation 'com.google.mlkit:text-recognition-korean:16.0.1'
> }
> ```


Android Studio 로 열어서 실행하려면 `npm run android:open`.

---

## 방법 C — 플레이스토어 업로드용 AAB (서명 필요)

플레이스토어는 `.aab` 를 받습니다. 서명 키를 한 번 만들고, 값을 GitHub Secrets 에 넣으면
`build-apk.yml` 의 두 번째 작업(**서명된 AAB 만들기**)이 자동으로 `.aab` 를 만들어 줍니다.

### 1) 서명 키 만들기 (내 PC, 한 번만 · 절대 잃어버리지 마세요)

```bash
keytool -genkeypair -v -keystore release.jks -alias shiftcalendar \
  -keyalg RSA -keysize 2048 -validity 10000
```

### 2) GitHub Secrets 4개 등록

저장소 → Settings → Secrets and variables → Actions → New repository secret

| 이름 | 값 |
|---|---|
| `KEYSTORE_BASE64` | `base64 -w0 release.jks` 결과 문자열 (PowerShell: `[Convert]::ToBase64String([IO.File]::ReadAllBytes("release.jks"))`) |
| `KEYSTORE_PASSWORD` | 키스토어 비밀번호 |
| `KEY_ALIAS` | `shiftcalendar` |
| `KEY_PASSWORD` | 키 비밀번호 |

### 3) 실행

방법 A 와 같습니다. 이번엔 Artifacts 에 `shift-calendar-release-aab` 도 함께 생깁니다.
Play Console → 프로덕션 → 새 버전 만들기 → 이 `.aab` 업로드.

> **키를 잃어버리면** 같은 앱을 다시 올릴 수 없습니다(패키지 이름이 같으면 거부).
> `release.jks` 는 클라우드·USB 두 곳에 백업하세요.

---

## AdMob 광고 연동 포인트 (나중에 붙일 때)

v1.0 은 **광고가 없습니다.** 붙이기로 결정하면 아래 순서대로 하세요.

1. https://admob.google.com 에서 앱 등록 → **앱 ID**(`ca-app-pub-…~…`)와 **광고 단위 ID** 발급
2. 패키지 추가
   ```bash
   npm install @capacitor-community/admob
   npx cap sync android
   ```
3. `android/app/src/main/AndroidManifest.xml` 의 `<application>` 안에 앱 ID 추가
   ```xml
   <meta-data
       android:name="com.google.android.gms.ads.APPLICATION_ID"
       android:value="ca-app-pub-################~##########"/>
   ```
4. 앱 코드(또는 Capacitor 플러그인 초기화)에서 배너·전면 호출
   ```js
   import { AdMob, BannerAdPosition } from '@capacitor-community/admob';
   await AdMob.initialize();
   await AdMob.showBanner({ adId: 'ca-app-pub-…/…', position: BannerAdPosition.BOTTOM_CENTER });
   ```
   **웹(PWA) 버전에는 광고를 넣지 마세요.** 구글 정책상 웹뷰·PWA 광고는 별도 승인이 필요합니다.
5. **동의(UMP)** — 유럽·한국 사용자를 위해 `AdMob.showConsentForm()` 로 동의 화면을 먼저 띄우세요.
6. **스토어 신고 변경(필수)** — 이때부터 `store-listing-ko.md` 의 데이터 보안 답변을
   `기기 또는 기타 ID: 수집·공유` / `광고 포함: 예` 로 바꿔야 합니다. 안 바꾸면 정책 위반입니다.

광고를 넣지 않는 선택도 충분히 합리적입니다. 이 앱의 강점은 **광고·회원가입 없음**이고,
그 문구가 스토어 설명 첫머리에 들어가 있습니다.

---

## 자주 막히는 곳

| 증상 | 원인·해결 |
|---|---|
| `Android SDK not found` | Android Studio → SDK Manager 에서 API 34 설치 후 `ANDROID_HOME` 지정 |
| `Unsupported class file major version` | JDK 버전 불일치. **JDK 17** 로 실행 |
| `cap add android` 가 "android platform already exists" | `android/` 폴더를 지우거나 `npm run android:sync` 만 실행 |
| Gradle 다운로드가 느리거나 실패 | 사내망·백신 차단. GitHub Actions(방법 A)를 쓰면 이 문제가 없습니다 |
| 내려받은 APK 가 "설치할 수 없음" | 이전에 같은 앱을 다른 서명으로 설치한 경우. 기존 앱을 지우고 다시 설치 |
| 폰에서 "출처를 알 수 없는 앱" 경고 | 카톡/드라이브로 받은 APK 는 정상적인 경고입니다. 해당 앱(카톡 등)에 설치 허용 |

---

## 앱 내용을 고쳤을 때

1. `../shift-calendar/index.html` 등을 수정
2. `../shift-calendar/sw.js` 의 `VERSION` 값을 올림 (오프라인 캐시 갱신용)
3. 커밋·푸시 → GitHub Actions 가 새 APK 를 자동으로 만듦
4. 웹(PWA) 사용자는 앱을 다시 열면 새 버전을 받습니다

---

## 패키지 이름 주의

`capacitor.config.json` 의 `appId` 는 **`com.parkyunjae.shiftcalendar`** 입니다.
이 값은 안드로이드 `applicationId` 가 되어 **플레이스토어에 한 번 올리면 절대 바꿀 수 없습니다.**
출시 전에 바꾸려면 지금 바꾸세요(예: `kr.co.내이름.shiftcalendar`).
