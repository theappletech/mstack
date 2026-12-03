#!/bin/sh
# Runs mac-lint.py with whichever python3 is available.
# Usage: mac-lint.sh [project folder] [options]; see mac-lint.sh --help
here=$(cd "$(dirname "$0")" && pwd)
if ! command -v python3 >/dev/null 2>&1; then
  echo "mac-lint: python3 not found. On a Mac, run xcode-select --install." >&2
  exit 2
fi
exec python3 -I "$here/mac-lint.py" "$@"
