#!/bin/sh
# Verify namespace failure cannot fall back to executing Python.
set -eu
cd "$(dirname "$0")"
root=$(mktemp -d)
trap 'rm -rf "$root"' EXIT
export MARKER="$root/python-called"
printf '#!/bin/sh\nexit 73\n' > "$root/unshare"
printf '#!/bin/sh\ntouch "$MARKER"\nexit 0\n' > "$root/python3"
chmod +x "$root/unshare" "$root/python3"
status=0
PATH="$root:$PATH" sh run-offline-ci.sh || status=$?
[ "$status" -eq 73 ]
[ ! -e "$MARKER" ]
printf '%s\n' 'PASS: namespace failure propagated; Python not invoked'
