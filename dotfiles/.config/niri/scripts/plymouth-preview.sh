#!/usr/bin/env bash
# Preview a Plymouth theme from a TTY without rebooting.
#
# Usage: plymouth-preview [theme] [seconds]
# Default: the current theme, 8 seconds.
# Run it from a real TTY (Ctrl+Alt+F2); it needs root and elevates via sudo.
set -euo pipefail

usage() {
    cat <<'USAGE'
Usage: plymouth-preview [theme] [seconds]
       plymouth-preview --list
       plymouth-preview --help

Run from a TTY (Ctrl+Alt+F2), not from a graphical terminal.
The script starts plymouthd on the current TTY, shows the splash, then quits.
USAGE
}

list_themes() {
    find /usr/share/plymouth/themes -mindepth 1 -maxdepth 1 -type d -printf '%f\n' | sort
}

theme=${1:-}
duration=${2:-${PLYMOUTH_PREVIEW_SECONDS:-8}}

case "$theme" in
    -h|--help) usage; exit 0 ;;
    -l|--list) list_themes; exit 0 ;;
esac

if [[ $EUID -ne 0 ]]; then
    script_path=$(readlink -f -- "$0")
    exec sudo -- "$script_path" "$@"
fi

[[ -t 0 && -t 1 ]] || {
    printf 'plymouth-preview: run this from a real TTY (Ctrl+Alt+F2), not a pipe/Graphical terminal.\n' >&2
    exit 1
}

if plymouth --ping >/dev/null 2>&1; then
    printf 'plymouth-preview: an active plymouthd is already running; refusing to interfere.\n' >&2
    exit 1
fi

original_theme=$(plymouth-set-default-theme)
if [[ -z $theme ]]; then
    theme=$original_theme
fi
if [[ ! -d /usr/share/plymouth/themes/$theme ]]; then
    printf 'plymouth-preview: unknown theme "%s". Available:\n' "$theme" >&2
    list_themes >&2
    exit 1
fi
if ! [[ $duration =~ ^[0-9]+$ ]] || (( duration < 1 )); then
    printf 'plymouth-preview: seconds must be a positive integer.\n' >&2
    exit 1
fi

tty_dev=$(tty 2>/dev/null || true)
[[ $tty_dev == /dev/tty* ]] || {
    printf 'plymouth-preview: could not determine the TTY device.\n' >&2
    exit 1
}

log=/tmp/plymouth-preview.log
quit_plymouth() {
    plymouth --quit >/dev/null 2>&1 || true
    sleep 0.2
    plymouth-set-default-theme "$original_theme" >/dev/null 2>&1 || true
    clear 2>/dev/null || true
}
trap quit_plymouth EXIT INT TERM

if [[ $theme != "$original_theme" ]]; then
    plymouth-set-default-theme "$theme"
fi

printf 'Starting Plymouth preview (theme=%s, tty=%s, %ss)...\n' "$theme" "$tty_dev" "$duration"
plymouthd --mode=boot --graphical-boot \
    --kernel-command-line='quiet splash' \
    --tty="$tty_dev" --no-boot-log \
    --debug --debug-file="$log"

for _ in $(seq 1 20); do
    plymouth --ping >/dev/null 2>&1 && break
    sleep 0.1
done
if ! plymouth --ping >/dev/null 2>&1; then
    printf 'plymouth-preview: plymouthd failed to start. Log tail:\n' >&2
    tail -20 "$log" >&2 || true
    exit 1
fi

plymouth --show-splash >/dev/null 2>&1 || {
    printf 'plymouth-preview: could not show splash. Log tail:\n' >&2
    tail -20 "$log" >&2 || true
    exit 1
}

# Plymouth owns the console while the splash is visible; sleep rather than
# reading input. Set PLYMOUTH_PREVIEW_HOLD=1 to require a keypress instead.
if [[ ${PLYMOUTH_PREVIEW_HOLD:-0} == 1 ]]; then
    printf '\nPress any key to stop the preview...\n' >/dev/tty
    read -r -n 1 -s || true
else
    sleep "$duration"
fi

quit_plymouth
trap - EXIT INT TERM
printf 'Plymouth preview finished (restored theme: %s).\n' "$original_theme"
