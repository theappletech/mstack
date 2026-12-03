#!/usr/bin/env bash
# mstack verify script.
# Copy this file to scripts/verify.sh and scripts/preflight.sh next to it as scripts/mstack-preflight.sh,
# then edit the CONFIG block. Run from the project root.
#
#   scripts/verify.sh --preflight   print the machine check and exit
#   scripts/verify.sh               build, launch, drive, capture, write evidence
#
# Environment overrides: SCHEME, WORKSPACE, PROJECT, APP_NAME, CONFIGURATION, DERIVED,
# DRIVE_SCRIPT, APPEARANCES (for example "light dark"), SETTLE_SECONDS.
set -euo pipefail

# CONFIG
SCHEME="${SCHEME:-MyApp}"
WORKSPACE="${WORKSPACE:-}"
PROJECT="${PROJECT:-}"
APP_NAME="${APP_NAME:-$SCHEME}"
CONFIGURATION="${CONFIGURATION:-Debug}"
DERIVED="${DERIVED:-.mstack/build}"
DRIVE_SCRIPT="${DRIVE_SCRIPT:-scripts/drive.applescript}"
APPEARANCES="${APPEARANCES:-light}"
SETTLE_SECONDS="${SETTLE_SECONDS:-2}"

here="$(cd "$(dirname "$0")" && pwd)"
preflight="$here/mstack-preflight.sh"

if [ "${1:-}" = "--preflight" ]; then
  exec "$preflight"
fi

if ! "$preflight" >/tmp/mstack-preflight.json; then
  cat /tmp/mstack-preflight.json
  echo "mstack: this shell cannot run verification. Run this from a terminal on your Mac (Claude Code), with Screen Recording and Accessibility granted to the host app." >&2
  exit 2
fi

# Build
build_args=(-scheme "$SCHEME" -configuration "$CONFIGURATION" -derivedDataPath "$DERIVED" build)
if [ -n "$WORKSPACE" ]; then
  build_args=(-workspace "$WORKSPACE" "${build_args[@]}")
elif [ -n "$PROJECT" ]; then
  build_args=(-project "$PROJECT" "${build_args[@]}")
fi
xcodebuild "${build_args[@]}"

app_path="$DERIVED/Build/Products/$CONFIGURATION/$APP_NAME.app"
if [ ! -d "$app_path" ]; then
  echo "mstack: built app not found at $app_path" >&2
  exit 3
fi

stamp="$(date +%Y%m%d-%H%M%S)"
out=".mstack/evidence/$stamp"
mkdir -p "$out"
export MSTACK_EVIDENCE_DIR="$out"
export MSTACK_APP_NAME="$APP_NAME"

original_dark="$(osascript -e 'tell application "System Events" to tell appearance preferences to get dark mode' 2>/dev/null || echo false)"
restore_appearance() {
  osascript -e "tell application \"System Events\" to tell appearance preferences to set dark mode to $original_dark" >/dev/null 2>&1 || true
}
trap restore_appearance EXIT

for appearance in $APPEARANCES; do
  if [ "$appearance" = "dark" ]; then dark=true; else dark=false; fi
  osascript -e "tell application \"System Events\" to tell appearance preferences to set dark mode to $dark" >/dev/null 2>&1 || true
  export MSTACK_APPEARANCE="$appearance"

  open -n "$app_path"
  sleep "$SETTLE_SECONDS"
  screencapture -x "$out/launch-$appearance.png"

  # Optional per-flow driving. The drive script can capture more shots into $MSTACK_EVIDENCE_DIR.
  if [ -f "$DRIVE_SCRIPT" ]; then
    osascript "$DRIVE_SCRIPT" || echo "mstack: drive script failed for $appearance" | tee -a "$out/log.txt"
  fi

  osascript -e "tell application \"$APP_NAME\" to quit" >/dev/null 2>&1 || true
  sleep 1
done

{
  echo "# Evidence manifest"
  echo
  echo "- Date: $(date)"
  echo "- Commit: $(git rev-parse --short HEAD 2>/dev/null || echo unknown)"
  echo "- Host: $(hostname -s)"
  echo "- macOS: $(sw_vers -productVersion)"
  echo "- Xcode: $(xcodebuild -version | head -1)"
  echo "- Scheme: $SCHEME ($CONFIGURATION)"
  echo "- Appearances: $APPEARANCES"
  echo "- Files:"
  (cd "$out" && ls -1 *.png 2>/dev/null | sed 's/^/  - /')
} > "$out/manifest.md"

echo "mstack: evidence written to $out"
