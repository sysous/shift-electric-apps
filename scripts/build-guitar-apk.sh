#!/usr/bin/env bash
# 기타 연습 코치 — 안드로이드 릴리스(테스트) APK 빌드 (GitHub Actions / Linux 기준)
#
# scripts/build-apk.sh 가 저장소 루트의 `.artifact-target` 값을 보고 이 스크립트로 넘어옵니다.
# (.artifact-target = guitarcoach 이면 이 앱을 빌드해 아티팩트 자리에 놓는다)
#
# 교대근무표 키트(playstore-launch-kit)와 **같은 개인 서명키**(ci-signing.p12)로
# 서명하므로, 이전 테스트 APK 위에 덮어 설치할 수 있다.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
KIT="$ROOT/guitar-coach-kit"
SIGN_KIT="$ROOT/playstore-launch-kit"
APP_NAME="기타 연습 코치"
VERSION_NAME="1.1.0"
VERSION_CODE="2"

echo "== JDK 선택 (Gradle 은 Java 17 이 가장 안전)"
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

echo "== Capacitor 패키지 설치"
cd "$KIT"
if [ -f package-lock.json ]; then npm ci --no-audit --no-fund; else npm install --no-audit --no-fund; fi

echo "== 웹앱(PWA) → www 복사"
rm -rf "$KIT/www"
mkdir -p "$KIT/www"
cp -R "$ROOT/guitar-coach/." "$KIT/www/"
ls -la "$KIT/www"

echo "== 안드로이드 프로젝트 생성/동기화"
if [ -d "$KIT/android" ]; then
  npx --yes cap sync android
else
  npx --yes cap add android
  npx --yes cap sync android
fi

echo "== 앱 버전 표시"
if [ -f "$KIT/android/app/build.gradle" ]; then
  sed -i -E "s/^([[:space:]]*versionCode)[[:space:]]+[0-9]+/\1 ${VERSION_CODE}/" "$KIT/android/app/build.gradle" || true
  sed -i -E "s/^([[:space:]]*versionName)[[:space:]]+\"[^\"]*\"/\1 \"${VERSION_NAME}\"/" "$KIT/android/app/build.gradle" || true
  grep -E 'versionCode|versionName|applicationId' "$KIT/android/app/build.gradle" || true
fi

echo "== 고정 개인 서명키 주입 (교대근무표 키트와 동일한 인증서)"
cp "$SIGN_KIT/android-overlay/app/release-signing.gradle" "$KIT/android/app/release-signing.gradle"
cp "$SIGN_KIT/android-overlay/app/ci-signing.p12" "$KIT/android/app/ci-signing.p12"
if ! grep -q "release-signing.gradle" "$KIT/android/app/build.gradle"; then
  printf "\napply from: 'release-signing.gradle'\n" >> "$KIT/android/app/build.gradle"
fi

echo "== 앱 이름·아이콘·스플래시 리소스·매니페스트 덮어쓰기"
find "$KIT/android/app/src/main/res" -name 'splash.png' -delete || true
cp -R "$KIT/android-overlay/app/src/main/." "$KIT/android/app/src/main/"
mkdir -p "$KIT/android/app/src/release" "$KIT/android/app/src/debug"
cp -R "$KIT/android-overlay/app/src/release/." "$KIT/android/app/src/release/"
cp -R "$KIT/android-overlay/app/src/debug/." "$KIT/android/app/src/debug/"
ls "$KIT/android/app/src/main/res/mipmap-xxxhdpi/"

echo "== 앱 표시 이름 확인"
if [ -f "$KIT/android/app/src/main/res/values/strings.xml" ]; then
  sed -i -E "s#<string name=\"app_name\">[^<]*</string>#<string name=\"app_name\">${APP_NAME}</string>#g" \
    "$KIT/android/app/src/main/res/values/strings.xml" || true
  sed -i -E "s#<string name=\"title_activity_main\">[^<]*</string>#<string name=\"title_activity_main\">${APP_NAME}</string>#g" \
    "$KIT/android/app/src/main/res/values/strings.xml" || true
  cat "$KIT/android/app/src/main/res/values/strings.xml"
fi

echo "== 권한·captureInput 확인 (빌드 전 점검)"
grep -q "android.permission.RECORD_AUDIO" "$KIT/android/app/src/release/AndroidManifest.xml" && grep -q "android.permission.RECORD_AUDIO" "$KIT/android/app/src/debug/AndroidManifest.xml" && echo "RECORD_AUDIO OK (release+debug 오버레이)" || { echo "RECORD_AUDIO 권한 누락"; exit 1; }
grep -q "android.permission.CAMERA" "$KIT/android/app/src/release/AndroidManifest.xml" && grep -q "android.permission.CAMERA" "$KIT/android/app/src/debug/AndroidManifest.xml" && echo "CAMERA OK (release+debug 오버레이)" || { echo "CAMERA 권한 누락"; exit 1; }
grep -q '"captureInput": false' "$KIT/android/app/src/main/assets/capacitor.config.json" && echo "captureInput:false OK" || { echo "captureInput:false 누락"; exit 1; }

echo "== 릴리스 APK 빌드 (assembleRelease · debuggable=false)"
cd "$KIT/android"
chmod +x gradlew
./gradlew assembleRelease --no-daemon --stacktrace

APK="$KIT/android/app/build/outputs/apk/release/app-release.apk"
if [ ! -f "$APK" ]; then
  echo "== APK 가 만들어지지 않았습니다"
  exit 1
fi
echo "== 완료: v${VERSION_NAME} (${VERSION_CODE}) $APK ($(du -h "$APK" | cut -f1))"

# 워크플로(.github/workflows/build-apk.yml)는 이 자리에서만 APK 를 업로드한다.
# workflows 권한이 없어 경로를 바꿀 수 없으므로, 이번 빌드의 APK 를 그 자리에 놓는다.
mkdir -p "$SIGN_KIT/android/app/build/outputs/apk/debug"
cp -f "$APK" "$SIGN_KIT/android/app/build/outputs/apk/debug/app-debug.apk"
echo "== artifact 사본: playstore-launch-kit/android/app/build/outputs/apk/debug/app-debug.apk"
sha256sum "$APK" || true
