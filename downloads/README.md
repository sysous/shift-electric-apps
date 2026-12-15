# 설치 파일 (.apk)

폰에서 아래 주소를 열면 바로 내려받아 설치할 수 있습니다(로그인 불필요).

- 최신: https://sysous.github.io/shift-electric-apps/downloads/app-debug-v1.1.1.apk

| 파일 | 버전 | 내용 |
|---|---|---|
| app-debug-v1.1.1.apk | 1.1.1 (versionCode 3) | **위젯 로드 오류 수정** — `위젯을 로드할 수 없습니다` 해결 |
| app-debug-v1.1.0.apk | 1.1.0 (versionCode 2) | 홈 화면 위젯 추가. **위젯을 붙이면 로드 오류가 나는 버그 있음** — 쓰지 마세요 |

1.1.1 에서 고친 것: 2×2 위젯이 `<View>` 태그를 써서 런처가 레이아웃을 inflate 하지 못했다
(RemoteViews 는 `@RemoteView` 가 붙은 클래스만 허용). `<View>` → `TextView` 로 바꾸고,
처음 그리는 `initialLayout` 을 무조건 그려지는 안전 레이아웃으로 교체했다.
자세한 원인과 재발 방지 검사는 `playstore-launch-kit/WIDGET.md` 의 「1.1.1 수정 내용」.

설치 후 홈 화면을 길게 눌러 「위젯」 → 「교대근무 · 오늘」/「교대근무 · 이번 주」를 골라 놓으면 됩니다.
(1.1.0 에서 오류가 났던 위젯이 남아 있으면 길게 눌러 지우고 다시 추가하세요.)
