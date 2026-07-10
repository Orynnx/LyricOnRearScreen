#!/system/bin/sh

SKIPUNZIP=0

ui_print "- Installing Lyrics Music runtime template"
ui_print "- Target: /data/system/theme_magic/users/0/subscreencenter/smart_assistant/music"
ui_print "- The official template will be backed up before the first replacement"

set_perm_recursive "$MODPATH" 0 0 0755 0644
set_perm "$MODPATH/service.sh" 0 0 0755
set_perm "$MODPATH/action.sh" 0 0 0755
set_perm "$MODPATH/uninstall.sh" 0 0 0755
set_perm "$MODPATH/common.sh" 0 0 0755
