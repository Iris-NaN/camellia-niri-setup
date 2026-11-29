#!/usr/bin/env bash
# Repatch the DMS-owned adw-gtk3 copies when the GTK colour files change, so
# GTK3 apps follow DMS theme changes like Qt and kitty already do.
set -euo pipefail

runtime=$(ls -d "/run/user/$(id -u)"/dms-shell/*/ 2>/dev/null | head -1)
[[ -n $runtime && -x $runtime/scripts/gtk.sh ]] || exit 0

scheme=$(gsettings get org.gnome.desktop.interface color-scheme 2>/dev/null || true)
is_light=false
case $scheme in
    *default*|*prefer-light*) is_light=true ;;
esac

bash "$runtime/scripts/gtk.sh" "$HOME/.config" patch "$is_light" >/dev/null 2>&1 || true
