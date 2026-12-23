#!/bin/bash
# Builds the Release app (universal) at build/Build/Products/Release. The build check runs it as it is; a release calls
# it from w0ts/mac-app-kit, which then notarizes and packages the app (mac-app.json).
#
#   VERSION            the app's version (default: the one in project.yml)
#   DEVELOPER_ID_APP   "Developer ID Application: Name (TEAMID)"; without it the identity comes from
#                      Signing.xcconfig / Local.xcconfig (ad-hoc by default)
#   CODESIGN_KEYCHAIN  keychain holding that identity, when this Mac has a second copy of it
#   JOBS               parallel build jobs
set -euo pipefail
cd "$(dirname "$0")/.."
command -v xcodegen >/dev/null || { echo "xcodegen missing: brew install xcodegen" >&2; exit 1; }
xcodegen generate --quiet

SIGN_ARGS=()
if [ -n "${DEVELOPER_ID_APP:-}" ]; then
  TEAM=$(sed -n 's/.*(\([A-Z0-9]*\))$/\1/p' <<<"$DEVELOPER_ID_APP")
  [ -n "$TEAM" ] || { echo "DEVELOPER_ID_APP must end in (TEAMID): $DEVELOPER_ID_APP" >&2; exit 1; }
  # --timestamp: notarization rejects a signature without a secure timestamp, and a plain `xcodebuild build`
  # does not add one by itself (first release attempt, 2026-10-26).
  SIGN_ARGS=("CODE_SIGN_IDENTITY=$DEVELOPER_ID_APP" "DEVELOPMENT_TEAM=$TEAM" "OTHER_CODE_SIGN_FLAGS=--timestamp${CODESIGN_KEYCHAIN:+ --keychain $CODESIGN_KEYCHAIN}")
fi

rm -rf build/Build/Products/Release
xcodebuild -project ClaudeVoice.xcodeproj -scheme ClaudeVoice -configuration Release -derivedDataPath build \
  ${JOBS:+-jobs "$JOBS"} ${VERSION:+"MARKETING_VERSION=$VERSION"} -quiet ARCHS="arm64 x86_64" ONLY_ACTIVE_ARCH=NO ${SIGN_ARGS[@]+"${SIGN_ARGS[@]}"} build
APP="build/Build/Products/Release/Claude Voice.app"
[ -d "$APP" ] || { echo "no app at $APP" >&2; exit 1; }
codesign --verify --deep --strict "$APP"
lipo -archs "$APP/Contents/MacOS/Claude Voice"
