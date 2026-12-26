#!/bin/sh
# Fail closed: never fall back to a network-enabled test run.
set -eu
cd "$(dirname "$0")"
command -v unshare >/dev/null
command -v python3 >/dev/null
exec unshare -Urn python3 -B offline_smoke.py
