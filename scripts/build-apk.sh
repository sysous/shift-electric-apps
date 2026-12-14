#!/usr/bin/env bash
# 주·야·비 교대근무표 — 안드로이드 디버그 APK 빌드 (GitHub Actions / Linux 기준)
# 로컬(윈도우)에서는 README_BUILD.md 의 PowerShell 절차를 쓰세요.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
KIT="$ROOT/playstore-launch-kit"

echo "== 도구 확인"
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

echo "== 앱 아이콘·스플래시·배경색 덮어쓰기"
find "$KIT/android/app/src/main/res" -name 'splash.png' -delete || true
cp -R "$KIT/android-overlay/app/src/main/." "$KIT/android/app/src/main/"
ls "$KIT/android/app/src/main/res/mipmap-xxxhdpi/"

echo "== 디버그 APK 빌드"
cd "$KIT/android"
chmod +x gradlew
./gradlew assembleDebug --no-daemon --stacktrace

APK="$KIT/android/app/build/outputs/apk/debug/app-debug.apk"
if [ -f "$APK" ]; then
  echo "== 완료: $APK ($(du -h "$APK" | cut -f1))"
else
  echo "== APK 가 만들어지지 않았습니다"
  exit 1
fi
