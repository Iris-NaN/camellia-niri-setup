#!/bin/bash

scripts_dir="$HOME/.config/niri/scripts"
current_wallpaper="$HOME/.config/niri/.cache/current_wallpaper.png"
current_mode=""
if [[ -r "$HOME/.config/niri/.cache/.current_mode" ]]; then
    current_mode=$(<"$HOME/.config/niri/.cache/.current_mode")
fi
if [[ -f "$current_wallpaper" ]]; then
    rm -rf "$HOME/.cache/wal/schemes"
    if [[ -f "$HOME/.config/niri/.cache/.current_mode" ]]; then
        if [[ "$current_mode" == "dark" ]]; then
            wal -q -e -i "$current_wallpaper"
        elif [[ "$current_mode" == "light" ]]; then
            wal -q -e -l -i "$current_wallpaper"
        fi
    else
        wal -q -e -i "$current_wallpaper"
    fi
fi

colors_file="$HOME/.cache/wal/colors.json"
colors_shell="$HOME/.cache/wal/colors.sh"

if [[ -r "$colors_shell" ]]; then
    # Keep Pywal as the source of truth; consume its generated shell palette.
    source "$colors_shell"
else
    echo "Pywal colors were not generated: $colors_shell" >&2
    exit 1
fi

# setting kitty colors 
kitty_colors="$HOME/.cache/wal/colors-kitty.conf"
kitty="$HOME/.config/kitty/kitty.conf"

# Define a function to extract a specific color
extract_color() {
  color_keyword="$1"
  grep "^${color_keyword}" $kitty_colors | awk '{print $2}'
}

# Extract background and foreground colors
active_border_color=$(extract_color "foreground")
inactive_border_color=$(extract_color "color5")

# kitty colors
sed -i "s/active_border_color .*$/active_border_color $active_border_color/g" "$kitty"
sed -i "s/inactive_border_color .*$/inactive_border_color $inactive_border_color/g" "$kitty"

ln -sf "$HOME/.cache/wal/colors-kitty.conf" "$HOME/.config/kitty/"

# niri colors.
niriConfig="$HOME/.config/niri/config.kdl"
sed -i "s/active-color .*$/active-color \"$active_border_color\"/g" "$niriConfig"
sed -i "s/inactive-color .*$/inactive-color \"$inactive_border_color\"/g" "$niriConfig"
# Focus ring gradient: keep the two stops in sync with the palette above,
# otherwise the static gradient would override the dynamic colors.
sed -i "s/active-gradient .*$/active-gradient from=\"$active_border_color\" to=\"$inactive_border_color\" angle=45/g" "$niriConfig"

# fuzzel launcher colors, derived from the same Pywal palette so the launcher
# follows wallpaper changes instead of drifting from a hand-written palette.
fuzzel_ini="$HOME/.config/fuzzel/fuzzel.ini"
if [[ -f "$fuzzel_ini" ]]; then
    sed -i \
        -e "s/^background .*/background       = ${background#\#}99/" \
        -e "s/^text .*/text             = ${foreground#\#}ff/" \
        -e "s/^input .*/input            = ${foreground#\#}ff/" \
        -e "s/^prompt .*/prompt           = ${color2#\#}ff/" \
        -e "s/^placeholder .*/placeholder      = ${color8#\#}ff/" \
        -e "s/^match .*/match            = ${color1#\#}ff/" \
        -e "s/^selection .*/selection        = ${background#\#}cc/" \
        -e "s/^selection-text .*/selection-text   = ${foreground#\#}ff/" \
        -e "s/^selection-match .*/selection-match  = ${color1#\#}ff/" \
        -e "s/^border .*/border           = ${color8#\#}aa/" \
        -e "s/^counter .*/counter          = ${color8#\#}ff/" \
        "$fuzzel_ini"
fi

# Apply new colors dynamically
if pidof kitty >/dev/null; then
    kill -SIGUSR1 $(pidof kitty)
fi

# setting rofi theme
ln -sf "$HOME/.cache/wal/colors-rofi-dark.rasi" "$HOME/.config/rofi/themes/rofi-colors.rasi"

# setting waybar colors
ln -sf "$HOME/.cache/wal/colors-waybar.css" "$HOME/.config/waybar/theme.css"

# setting swaync colors
[[ -n "$(command -v swaync)" ]] && ln -sf "$HOME/.cache/wal/colors-swaync.css" "$HOME/.config/swaync/colors.css"

# setting wlogout colors
ln -sf "$HOME/.cache/wal/colors-waybar.css" "$HOME/.config/wlogout/colors.css"

# updated system update gum colors.
sysupd_script="$scripts_dir/pkgupdate.sh"
monitor_setup_script="$scripts_dir/monitor.sh"
settings_script="$scripts_dir/settings.sh"
avatar_script="$scripts_dir/sddm_avatar.sh"

background_color=$background
foreground_color=$foreground

if [[ -f "$sysupd_script" ]]; then
    sed -i "s/--prompt.foreground .*/--prompt.foreground \"$foreground_color\" \\\/g" "$sysupd_script"
    sed -i "s/--selected.background .*/--selected.background \"$foreground_color\" \\\/g" "$sysupd_script"
    sed -i "s/--selected.foreground .*/--selected.foreground \"$background_color\" \\\/g" "$sysupd_script"
    sed -i "s/--spinner.foreground .*/--spinner.foreground \"$foreground_color\" \\\/g" "$sysupd_script"
fi

if [[ -f "$monitor_setup_script" ]]; then
    sed -i "s/--spinner.foreground .*/--spinner.foreground \"$foreground_color\" \\\/g" "$monitor_setup_script"
    sed -i "s/--title.foreground .*/--title.foreground \"$foreground_color\" \\\/g" "$monitor_setup_script"
    sed -i "s/--header.foreground .*/--header.foreground \"$foreground_color\" \\\/g" "$monitor_setup_script"
    sed -i "s/--selected.foreground .*/--selected.foreground \"$foreground_color\" \\\/g" "$monitor_setup_script"
    sed -i "s/--cursor.foreground .*/--cursor.foreground \"$foreground_color\" \\\/g" "$monitor_setup_script"
fi

if [[ -f "$settings_script" ]]; then
    sed -i "s/--header.foreground .*/--header.foreground \"$foreground_color\" \\\/g" "$settings_script"
    sed -i "s/--cursor.foreground .*/--cursor.foreground \"$foreground_color\" \\\/g" "$settings_script"
fi

if [[ -f "$avatar_script" ]]; then
    sed -i "s/--header.foreground .*/--header.foreground \"$foreground_color\" \\\/g" "$avatar_script"
    sed -i "s/--placeholder.foreground .*/--placeholder.foreground \"$foreground_color\" \\\/g" "$avatar_script"
fi

# remove these part if you don't like the colors according to your wallpaper.
if [ -f "$colors_file" ]; then
    background_color=$background
    foreground_color=$foreground

    # Path to VS Code settings.json file
    vscode_settings_file="$HOME/.config/Code/User/settings.json"

    # Check if the VS Code settings file exists
    if [[ -f "$vscode_settings_file" ]]; then
        sed -i "s/\"editor.background\":\ \".*\"/\"editor.background\": \"$background_color\"/" "$vscode_settings_file"
        sed -i "s/\"sideBar.background\":\ \".*\"/\"sideBar.background\": \"$background_color\"/" "$vscode_settings_file"

        # Uncomment and update more settings as neede
        sed -i "s/\"sideBar.border\":\ \".*\"/\"sideBar.border\": \"$background_color\"/" "$vscode_settings_file"
        sed -i "s/\"sideBar.foreground\":\ \".*\"/\"sideBar.foreground\": \"$foreground_color\"/" "$vscode_settings_file"
        sed -i "s/\"editorGroupHeader.tabsBackground\":\ \".*\"/\"editorGroupHeader.tabsBackground\": \"$background_color\"/" "$vscode_settings_file"
        sed -i "s/\"activityBar.background\":\ \".*\"/\"activityBar.background\": \"$background_color\"/" "$vscode_settings_file"
        sed -i "s/\"activityBar.border\":\ \".*\"/\"activityBar.border\": \"$background_color\"/" "$vscode_settings_file"
        sed -i "s/\"activityBar.foreground\":\ \".*\"/\"activityBar.foreground\": \"$foreground_color\"/" "$vscode_settings_file"
        sed -i "s/\"tab.activeBackground\":\ \".*\"/\"tab.activeBackground\": \"$background_color\"/" "$vscode_settings_file"
        sed -i "s/\"tab.activeForeground\":\ \".*\"/\"tab.activeForeground\": \"$foreground_color\"/" "$vscode_settings_file"
        sed -i "s/\"tab.activeBorder\":\ \".*\"/\"tab.activeBorder\": \"$background_color\"/" "$vscode_settings_file"
        sed -i "s/\"tab.border\":\ \".*\"/\"tab.border\": \"$background_color\"/" "$vscode_settings_file"
        sed -i "s/\"tab.inactiveBackground\":\ \".*\"/\"tab.inactiveBackground\": \"$background_color\"/" "$vscode_settings_file"
        sed -i "s/\"tab.inactiveForeground\":\ \".*\"/\"tab.inactiveForeground\": \"$foreground_color\"/" "$vscode_settings_file"
        sed -i "s/\"terminal.foreground\":\ \".*\"/\"terminal.foreground\": \"$foreground_color\"/" "$vscode_settings_file"
        sed -i "s/\"terminal.background\":\ \".*\"/\"terminal.background\": \"$background_color\"/" "$vscode_settings_file"
    fi
else
    echo "Colors file not found!"
    exit 1
fi

# Reload SwayNC after updating its generated color stylesheet.
"$scripts_dir/sync-pywal-targets.sh"
swaync-client --reload-css >/dev/null 2>&1 || true

# ------------------------
