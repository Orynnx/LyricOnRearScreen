#!/system/bin/sh

MODDIR=${0%/*}
. "$MODDIR/common.sh"

release_template_lock

if [ -f "$BACKUP" ] && [ -f "$TARGET" ]; then
    if copy_with_target_metadata "$BACKUP" "$TARGET" "$TARGET"; then
        log_message "restored official runtime template during uninstall"
    else
        log_message "failed to restore official runtime template during uninstall"
    fi
fi

rm -rf "$STATE_DIR"
am force-stop com.xiaomi.subscreencenter >/dev/null 2>&1
sleep 2
am startservice -n com.xiaomi.subscreencenter/.service.SubScreenService >/dev/null 2>&1
