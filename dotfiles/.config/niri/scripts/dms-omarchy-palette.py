#!/usr/bin/env python3
"""Publish the active DMS custom theme as an Omarchy palette.

The DeepSeek Harness desktop shell reads Omarchy's colors.toml and exposes it
to the web client as dshDesktop.systemPalette; with the ui-theme preference set
to "system", DSH then follows the same colors as DMS.
"""
from __future__ import annotations

import json
from pathlib import Path

HOME = Path.home()
SETTINGS = HOME / ".config/dms/settings.json"
DEFAULT_THEME = HOME / ".config/dms/themes/pywal-moss/theme.json"
OUT = HOME / ".local/state/omarchy/current/theme/colors.toml"
NAME = HOME / ".local/state/omarchy/current/theme.name"


def hex_to_rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)


def mix(a: str, b: str, t: float) -> str:
    ar, ag, ab = hex_to_rgb(a)
    br, bg, bb = hex_to_rgb(b)
    return "#%02x%02x%02x" % tuple(
        max(0, min(255, round(x * (1 - t) + y * t))) for x, y in ((ar, br), (ag, bg), (ab, bb))
    )


def theme_file() -> Path:
    try:
        settings = json.loads(SETTINGS.read_text(encoding="utf-8"))
        candidate = settings.get("customThemeFile")
        if candidate and Path(candidate).is_file():
            return Path(candidate)
    except (OSError, ValueError):
        pass
    return DEFAULT_THEME


def main() -> int:
    theme = json.loads(theme_file().read_text(encoding="utf-8"))
    bg = theme.get("background", "#101317")
    fg = theme.get("surfaceText", "#efdac1")
    primary = theme.get("primary", "#efac7c")
    secondary = theme.get("secondary", "#b2a69d")
    surface = theme.get("surface", mix(bg, fg, 0.10))
    outline = theme.get("outline", mix(bg, fg, 0.35))
    warning = theme.get("warning", secondary)
    error = theme.get("error", "#b85c5c")

    values = {
        "mode": "dark",
        "accent": primary,
        "selection": primary,
        "muted": outline,
        "background": bg,
        "dark_background": mix(bg, "#000000", 0.20),
        "darker_background": mix(bg, "#000000", 0.40),
        "lighter_background": surface,
        "foreground": fg,
        "dark_foreground": mix(fg, bg, 0.45),
        "light_foreground": mix(fg, "#ffffff", 0.25),
        "bright_foreground": mix(fg, "#ffffff", 0.12),
        "red": error,
        "green": primary,
        "yellow": warning,
        "orange": warning,
    }
    for key, value in values.items():
        if key == "mode":
            continue
        if not (isinstance(value, str) and len(value) == 7 and value.startswith("#")):
            raise SystemExit(f"dms-omarchy-palette: invalid {key}: {value!r}")
        values[key] = value.lower()

    OUT.parent.mkdir(parents=True, exist_ok=True)
    body = "\n".join(f'{key} = "{value}"' for key, value in values.items()) + "\n"
    tmp = OUT.with_suffix(".tmp")
    tmp.write_text(body, encoding="utf-8")
    tmp.replace(OUT)
    NAME.write_text("DMS pywal-moss\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
