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
if [[ $desired != "$current" ]]; then
    tmp=$(mktemp "${colors}.XXXXXX")
    printf '%s\n' "$desired" >"$tmp"
    mv -f "$tmp" "$colors"
fi

# KDE apps read the inline [Colors:*] sections in kdeglobals instead of
# following the named scheme file. Refresh them from the DMS scheme so Ark,
# KDE Connect and other KDE/Qt apps see the current wallpaper colours.
kdeglobals="$HOME/.config/kdeglobals"
if [[ -f $kdeglobals ]]; then
    python3 - "$colors" "$kdeglobals" <<'PY'
import pathlib
import re
import sys

scheme_path, kdeglobals_path = map(pathlib.Path, sys.argv[1:3])
scheme_text = scheme_path.read_text(encoding="utf-8")
kde_text = kdeglobals_path.read_text(encoding="utf-8")


def wanted(name):
    return name.startswith("Colors:") or name.startswith("ColorEffects:") or name == "WM"


def sections(text):
    found = []
    for part in re.split(r"(?m)^(?=\[)", text):
        match = re.match(r"\[([^]]+)\]", part)
        if match and wanted(match.group(1)):
            found.append(part.rstrip("\n") + "\n")
    return found


colors = sections(scheme_text)
if not colors:
    sys.exit(0)

kept = []
for part in re.split(r"(?m)^(?=\[)", kde_text):
    match = re.match(r"\[([^]]+)\]", part)
    if match and wanted(match.group(1)):
        continue
    kept.append(part)

desired = "".join(kept).rstrip("\n") + "\n\n" + "\n".join(colors)
if desired != kde_text:
    kdeglobals_path.write_text(desired, encoding="utf-8")
PY
fi

# Feed the same palette to the DeepSeek Harness desktop shell via Omarchy.
python3 "$HOME/.config/niri/scripts/dms-omarchy-palette.py" >/dev/null 2>&1 || true
