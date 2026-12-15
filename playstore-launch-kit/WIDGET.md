# 홈 화면 위젯 — 주·야·비 교대근무표

앱을 열지 않아도 **오늘 근무 · 다음 비번 D-day · 이번 주 근무**가 홈 화면에 보이게 하는
안드로이드 위젯(AppWidget)입니다. 위젯을 누르면 앱이 열립니다.

---

## 1. 홈 화면에 놓는 방법

1. 폰 홈 화면의 **빈 곳을 1~2초 길게 누릅니다**
2. 아래쪽 메뉴에서 **「위젯」** 을 고릅니다
   (삼성: `위젯` · 샤오미: `위젯 추가` · 픽셀/순정: `홈 화면 설정 → 위젯`)
3. 목록에서 **「교대근무 · 오늘」** 또는 **「교대근무 · 이번 주」** 를 찾습니다
4. **길게 눌러 홈 화면으로 끌어다 놓습니다**
5. 모서리를 끌어 크기를 바꿀 수 있습니다

| 위젯 | 권장 크기 | 보이는 것 |
|---|---|---|
| 교대근무 · 오늘 | 2×2 | 오늘 근무(주간/야간/비번/휴무), 오늘 날짜, 오늘 메모, 다음 비번까지 남은 날(D-2 등) |
| 교대근무 · 이번 주 | 4×1 | 일~토 7일 근무 (오늘은 꽉 찬 색 알약) |
| 교대근무 · 이번 주 (키우면) | 4×2 | 위 7일 + 오늘 근무 + 다음 비번 날짜 |

> 위젯 목록에 안 보이면 **구버전 앱**입니다. 위젯이 들어간 새 APK로 다시 설치해 주세요.

---

## 2. 어떤 값을 보여 주나

- 근무 코드와 색은 앱과 같습니다 — **주**(주간·하늘) **야**(야간·남색) **비**(비번·초록) **휴**(휴무·산호)
- **다음 비번 D-day** 는 앱의 "다음 비번"과 같은 규칙입니다. 오늘이 비번이면 `오늘 비번`,
  내일이면 `내일 비번`, 그 뒤는 `D-n`. 패턴에 비번이 없으면 `다음 비번 —`.
- 날짜에 직접 고친 근무(앱에서 날짜를 눌러 바꾼 값)가 패턴보다 우선합니다.
- 2×2 위젯에는 **오늘 날짜에 적어 둔 메모**(예: 야간 인수인계)가 함께 보입니다.
- 패턴을 아직 설정하지 않았으면 `앱에서 패턴을 설정하세요` 가 보입니다.

## 3. 값은 어떻게 위젯까지 오나

앱(웹뷰)이 쓰는 `localStorage` 는 안드로이드가 직접 읽을 수 없습니다. 그래서 앱이 켜지거나
근무표가 바뀔 때마다 **근무표 요약 한 덩어리**(주기·시작일·offset·직접 고친 날들·오늘 메모)를
Capacitor 플러그인(`ShiftWidget`)으로 네이티브에 넘기고, 네이티브는 그걸
`SharedPreferences`(`shift_widget` / `snapshot`)에 저장합니다. 위젯은 그 값으로 날짜를 직접 계산합니다.

갱신 시점
- 앱에서 근무표·패턴·메모를 바꾼 직후 (즉시 다시 그림)
- 앱을 다시 열었을 때 (날짜가 바뀌었을 수 있으므로 한 번 더)
- **자정 00:05** (AlarmManager) 과 30분마다(updatePeriodMillis) — 앱을 안 열어도 날짜가 넘어가면 다시 그림

기록은 여전히 폰 안에만 있습니다. 서버로 나가는 값은 없습니다.

> 앱을 업데이트하면 서비스 워커 캐시 때문에 첫 실행에서 예전 화면이 한 번 뜰 수 있습니다.
> 그래서 앱이 화면에 나올 때마다 `assets/widget-sync.js` 를 웹뷰에 넣어 localStorage 만 읽어
> 위젯 값을 채우는 안전망을 두었습니다(어떤 화면이 떠 있어도 위젯은 채워짐).

---

## 4. 문제 해결

| 증상 | 확인 |
|---|---|
| **`위젯을 로드할 수 없습니다`** | 1.1.0 의 버그(아래 「1.1.1 수정 내용」). **1.1.1 이상으로 업데이트**한 뒤, 홈 화면의 위젯을 **길게 눌러 삭제하고 다시 추가**하세요 |
| 위젯이 목록에 없다 | 구버전 APK. 새 APK 설치 후 홈 화면 새로고침(런처 재시작) |
| `앱에서 패턴을 설정하세요` | 앱을 열어 패턴을 한 번 설정합니다(앱 → 상단 「패턴 설정」) |
| 근무가 앱과 다르다 | 앱에서 앱을 완전히 닫았다가 다시 엽니다(값을 다시 보냄). 그래도 다르면 날짜를 직접 고친 값이 있는지 확인 |
| 자정이 지나도 어제 근무가 보인다 | 배터리 최적화로 알람이 늦을 수 있습니다. 위젯을 눌러 앱을 열면 바로 맞습니다 |
| 위젯 글자가 잘린다 | 모서리를 끌어 조금 키우세요 (2×2 → 2×3 등) |

### 1.1.1 수정 내용 — 「위젯을 로드할 수 없습니다」
- **원인**: 두 레이아웃(`widget_shift_today.xml`, `widget_shift_week_tall.xml`)이 구분선·여백용으로
  `<View>` 를 썼다. RemoteViews 는 `@RemoteViews.RemoteView` 가 붙은 클래스만 inflate 하므로
  (`RemoteViews.onLoadClass`) `android.view.View` 는 거부되고,
  런처에서 `InflateException: Class not allowed to be inflated android.view.View` 가 나
  "위젯을 로드할 수 없습니다" 화면이 뜬다. 컴파일은 통과해서 빌드만으로는 잡히지 않는다.
- **수정**: `<View>` → 빈 `TextView`. `initialLayout` 을 "무조건 그려지는" `widget_shift_safe.xml`
  (LinearLayout + TextView 만) 로 바꾸고 실제 화면은 첫 `onUpdate` 에서 채운다.
  `onUpdate`/`onReceive`/플러그인 갱신을 모두 `try-catch(Throwable)` 로 감싸 어떤 예외에서도
  `AppWidgetManager.updateAppWidget` 이 반드시 불리게 했다.
- **재발 방지**: `tools/check-widget-layouts.py` 가 레이아웃의 모든 태그가 RemoteViews 허용
  클래스인지, provider XML·`R.*` 참조가 맞는지 검사한다. `scripts/build-apk.sh` 가 빌드 전에
  이 검사를 돌리므로 위반이 있으면 빌드가 실패한다.

### 1.1.2 추가 — 업데이트(덮어 설치)가 되게

GitHub Actions 러너는 매번 초기화되어 `~/.android/debug.keystore` 가 빌드마다 새로 만들어진다.
그래서 빌드마다 인증서가 달라져 폰에서 `앱이 설치되지 않았습니다`(INSTALL_FAILED_UPDATE_INCOMPATIBLE)
가 나고, 지웠다 다시 설치하면 앱 데이터(근무 패턴·메모)가 날아갔다.

- 저장소에 고정 키를 두고 서명하도록 바꿨다:
  `android-overlay/app/ci-signing.p12`(PKCS12) + `debug-signing.gradle`, 공개 인증서는 `ci-signing-cert.pem`
  (SHA-256 `3F:F3:CC:67:92:E7:27:9B:92:DB:A4:90:F9:17:4D:80:48:CD:ED:9D:BF:B8:E8:6C:57:33:5D:F2:D5:EA:91:14`).
- **이 키는 사이드로드 APK 전용**이다. 플레이스토어 업로드는 `signing.gradle` + GitHub Secrets
  (`KEYSTORE_BASE64`)의 release 키를 그대로 쓴다.
- 주의: 공개 저장소에 있으니 누구나 같은 인증서로 APK 를 만들 수 있다(설치는 사용자가 직접 해야 함).
  더 조이려면 이 키를 GitHub Secrets 로 옮기고 `debug-signing.gradle` 의 비밀번호를 Secret 에서 읽게 바꾸면 된다.
- 1.1.1 → 1.1.2 로 한 번은 인증서가 바뀌므로, 이미 1.1.0/1.1.1 이 깔린 폰에서는 **한 번만** 앱을 지우고
  다시 설치해야 한다.

---

## 5. 개발자용 — 파일 위치

```
playstore-launch-kit/android-overlay/app/src/
├─ main/java/com/parkyunjae/shiftcalendar/
│  ├─ MainActivity.java               ← 위젯 플러그인 등록 + widget-sync.js 주입 (Capacitor 기본 파일을 덮어씀)
│  ├─ ShiftWidgetPlugin.java          ← 웹앱 → 네이티브 다리 (sync / clear / ping)
│  ├─ ShiftPlan.java                  ← 근무표 계산 (앱의 patternCode/getShift 와 같은 규칙)
│  ├─ ShiftWidgetUi.java              ← RemoteViews 그리기·색·글자·자정 알람
│  ├─ BaseShiftWidgetProvider.java    ← 공통 AppWidgetProvider 뼈대
│  ├─ ShiftTodayWidgetProvider.java   ← 2×2
│  └─ ShiftWeekWidgetProvider.java    ← 4×1 / 4×2
├─ main/assets/widget-sync.js         ← 앱이 열릴 때 웹뷰에 넣는 안전망 스크립트
├─ main/res/layout/                   ← widget_shift_today / widget_shift_week / widget_shift_week_tall
│                                       + widget_shift_safe (initialLayout — 무조건 그려지는 안전 레이아웃)
├─ main/res/xml/                      ← widget_shift_today_info / widget_shift_week_info (appwidget-provider)
├─ main/res/drawable/                 ← widget_bg, widget_chip_*, widget_fill_*
└─ tools/check-widget-layouts.py       ← 레이아웃이 RemoteViews 허용 클래스만 쓰는지 검사(빌드 전 자동 실행)
├─ main/res/values/widget_colors.xml  ← 앱 다크 테마와 같은 색 토큰
├─ main/res/values/widget_strings.xml
├─ debug/AndroidManifest.xml          ← 위젯 리시버 (debug 빌드에 merge)
└─ release/AndroidManifest.xml        ← 위젯 리시버 (release 빌드에 merge) — debug 와 같은 내용
```

- `main/AndroidManifest.xml` 은 Capacitor 가 만들므로 **덮어쓰지 않습니다.** 위젯 리시버는
  빌드 타입별 매니페스트(`src/debug`, `src/release`)로 넣어 manifest merge 로 합칩니다.
  → 리시버를 고칠 때는 **두 파일을 같이** 고쳐야 합니다.
- 웹앱 쪽 코드는 `shift-calendar/index.html` 의 `widgetPayload()` / `pushWidget()` /
  `queueWidgetSync()` 입니다. `renderAll()` 끝에서 호출되므로 근무표가 바뀌는 모든 경로를 덮습니다.
- `sw.js` 의 `VERSION` 을 올려 두었습니다. 앱을 업데이트해도 예전 캐시 HTML이 남지 않게 하려는 것입니다.

### 빌드 확인

```bash
# GitHub Actions: 저장소 → Actions → 「APK 빌드 (주·야·비 교대근무표)」
# 로컬
bash scripts/build-apk.sh
# 결과: playstore-launch-kit/android/app/build/outputs/apk/debug/app-debug.apk
```

빌드 후 APK 안에 위젯이 들어갔는지:

```bash
unzip -l app-debug.apk | grep -E "widget_shift|widget_chip|widget_fill"
```
