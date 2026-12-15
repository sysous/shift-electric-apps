# 홈 화면 위젯 — 주·야·비 교대근무표 (v1.3.0 · 10종 + 예전 2종)

앱을 열지 않아도 **이번 달 근무가 홈 화면에** 보이게 하는 안드로이드 위젯(AppWidget)입니다.
위젯을 누르면 앱이 열립니다.

**v1.3.0 부터** 모든 위젯 위쪽에 머리줄이 있습니다:

```
  ⚙        ‹  2026. 12  ›        ↻
 설정                                  새로고침
```

- **⚙ (왼쪽)** → 위젯 설정 화면 (배경 투명도 · 라이트/다크 · 공휴일 이름 · 메모 점)
- **‹ › (가운데)** → 보는 달 이동 (한달 · 작은 한달 · 동료 한달)
- **↻ (오른쪽)** → 지금 바로 다시 그리기 (짧은 토스트로 알려 줍니다)
- 1×1 · 2×1 같이 아주 작은 위젯은 ⚙ 와 ↻ 아이콘만 들어갑니다

---

## 1. 홈 화면에 놓는 방법

1. 폰 홈 화면의 **빈 곳을 1~2초 길게 누릅니다**
2. 아래쪽 메뉴에서 **「위젯」** 을 고릅니다
   (삼성: `위젯` · 샤오미: `위젯 추가` · 픽셀/순정: `홈 화면 설정 → 위젯`)
3. 목록에서 **「교대근무표」** 를 펼치면 위젯 10종(＋예전 위젯 2종)이 나옵니다
4. **길게 눌러 홈 화면으로 끌어다 놓습니다**
5. 모서리를 끌어 크기를 바꿀 수 있습니다

| # | 위젯 | 크기 | 보이는 것 |
|---|---|---|---|
| 1 | 한달 | 4×4 | 이번 달 전체 달력 + 날짜 아래 주·야·비 뱃지, **‹ ›로 달 이동** |
| 2 | 작은 한달 | 3×2 | 같은 달력을 3×2 로 압축 |
| 3 | 일주일 | 4×1 | 오늘부터 7일 (날짜 + 요일 + 뱃지) |
| 4 | 4일 | 2×2 | 2×2 격자 4일, 오늘은 파스텔 파랑 칸 |
| 5 | 3일 | 3×2 | 3일 세로 3줄 + 그날 앱에 적은 **메모** |
| 6 | 2일 | 2×1 | 오늘 + 내일 |
| 7 | 하루 | 1×1 | 오늘 하루만 아주 작게 |
| 8 | 동료 7일 | 4×2 | A·B·C·D조 × 7일 비교표 |
| 9 | 동료 한달 | 4×4 | A·B·C·D조 × 주 단위 달력(2~4주, 높이에 맞춰) |
| 10 | 동료 4일 | 2×2 | A·B·C·D조 × 4일 컴팩트 비교표 |
| (예전) | 교대근무 · 오늘 | 2×2 | 오늘 근무 크게 + 다음 비번 D-day |
| (예전) | 교대근무 · 이번 주 | 4×1 | 이번 주 7일 (4×2로 키우면 오늘·다음 비번) |

- **색**: 주(주간)=노란 원, 야(야간)=검은 원, 비·휴=주황 글씨,
  **오늘=파스텔 파랑 칸 + 파란 테두리(#2563EB 1.5dp)**,
  이전/다음 달 날짜=흐린 칸(알파), 일요일 빨강 · 토요일 파랑
- **날짜 표기(1.3.0)**: 그 달 1일은 `12.01` 처럼 달을 붙여 경계를 보여 주고, 공휴일은
  **빨간 글씨 + 이름**(`25 성탄절`, `1월1일`)을 날짜 옆에 답니다. 그 날이 공휴일이면서 1일이면
  `1 삼일절` 처럼 숫자 옆에 이름을 붙입니다(칸이 좁아 겹치지 않게).
- **주 사이 간격(1.3.0)**: 칸 내용을 위쪽에 붙이고 각 주가 위젯 높이를 똑같이 나눠 갖습니다
  (`layout_weight=1`). 그래서 위젯을 키우면 줄 사이가 시원하게 벌어집니다.
- **색은 앱에서 직접 고를 수 있습니다(1.2.1)** — 기본값은 위와 같습니다.
  앱 → 패턴 설정 → **근무 색** 에서 주·야·비·휴 각각 견본 8색 / 직접 고르기(color picker) /
  기본값 되돌리기. 고른 색은 앱 달력과 위젯 12종에 그대로 적용되고,
  글자색은 밝기에 맞춰 자동으로 정해집니다(밝은 색 → #111827, 어두운 색 → 흰색).
- 예전 위젯 2종은 **이미 홈 화면에 놓은 위젯이 깨지지 않도록** 지우지 않고 남겨 두었습니다
  (1.2.1 부터 근무 글씨에 고른 색이 들어갑니다).

> 위젯 목록에 안 보이면 **구버전 앱**입니다. 위젯 10종이 들어간 1.2.0 이상 APK로 다시 설치해 주세요.

### 동료(A·B·C·D조) 위젯은 어떻게 계산하나

앱 → **패턴 설정 → 내 조** 에서 A·B·C·D 중 하나를 고르면, 그 조를 기준으로
**같은 주기를 조만큼 밀어서** 옆 조 근무를 계산합니다.

```
주기가 주·야·비·휴(4일)이고 내가 A조일 때
  A : 주 야 비 휴
  B : 휴 주 야 비   ← 하루 뒤로 밀림
  C : 비 휴 주 야
  D : 야 비 휴 주
주기가 8일(주·주·야·야·비·비·휴·휴)이면 조 하나 차이는 이틀씩 밀립니다.
```

- 내 조 줄의 **A·B·C·D 글자에 노란 표시**가 됩니다
- 내 조는 앱에서 **날짜를 눌러 직접 고친 값**(교대 변경·연차)이 그대로 반영되고,
  다른 조는 패턴으로만 계산합니다
- 앱에서 **내 조**를 정하지 않았으면 A조로 봅니다

---

## 1-1. 위젯 설정 (⚙) — v1.3.0

위젯의 ⚙ 를 누르면 **위젯 설정** 화면이 열립니다. 설정은 **위젯 12종에 함께** 적용되고,
저장하면 `ShiftWidgetUi.updateAll()` 로 홈 화면 위젯이 즉시 다시 그려집니다.

| 항목 | 값 | 설명 |
|---|---|---|
| 위젯 배경 투명도 | 불투명(100%) · 약간 투명(85%) · 반투명(65%) · 완전 투명(0%) | 벽지가 비치는 정도 |
| 위젯 글자 테마 | 라이트 / 다크 | 다크는 어두운 카드 + 밝은 글자, 오늘 칸은 짙은 파랑 + 밝은 파랑 테두리 |
| 공휴일 이름 표시 | ON / OFF | 끄면 이름 없이 **빨간 날짜**만 (색은 유지) |
| 하단 메모 점(•) 표기 | ON / OFF | 앱에서 메모를 적은 날짜 아래에 작은 주황 점 |
| 근무 패턴 · 색상 바꾸러 앱 열기 | 버튼 | 패턴·근무 색은 앱에서 바꿉니다 |

- 설정은 `SharedPreferences("shift_widget")` 의 `w_bg_alpha` · `w_theme` · `w_show_holiday` ·
  `w_show_memo` 에 저장됩니다. 앱이 근무표를 다시 보내도(ShiftWidget.sync) 이 값은 건드리지 않습니다.
- 배경은 drawable 8종(`w_card` / `w_card_85` / `w_card_65` / `w_card_0` + `w_card_dark*`) 중에서
  `setBackgroundResource` 로 고릅니다 — 둥근 모서리·테두리를 그대로 유지하려고 shape 을 나눠 두었습니다.
- 아이콘은 **PNG**(`drawable-*dpi/ic_w_gear.png` · `ic_w_refresh.png`)이고 색은
  `ImageView.setColorFilter(int)` 로 입힙니다(테마에 따라 회색/밝은 회색).

## 1-2. 공휴일 (v1.3.0)

- 위젯은 오프라인에서 그려지므로 음력(설날·추석·부처님오신날)과 대체공휴일을 **표로 미리 계산**해
  `Holidays.java` 에 넣어 두었습니다 (`python3 tools/gen-kr-holidays.py` 가 생성).
- 범위: **2025 ~ 2028년** — 신정, 설날 연휴, 삼일절, 노동절(2026~), 어린이날, 부처님오신날,
  현충일, 제헌절(2026~), 광복절, 추석 연휴, 개천절, 한글날, 성탄절 + 대체공휴일
  (+ 발표된 선거일·임시공휴일).
- 대체공휴일 규칙(「관공서의 공휴일에 관한 규정」): 설·추석 연휴는 **일요일 또는 다른 공휴일**과 겹칠 때,
  어린이날은 **토·일 또는 다른 공휴일**과 겹칠 때, 그 밖의 국경일·성탄절·부처님오신날·노동절은
  **토·일**과 겹칠 때 → 그 다음 첫 비공휴일. 신정·현충일은 대체 없음.
- 표에 없는 해(2029년 이후)는 공휴일 이름 없이 달력만 정상 표시됩니다. 다음 해 표를 넣으려면
  `tools/gen-kr-holidays.py` 의 `LAST_YEAR` 를 늘리고 다시 생성하면 됩니다.

---

## 2. 어떤 값을 보여 주나

- 앱의 근무 코드·색과 같습니다 — **주**(주간·노란 원) **야**(야간·검은 원) **비**(비번·주황) **휴**(휴무·산호)
- **3일 위젯의 메모** 는 앱에서 날짜를 눌러 적은 메모입니다. 없으면 `메모 없음`
- 날짜에 직접 고친 근무(앱에서 날짜를 눌러 바꾼 값)가 패턴보다 우선합니다
- 패턴을 아직 설정하지 않았으면 뱃지 없이 날짜만 보입니다 (`앱에서 패턴을 설정하세요`)

## 3. 값은 어떻게 위젯까지 오나

앱(웹뷰)이 쓰는 `localStorage` 는 안드로이드가 직접 읽을 수 없습니다. 그래서 앱이 켜지거나
근무표가 바뀔 때마다 **근무표 요약 한 덩어리**(주기·시작일·offset·내 조·직접 고친 날들·앞뒤 400일 메모)를
Capacitor 플러그인(`ShiftWidget`)으로 네이티브에 넘기고, 네이티브는 그걸
`SharedPreferences`(`shift_widget` / `snapshot`)에 저장합니다. 위젯은 그 값으로 날짜를 직접 계산합니다.

갱신 시점
- 앱에서 근무표·패턴·메모·내 조를 바꾼 직후 (즉시 다시 그림 — **위젯 12종 모두**)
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
| **`위젯을 로드할 수 없습니다`** | 1.1.0 의 버그(아래 「1.1.1 수정 내용」). **1.2.0 이상으로 업데이트**한 뒤, 홈 화면의 위젯을 **길게 눌러 삭제하고 다시 추가**하세요 |
| 위젯이 목록에 없다 | 구버전 APK. 새 APK 설치 후 홈 화면 새로고침(런처 재시작) |
| `앱에서 패턴을 설정하세요` | 앱을 열어 패턴을 한 번 설정합니다(앱 → 상단 「패턴 설정」) |
| 근무가 앱과 다르다 | 앱에서 앱을 완전히 닫았다가 다시 엽니다(값을 다시 보냄). 그래도 다르면 날짜를 직접 고친 값이 있는지 확인 |
| 자정이 지나도 어제 근무가 보인다 | 배터리 최적화로 알람이 늦을 수 있습니다. 위젯을 눌러 앱을 열면 바로 맞습니다 |
| 위젯 글자가 잘린다 | 모서리를 끌어 조금 키우세요 (예: 2×1 → 2×2). 동료 위젯은 처음부터 2칸 높이입니다 |
| 3일 위젯에 `메모 없음` 만 보인다 | 앱에서 그 날짜를 눌러 메모를 저장하면 위젯에 바로 나타납니다 |
| 동료 위젯의 다른 조가 이상하다 | 앱 → 패턴 설정 → **내 조**를 확인하세요. 내 조가 아니면 패턴만으로 계산합니다 |

### 1.3.0 — 위젯 디자인·설정 업그레이드 (머리줄 · 공휴일 · 오늘 테두리 · 설정 화면)

- **머리줄**: 모든 위젯 위에 `⚙ · ‹ 2026. 12 › · ↻` (작은 위젯은 ⚙·↻ 만). ⚙ 는 설정 화면,
  ↻ 는 즉시 새로고침 + 토스트.
- **위젯 설정 화면**(`WidgetConfigActivity`): 배경 투명도 4단계 · 라이트/다크 · 공휴일 이름 · 메모 점.
  저장하면 위젯 12종 즉시 갱신. 「근무 패턴·색상 바꾸러 앱 열기」 버튼도 있습니다.
- **오늘 칸**: 파스텔 파랑 + **#2563EB 1.5dp 테두리**(`w_cell_today.xml`).
- **공휴일**: `Holidays.java`(2025~2028) 표로 빨간 글씨 + 이름 표시. 이름 표시는 설정에서 끌 수 있고,
  색은 그래도 유지됩니다.
- **시원한 간격**: 칸 내용을 위쪽 정렬하고 주(week)마다 `layout_weight=1` — 위젯이 크면 줄 사이가 벌어집니다.
- **작은 한달(3×2)**: 날짜와 뱃지를 **한 줄**로 배치해 6주가 잘리지 않게 했습니다
  (이 위젯만 공휴일 이름을 생략하고 빨간 날짜로 표시).
- `versionCode 9 / versionName "1.3.0"`, 서명 키(`ci-signing.p12`) 그대로 → 1.2.3 위에 덮어 설치 가능.

### 1.2.3 — 스와이프 방향만 반대로 (위젯 코드 변경 없음)

- 날짜 시트의 터치 스와이프 방향을 뒤집었습니다: **왼쪽으로 밀면 다음 날, 오른쪽으로 밀면 이전 날**.
- 버튼(`‹`/`›`)·키보드 화살표·위젯 전송 경로·`sc.colors` 저장 형식은 1.2.2 그대로입니다.

### 1.2.2 — 앱 화면만 바뀐 버전 (위젯 코드 변경 없음)

- 하루 수정 시트에서 **‹ 이전 / 다음 › 버튼과 좌우 스와이프**로 날짜를 넘길 수 있게 했고,
  같은 시트의 주·야·비·휴 카드 오른쪽 동그라미로 **그 자리에서 색을 고를 수 있게** 했습니다.
- 색 저장 방식·payload·위젯 그리는 코드는 1.2.1 그대로입니다(`sc.colors` → `colors` → `SharedPreferences`).
  시트에서 고른 색도 같은 경로로 12종 위젯에 바로 갑니다.

### 1.2.1 — 근무 색 커스텀 (RemoteViews 로 색을 바꾸는 방법)

- 앱에서 고른 색은 `sc.colors`(localStorage) → `ShiftWidget.sync` payload 의 `colors` →
  `SharedPreferences("shift_widget") / "colors"` 로 위젯에 도착합니다.
  ```json
  "colors": {"D":{"bg":"#FFD600","fg":"#111827"}, "N":{"bg":"#33353A","fg":"#FFFFFF"},
             "O":{"fg":"#EA580C"}, "H":{"fg":"#64748B"}}
  ```
  예전 앱이나 `assets/widget-sync.js` 안전망은 색 하나짜리(`{"D":"#FFD600"}`)를 보낼 수도 있어서,
  그때는 `ShiftColors` 가 글자색을 직접 계산합니다(같은 규칙: 밝은 색 → #111827, 어두운 색 → 흰색).
- **RemoteViews 에서 색을 바꾸는 법**: `shape` drawable 의 fillColor 는 런타임에 못 바꾸고,
  뷰를 코드로 만들 수도 없습니다. 그래서 뱃지를
  **`FrameLayout`(고정 크기) + `ImageView`(흰 원 `w_badge_white`) + `TextView`** 로 바꾸고
  `views.setInt(circleId, "setColorFilter", color)` 로 원을 칠합니다.
  `ImageView.setColorFilter(int)` 는 `@RemotableViewMethod` 라서 RemoteViews 가 그대로 호출할 수 있습니다
  (AOSP `ImageView.java` — API 27·최신 모두 같은 애노테이션). 글자색은 `setTextColor`,
  이전·다음 달 뱃지는 `setImageAlpha` 로 흐리게 합니다.
- 비·휴는 원 없이 **글자색만** 칠합니다. 흰 카드 위에서 노랑 같은 밝은 색이 안 보이지 않도록
  `ShiftColors.inkOnLight()` 가 같은 색감으로 조금씩 어둡게 해 대비 3.2:1 을 넘깁니다.
- 레이아웃은 생성기(`tools/gen-widget-layouts.py`)의 `wrap_badges()` 가 기존 뱃지 `TextView` 를
  자동으로 감싸서 만듭니다(42·112칸도 손으로 고치지 않음). 뱃지 id 뒤에 `c` 를 붙인
  원 id 가 `WidgetIds.*_DISC` 배열로 생성됩니다.
- 이전 위젯 2종(오늘·이번 주)은 레이아웃을 그대로 두고 알약 배경을 중립색(`widget_chip_none`/`widget_chip_today`)으로,
  근무 글씨를 고른 색으로 바꿉니다.
- 미리보기: `python3 tools/make-widget-preview.py --set "D=#22C55E,N=#4C1D95,O=#E11D48,H=#14B8A6" 출력.png`

### 1.2.0 — 위젯 10종 (레이아웃을 코드로 만들지 않은 이유)

- 런처는 **RemoteViews 로 넘어온 뷰만** 그릴 수 있어, 코드로 뷰를 추가할 수 없습니다.
  그래서 한달 위젯의 42칸(6주×7일), 동료 한달 위젯의 112칸(4주×4조×7일)을
  **XML 에 미리 만들어 두고 id 로 값을 채웁니다**(`tools/gen-widget-layouts.py` 가 생성).
- 구분선·여백도 `<View>`/`<Space>` 대신 **1dp `TextView`** 를 씁니다(1.1.0 사고의 원인).
- 원형 뱃지는 **흰 원 `ImageView` + 글자 `TextView`** 를 겹쳐 두고 `setColorFilter` 로 칠합니다(1.2.1).
- 레이아웃에 **없는 id** 에 클릭(‹ ›)을 걸면 런처가 RemoteViews 를 적용할 때 터지므로,
  달 이동 화살표는 레이아웃마다 그 레이아웃에 있는 id 로만 겁니다.
- 검증 2단계:
  - `tools/check-widget-layouts.py` — 빌드 전, 소스 레이아웃 태그·리소스 참조 검사(0건이어야 빌드 통과)
  - `tools/verify-apk.py <apk>` — 빌드 후, **내려받은 APK 바이너리**에서 매니페스트(AXML) →
    `resources.arsc` → 실제 레이아웃 파일까지 따라가 리시버 12개·RemoteViews 태그·서명 지문을 확인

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

---

## 5. 개발자용 — 파일 위치

```
playstore-launch-kit/
├─ tools/gen-widget-layouts.py         ← 위젯 10종 레이아웃 XML + WidgetIds.java 생성기
├─ tools/check-widget-layouts.py       ← 빌드 전 검사(RemoteViews 허용 클래스·리소스 참조)
├─ tools/verify-apk.py                 ← 빌드 후 APK 바이너리 검사(AXML·arsc·서명)
├─ tools/make-widget-preview.py        ← 위젯 10종 미리보기 PNG(설계 확인용)
└─ android-overlay/app/src/
   ├─ main/java/com/parkyunjae/shiftcalendar/
   │  ├─ MainActivity.java             ← 위젯 플러그인 등록 + widget-sync.js 주입
   │  ├─ ShiftWidgetPlugin.java        ← 웹앱 → 네이티브 다리 (sync / clear / ping)
   │  ├─ ShiftPlan.java                ← 근무표 계산(+ 팀 A·B·C·D 오프셋)
   │  ├─ ShiftWidgetUi.java            ← 위젯 12종 그리기·색·뱃지·달 이동·자정 알람
   │  ├─ WidgetIds.java                ← (생성) 레이아웃 칸 id 표
   │  ├─ BaseShiftWidgetProvider.java  ← 공통 AppWidgetProvider 뼈대
   │  └─ *WidgetProvider.java          ← 위젯별 12개(10종 + 예전 2종)
   ├─ main/assets/widget-sync.js       ← 앱이 열릴 때 웹뷰에 넣는 안전망 스크립트
   ├─ main/res/layout/                 ← widget_month / widget_month_small / widget_week7 /
   │                                     widget_four_day / widget_three_day / widget_two_day /
   │                                     widget_one_day / widget_team_week / widget_team_month /
   │                                     widget_team_four_day (+ 예전 4개, safe 포함)
   ├─ main/res/xml/                    ← appwidget-provider 12개
   ├─ main/res/drawable/               ← w_card, w_cell_*, w_badge_*, w_letter_me
   └─ main/res/values/                 ← widget_colors / widget_strings
├─ debug/AndroidManifest.xml           ← 위젯 리시버 12개 (debug 빌드에 merge)
└─ release/AndroidManifest.xml         ← 위젯 리시버 12개 (release 빌드에 merge) — 같은 내용
```

- 레이아웃·id 표를 고칠 때는 **XML 을 직접 고치지 말고 `tools/gen-widget-layouts.py`** 를 고친 뒤
  `python3 tools/gen-widget-layouts.py` 로 다시 만든다(`--check` 로 최신 여부 확인).
- `main/AndroidManifest.xml` 은 Capacitor 가 만들므로 **덮어쓰지 않습니다.** 위젯 리시버는
  빌드 타입별 매니페스트(`src/debug`, `src/release`)로 넣어 manifest merge 로 합칩니다.
  → 리시버를 고칠 때는 **두 파일을 같이** 고쳐야 합니다.
- 웹앱 쪽 코드는 `shift-calendar/index.html` 의 `widgetPayload()` / `pushWidget()` /
  `queueWidgetSync()` / `pickTeam()` 입니다. `renderAll()` 끝에서 호출되므로 근무표가 바뀌는 모든 경로를 덮습니다.
- `sw.js` 의 `VERSION` 을 올려 두었습니다. 앱을 업데이트해도 예전 캐시 HTML이 남지 않게 하려는 것입니다.

### 빌드 확인

```bash
# GitHub Actions: 저장소 → Actions → 「APK 빌드 (주·야·비 교대근무표)」
# 로컬
bash scripts/build-apk.sh
# 결과: playstore-launch-kit/android/app/build/outputs/apk/debug/app-debug.apk (릴리스 서명본)

# 내려받은 APK 검증 (SDK 없이)
python3 playstore-launch-kit/tools/verify-apk.py <apk경로>
```

빌드 후 APK 안에 위젯이 들어갔는지:

```bash
python3 playstore-launch-kit/tools/verify-apk.py app-debug.apk
# → 위젯 12종 리시버·provider·레이아웃이 APK 안에 있고, RemoteViews 태그 위반 0건
```
