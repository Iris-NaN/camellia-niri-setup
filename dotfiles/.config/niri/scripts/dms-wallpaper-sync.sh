#!/usr/bin/env bash
# DMS renders the wallpaper itself. When its session wallpaper changes (DMS
# picker), mirror the path to the pywal cache and regenerate the palette/theme.
set -euo pipefail

session="$HOME/.local/state/dms/session.json"
current_link="$HOME/.config/niri/.cache/current_wallpaper.png"
[[ -f $session ]] || exit 0

wallpaper=$(python3 - "$session" <<'PY'
import json, sys
try:
    print(json.load(open(sys.argv[1])).get("wallpaperPath") or "")
except Exception:
    print("")
PY
)
[[ -n $wallpaper && $wallpaper == /* && -f $wallpaper ]] || exit 0
[[ $wallpaper == "$(readlink -f "$current_link" 2>/dev/null || true)" ]] && exit 0

scripts_dir="$HOME/.config/niri/scripts"
ln -sfn "$wallpaper" "$current_link"
basename=${wallpaper##*/}
printf '%s\n' "${basename%.*}" > "$HOME/.config/niri/.cache/.wallpaper"
"$scripts_dir/wallcache.sh" >/dev/null 2>&1 || true
"$scripts_dir/pywal.sh" >/dev/null 2>&1 || true
