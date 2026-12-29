#!/bin/zsh
set -eu
cd "${0:A:h:h:h:h}"
export PE_MAIN="${PE_MAIN:-$HOME/Documents/Unreal Projects/IronFelix}"
export PYTHONDONTWRITEBYTECODE=1
if [[ -f "$PE_MAIN/Saved/Architecture/Integration.lock" ]] || pgrep -x UnrealEditor >/dev/null; then
    echo "Unreal уже занят. Закройте свой игровой сеанс или дождитесь завершения импорта."
    exit 1
fi
exec python3 Scripts/PalaceArt/SmolnyDistrict/session.py play "Play_$(date +%Y%m%d_%H%M%S)_$$" "${1:-Exterior}"
