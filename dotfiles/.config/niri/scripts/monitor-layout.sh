#!/usr/bin/env bash
# Switch the external monitor between "above" and "to the right of" the laptop.
#
# Kanshi (~/.config/kanshi/config) is the single source of truth for the output
# layout. Rewriting its docked profile and sending SIGHUP keeps the choice
# across dock/undock events; calling `niri msg output` directly would be reset
# by the next Kanshi profile application.
set -euo pipefail

KANSHI_CONFIG="${KANSHI_CONFIG:-$HOME/.config/kanshi/config}"
HDMI_OUTPUT=${HDMI_OUTPUT:-HDMI-A-1}
LAPTOP_OUTPUT=${LAPTOP_OUTPUT:-eDP-1}
HDMI_MODE=${HDMI_MODE:-3840x2160@60.000}
LAPTOP_MODE=${LAPTOP_MODE:-1920x1080@60.008}

# Every layout as (HDMI position, eDP position). The external panel is 2x
# scaled, so its logical width is 1920.
positions_for() {
    case "$1" in
        top)    printf '0,0 0,1080\n' ;;
        bottom) printf '0,1080 0,0\n' ;;
        right)  printf '1920,0 0,0\n' ;;
        left)   printf '0,0 1920,0\n' ;;
        *)      return 1 ;;
    esac
}

current_layout() {
    awk '
        /^[[:space:]]*profile "docked"/ { docked = 1 }
        docked && /"HDMI-A-1"/ {
            if (match($0, /position [0-9]+,[0-9]+/)) hdmi = substr($0, RSTART + 9, RLENGTH - 9)
        }
        docked && /"eDP-1"/ {
            if (match($0, /position [0-9]+,[0-9]+/)) edp = substr($0, RSTART + 9, RLENGTH - 9)
        }
        END { print hdmi "," edp }
    ' "$KANSHI_CONFIG"
}

write_layout() {
    local layout=$1 hdmi_pos laptop_pos block tmp
    if ! read -r hdmi_pos laptop_pos <<<"$(positions_for "$layout")"; then
        printf 'unknown layout: %s\n' "$layout" >&2
        return 2
    fi

    block=$(printf 'profile "docked" {\n    output "%s" enable mode "%s" scale 2 position %s\n    output "%s" enable mode "%s" scale 1 position %s\n}\n' \
        "$HDMI_OUTPUT" "$HDMI_MODE" "$hdmi_pos" \
        "$LAPTOP_OUTPUT" "$LAPTOP_MODE" "$laptop_pos")

    tmp=$(mktemp)
    if grep -q '^[[:space:]]*profile "docked"' "$KANSHI_CONFIG"; then
        # Replace the existing docked profile, keeping every other profile and
        # comment untouched.
        BLOCK="$block" awk '
            /^[[:space:]]*profile "docked"/ { print ENVIRON["BLOCK"]; skip = 1; next }
            skip && /^}/ { skip = 0; next }
            skip { next }
            { print }
        ' "$KANSHI_CONFIG" >"$tmp"
    else
        # Kanshi applies the first matching profile, so the explicit docked
        # profile has to come before the portable "enable everything" fallback.
        { printf '%s\n\n' "$block"; cat "$KANSHI_CONFIG"; } >"$tmp"
    fi
    mv "$tmp" "$KANSHI_CONFIG"

    # Apply immediately and let Kanshi re-read the file so the choice survives
    # the next hotplug event.
    if pgrep -x kanshi >/dev/null; then
        pkill -HUP -x kanshi
    else
        setsid -f kanshi >/dev/null 2>&1
    fi
}

case "${1:-toggle}" in
    top|bottom|left|right)
        write_layout "$1"
        ;;
    toggle)
        # Keep the original habit: switch between "above" and "right".
        if [[ "$(current_layout)" == "0,0,0,1080" ]]; then
            write_layout right
        else
            write_layout top
        fi
        ;;
    *)
        printf 'usage: %s [top|bottom|left|right|toggle]\n' "$0" >&2
        exit 2
        ;;
esac
