#!/usr/bin/env python3
"""Generate GTK/Qt colors from the current pywal palette.

Matches Kitty, VSCode workbench customizations, and the Firefox Moss theme:
dark forest background, lichen foreground, yellow-green accent.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

HOME = Path.home()
WAL = HOME / ".cache/wal"
FLATCOLOR = HOME / ".themes/FlatColor"
KV_SRC = HOME / ".config/Kvantum/Dracula"
KV_DST = HOME / ".config/Kvantum/Moss"

GTK_THEME = "FlatColor"
GTK4_THEME = "Adwaita"
ICON_THEME = "Papirus-Dark"
CURSOR_THEME = "Bibata-Modern-Ice"
CURSOR_SIZE = 24
FONT_NAME = "Maple Mono NF CN 11"
QT_WIDGET_STYLE = "kvantum"
KDE_WIDGET_STYLE = "Fusion"


def hex_to_rgb(color: str) -> tuple[int, int, int]:
    color = color.lstrip("#")
    return int(color[0:2], 16), int(color[2:4], 16), int(color[4:6], 16)


def rgb_to_hex(r: int, g: int, b: int) -> str:
    return f"#{max(0, min(255, r)):02X}{max(0, min(255, g)):02X}{max(0, min(255, b)):02X}"


def mix(c1: str, c2: str, t: float) -> str:
    a = hex_to_rgb(c1)
    b = hex_to_rgb(c2)
    return rgb_to_hex(*[int(round(a[i] * (1 - t) + b[i] * t)) for i in range(3)])


def argb(color: str, alpha: int = 255) -> str:
    return f"#{alpha:02X}{color.lstrip('#').upper()}"


def rgb_csv(color: str) -> str:
    return "{},{},{}".format(*hex_to_rgb(color))


def load_wal() -> dict[str, str]:
    colors_file = WAL / "colors"
    special = WAL / "colors.sh"
    if not colors_file.is_file() or not special.is_file():
        raise SystemExit("pywal palette not found")

    lines = [ln.strip() for ln in colors_file.read_text().splitlines() if ln.strip()]
    palette = {f"color{i}": lines[i] for i in range(16)}

    for line in special.read_text().splitlines():
        if line.startswith("background="):
            palette["background"] = line.split("=", 1)[1].strip().strip("'\"")
        elif line.startswith("foreground="):
            palette["foreground"] = line.split("=", 1)[1].strip().strip("'\"")
        elif line.startswith("cursor="):
            palette["cursor"] = line.split("=", 1)[1].strip().strip("'\"")

    palette.setdefault("background", palette["color0"])
    palette.setdefault("foreground", palette["color7"])
    palette.setdefault("cursor", palette["foreground"])
    return palette


def derived(p: dict[str, str]) -> dict[str, str]:
    bg = p["background"]
    fg = p["foreground"]
    muted = p["color8"]
    accent = p["color5"]
    selected = p["color2"]
    button = p["color1"]
    link = p["color4"]
    window = mix(bg, fg, 0.10)
    base = mix(bg, fg, 0.04)
    alt = mix(bg, fg, 0.07)
    tooltip = mix(bg, fg, 0.16)
    highlight = selected
    # FlatColor paints menubar items with selected_fg even when idle, and
    # Qt menubars often use HighlightedText on the window background.
    # Keep that text light so it stays readable on dark moss chrome.
    highlight_text = fg
    button_text = fg
    return {
        **p,
        "window": window,
        "base": base,
        "alt": alt,
        "tooltip": tooltip,
        "accent": accent,
        "selected": selected,
        "button": mix(window, selected, 0.18),
        "button_fill": button,
        "button_text": button_text,
        "highlight": highlight,
        "highlight_text": highlight_text,
        "muted": muted,
        "link": link,
        "error": "#C44C4C",
        "warning": "#E0A14A",
        "shadow": mix(bg, "#000000", 0.45),
        "border": mix(window, fg, 0.22),
    }


def write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)
    print(f"wrote {path}")


def gtk3_widget_fixes() -> str:
    return """
/* Dark moss: never use black/selected-dark text on chrome. */
menubar,
.menubar,
menubar > menuitem,
.menubar > menuitem,
menu,
.menu,
menu menuitem,
.menu menuitem,
toolbar,
.toolbar,
headerbar,
.titlebar {
    color: @fg_color;
}
menubar > menuitem:hover,
.menubar > menuitem:hover,
menu menuitem:hover,
.menu menuitem:hover {
    color: @fg_color;
}
menubar > menuitem:disabled,
.menubar > menuitem:disabled,
menu menuitem:disabled,
.menu menuitem:disabled {
    color: alpha(@fg_color, 0.45);
}

/* Rounded popup menus: keep the native popup window transparent so its
   square surface does not show around the rounded menu card. */
window.popup.background {
    background-color: transparent;
    background-image: none;
}
menu,
.menu {
    padding: 6px;
    border-radius: 14px;
    border-style: none;
    background-color: @theme_tooltip_bg_color;
    background-image: none;
}
menu menuitem,
.menu menuitem {
    border-radius: 8px;
}

/* Buttons: FlatColor's 2px same-color border + tiny padding collapses
   labels, and shade(bg, 1.20) is almost the window color. */
button,
.button {
    min-height: 24px;
    min-width: 16px;
    padding: 4px 10px;
    border-width: 1px;
    border-style: solid;
    border-color: mix(@fg_color, @bg_color, 0.72);
    border-radius: 6px;
    background-color: mix(@bg_color, @fg_color, 0.16);
    background-image: none;
    color: @fg_color;
    box-shadow: none;
    text-shadow: none;
    -gtk-icon-shadow: none;
}
button:hover,
.button:hover {
    background-color: mix(@bg_color, @fg_color, 0.30);
    border-color: mix(@fg_color, @bg_color, 0.45);
    color: @fg_color;
    box-shadow: none;
}
button:focus,
.button:focus {
    color: @fg_color;
    border-color: @color5;
    box-shadow: inset 0 0 0 1px alpha(@color5, 0.70);
}
button:active,
button:checked,
button.toggle:checked,
button:active:hover,
button:checked:hover,
.button:active,
.button:checked,
.button:active:hover {
    background-color: mix(@color0, @color5, 0.38);
    border-color: @color5;
    border-width: 2px;
    color: @fg_color;
    box-shadow: inset 0 2px 5px alpha(@color0, 0.55);
}
button:disabled,
.button:insensitive,
.button:disabled {
    background-color: mix(@bg_color, @fg_color, 0.08);
    border-color: mix(@fg_color, @bg_color, 0.82);
    color: alpha(@fg_color, 0.45);
    box-shadow: none;
}
button.suggested-action,
.suggested-action.button {
    background-color: mix(@color0, @selected_bg_color, 0.55);
    border-color: @color5;
    color: @fg_color;
}
button.suggested-action:hover,
.suggested-action.button:hover {
    background-color: mix(@color0, @color5, 0.50);
    color: @fg_color;
}
button.suggested-action:active,
button.suggested-action:checked,
.suggested-action.button:active {
    background-color: mix(@color0, @color5, 0.38);
    border-color: @color5;
    color: @fg_color;
    box-shadow: inset 0 2px 5px alpha(@color0, 0.55);
}
button.destructive-action,
.destructive-action.button {
    background-color: @error_color;
    border-color: @error_color;
    color: @fg_color;
}
button.flat,
button.image-button,
headerbar button,
.titlebar button,
toolbar button {
    background-color: transparent;
    border-color: transparent;
    box-shadow: none;
    min-height: 24px;
}
button.flat:hover,
button.image-button:hover,
headerbar button:hover,
.titlebar button:hover,
toolbar button:hover {
    background-color: alpha(@fg_color, 0.12);
    border-color: transparent;
    color: @fg_color;
}
button.flat:active,
button.flat:checked,
button.image-button:active,
button.image-button:checked,
headerbar button:active,
headerbar button:checked,
.titlebar button:active,
.titlebar button:checked,
toolbar button:active,
toolbar button:checked {
    background-color: mix(@color0, @color5, 0.38);
    border-color: @color5;
    color: @fg_color;
    box-shadow: inset 0 2px 5px alpha(@color0, 0.55);
}
.titlebar .titlebutton,
headerbar .titlebutton {
    min-width: 24px;
    min-height: 24px;
    padding: 2px;
    background-color: transparent;
    border-color: transparent;
    color: @fg_color;
    box-shadow: none;
}
.titlebar .titlebutton:hover,
headerbar .titlebutton:hover {
    background-color: alpha(@fg_color, 0.12);
    color: @fg_color;
}
.titlebar .titlebutton:active,
headerbar .titlebutton:active {
    background-color: mix(@color0, @color5, 0.38);
    color: @fg_color;
}

check, radio {
    min-width: 16px;
    min-height: 16px;
    margin: 2px;
    border: 1px solid mix(@fg_color, @bg_color, 0.55);
    background-color: mix(@bg_color, @fg_color, 0.10);
    color: @fg_color;
}
check:checked, check:indeterminate,
radio:checked, radio:indeterminate {
    background-color: @selected_bg_color;
    border-color: @selected_bg_color;
    color: @fg_color;
}

switch {
    background-color: mix(@bg_color, @fg_color, 0.18);
    color: @fg_color;
}
switch:checked {
    background-color: @selected_bg_color;
}
switch slider {
    background-color: @fg_color;
    color: @fg_color;
    border: none;
    min-width: 20px;
    min-height: 20px;
}
"""


def gtk4_adwaita_overlay(d: dict[str, str]) -> str:
    return f'''@define-color accent_color {d["accent"]};
@define-color accent_bg_color {d["selected"]};
@define-color accent_fg_color {d["foreground"]};
@define-color destructive_color {d["error"]};
@define-color destructive_bg_color {d["error"]};
@define-color destructive_fg_color {d["foreground"]};
@define-color success_color {d["color2"]};
@define-color success_bg_color {d["color2"]};
@define-color success_fg_color {d["background"]};
@define-color warning_color {d["warning"]};
@define-color warning_bg_color {d["warning"]};
@define-color warning_fg_color {d["background"]};
@define-color error_color {d["error"]};
@define-color error_bg_color {d["error"]};
@define-color error_fg_color {d["foreground"]};
@define-color window_bg_color {d["window"]};
@define-color window_fg_color {d["foreground"]};
@define-color view_bg_color {d["base"]};
@define-color view_fg_color {d["foreground"]};
@define-color headerbar_bg_color {d["window"]};
@define-color headerbar_fg_color {d["foreground"]};
@define-color headerbar_border_color {d["border"]};
@define-color headerbar_backdrop_color {d["background"]};
@define-color headerbar_shade_color {d["shadow"]};
@define-color card_bg_color {d["alt"]};
@define-color card_fg_color {d["foreground"]};
@define-color dialog_bg_color {d["window"]};
@define-color dialog_fg_color {d["foreground"]};
@define-color popover_bg_color {d["tooltip"]};
@define-color popover_fg_color {d["foreground"]};
@define-color sidebar_bg_color {d["window"]};
@define-color sidebar_fg_color {d["foreground"]};
@define-color sidebar_backdrop_color {d["background"]};
@define-color sidebar_shade_color {d["shadow"]};
@define-color secondary_sidebar_bg_color {d["background"]};
@define-color secondary_sidebar_fg_color {d["foreground"]};
@define-color thumbnail_bg_color {d["alt"]};
@define-color thumbnail_fg_color {d["foreground"]};
@define-color shade_color {d["shadow"]};
@define-color scrollbar_outline_color {d["background"]};
@define-color theme_bg_color {d["window"]};
@define-color theme_fg_color {d["foreground"]};
@define-color theme_base_color {d["base"]};
@define-color theme_text_color {d["foreground"]};
@define-color theme_selected_bg_color {d["selected"]};
@define-color theme_selected_fg_color {d["foreground"]};
@define-color theme_unfocused_bg_color {d["background"]};
@define-color theme_unfocused_fg_color {d["muted"]};
@define-color borders {d["border"]};

window, .background {{
    background-color: {d["window"]};
    color: {d["foreground"]};
}}

/* The popover surface is square; its rounded card lives in > contents.
   Painting this node makes an opaque square show around the menu. */
popover.background {{
    background-color: transparent;
}}

button {{
    min-height: 24px;
    padding: 4px 10px;
    border-radius: 6px;
    background-color: mix({d["window"]}, {d["foreground"]}, 0.16);
    color: {d["foreground"]};
    box-shadow: inset 0 0 0 1px mix({d["foreground"]}, {d["window"]}, 0.78);
}}
button:hover {{
    background-color: mix({d["window"]}, {d["foreground"]}, 0.30);
    color: {d["foreground"]};
}}
button:active, button:checked, button:checked:hover, button:active:hover {{
    background-color: mix({d["background"]}, {d["accent"]}, 0.38);
    color: {d["foreground"]};
    box-shadow: inset 0 2px 5px alpha({d["background"]}, 0.55),
                inset 0 0 0 2px {d["accent"]};
}}
button:disabled {{
    color: alpha({d["foreground"]}, 0.45);
}}
button.suggested-action {{
    background-color: mix({d["background"]}, {d["selected"]}, 0.55);
    color: {d["foreground"]};
}}
button.suggested-action:hover {{
    background-color: mix({d["background"]}, {d["accent"]}, 0.50);
    color: {d["foreground"]};
}}
button.suggested-action:active, button.suggested-action:checked {{
    background-color: mix({d["background"]}, {d["accent"]}, 0.38);
    color: {d["foreground"]};
    box-shadow: inset 0 2px 5px alpha({d["background"]}, 0.55),
                inset 0 0 0 2px {d["accent"]};
}}
button.destructive-action {{
    background-color: {d["error"]};
    color: {d["foreground"]};
}}
button.flat, button.image-button {{
    background-color: transparent;
    box-shadow: none;
}}
button.flat:hover, button.image-button:hover {{
    background-color: alpha({d["foreground"]}, 0.12);
}}
button.flat:active, button.flat:checked,
button.image-button:active, button.image-button:checked {{
    background-color: mix({d["background"]}, {d["accent"]}, 0.38);
    color: {d["foreground"]};
    box-shadow: inset 0 2px 5px alpha({d["background"]}, 0.55),
                inset 0 0 0 2px {d["accent"]};
}}
'''



def generate_flatcolor(d: dict[str, str]) -> None:
    mapping = {f"color{i}": d[f"color{i}"] for i in range(16)}
    mapping["active"] = d["selected"]

    gtk2_base = (FLATCOLOR / "gtk-2.0/gtkrc.base").read_text()
    gtk2 = gtk2_base.format(**mapping)
    gtk2 = gtk2.replace(
        "bg[ACTIVE] = shade (1.00, @selected_bg_color)",
        "bg[ACTIVE] = mix (0.38, @color5, @bg_color)",
        1,
    )
    gtk2 = gtk2.replace(
        "bg[PRELIGHT] = shade (0.80, @selected_bg_color)",
        "bg[PRELIGHT] = mix (0.35, @color5, @bg_color)",
        1,
    )
    write(FLATCOLOR / "gtk-2.0/gtkrc", gtk2)

    gtk320_base = (FLATCOLOR / "gtk-3.20/gtk.css.base").read_text()
    gtk320 = gtk320_base.format(**mapping)
    gtk320 = gtk320.replace(
        "@define-color button_normal_color shade(@theme_bg_color, 1.20);",
        "@define-color button_normal_color mix(@theme_bg_color, @theme_fg_color, 0.16);",
    )
    gtk320 += gtk3_widget_fixes()
    write(FLATCOLOR / "gtk-3.20/gtk.css", gtk320)
    write(FLATCOLOR / "gtk-3.20/gtk-dark.css", gtk320)

    gtk3 = f'''@import url("file://{WAL / "colors-waybar.css"}");
@define-color selected_bg_color @color4;
@define-color bg_color mix(@color0, @color15, 0.10);
@define-color tooltip_bg_color mix(@color0, @color15, 0.16);
@define-color base_color mix(@color0, @color15, 0.04);
@define-color fg_color @color15;
@define-color text_color @color15;
@define-color text_color_disabled mix(@text_color, @base_color, 0.4);
@define-color selected_fg_color @color15;
@define-color tooltip_fg_color @color15;

@define-color theme_bg_color @bg_color;
@define-color theme_fg_color @fg_color;
@define-color theme_base_color @base_color;
@define-color theme_text_color @text_color;
@define-color theme_selected_bg_color @selected_bg_color;
@define-color theme_selected_fg_color @selected_fg_color;
@define-color theme_tooltip_bg_color @tooltip_bg_color;
@define-color theme_tooltip_fg_color @tooltip_fg_color;

@define-color shadow alpha(@theme_fg_color, 0.1);
@define-color info_fg_color @text_color;
@define-color info_bg_color @bg_color;
@define-color warning_fg_color @text_color;
@define-color warning_bg_color {d["warning"]};
@define-color question_fg_color @text_color;
@define-color question_bg_color @theme_selected_bg_color;
@define-color error_fg_color @text_color;
@define-color error_bg_color {d["error"]};
@define-color link_color mix(@theme_selected_bg_color, black, 0.15);
@define-color success_color {d["color2"]};
@define-color warning_color {d["warning"]};
@define-color error_color {d["error"]};

@define-color border_color shade(@theme_selected_bg_color, 0.2);
@define-color button_normal_color mix(@theme_bg_color, @theme_fg_color, 0.16);
@define-color button_info_color @theme_selected_bg_color;
@define-color button_default_active_color @theme_selected_bg_color;
@define-color entry_border_color shade(@theme_base_color, 0.9);
@define-color frame_border_bottom_color shade(@bg_color, 0.8);
@define-color sel_color shade(@theme_selected_bg_color, 0.857);
@define-color switch_bg_color shade(@bg_color, 0.8);
@define-color panel_bg_color @bg_color;
@define-color panel_fg_color @fg_color;
@define-color borders shade(@theme_selected_bg_color, 0.857);
@define-color scrollbar_trough shade(@theme_base_color, 0.9);
@define-color scrollbar_slider_prelight mix(@scrollbar_trough, @theme_fg_color, 0.5);

@define-color osd_separator {d["border"]};
@define-color osd_fg {d["foreground"]};
@define-color osd_bg {d["window"]};

@define-color wm_bg @theme_bg_color;
@define-color wm_title_focused @theme_fg_color;
@define-color wm_title_unfocused @theme_text_color;
@define-color wm_border_focused @border_color;
@define-color wm_border_unfocused @border_color;

@import url("gtk-widgets.css");
@import url("gtk-widgets-assets.css");
@import url("unity.css");
@import url("widgets/button.css");
@import url("widgets/cell-row.css");
@import url("widgets/check-radio.css");
@import url("widgets/column-header.css");
@import url("widgets/calendar.css");
@import url("widgets/entry.css");
@import url("widgets/infobar.css");
@import url("widgets/menu.css");
@import url("widgets/notebook.css");
@import url("widgets/progress-scale.css");
@import url("widgets/scrollbar.css");
@import url("widgets/separator.css");
@import url("widgets/sidebar.css");
@import url("widgets/spinbutton.css");
@import url("widgets/spinner.css");
@import url("widgets/switch.css");
@import url("widgets/color-chooser.css");
@import url("widgets/toolbar.css");
@import url("widgets/header-bar.css");
@import url("widgets/osd.css");
@import url("widgets/csd.css");
@import url("widgets/combobox.css");
@import url("widgets/selection-mode.css");
''' + gtk3_widget_fixes()
    write(FLATCOLOR / "gtk-3.0/gtk.css", gtk3)
    write(FLATCOLOR / "gtk-3.0/gtk-dark.css", gtk3)

    adwaita = gtk4_adwaita_overlay(d)
    gtk4_dir = FLATCOLOR / "gtk-4.0"
    gtk4_dir.mkdir(exist_ok=True)
    write(gtk4_dir / "gtk.css", adwaita)
    write(gtk4_dir / "gtk-dark.css", adwaita)

    index = """[Desktop Entry]
Type=X-GNOME-Metatheme
Name=FlatColor
Comment=pywal-driven dark moss GTK theme
Encoding=UTF-8

[X-GNOME-Metatheme]
GtkTheme=FlatColor
MetacityTheme=FlatColor
ButtonLayout=:minimize,maximize,close
IconTheme=Papirus-Dark
"""
    write(FLATCOLOR / "index.theme", index)


def generate_gtk_overlays(d: dict[str, str]) -> None:
    r, g, b = hex_to_rgb(d["background"])
    colors = f'''@define-color theme_bg_color {d["window"]};
@define-color theme_fg_color {d["foreground"]};
@define-color theme_base_color {d["base"]};
@define-color theme_text_color {d["foreground"]};
@define-color theme_selected_bg_color {d["selected"]};
@define-color theme_selected_fg_color {d["highlight_text"]};
@define-color theme_unfocused_bg_color {d["background"]};
@define-color theme_unfocused_fg_color {d["muted"]};
@define-color borders {d["border"]};
@define-color warning_color {d["warning"]};
@define-color error_color {d["error"]};
@define-color success_color {d["color2"]};
'''
    write(HOME / ".config/gtk-3.0/colors.css", colors)
    write(HOME / ".config/gtk-4.0/colors.css", colors)

    gtk4_overlay_path = HOME / ".config/gtk-4.0/gtk.css"
    gtk4_dark_path = HOME / ".config/gtk-4.0/gtk-dark.css"
    if gtk4_overlay_path.is_symlink() or gtk4_overlay_path.exists():
        gtk4_overlay_path.unlink()
    if gtk4_dark_path.is_symlink() or gtk4_dark_path.exists():
        gtk4_dark_path.unlink()
    assets = HOME / ".config/gtk-4.0/assets"
    if assets.is_symlink():
        assets.unlink()
    write(gtk4_overlay_path, gtk4_adwaita_overlay(d))
    write(gtk4_dark_path, gtk4_adwaita_overlay(d))

    gtk3_overlay = f'''@import 'colors.css';

menubar,
.menubar,
menubar > menuitem,
.menubar > menuitem,
menu,
.menu,
menu menuitem,
.menu menuitem {{
    color: {d["foreground"]};
}}
menubar > menuitem:disabled,
.menubar > menuitem:disabled,
menu menuitem:disabled,
.menu menuitem:disabled {{
    color: alpha({d["foreground"]}, 0.45);
}}

/* Rounded popup menus: keep the native popup window transparent so its
   square surface does not show around the rounded menu card. */
window.popup.background {{
    background-color: transparent;
    background-image: none;
}}
menu,
.menu {{
    padding: 6px;
    border-radius: 14px;
    border-style: none;
    background-color: {d["tooltip"]};
    background-image: none;
}}
menu menuitem,
.menu menuitem {{
    border-radius: 8px;
}}

button,
.button {{
    min-height: 24px;
    min-width: 16px;
    padding: 4px 10px;
    border-width: 1px;
    border-style: solid;
    border-color: mix({d["foreground"]}, {d["window"]}, 0.72);
    border-radius: 6px;
    background-color: mix({d["window"]}, {d["foreground"]}, 0.16);
    background-image: none;
    color: {d["foreground"]};
    box-shadow: none;
    text-shadow: none;
}}
button:hover,
.button:hover {{
    background-color: mix({d["window"]}, {d["foreground"]}, 0.30);
    color: {d["foreground"]};
    box-shadow: none;
}}
button:active,
button:checked,
button:active:hover,
button:checked:hover,
.button:active,
.button:checked {{
    background-color: mix({d["background"]}, {d["accent"]}, 0.38);
    border-color: {d["accent"]};
    border-width: 2px;
    color: {d["foreground"]};
    box-shadow: inset 0 2px 5px alpha({d["background"]}, 0.55);
}}
button:disabled,
.button:insensitive,
.button:disabled {{
    color: alpha({d["foreground"]}, 0.45);
}}
button.flat,
button.image-button,
headerbar button,
.titlebar button,
toolbar button {{
    background-color: transparent;
    border-color: transparent;
    box-shadow: none;
}}
button.flat:hover,
button.image-button:hover,
headerbar button:hover,
.titlebar button:hover,
toolbar button:hover {{
    background-color: alpha({d["foreground"]}, 0.12);
    color: {d["foreground"]};
}}
button.flat:active,
button.flat:checked,
button.image-button:active,
button.image-button:checked,
headerbar button:active,
headerbar button:checked,
.titlebar button:active,
.titlebar button:checked,
toolbar button:active,
toolbar button:checked {{
    background-color: mix({d["background"]}, {d["accent"]}, 0.38);
    border-color: {d["accent"]};
    color: {d["foreground"]};
    box-shadow: inset 0 2px 5px alpha({d["background"]}, 0.55);
}}
'''
    write(HOME / ".config/gtk-3.0/gtk.css", gtk3_overlay)


def generate_kvantum(d: dict[str, str]) -> None:
    if not (KV_SRC / "Dracula.kvconfig").is_file() or not (KV_SRC / "Dracula.svg").is_file():
        print("skip kvantum: Dracula source missing", file=sys.stderr)
        return

    KV_DST.mkdir(parents=True, exist_ok=True)
    kv = (KV_SRC / "Dracula.kvconfig").read_text()
    kv = kv.replace("author=Eliver Lara", "author=camellia (Dracula structure, pywal moss palette)")
    kv = kv.replace(
        "comment=A dark theme created using the awesome Dracula color palette.",
        "comment=Moss/pywal dark green to match Kitty, VSCode and Firefox Moss.",
    )
    kv = kv.replace("respect_DE=true", "respect_DE=false")

    general = f"""[GeneralColors]
window.color={d["window"]}
base.color={d["base"]}
alt.base.color={d["alt"]}78
button.color={d["button"]}
light.color={mix(d["window"], d["foreground"], 0.28)}
mid.light.color={mix(d["window"], d["foreground"], 0.18)}
dark.color={d["background"]}
mid.color={d["border"]}
highlight.color={d["highlight"]}
inactive.highlight.color={mix(d["highlight"], d["background"], 0.35)}
text.color={d["foreground"]}
window.text.color={d["foreground"]}
button.text.color={d["foreground"]}
disabled.text.color={d["muted"]}78
tooltip.text.color={d["foreground"]}
highlight.text.color={d["highlight_text"]}
link.color={d["link"]}
link.visited.color={d["color6"]}
progress.indicator.text.color={d["highlight_text"]}
"""
    kv = re.sub(r"\[GeneralColors\]\n(?:.*\n)*?(?=\n\[)", general + "\n", kv, count=1)

    replacements = {
        "#f8f8f2": d["foreground"],
        "#c8c8ca": d["color6"],
        "#d2d2d4": mix(d["foreground"], d["muted"], 0.25),
        "#dadadc": d["foreground"],
        "#7c60a3": d["highlight"],
        "#654ea3": mix(d["highlight"], d["background"], 0.35),
        "#1e1f29": d["window"],
        "#282a36": d["base"],
        "#1e1e20": d["button"],
        "#0C0E15": d["background"],
    }
    for old, new in replacements.items():
        kv = re.sub(old, new, kv, flags=re.IGNORECASE)
    write(KV_DST / "Moss.kvconfig", kv)

    svg = (KV_SRC / "Dracula.svg").read_text()
    # Only remap Dracula signature colors. Recoloring white/gray structure
    # flattens the sprite and Kvantum looks like it has no theme.
    svg_map = {
        "1e1f29": d["window"],
        "1e1e20": d["button"],
        "16171d": mix(d["background"], "#000000", 0.15),
        "10121c": mix(d["background"], "#000000", 0.25),
        "0c0e14": mix(d["background"], "#000000", 0.30),
        "0c0e15": d["background"],
        "131621": mix(d["background"], "#000000", 0.10),
        "1d1f28": d["window"],
        "001419": d["background"],
        "252a3f": d["alt"],
        "272834": d["alt"],
        "282a36": d["base"],
        "bd93f9": d["accent"],
        "7c60a3": d["highlight"],
        "654ea3": mix(d["highlight"], d["background"], 0.35),
        "8be9fd": d["color6"],
        "ff79c6": d["color3"],
        "17b58e": d["color2"],
        "50fa7b": d["color2"],
        "ffb86c": d["warning"],
        "f1fa8c": d["accent"],
        "6272a4": d["muted"],
        "ff00cc": d["accent"],
        "ff00ff": d["accent"],
        "e323f0": d["accent"],
        "fc01cb": d["accent"],
        "fc0181": d["color1"],
        "333399": d["color1"],
        "f8f8f2": d["foreground"],
    }

    def svg_repl(match: re.Match[str]) -> str:
        key = match.group(1).lower()
        if key in svg_map:
            return "#" + svg_map[key].lstrip("#")
        return match.group(0)

    svg = re.sub(r"#([0-9A-Fa-f]{6})", svg_repl, svg)
    write(KV_DST / "Moss.svg", svg)


def generate_qt_colors(d: dict[str, str]) -> None:
    # QPalette roles: WindowText, Button, Light, Midlight, Dark, Mid, Text,
    # BrightText, ButtonText, Base, Window, Shadow, Highlight, HighlightedText,
    # Link, LinkVisited, AlternateBase, NoRole, ToolTipBase, ToolTipText, PlaceholderText
    active = ",".join(
        [
            argb(d["foreground"]),
            argb(d["button"]),
            argb(mix(d["window"], d["foreground"], 0.35)),
            argb(mix(d["window"], d["foreground"], 0.22)),
            argb(d["background"]),
            argb(d["border"]),
            argb(d["foreground"]),
            argb(d["foreground"]),
            argb(d["foreground"]),
            argb(d["base"]),
            argb(d["window"]),
            argb(d["shadow"]),
            argb(d["highlight"]),
            argb(d["highlight_text"]),
            argb(d["link"]),
            argb(d["color6"]),
            argb(d["alt"]),
            argb(d["window"]),
            argb(d["tooltip"]),
            argb(d["foreground"]),
            argb(d["muted"], 128),
        ]
    )
    disabled = ",".join(
        [
            argb(d["muted"]),
            argb(d["button"]),
            argb(mix(d["window"], d["foreground"], 0.35)),
            argb(mix(d["window"], d["foreground"], 0.22)),
            argb(d["background"]),
            argb(d["border"]),
            argb(d["muted"]),
            argb(d["foreground"]),
            argb(d["muted"]),
            argb(d["base"]),
            argb(d["window"]),
            argb(d["shadow"]),
            argb(mix(d["highlight"], d["background"], 0.4)),
            argb(d["muted"]),
            argb(d["link"]),
            argb(d["color6"]),
            argb(d["alt"]),
            argb(d["window"]),
            argb(d["tooltip"]),
            argb(d["foreground"]),
            argb(d["muted"], 128),
        ]
    )
    conf = f"""[ColorScheme]
active_colors={active}
disabled_colors={disabled}
inactive_colors={active}
"""
    write(HOME / ".config/qt5ct/colors/Moss.conf", conf)
    write(HOME / ".config/qt6ct/colors/Moss.conf", conf)

    kde = f"""[ColorEffects:Disabled]
Color={rgb_csv(d["muted"])}
ColorAmount=0
ColorEffect=0
ContrastAmount=0.65
ContrastEffect=1
IntensityAmount=0.1
IntensityEffect=0

[ColorEffects:Inactive]
ChangeSelectionColor=true
Color={rgb_csv(d["muted"])}
ColorAmount=0.025
ColorEffect=2
ContrastAmount=0.1
ContrastEffect=2
Enable=true
IntensityAmount=0
IntensityEffect=0

[Colors:Button]
BackgroundAlternate={rgb_csv(d["alt"])}
BackgroundNormal={rgb_csv(d["button"])}
DecorationFocus={rgb_csv(d["accent"])}
DecorationHover={rgb_csv(d["selected"])}
ForegroundActive={rgb_csv(d["accent"])}
ForegroundInactive={rgb_csv(d["muted"])}
ForegroundLink={rgb_csv(d["link"])}
ForegroundNegative={rgb_csv(d["error"])}
ForegroundNeutral={rgb_csv(d["warning"])}
ForegroundNormal={rgb_csv(d["foreground"])}
ForegroundPositive={rgb_csv(d["color2"])}
ForegroundVisited={rgb_csv(d["color6"])}

[Colors:Selection]
BackgroundAlternate={rgb_csv(mix(d["highlight"], d["background"], 0.15))}
BackgroundNormal={rgb_csv(d["highlight"])}
DecorationFocus={rgb_csv(d["accent"])}
DecorationHover={rgb_csv(d["selected"])}
ForegroundActive={rgb_csv(d["accent"])}
ForegroundInactive={rgb_csv(d["muted"])}
ForegroundLink={rgb_csv(d["link"])}
ForegroundNegative={rgb_csv(d["error"])}
ForegroundNeutral={rgb_csv(d["warning"])}
ForegroundNormal={rgb_csv(d["highlight_text"])}
ForegroundPositive={rgb_csv(d["color2"])}
ForegroundVisited={rgb_csv(d["color6"])}

[Colors:Tooltip]
BackgroundAlternate={rgb_csv(d["tooltip"])}
BackgroundNormal={rgb_csv(d["tooltip"])}
DecorationFocus={rgb_csv(d["accent"])}
DecorationHover={rgb_csv(d["selected"])}
ForegroundActive={rgb_csv(d["accent"])}
ForegroundInactive={rgb_csv(d["muted"])}
ForegroundLink={rgb_csv(d["link"])}
ForegroundNegative={rgb_csv(d["error"])}
ForegroundNeutral={rgb_csv(d["warning"])}
ForegroundNormal={rgb_csv(d["foreground"])}
ForegroundPositive={rgb_csv(d["color2"])}
ForegroundVisited={rgb_csv(d["color6"])}

[Colors:View]
BackgroundAlternate={rgb_csv(d["alt"])}
BackgroundNormal={rgb_csv(d["base"])}
DecorationFocus={rgb_csv(d["accent"])}
DecorationHover={rgb_csv(d["selected"])}
ForegroundActive={rgb_csv(d["accent"])}
ForegroundInactive={rgb_csv(d["muted"])}
ForegroundLink={rgb_csv(d["link"])}
ForegroundNegative={rgb_csv(d["error"])}
ForegroundNeutral={rgb_csv(d["warning"])}
ForegroundNormal={rgb_csv(d["foreground"])}
ForegroundPositive={rgb_csv(d["color2"])}
ForegroundVisited={rgb_csv(d["color6"])}

[Colors:Window]
BackgroundAlternate={rgb_csv(d["alt"])}
BackgroundNormal={rgb_csv(d["window"])}
DecorationFocus={rgb_csv(d["accent"])}
DecorationHover={rgb_csv(d["selected"])}
ForegroundActive={rgb_csv(d["accent"])}
ForegroundInactive={rgb_csv(d["muted"])}
ForegroundLink={rgb_csv(d["link"])}
ForegroundNegative={rgb_csv(d["error"])}
ForegroundNeutral={rgb_csv(d["warning"])}
ForegroundNormal={rgb_csv(d["foreground"])}
ForegroundPositive={rgb_csv(d["color2"])}
ForegroundVisited={rgb_csv(d["color6"])}

[Colors:Header]
BackgroundAlternate={rgb_csv(d["window"])}
BackgroundNormal={rgb_csv(d["window"])}
DecorationFocus={rgb_csv(d["accent"])}
DecorationHover={rgb_csv(d["selected"])}
ForegroundActive={rgb_csv(d["accent"])}
ForegroundInactive={rgb_csv(d["muted"])}
ForegroundLink={rgb_csv(d["link"])}
ForegroundNegative={rgb_csv(d["error"])}
ForegroundNeutral={rgb_csv(d["warning"])}
ForegroundNormal={rgb_csv(d["foreground"])}
ForegroundPositive={rgb_csv(d["color2"])}
ForegroundVisited={rgb_csv(d["color6"])}

[Colors:Complementary]
BackgroundAlternate={rgb_csv(d["background"])}
BackgroundNormal={rgb_csv(d["background"])}
DecorationFocus={rgb_csv(d["accent"])}
DecorationHover={rgb_csv(d["selected"])}
ForegroundActive={rgb_csv(d["accent"])}
ForegroundInactive={rgb_csv(d["muted"])}
ForegroundLink={rgb_csv(d["link"])}
ForegroundNegative={rgb_csv(d["error"])}
ForegroundNeutral={rgb_csv(d["warning"])}
ForegroundNormal={rgb_csv(d["foreground"])}
ForegroundPositive={rgb_csv(d["color2"])}
ForegroundVisited={rgb_csv(d["color6"])}

[General]
ColorScheme=Moss
Name=Moss
shadeSortColumn=true

[KDE]
contrast=0

[WM]
activeBackground={rgb_csv(d["window"])}
activeBlend={rgb_csv(d["window"])}
activeForeground={rgb_csv(d["foreground"])}
inactiveBackground={rgb_csv(d["background"])}
inactiveBlend={rgb_csv(d["background"])}
inactiveForeground={rgb_csv(d["muted"])}
"""
    write(HOME / ".local/share/color-schemes/Moss.colors", kde)


def patch_qtct(d: dict[str, str]) -> None:
    qt5 = HOME / ".config/qt5ct/qt5ct.conf"
    qt6 = HOME / ".config/qt6ct/qt6ct.conf"
    moss5 = str(HOME / ".config/qt5ct/colors/Moss.conf")
    moss6 = str(HOME / ".local/share/color-schemes/Moss.colors")

    def patch(path: Path, scheme: str) -> None:
        if not path.is_file():
            return
        text = path.read_text()
        text = re.sub(r"(?m)^icon_theme=.*$", f"icon_theme={ICON_THEME}", text)
        text = re.sub(r"(?m)^style=.*$", f"style={QT_WIDGET_STYLE}", text)
        if re.search(r"(?m)^custom_palette=", text):
            text = re.sub(r"(?m)^custom_palette=.*$", "custom_palette=false", text)
        else:
            text = text.replace("[Appearance]\n", "[Appearance]\ncustom_palette=false\n", 1)
        if re.search(r"(?m)^color_scheme_path=", text):
            text = re.sub(r"(?m)^color_scheme_path=.*$", f"color_scheme_path={scheme}", text)
        else:
            text = text.replace("[Appearance]\n", f"[Appearance]\ncolor_scheme_path={scheme}\n", 1)
        write(path, text)

    patch(qt5, moss5)
    patch(qt6, moss6)
    apply_kdeglobals(d)


def _kde_color_block(name: str, d: dict[str, str], bg: str, alt: str) -> str:
    return f"""[{name}]
BackgroundAlternate={rgb_csv(alt)}
BackgroundNormal={rgb_csv(bg)}
DecorationFocus={rgb_csv(d["accent"])}
DecorationHover={rgb_csv(d["selected"])}
ForegroundActive={rgb_csv(d["accent"])}
ForegroundInactive={rgb_csv(d["muted"])}
ForegroundLink={rgb_csv(d["link"])}
ForegroundNegative={rgb_csv(d["error"])}
ForegroundNeutral={rgb_csv(d["warning"])}
ForegroundNormal={rgb_csv(d["foreground"])}
ForegroundPositive={rgb_csv(d["color2"])}
ForegroundVisited={rgb_csv(d["color6"])}
"""


def apply_kdeglobals(d: dict[str, str]) -> None:
    """Kirigami/QML apps (Kasts, etc.) read colors from kdeglobals, not Kvantum."""
    kde = HOME / ".config/kdeglobals"
    file_settings = ""
    if kde.is_file():
        text = kde.read_text()
        m = re.search(r"^\[KFileDialog Settings\](?:\n(?!\[).*)*", text, re.M)
        if m:
            file_settings = m.group(0).rstrip() + "\n\n"

    body = (
        "[General]\n"
        "ColorScheme=Moss\n"
        "Name=Moss\n"
        "shadeSortColumn=true\n"
        f"font={FONT_NAME}\n"
        f"menuFont={FONT_NAME}\n"
        f"toolBarFont={FONT_NAME}\n"
        "smallestReadableFont=Maple Mono NF CN 9\n"
        "\n"
        "[KDE]\n"
        f"widgetStyle={KDE_WIDGET_STYLE}\n"
        "\n"
        "[Icons]\n"
        f"Theme={ICON_THEME}\n"
        "\n"
        "[UiSettings]\n"
        "ColorScheme=Moss\n"
        "\n"
        "[KCursor]\n"
        f"cursorTheme={CURSOR_THEME}\n"
        f"cursorSize={CURSOR_SIZE}\n"
        "\n"
        + _kde_color_block("Colors:Window", d, d["window"], d["alt"])
        + "\n"
        + _kde_color_block("Colors:View", d, d["base"], d["alt"])
        + "\n"
        + _kde_color_block("Colors:Button", d, d["button"], d["alt"])
        + "\n"
        + _kde_color_block("Colors:Selection", d, d["highlight"], mix(d["highlight"], d["background"], 0.15))
        + "\n"
        + _kde_color_block("Colors:Tooltip", d, d["tooltip"], d["tooltip"])
        + "\n"
        + _kde_color_block("Colors:Header", d, d["window"], d["window"])
        + "\n"
        + _kde_color_block("Colors:Complementary", d, d["background"], d["background"])
        + "\n"
        "[ColorEffects:Disabled]\n"
        f"Color={rgb_csv(d['muted'])}\n"
        "ColorAmount=0\n"
        "ColorEffect=0\n"
        "ContrastAmount=0.65\n"
        "ContrastEffect=1\n"
        "IntensityAmount=0.1\n"
        "IntensityEffect=0\n"
        "\n"
        "[ColorEffects:Inactive]\n"
        "ChangeSelectionColor=true\n"
        f"Color={rgb_csv(d['muted'])}\n"
        "ColorAmount=0.025\n"
        "ColorEffect=2\n"
        "ContrastAmount=0.1\n"
        "ContrastEffect=2\n"
        "Enable=true\n"
        "IntensityAmount=0\n"
        "IntensityEffect=0\n"
        "\n"
        "[WM]\n"
        f"activeBackground={rgb_csv(d['window'])}\n"
        f"activeBlend={rgb_csv(d['window'])}\n"
        f"activeForeground={rgb_csv(d['foreground'])}\n"
        f"inactiveBackground={rgb_csv(d['background'])}\n"
        f"inactiveBlend={rgb_csv(d['background'])}\n"
        f"inactiveForeground={rgb_csv(d['muted'])}\n"
    )
    write(kde, file_settings + body)


def write_ini_settings(path: Path, values: dict[str, str], extra: str = "") -> None:
    lines = ["[Settings]"]
    lines.extend(f"{k}={v}" for k, v in values.items())
    if extra:
        lines.append(extra.rstrip())
    write(path, "\n".join(lines) + "\n")


def apply_gtk_settings() -> None:
    common = {
        "gtk-theme-name": GTK_THEME,
        "gtk-icon-theme-name": ICON_THEME,
        "gtk-font-name": FONT_NAME,
        "gtk-cursor-theme-name": CURSOR_THEME,
        "gtk-cursor-theme-size": str(CURSOR_SIZE),
        "gtk-application-prefer-dark-theme": "1",
    }
    gtk3 = {
        **common,
        "gtk-toolbar-style": "GTK_TOOLBAR_BOTH",
        "gtk-toolbar-icon-size": "GTK_ICON_SIZE_LARGE_TOOLBAR",
        "gtk-button-images": "1",
        "gtk-menu-images": "1",
        "gtk-enable-event-sounds": "1",
        "gtk-enable-input-feedback-sounds": "0",
        "gtk-xft-antialias": "1",
        "gtk-xft-hinting": "1",
        "gtk-xft-hintstyle": "hintslight",
        "gtk-xft-rgba": "rgb",
        "gtk-decoration-layout": "menu:",
    }
    gtk4 = {
        **common,
        "gtk-theme-name": GTK4_THEME,
    }
    write_ini_settings(HOME / ".config/gtk-3.0/settings.ini", gtk3)
    write_ini_settings(HOME / ".config/gtk-4.0/settings.ini", gtk4)

    gtk2_mine = HOME / ".gtkrc-2.0.mine"
    if not gtk2_mine.exists():
        gtk2_mine.write_text("")
    gtk2 = (
        "# Managed by apply-desktop-theme.py. Extra GTK2 tweaks go in ~/.gtkrc-2.0.mine.\n"
        f'include "{gtk2_mine}"\n'
        f'gtk-theme-name="{GTK_THEME}"\n'
        f'gtk-icon-theme-name="{ICON_THEME}"\n'
        f'gtk-font-name="{FONT_NAME}"\n'
        f'gtk-cursor-theme-name="{CURSOR_THEME}"\n'
        f"gtk-cursor-theme-size={CURSOR_SIZE}\n"
        "gtk-toolbar-style=GTK_TOOLBAR_BOTH\n"
        "gtk-toolbar-icon-size=GTK_ICON_SIZE_LARGE_TOOLBAR\n"
        "gtk-button-images=1\n"
        "gtk-menu-images=1\n"
        "gtk-enable-event-sounds=1\n"
        "gtk-enable-input-feedback-sounds=0\n"
        "gtk-xft-antialias=1\n"
        "gtk-xft-hinting=1\n"
        'gtk-xft-hintstyle="hintslight"\n'
        'gtk-xft-rgba="rgb"\n'
    )
    write(HOME / ".gtkrc-2.0", gtk2)

    xsettings = (
        f'Net/ThemeName "{GTK_THEME}"\n'
        f'Net/IconThemeName "{ICON_THEME}"\n'
        f'Gtk/CursorThemeName "{CURSOR_THEME}"\n'
        f"Gtk/CursorThemeSize {CURSOR_SIZE}\n"
        f'Gtk/FontName "{FONT_NAME}"\n'
        "Net/EnableEventSounds 1\n"
        "EnableInputFeedbackSounds 0\n"
        "Xft/Antialias 1\n"
        "Xft/Hinting 1\n"
        'Xft/HintStyle "hintslight"\n'
        'Xft/RGBA "rgb"\n'
    )
    write(HOME / ".config/xsettingsd/xsettingsd.conf", xsettings)


def apply_cursor() -> None:
    index = (
        "[Icon Theme]\n"
        "Name=Default\n"
        f"Comment={CURSOR_THEME}\n"
        f"Inherits={CURSOR_THEME}\n"
    )
    write(HOME / ".icons/default/index.theme", index)
    write(HOME / ".local/share/icons/default/index.theme", index)


def apply_env_files() -> None:
    env = (
        f"QT_QPA_PLATFORMTHEME=qt5ct\n"
        f"QT_QPA_PLATFORM_THEME=qt5ct\n"
        f"QT_QUICK_CONTROLS_STYLE=org.kde.desktop\n"
        f"QT_ICON_THEME={ICON_THEME}\n"
        f"GTK_ICON_THEME={ICON_THEME}\n"
        f"XCURSOR_THEME={CURSOR_THEME}\n"
        f"XCURSOR_SIZE={CURSOR_SIZE}\n"
        "GTK_APPLICATION_PREFER_DARK_THEME=1\n"
        "ADW_DISABLE_PORTAL=1\n"
    )
    write(HOME / ".config/environment.d/qt-theme.conf", env)
    write(
        HOME / ".config/qtquickcontrols2.conf",
        "[Controls]\nStyle=org.kde.desktop\n",
    )
    write(HOME / ".config/Kvantum/kvantum.kvconfig", "[General]\ntheme=Moss\n")

    nwg = HOME / ".config/nwg-look/config"
    if nwg.is_file():
        try:
            data = json.loads(nwg.read_text())
        except json.JSONDecodeError:
            data = {}
        data["export-gtk4-symlinks"] = False
        write(nwg, json.dumps(data, indent=1) + "\n")


def apply_gsettings() -> None:
    pairs = [
        ("org.gnome.desktop.interface", "gtk-theme", GTK_THEME),
        ("org.gnome.desktop.interface", "icon-theme", ICON_THEME),
        ("org.gnome.desktop.interface", "cursor-theme", CURSOR_THEME),
        ("org.gnome.desktop.interface", "cursor-size", str(CURSOR_SIZE)),
        ("org.gnome.desktop.interface", "font-name", FONT_NAME),
        ("org.gnome.desktop.interface", "color-scheme", "prefer-dark"),
        ("org.gnome.desktop.interface", "accent-color", "green"),
    ]
    for schema, key, value in pairs:
        subprocess.run(
            ["gsettings", "set", schema, key, value],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )


def notify_theme_reload() -> None:
    subprocess.run(
        [
            "dbus-send",
            "--session",
            "--type=signal",
            "/KGlobalSettings",
            "org.kde.KGlobalSettings.notifyChange",
            "int32:0",
            "int32:0",
        ],
        check=False,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def dms_owns_app_themes() -> bool:
    return os.environ.get("DMS_APP_THEMES", "").strip().lower() in {"1", "true", "yes"}


def main() -> None:
    d = derived(load_wal())
    # With DMS_APP_THEMES=1 the shell owns GTK/Qt/Kvantum theming: pywal only
    # feeds the DMS custom theme, so skip the writers that would fight it.
    if not dms_owns_app_themes():
        generate_flatcolor(d)
        generate_gtk_overlays(d)
        generate_kvantum(d)
        generate_qt_colors(d)
        patch_qtct(d)
        apply_gtk_settings()
    apply_cursor()
    apply_env_files()
    if not dms_owns_app_themes():
        apply_gsettings()
    notify_theme_reload()


if __name__ == "__main__":
    main()
