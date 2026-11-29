#!/usr/bin/env bash
# Keep the SilentSDDM login theme in sync with the current Pywal palette and
# wallpaper.
#
# The theme directory has to be writable by the current user. deploy-system-
# config.sh installs the theme with the invoking user's ownership so this can
# run from pywal.sh without sudo.
set -u

theme_dir=${SDDM_THEME_DIR:-/usr/share/sddm/themes/SilentSDDM}
theme_conf="$theme_dir/configs/default-left.conf"
wallpaper=${SDDM_WALLPAPER:-$HOME/.config/niri/.cache/current_wallpaper.png}
colors_json=${WAL_COLORS_JSON:-${XDG_CACHE_HOME:-$HOME/.cache}/wal/colors.json}
quiet=0
[[ ${1:-} == --quiet ]] && quiet=1

say() { (( quiet )) || printf '%s\n' "$*"; }
fail() {
    printf 'sddm_theme: %s\n' "$*" >&2
    exit 1
}

[[ -f $colors_json ]] || fail "missing palette: $colors_json (run pywal first)"
[[ -f $theme_conf ]] || fail "missing theme config: $theme_conf"
[[ -w $theme_conf ]] || fail "theme is not writable by $USER: $theme_dir"
[[ -f $wallpaper ]] || fail "missing wallpaper: $wallpaper"

palette=$(python3 - "$colors_json" <<'PY'
import json
import sys

with open(sys.argv[1], encoding="utf-8") as handle:
    data = json.load(handle)
print(data["special"]["background"])
print(data["special"]["foreground"])
print(data["colors"]["color2"])
print(data["colors"]["color5"])
PY
) || fail "cannot read palette from $colors_json"

read -r background foreground primary active <<<"$(printf '%s' "$palette" | paste -sd' ' -)"
[[ -n ${background:-} && -n ${foreground:-} && -n ${primary:-} && -n ${active:-} ]] ||
    fail "incomplete palette in $colors_json"

extension=${wallpaper##*.}
extension=${extension,,}
case $extension in
    png|jpg|jpeg) ;;
    *) fail "unsupported wallpaper format: $extension" ;;
esac
background_file="pywal.$extension"

install -m 0644 -- "$wallpaper" "$theme_dir/backgrounds/$background_file" ||
    fail "cannot copy wallpaper into $theme_dir/backgrounds"

python3 - "$theme_conf" "$background_file" "$background" "$foreground" "$primary" "$active" <<'PY'
import re
import sys

conf, background_file, background, foreground, primary, active = sys.argv[1:7]
text = open(conf, encoding="utf-8").read()

# Recolour the bundled teal/dark palette first, then set the semantic accents.
text = text.replace("#a1e6d7", foreground).replace("#0C0A0D", background)

def set_value(source, section, key, value):
    pattern = re.compile(r"(?ms)^\[" + re.escape(section) + r"\]\n(.*?)(?=^\[|\Z)")
    match = pattern.search(source)
    if not match:
        return source
    body, count = re.subn(
        r"(?m)^" + re.escape(key) + r" = .*$", f"{key} = {value}", match.group(1)
    )
    if count == 0:
        body = match.group(1).rstrip("\n") + f"\n{key} = {value}\n"
    return source[: match.start(1)] + body + source[match.end(1):]

settings = [
    # Login goes straight to the password field; the greeter's fake lock screen
    # only added an extra "Press any key" before typing.
    ("LockScreen", "display", "false"),
    ("LockScreen", "background", f'"{background_file}"'),
    ("LockScreen", "use-background-color", "false"),
    ("LockScreen", "background-color", f'"{background}"'),
    ("LockScreen", "blur", "0"),
    ("LockScreen", "brightness", "-0.25"),
    ("LoginScreen", "background", f'"{background_file}"'),
    ("LoginScreen", "use-background-color", "false"),
    ("LoginScreen", "background-color", f'"{background}"'),
    ("LoginScreen", "blur", "64"),
    ("LoginScreen", "brightness", "-0.45"),
    ("LoginScreen.LoginArea.PasswordInput", "border-color", f'"{primary}"'),
    ("LoginScreen.LoginArea.LoginButton", "border-color", f'"{primary}"'),
    ("LoginScreen.LoginArea.LoginButton", "active-background-color", f'"{active}"'),
    ("LoginScreen.LoginArea.Avatar", "active-border-color", f'"{active}"'),
]
for section, key, value in settings:
    text = set_value(text, section, key, value)

open(conf, "w", encoding="utf-8").write(text)
PY
[[ $? -eq 0 ]] || fail "cannot patch $theme_conf"

say "SDDM theme synced: background=$background_file, bg=$background, fg=$foreground, primary=$primary, active=$active"
