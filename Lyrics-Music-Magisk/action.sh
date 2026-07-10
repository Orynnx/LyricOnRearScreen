#!/system/bin/sh

MODDIR=${0%/*}
. "$MODDIR/common.sh"

if apply_runtime_template; then
    if [ "$APPLY_CHANGED" = "1" ]; then
        restart_subscreen_center
        sleep 8
        release_template_lock
    fi
    echo "Lyrics Music is installed at:"
    echo "$TARGET"
    echo "Subscreen Center reloaded it and the temporary lock was released."
else
    release_template_lock
    echo "Failed to install Lyrics Music runtime template."
    exit 1
fi
