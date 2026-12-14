#!/usr/bin/env bash
# (선택) 플레이스토어 업로드용 서명 AAB 빌드.
# GitHub Secrets 에 KEYSTORE_BASE64 / KEYSTORE_PASSWORD / KEY_ALIAS / KEY_PASSWORD 를
# 넣어 두면 서명된 .aab 를 만든다. 없으면 조용히 건너뛴다.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
KIT="$ROOT/playstore-launch-kit"

if [ -z "${KEYSTORE_BASE64:-}" ]; then
  echo "KEYSTORE_BASE64 Secret 이 없어 AAB 빌드를 건너뜁니다."
  exit 0
fi

echo "== 키스토어 복원"
printf '%s' "$KEYSTORE_BASE64" | base64 -d > "$KIT/android/release.jks"

echo "== 서명 설정 주입"
cp "$KIT/android-overlay/app/signing.gradle" "$KIT/android/app/signing.gradle"
printf "\napply from: 'signing.gradle'\n" >> "$KIT/android/app/build.gradle"
tail -3 "$KIT/android/app/build.gradle"

echo "== AAB 빌드"
cd "$KIT/android"
chmod +x gradlew
./gradlew bundleRelease --no-daemon --stacktrace

AAB="$KIT/android/app/build/outputs/bundle/release/app-release.aab"
[ -f "$AAB" ] && echo "== 완료: $AAB ($(du -h "$AAB" | cut -f1))" || { echo "AAB 생성 실패"; exit 1; }
