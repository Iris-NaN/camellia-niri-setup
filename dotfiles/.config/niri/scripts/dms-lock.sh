#!/usr/bin/env bash
# Lock the session through DMS when it is running, otherwise fall back to
# swaylock. DMS turns the monitors off after locking, matching the old
# lock-screen.sh behaviour.
set -u

if dms ipc call lock status >/dev/null 2>&1; then
    if dms ipc call lock lockAndOutputsOff >/dev/null 2>&1; then
        exit 0
    fi
fi

exec swaylock -f
