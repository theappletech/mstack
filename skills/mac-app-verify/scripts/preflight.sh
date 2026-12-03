#!/usr/bin/env bash
# mstack preflight: can this shell run Mac app verification?
# Prints one JSON object. Safe to run anywhere. Exit code 0 means ready, 1 means not ready.
set -u

os="$(uname -s 2>/dev/null || echo unknown)"
darwin=false
[ "$os" = "Darwin" ] && darwin=true

surface="unknown"
case "$os" in
  Darwin) surface="macos-shell" ;;
  Linux) surface="linux-sandbox" ;;
esac
case "$(pwd 2>/dev/null)" in
  /sessions/*) surface="linux-sandbox" ;;
esac

xcode_path=""
xcodebuild_ok=false
xctrace_ok=false
tools_ok=false
screen="not_checked"
ax="not_checked"

if $darwin; then
  xcode_path="$(xcode-select -p 2>/dev/null || true)"
  xcrun --find xcodebuild >/dev/null 2>&1 && xcodebuild_ok=true
  xcrun --find xctrace >/dev/null 2>&1 && xctrace_ok=true
  if command -v screencapture >/dev/null 2>&1 && command -v osascript >/dev/null 2>&1; then
    tools_ok=true
  fi

  if command -v screencapture >/dev/null 2>&1; then
    probe_dir="$(mktemp -d)"
    if screencapture -x "$probe_dir/probe.png" >/dev/null 2>&1 && [ -s "$probe_dir/probe.png" ]; then
      screen="capture_ok"
    else
      screen="capture_failed"
    fi
    rm -rf "$probe_dir"
  fi

  if command -v osascript >/dev/null 2>&1; then
    if out="$(osascript -e 'tell application "System Events" to get name of first process' 2>&1)"; then
      ax="granted"
    elif printf '%s' "$out" | grep -Eq -e '-1719|-25211|not allowed assistive'; then
      ax="denied"
    else
      ax="error"
    fi
  fi
fi

ready=false
if $darwin && [ -n "$xcode_path" ] && $xcodebuild_ok && $tools_ok && [ "$screen" = "capture_ok" ] && [ "$ax" = "granted" ]; then
  ready=true
fi

cat <<EOF
{
  "surface": "$surface",
  "darwin": $darwin,
  "xcode_path": "$xcode_path",
  "xcodebuild": $xcodebuild_ok,
  "xctrace": $xctrace_ok,
  "screen_capture": "$screen",
  "accessibility": "$ax",
  "ready": $ready
}
EOF

$ready && exit 0
exit 1
