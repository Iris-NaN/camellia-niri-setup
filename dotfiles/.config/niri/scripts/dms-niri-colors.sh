#!/usr/bin/env bash
# Reload niri when DMS regenerates its colour fragment so focus/border colours
# follow DMS theme changes instead of waiting for a manual reload.
set -euo pipefail

command -v niri >/dev/null 2>&1 || exit 0
niri msg action load-config-file >/dev/null 2>&1 || true
