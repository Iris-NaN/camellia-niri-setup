#!/usr/bin/env bash
# DMS owns the visible wallpaper; this script feeds it the selected image and
# refreshes the pywal palette/DMS theme from the same file.

wallpaper=${1:-}
scripts_dir="$HOME/.config/niri/scripts"
cache_dir="$HOME/.config/niri/.cache"

if [[ -z "$wallpaper" || ! -f "$wallpaper" ]]; then
    notify-send -u critical "Wallpaper" "Image not found: $wallpaper"
    exit 1
fi

wallpaper=$(realpath "$wallpaper")
mkdir -p "$cache_dir"

# Update the shared cache first so the session watcher sees it as current.
ln -sfn "$wallpaper" "$cache_dir/current_wallpaper.png"
basename=${wallpaper##*/}
printf '%s\n' "${basename%.*}" > "$cache_dir/.wallpaper"

# Ask DMS to render it. Fall back to a layer-shell wallpaper if DMS is not
# available (e.g. a bare niri session).
if ! dms ipc call wallpaper set "$wallpaper" >/dev/null 2>&1; then
    pkill -x swaybg 2>/dev/null || true
    pkill -x mpvpaper 2>/dev/null || true
    case "${wallpaper,,}" in
        *.gif)
            setsid -f mpvpaper -o "no-audio loop" "*" "$wallpaper" >/dev/null 2>&1
            ;;
        *)
            setsid -f swaybg -i "$wallpaper" -m fill >/dev/null 2>&1
            ;;
    esac
fi

"$scripts_dir/wallcache.sh"
"$scripts_dir/pywal.sh"
