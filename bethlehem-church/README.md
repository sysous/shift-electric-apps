# 베들레헴교회 웹앱 (아이폰 PWA)

경남 양산시 원동면 베들레헴교회 안내 앱을 **아이폰(iOS Safari)에서도 쓸 수 있도록** 웹앱(PWA)으로 옮긴 것입니다.
원본은 같은 교회의 안드로이드 앱 `com.bethlehem.yangsan.app` **3.0.0**(`BethlehemChurch-11*.apk`)이며,
화면 구성·문구·데이터를 그대로 옮겼습니다.

- 주소: https://sysous.github.io/shift-electric-apps/bethlehem-church/
- 개인정보처리방침: https://sysous.github.io/shift-electric-apps/bethlehem-church/privacy.html (원본 그대로, 수정 없음)

## 아이폰에서 앱처럼 쓰기

1. 아이폰 **사파리**로 위 주소를 연다.
2. 화면 아래(아이패드는 위) **공유 버튼**을 누른다.
3. **홈 화면에 추가** → **추가**를 누른다.

앱 안에도 같은 안내 배너가 뜨고(닫을 수 있음), 홈 화면 맨 아래 `홈 화면에 추가하는 방법`으로 다시 볼 수 있습니다.

## 구성

| 파일 | 설명 |
|---|---|
| `index.html` | 화면 5개 탭(홈·예배·소식·미니스트리·설교) + 상세·검색. 스타일과 동작을 모두 포함 |
| `content.js` | 원본 `Content.java`에서 **자동 추출**한 모든 문구·배열·URL (수정은 이 파일에서) |
| `manifest.webmanifest` | PWA 정보(이름·아이콘·standalone) |
| `sw.js` | 서비스 워커 — 한 번 연 뒤에는 인터넷 없이도 열림 |
| `apple-touch-icon.png` / `icon-192.png` / `icon-512.png` | 홈 화면 아이콘(APK 런처 아이콘 그대로) |
| `img/home_building.jpg` | 홈 상단 교회 건물 사진(APK `drawable-nodpi/home_building.jpg`) |

## 원본 앱과 같은 동작

- 다음 예배 자동 계산(주일 오전 11:00 · 주일 오후 1:30 · 수·금 오후 8:00), 오늘의 말씀(연중 날짜 순환 14구절)
- 교회 일정 공지 + `오늘 그만보기`, 홈 바로가기 6개, 전체 검색
- 예배 시간표, 교회 안내 5개, 지도 열기, 주소 복사, 초대 문구 공유(`navigator.share` → 실패 시 복사)
- 12월 일정, 주보 574호 소식·기도제목
- 다소니 미니스트리·공동체·전도훈련·캠프·해외선교, 다소니 농원(블루베리·가격·예약 문의·새싹인삼)
- 설교 영상(유튜브), 주일 설교 요약, 하브루타 질문, 기도 메모, 즐겨찾기, 글자 크기 3단계
- 기도 메모·즐겨찾기·글자 크기·공지 숨김은 **기기 안(localStorage)에만** 저장되며 서버로 보내지 않습니다.

## 문구를 고칠 때

`content.js`의 `consts` / `arrays` / `items` 값을 바꾸면 화면에 그대로 반영됩니다.
`items`의 각 항목은 `id · section · title · subtitle · body · url · badge` 순서입니다.
서비스 워커가 이전 파일을 보관하므로, 내용을 바꾼 뒤에는 `sw.js`의 `VERSION` 값을 올려 주세요.
