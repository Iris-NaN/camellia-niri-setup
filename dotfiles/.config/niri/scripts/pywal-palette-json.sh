#!/usr/bin/env bash
# Emit the current Pywal palette as a flat JSON object for DMS's palette-inject
# feature. DMS merges the keys under the configured namespace so matugen
# templates can use {{pywal.color2}}, {{pywal.background}} or the derived
# semantic keys below.
#
# Besides the raw palette it exposes the same derived roles the Pywal desktop
# theme uses (window/base/alt/button/border/...), plus ready-made Qt palette
# lists (qt_active/qt_disabled/qt_inactive) for the qt5ct/qt6ct templates.
set -u

colors_json=${WAL_COLORS_JSON:-${XDG_CACHE_HOME:-$HOME/.cache}/wal/colors.json}

if [[ ! -f $colors_json ]]; then
    printf 'pywal-palette-json: missing palette: %s\n' "$colors_json" >&2
    exit 1
fi

exec python3 - "$colors_json" <<'PY'
import json
import sys


def hex_to_rgb(color):
    color = color.lstrip("#")
    return int(color[0:2], 16), int(color[2:4], 16), int(color[4:6], 16)


def rgb_to_hex(r, g, b):
    return "#{:02X}{:02X}{:02X}".format(
        max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b))
    )


def mix(c1, c2, t):
    a = hex_to_rgb(c1)
    b = hex_to_rgb(c2)
    return rgb_to_hex(*[int(round(a[i] * (1 - t) + b[i] * t)) for i in range(3)])


def argb(color, alpha=255):
    return "#{:02X}{}".format(alpha, color.lstrip("#").upper())


with open(sys.argv[1], encoding="utf-8") as handle:
    data = json.load(handle)

palette = {}
palette.update(data.get("special", {}))
palette.update(data.get("colors", {}))
palette.setdefault("background", palette.get("color0", "#000000"))
palette.setdefault("foreground", palette.get("color7", "#FFFFFF"))
palette.setdefault("cursor", palette["foreground"])

bg = palette["background"]
fg = palette["foreground"]
muted = palette.get("color8", mix(bg, fg, 0.45))
selected = palette.get("color2", palette.get("color4", fg))
button_fill = palette.get("color1", selected)
link = palette.get("color4", selected)

window = mix(bg, fg, 0.10)
base = mix(bg, fg, 0.04)
alt = mix(bg, fg, 0.07)
tooltip = mix(bg, fg, 0.16)
button = mix(window, selected, 0.18)
shadow = mix(bg, "#000000", 0.45)
border = mix(window, fg, 0.22)

derived = {
    "window": window,
    "base": base,
    "alt": alt,
    "tooltip": tooltip,
    "accent": palette.get("color5", selected),
    "selected": selected,
    "button": button,
    "button_fill": button_fill,
    "button_text": fg,
    "highlight": selected,
    "highlight_text": fg,
    "muted": muted,
    "link": link,
    "error": "#C44C4C",
    "warning": "#E0A14A",
    "shadow": shadow,
    "border": border,
}
palette.update(derived)

# QPalette order used by qt5ct/qt6ct, matching the Pywal desktop theme.
active = ",".join(
    [
        argb(fg),
        argb(button),
        argb(mix(window, fg, 0.35)),
        argb(mix(window, fg, 0.22)),
        argb(bg),
        argb(border),
        argb(fg),
        argb(fg),
        argb(fg),
        argb(base),
        argb(window),
        argb(shadow),
        argb(selected),
        argb(fg),
        argb(link),
        argb(palette.get("color6", fg)),
        argb(alt),
        argb(window),
        argb(tooltip),
        argb(fg),
        argb(muted, 128),
    ]
)
disabled = ",".join(
    [
        argb(muted),
        argb(button),
        argb(mix(window, fg, 0.35)),
        argb(mix(window, fg, 0.22)),
        argb(bg),
        argb(border),
        argb(muted),
        argb(fg),
        argb(muted),
        argb(base),
        argb(window),
        argb(shadow),
        argb(mix(selected, bg, 0.4)),
        argb(muted),
        argb(link),
        argb(palette.get("color6", fg)),
        argb(alt),
        argb(window),
        argb(tooltip),
        argb(fg),
        argb(muted, 128),
    ]
)
palette["qt_active"] = active
palette["qt_disabled"] = disabled
palette["qt_inactive"] = active

json.dump(palette, sys.stdout, separators=(",", ":"))
print()
PY
