#!/bin/bash

scripts_dir="$HOME/.config/niri/scripts"
wallpaper="$HOME/.config/niri/.cache/current_wallpaper.png"

if [[ -f "$wallpaper" ]]; then
    "$scripts_dir/set-wallpaper.sh" "$wallpaper"
else
    "$scripts_dir/Wallpaper.sh"
fi

"$scripts_dir/default_browser.sh"

# Clipboard history: keep the newest 1000 text entries and drop anything older.
# wl-paste now stores text only, so this also prunes screenshots captured before.
if command -v cliphist >/dev/null 2>&1; then
    cliphist list 2>/dev/null | tail -n +1001 | cliphist delete 2>/dev/null || true
    cliphist list 2>/dev/null | grep 'binary data' | cliphist delete 2>/dev/null || true
fi
