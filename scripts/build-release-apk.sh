#!/usr/bin/env bash
# 원스토어 업로드용 **서명된 릴리스 APK** 빌드.
#
# GitHub Secrets 가 필요 없다. 저장소에 커밋해 둔 개인키(ci-signing.p12)로 서명한다.
# build-apk.sh 가 android/ 프로젝트를 만든 **뒤에** 실행해야 한다(같은 워크플로에서 연달아 실행).
#
# 산출물: playstore-launch-kit/android/app/build/outputs/apk/release/app-release.apk
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
KIT="$ROOT/playstore-launch-kit"

if [ ! -d "$KIT/android" ]; then
  echo "android/ 프로젝트가 없습니다. 먼저 scripts/build-apk.sh 를 실행하세요."
  exit 1
fi

echo "== 릴리스 서명 설정 주입 (ci-signing.p12)"
cp "$KIT/android-overlay/app/release-signing.gradle" "$KIT/android/app/release-signing.gradle"
if [ ! -f "$KIT/android/app/ci-signing.p12" ]; then
  cp "$KIT/android-overlay/app/ci-signing.p12" "$KIT/android/app/ci-signing.p12"
fi
if ! grep -q "release-signing.gradle" "$KIT/android/app/build.gradle"; then
  printf "\napply from: 'release-signing.gradle'\n" >> "$KIT/android/app/build.gradle"
fi

echo "== 버전 확인"
grep -E 'versionCode|versionName' "$KIT/android/app/build.gradle" || true

echo "== 릴리스 APK 빌드 (assembleRelease)"
cd "$KIT/android"
chmod +x gradlew
./gradlew assembleRelease --no-daemon --stacktrace

APK="$KIT/android/app/build/outputs/apk/release/app-release.apk"
if [ -f "$APK" ]; then
  echo "== 완료: $APK ($(du -h "$APK" | cut -f1))"
else
  echo "== 릴리스 APK 가 만들어지지 않았습니다"
  exit 1
fi
