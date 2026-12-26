#!/bin/zsh
set -eu
cd "${0:A:h:h:h:h}"
# Preserve the old pilot entry points while enforcing the coordinator lock.
case "${1:-}" in
    Install) variant=pilot ;;
    Restore) [[ "${WINTER_RESTORE:-0}" == 1 ]] || exit 2
             variant=restore ;;
    *) echo 'Usage: editor.command Install | WINTER_RESTORE=1 editor.command Restore' >&2
       exit 2 ;;
esac
exec python3 -B Scripts/PalaceArt/WinterPalace/integrate.py "$variant"
