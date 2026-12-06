#!/usr/bin/env bash
# Build the signed release APK and publish it to the Marquee server, where Settings
# offers it for download and installed apps pick it up as an update.
#
# Run on the Proxmox host (chungtu) from anywhere:  android/publish.sh ["what's new"]
#   Build:   dev CT 129 (JDK 21 + /opt/android-sdk, release keystore in
#            /root/.marquee-signing/, wired up by /root/.gradle/gradle.properties).
#   Publish: CT 130 /opt/marquee/data/android/{marquee.apk,latest.json}.
# Bump versionCode (and versionName) in app/build.gradle.kts first: phones only take
# a build whose versionCode is higher than the one they have.
set -euo pipefail

BUILD_CT=${BUILD_CT:-129}
SERVE_CT=${SERVE_CT:-130}
NOTES=${1:-}
HERE=$(cd "$(dirname "$0")" && pwd)
WORK=/root/marquee-android
# SHA-256 of the release signing certificate. Every published build must match, or
# installed apps can't update to it.
CERT_SHA256=${CERT_SHA256:-a334f69b24d8711232126bee2ae79cc78ffc51a34ca25b81456c128e0e7542fb}

echo "→ syncing android/ to CT $BUILD_CT"
pct exec "$BUILD_CT" -- bash -c "mkdir -p $WORK && rm -rf $WORK/app/src"
tar -C "$HERE" --exclude=./build --exclude=./app/build --exclude=./.gradle --exclude=./local.properties -cf - . \
  | pct exec "$BUILD_CT" -- tar -C "$WORK" -xf -

echo "→ building release APK"
pct exec "$BUILD_CT" -- bash -lc "cd $WORK && echo sdk.dir=/opt/android-sdk > local.properties && chmod +x gradlew \
  && grep -q '^marquee.keystore=' /root/.gradle/gradle.properties \
  && ./gradlew --no-daemon -q :app:assembleRelease"

APK=$WORK/app/build/outputs/apk/release/app-release.apk
CERT=$(pct exec "$BUILD_CT" -- bash -c "\$(ls -d /opt/android-sdk/build-tools/*/ | sort -V | tail -1)apksigner verify --print-certs $APK" \
  | sed -n 's/.*certificate SHA-256 digest: //p' | head -1)
[ -n "$CERT" ] || { echo "APK isn't signed" >&2; exit 1; }
if [ -n "$CERT_SHA256" ] && [ "$CERT" != "$CERT_SHA256" ]; then
  echo "APK signed with $CERT, expected $CERT_SHA256. Refusing to publish." >&2; exit 1
fi
META=$(pct exec "$BUILD_CT" -- cat "$WORK/app/build/outputs/apk/release/output-metadata.json")
CODE=$(python3 -c 'import json,sys; print(json.loads(sys.argv[1])["elements"][0]["versionCode"])' "$META")
NAME=$(python3 -c 'import json,sys; print(json.loads(sys.argv[1])["elements"][0]["versionName"])' "$META")

TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
pct pull "$BUILD_CT" "$APK" "$TMP/marquee.apk"
SHA=$(sha256sum "$TMP/marquee.apk" | cut -d' ' -f1)
SIZE=$(stat -c %s "$TMP/marquee.apk")

LIVE=$(pct exec "$SERVE_CT" -- bash -c 'cat /opt/marquee/data/android/latest.json 2>/dev/null' || true)
LIVE_CODE=$(python3 -c 'import json,sys; print(json.loads(sys.argv[1] or "{}").get("version_code",0))' "$LIVE" 2>/dev/null || echo 0)
if [ "$CODE" -le "$LIVE_CODE" ]; then
  echo "versionCode $CODE isn't above the published $LIVE_CODE. Bump it in app/build.gradle.kts." >&2; exit 1
fi

python3 - "$TMP/latest.json" "$CODE" "$NAME" "$SIZE" "$SHA" "$CERT" "$NOTES" <<'PY'
import json, sys, datetime
out, code, name, size, sha, cert, notes = sys.argv[1:]
json.dump({"version_code": int(code), "version_name": name, "size": int(size), "sha256": sha,
           "cert_sha256": cert, "notes": notes or None,
           "published_at": datetime.datetime.now().isoformat(timespec="seconds")}, open(out, "w"), indent=2)
PY

echo "→ publishing $NAME ($CODE) to CT $SERVE_CT"
pct exec "$SERVE_CT" -- mkdir -p /opt/marquee/data/android
pct push "$SERVE_CT" "$TMP/marquee.apk" /opt/marquee/data/android/marquee.apk.new
pct push "$SERVE_CT" "$TMP/latest.json" /opt/marquee/data/android/latest.json.new
# APK first, then the metadata that points phones at it.
pct exec "$SERVE_CT" -- bash -c 'cd /opt/marquee/data/android && mv marquee.apk.new marquee.apk && mv latest.json.new latest.json'
echo "✓ Marquee for Android $NAME ($CODE) published · $((SIZE / 1024)) KB · sha256 $SHA"
