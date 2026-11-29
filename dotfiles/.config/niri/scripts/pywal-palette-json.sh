#!/usr/bin/env bash
# Emit the current Pywal palette as a flat JSON object for DMS's palette-inject
# feature. DMS runs this on wallpaper changes and merges the keys under the
# namespace configured in ~/.config/matugen/palette-inject.json, so matugen
# templates can use e.g. {{pywal.color2}} or {{pywal.background}}.
set -u

colors_json=${WAL_COLORS_JSON:-${XDG_CACHE_HOME:-$HOME/.cache}/wal/colors.json}

if [[ ! -f $colors_json ]]; then
    printf 'pywal-palette-json: missing palette: %s\n' "$colors_json" >&2
    exit 1
fi

exec python3 - "$colors_json" <<'PY'
import json
import sys

with open(sys.argv[1], encoding="utf-8") as handle:
    data = json.load(handle)

palette = {}
palette.update(data.get("special", {}))
palette.update(data.get("colors", {}))
json.dump(palette, sys.stdout, separators=(",", ":"))
print()
PY
