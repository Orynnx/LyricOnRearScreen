#!/system/bin/sh

MODDIR=${0%/*}
. "$MODDIR/common.sh"

until [ "$(getprop sys.boot_completed)" = "1" ]; do
    sleep 5
done

until [ -f "$TARGET" ]; do
    sleep 5
done

if apply_runtime_template && [ "$APPLY_CHANGED" = "1" ]; then
    restart_subscreen_center
    sleep 8
    release_template_lock
    log_message "released temporary immutable flag after reload"
fi

log_message "runtime template monitor started"

# Subscreen Center may unpack its official template again after a later restart.
# Only repeat the protected reload sequence when the target hash changes.
while [ -d "$MODDIR" ] && [ ! -f "$MODDIR/disable" ] && [ ! -f "$MODDIR/remove" ]; do
    if ! cmp -s "$PAYLOAD" "$TARGET"; then
        if apply_runtime_template && [ "$APPLY_CHANGED" = "1" ]; then
            restart_subscreen_center
            sleep 8
            release_template_lock
            log_message "released temporary immutable flag after monitored reload"
        else
            release_template_lock
        fi
    fi
    sleep 60
done

release_template_lock
log_message "runtime template monitor stopped"
