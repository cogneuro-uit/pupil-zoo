#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
umask 077
export XDG_CACHE_HOME="$PWD/dev/cache"
python export.py "$@"
