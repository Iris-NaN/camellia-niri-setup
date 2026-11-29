#!/usr/bin/env python3
"""Generate a DMS custom theme from the active pywal palette.

pywal is the source of truth for the desktop colours; DMS keeps its own theme
folder. This script bridges the two so the shell follows wallpaper changes
instead of drifting from the app palette.

Usage: dms-theme-sync.py [--quiet]
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path

HOME = Path.home()
PALETTE = HOME / ".cache/wal/colors.json"
THEME_DIR = HOME / ".config/dms/themes/pywal-moss"
THEME_FILE = THEME_DIR / "theme.json"


def hex_to_rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)


def rgb_to_hex(rgb: tuple[float, float, float]) -> str:
    return "#" + "".join(f"{max(0, min(255, round(v))):02x}" for v in rgb)


def mix(a: str, b: str, t: float) -> str:
    """Blend colour a toward b by t (0..1)."""
    ar, ag, ab = hex_to_rgb(a)
    br, bg, bb = hex_to_rgb(b)
    return rgb_to_hex((ar + (br - ar) * t, ag + (bg - ag) * t, ab + (bb - ab) * t))


def build_theme(colors: dict) -> dict:
    special = colors["special"]
    palette = colors["colors"]

    bg = special["background"]
    fg = special["foreground"]
    primary = palette.get("color2", fg)
    secondary = palette.get("color5", fg)

    return {
        "name": "Pywal Moss",
        "primary": primary,
        "primaryText": bg,
        "primaryContainer": mix(primary, bg, 0.55),
        "secondary": secondary,
        "surface": mix(bg, fg, 0.10),
        "surfaceText": fg,
        "surfaceVariant": mix(bg, fg, 0.16),
        "surfaceVariantText": fg,
        "surfaceTint": primary,
        "background": bg,
        "backgroundText": fg,
        "outline": mix(bg, fg, 0.35),
        "surfaceContainerLowest": bg,
        "surfaceContainerLow": mix(bg, fg, 0.05),
        "surfaceContainer": mix(bg, fg, 0.08),
        "surfaceContainerHigh": mix(bg, fg, 0.12),
        "surfaceContainerHighest": mix(bg, fg, 0.18),
        "error": palette.get("color1", "#ff6b6b"),
        "warning": palette.get("color3", secondary),
        "info": palette.get("color6", fg),
        "matugen_type": "scheme-tonal-spot",
    }


def reload_dms(theme_file: Path) -> bool:
    """Point DMS at the regenerated theme file."""
    if shutil.which("dms") is None:
        return False

    settings = (
        ("customThemeFile", str(theme_file)),
        ("currentThemeCategory", "registry"),
        ("currentThemeName", "custom"),
    )
    ok = True
    for key, value in settings:
        result = subprocess.run(
            ["dms", "ipc", "call", "settings", "set", key, value],
            capture_output=True,
            timeout=10,
        )
        ok = ok and result.returncode == 0
    return ok


def main() -> int:
    quiet = "--quiet" in sys.argv

    if not PALETTE.is_file():
        if not quiet:
            print(f"pywal palette not found: {PALETTE}", file=sys.stderr)
        return 1

    theme = build_theme(json.loads(PALETTE.read_text()))
    THEME_DIR.mkdir(parents=True, exist_ok=True)
    THEME_FILE.write_text(json.dumps(theme, indent=2) + "\n")

    reloaded = reload_dms(THEME_FILE)

    if not quiet:
        print(f"wrote {THEME_FILE} (DMS reload: {'yes' if reloaded else 'skipped'})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
