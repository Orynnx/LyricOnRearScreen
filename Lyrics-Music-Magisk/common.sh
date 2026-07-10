#!/system/bin/sh

TARGET_DIR="/data/system/theme_magic/users/0/subscreencenter/smart_assistant"
TARGET="$TARGET_DIR/music"
STATE_DIR="/data/adb/lyrics_music_runtime"
BACKUP="$STATE_DIR/music.official"
LOG_FILE="$STATE_DIR/module.log"
PAYLOAD="$MODDIR/payload/music"
APPLY_CHANGED=0

log_message() {
    mkdir -p "$STATE_DIR"
    echo "$(date '+%Y-%m-%d %H:%M:%S') $*" >> "$LOG_FILE"
}

copy_with_target_metadata() {
    source_file="$1"
    destination="$2"
    reference="$3"
    temporary="${destination}.lyrics_music_tmp.$$"

    owner="$(stat -c '%u:%g' "$reference" 2>/dev/null)"
    mode="$(stat -c '%a' "$reference" 2>/dev/null)"
    context="$(ls -Zd "$reference" 2>/dev/null | awk '{print $1}')"

    cp -f "$source_file" "$temporary" || return 1
    [ -n "$owner" ] && chown "$owner" "$temporary"
    [ -n "$mode" ] && chmod "$mode" "$temporary"
    [ -n "$context" ] && chcon "$context" "$temporary" 2>/dev/null
    mv -f "$temporary" "$destination"
}

backup_official_template() {
    [ -f "$TARGET" ] || return 1
    mkdir -p "$STATE_DIR"
    if [ ! -f "$BACKUP" ]; then
        cp -p "$TARGET" "$BACKUP" || return 1
        log_message "backed up official template to $BACKUP"
    fi
}

release_template_lock() {
    chattr -i "$TARGET" 2>/dev/null
}

restart_subscreen_center() {
    am force-stop com.xiaomi.subscreencenter >/dev/null 2>&1
    sleep 2
    am startservice -n com.xiaomi.subscreencenter/.service.SubScreenService >/dev/null 2>&1
    log_message "restarted Subscreen Center to reload the mounted template"
}

apply_runtime_template() {
    APPLY_CHANGED=0
    [ -f "$PAYLOAD" ] || return 1
    [ -f "$TARGET" ] || return 1
    backup_official_template || return 1

    if cmp -s "$PAYLOAD" "$TARGET"; then
        return 0
    fi

    release_template_lock
    copy_with_target_metadata "$PAYLOAD" "$TARGET" "$TARGET" || {
        log_message "failed to replace runtime template"
        return 1
    }

    chattr +i "$TARGET" || {
        log_message "failed to lock runtime template during reload"
        return 1
    }

    APPLY_CHANGED=1
    log_message "installed and temporarily locked custom runtime template at $TARGET"
}
