#!/usr/bin/env bash
# 주·야·비 교대근무표 — 안드로이드 디버그 APK 빌드 (GitHub Actions / Linux 기준)
# 로컬(윈도우)에서는 README_BUILD.md 의 PowerShell 절차를 쓰세요.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
KIT="$ROOT/playstore-launch-kit"

# ── 어느 앱을 이번 빌드의 아티팩트로 올릴지 ─────────────────────────────
# 워크플로는 artifacts 경로가 고정돼 있고(workflows 권한 없음) 한 번에 APK 한 개만 올린다.
# 저장소 루트의 `.artifact-target` 값으로 이번 실행에서 빌드할 앱을 고른다.
#   shift-calendar (기본값) → 주·야·비 교대근무표
#   grad-credit             → 졸업까지 (학점·졸업요건 관리)
#   electric-calc           → 현장 전기·안전 계산기
#   bible-qt                → 말씀 암송·QT 노트
#   church-diary            → 교회 다이어리
#   pastor-ministry         → 사역 다이어리 (교역자·리더 사역 앱)
#   worship-team            → 찬양팀 다이어리 (찬양팀·예배봉사자 앱)
#   emergency-generator     → 비상발전기 실무 점검 (전기시설관리 실무 시리즈 1호)
#   nextgen-diary           → 다음세대 다이어리 (교회 다이어리 패밀리 4호 · 주일학교 교사 앱)
#   bible-journal           → 통독·기도 다이어리 (교회 다이어리 패밀리 5호 · 만년형 성경일독·기도수첩)
#   substation              → 수변전설비 실무 점검 (전기시설관리 실무 시리즈 2호)
#   upsbattery              → UPS·정류기반·축전지 실무 점검 (전기시설관리 실무 시리즈 3호)
#   panelbreaker            → 분전반·MCCB·ELB·차단기 실무 점검 (전기시설관리 실무 시리즈 4호)
#   groundingspd            → 접지·피뢰·SPD 실무 점검 (전기시설관리 실무 시리즈 5호)
#   powerfactor             → 역률 개선·진상용 콘덴서 실무 점검 (전기시설관리 실무 시리즈 6호)
TARGET="$(tr -d '[:space:]' < "$ROOT/.artifact-target" 2>/dev/null || true)"
TARGET="${TARGET:-shift-calendar}"
echo "== 빌드 대상: $TARGET"
if [ "$TARGET" = "grad-credit" ]; then
  exec bash "$ROOT/scripts/build-grad-apk.sh"
fi
if [ "$TARGET" = "electric-calc" ]; then
  exec bash "$ROOT/scripts/build-electric-apk.sh"
fi
if [ "$TARGET" = "bible-qt" ]; then
  exec bash "$ROOT/scripts/build-bible-apk.sh"
fi
if [ "$TARGET" = "church-diary" ]; then
  exec bash "$ROOT/scripts/build-church-apk.sh"
fi
if [ "$TARGET" = "pastor-ministry" ]; then
  exec bash "$ROOT/scripts/build-pastor-apk.sh"
fi
if [ "$TARGET" = "worship-team" ]; then
  exec bash "$ROOT/scripts/build-worship-apk.sh"
fi
if [ "$TARGET" = "emergency-generator" ]; then
  exec bash "$ROOT/scripts/build-emergency-apk.sh"
fi
if [ "$TARGET" = "nextgen-diary" ]; then
  exec bash "$ROOT/scripts/build-nextgen-apk.sh"
fi
if [ "$TARGET" = "bible-journal" ]; then
  exec bash "$ROOT/scripts/build-bible-journal-apk.sh"
fi
if [ "$TARGET" = "substation" ]; then
  exec bash "$ROOT/scripts/build-substation-apk.sh"
fi

if [ "$TARGET" = "upsbattery" ]; then
  exec bash "$ROOT/scripts/build-upsbattery-apk.sh"
fi

if [ "$TARGET" = "panelbreaker" ]; then
  exec bash "$ROOT/scripts/build-panel-breaker-apk.sh"
fi

if [ "$TARGET" = "groundingspd" ]; then
  exec bash "$ROOT/scripts/build-grounding-spd-apk.sh"
fi
if [ "$TARGET" = "powerfactor" ]; then
  exec bash "$ROOT/scripts/build-power-factor-apk.sh"
fi

echo "== JDK 선택 (Gradle 은 Java 17 이 가장 안전)"
# GitHub 러너 기본 JDK 가 너무 새 버전(예: 25)이면 Gradle 이
# 'Unsupported class file major version 69' 로 실패한다. 17 → 21 순으로 골라 쓴다.
if [ -d /usr/lib/jvm ]; then
  ls /usr/lib/jvm || true
  for v in 17 21; do
    for d in /usr/lib/jvm/*${v}*; do
      if [ -x "$d/bin/java" ]; then
        export JAVA_HOME="$d"
        export PATH="$d/bin:$PATH"
        echo "JAVA_HOME=$JAVA_HOME"
        break 2
      fi
    done
  done
fi

if [ -n "${JAVA_HOME:-}" ] && [ -f "$JAVA_HOME/release" ]; then
  echo "감지된 JDK 버전: $(grep JAVA_VERSION= "$JAVA_HOME/release" || true)"
fi

node --version || { echo "Node.js 가 없습니다"; exit 1; }
java -version || { echo "JDK 가 없습니다"; exit 1; }
echo "ANDROID_HOME=${ANDROID_HOME:-'(없음)'}"
echo "ANDROID_SDK_ROOT=${ANDROID_SDK_ROOT:-'(없음)'}"

echo "== Capacitor 패키지 설치"
cd "$KIT"
if [ -f package-lock.json ]; then npm ci --no-audit --no-fund; else npm install --no-audit --no-fund; fi

echo "== 웹앱(PWA) → www 복사"
rm -rf "$KIT/www"
mkdir -p "$KIT/www"
cp -R "$ROOT/shift-calendar/." "$KIT/www/"
ls -la "$KIT/www"

echo "== 안드로이드 프로젝트 생성"
if [ -d "$KIT/android" ]; then
  echo "android/ 가 이미 있습니다 → sync 만 합니다"
  npx --yes cap sync android
else
  npx --yes cap add android
  npx --yes cap sync android
fi

echo "== 앱 버전 표시 (위젯 포함 빌드 구분용)"
# Capacitor 가 새로 만드는 build.gradle 은 versionCode 1 / versionName "1.0" 이지만,
# android/ 가 남아 있는 경우(재빌드)도 있으니 값과 무관하게 덮어쓴다.
if [ -f "$KIT/android/app/build.gradle" ]; then
  sed -i -E 's/^(\s*versionCode)[[:space:]]+[0-9]+/\1 16/' "$KIT/android/app/build.gradle" || true
  sed -i -E 's/^(\s*versionName)[[:space:]]+"[^"]*"/\1 "1.5.1"/' "$KIT/android/app/build.gradle" || true
  grep -E 'versionCode|versionName' "$KIT/android/app/build.gradle" || true
fi

# 1.4.0 — 사진으로 근무표 채우기(오프라인 한국어 OCR). ML Kit 한국어 모델을 앱에 넣는다.
# Gradle 은 같은 이름의 dependencies 블록을 여러 번 써도 합쳐 주므로, 끝에 한 블록만 덧붙인다.
MLKIT="com.google.mlkit:text-recognition-korean:16.0.1"
if [ -f "$KIT/android/app/build.gradle" ]; then
  if ! grep -q "$MLKIT" "$KIT/android/app/build.gradle"; then
    printf "\n// v1.4.0 — 근무표 사진 OCR (오프라인)\ndependencies {\n    implementation '%s'\n}\n" "$MLKIT" >> "$KIT/android/app/build.gradle"
  fi
  grep -n "mlkit" "$KIT/android/app/build.gradle" || true
fi

echo "== 고정 서명 키 주입 (모든 빌드가 같은 인증서 → 폰에서 덮어 설치 가능)"
# 러너의 기본 debug.keystore 는 실행마다 새로 생겨 인증서가 달라진다 → 업데이트 설치 실패.
if [ -f "$KIT/android-overlay/app/ci-signing.p12" ]; then
  cp "$KIT/android-overlay/app/debug-signing.gradle" "$KIT/android/app/debug-signing.gradle"
  cp "$KIT/android-overlay/app/ci-signing.p12" "$KIT/android/app/ci-signing.p12"
  if ! grep -q "debug-signing.gradle" "$KIT/android/app/build.gradle"; then
    printf "\napply from: 'debug-signing.gradle'\n" >> "$KIT/android/app/build.gradle"
  fi
  grep -n "debug-signing" "$KIT/android/app/build.gradle" || true
else
  echo "경고: ci-signing.p12 가 없어 기본 디버그 키로 서명합니다(업데이트 설치가 안 될 수 있음)"
fi

echo "== 앱 아이콘·스플래시·위젯 리소스·자바 소스 덮어쓰기"
find "$KIT/android/app/src/main/res" -name 'splash.png' -delete || true
cp -R "$KIT/android-overlay/app/src/main/." "$KIT/android/app/src/main/"

# 위젯 리시버는 빌드 타입별 매니페스트(src/debug, src/release)로 넣는다.
# Capacitor 가 만든 src/main/AndroidManifest.xml 을 덮어쓰지 않고 manifest merge 로 합친다.
for variant in debug release; do
  mkdir -p "$KIT/android/app/src/$variant"
  cp -R "$KIT/android-overlay/app/src/$variant/." "$KIT/android/app/src/$variant/"
done

ls "$KIT/android/app/src/main/res/mipmap-xxxhdpi/"
echo "-- 위젯 자바·리소스 확인"
ls "$KIT/android/app/src/main/java/com/parkyunjae/shiftcalendar/"
ls "$KIT/android/app/src/main/res/layout/" | grep widget || true
ls "$KIT/android/app/src/main/res/xml/" | grep widget || true

echo "== 위젯 레이아웃 사전 검사 (RemoteViews 가 inflate 못 하는 뷰가 있으면 빌드 중단)"
# 컴파일은 <View> 를 써도 통과하지만 폰에서는 "위젯을 로드할 수 없습니다" 가 된다(v1.1.0 사고).
python3 "$KIT/tools/check-widget-layouts.py" "$KIT/android-overlay/app/src/main"
python3 "$KIT/tools/check-widget-layouts.py" "$KIT/android/app/src/main"

echo "== 릴리스 서명 설정 주입 (원스토어는 개인키로 서명한 APK 만 받는다)"
cp "$KIT/android-overlay/app/release-signing.gradle" "$KIT/android/app/release-signing.gradle"
cp "$KIT/android-overlay/app/ci-signing.p12" "$KIT/android/app/ci-signing.p12"
if ! grep -q "release-signing.gradle" "$KIT/android/app/build.gradle"; then
  printf "\napply from: 'release-signing.gradle'\n" >> "$KIT/android/app/build.gradle"
fi

echo "== 릴리스 APK 빌드 (assembleRelease · debuggable=false)"
cd "$KIT/android"
chmod +x gradlew
./gradlew assembleRelease --no-daemon --stacktrace

APK="$KIT/android/app/build/outputs/apk/release/app-release.apk"
if [ -f "$APK" ]; then
  echo "== 완료: $APK ($(du -h "$APK" | cut -f1))"
  # 워크플로(.github/workflows/build-apk.yml)의 artifact 경로는 이 저장소의
  # GitHub App 에 workflows 권한이 없어 바꿀 수 없다. 그래서 이미 업로드되는 자리
  # (apk/debug/app-debug.apk)에 **릴리스 서명본**을 같은 파일로 둔다.
  # → 내려받는 APK 는 릴리스 서명(개인키)이라 원스토어 업로드에 그대로 쓸 수 있다.
  mkdir -p "$KIT/android/app/build/outputs/apk/debug"
  cp -f "$APK" "$KIT/android/app/build/outputs/apk/debug/app-debug.apk"
  echo "== artifact 사본: apk/debug/app-debug.apk (내용은 릴리스 서명본, $(du -h "$APK" | cut -f1))"
else
  echo "== APK 가 만들어지지 않았습니다"
  exit 1
fi
