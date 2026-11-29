#!/usr/bin/env bash
# DMS writes DankMatugen.colors as a KDE colour scheme (no [ColorScheme]
# active_colors list). qt5ct needs that list, and qt6ct only applies the
# palette when it is present. Prepend the list from DMS's qt5ct matugen.conf
# so the "Apply Qt colors" button works for both Qt5 and Qt6.
set -euo pipefail

colors="$HOME/.local/share/color-schemes/DankMatugen.colors"
source="$HOME/.config/qt5ct/colors/matugen.conf"
[[ -f $colors && -f $source ]] || exit 0

block=$(awk '
    /^\[ColorScheme\]/ { inblock = 1 }
    inblock && /^\[/ && !/^\[ColorScheme\]/ { exit }
    inblock { print }
' "$source")
[[ -n $block ]] || exit 0

body=$(awk '
    /^\[ColorScheme\]/ { skip = 1; next }
    skip && /^\[/ { skip = 0 }
    !skip { print }
' "$colors")
[[ -n $body ]] || exit 0

desired="$block"$'\n'"$body"
current=$(cat "$colors")
[[ $desired == "$current" ]] && exit 0

tmp=$(mktemp "${colors}.XXXXXX")
printf '%s\n' "$desired" >"$tmp"
mv -f "$tmp" "$colors"
