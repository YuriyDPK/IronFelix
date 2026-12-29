#!/bin/zsh
# Restore normal collision after BugItGo, including in the museum review.
set -eu
cd "${0:A:h:h:h:h}"
if [[ -f Saved/Architecture/Integration.lock ]]; then
    echo "Идёт запись архитектуры в Unreal. Дождитесь окончания операции."
    exit 1
fi
editor="${UE_ROOT:-/Users/Shared/Epic Games/UE_5.9}/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor"
launch=("$editor")
review="$PWD/Saved/Architecture/Ensemble/Player"
mkdir -p "$review"
if [[ -f "$PWD/Saved/Architecture/Ensemble/Sky/GameUserSettings.ini" && ! -e "$review/GameUserSettings.ini" ]]; then
    cp -n "$PWD/Saved/Architecture/Ensemble/Sky/GameUserSettings.ini" "$review/GameUserSettings.ini"
fi
start='BugItGo 32537 -3463 146 12 -36.08 0,Walk'
if [[ "${1:-}" == square ]]; then
    launch=(/usr/bin/open -n -a "${editor:h:h:h}" --args)
elif [[ "${1:-}" == museum ]]; then
    start='BugItGo 48876 11390 146 24 -19.64 0,Walk'
    launch=(/usr/bin/open -n -a "${editor:h:h:h}" --args)
fi
if [[ "${IF_STOCK_SKY:-0}" != 1 ]]; then
    start="r.VolumetricCloud.ViewRaySampleMaxCount 48,r.VolumetricCloud.Shadow.ViewRaySampleMaxCount 6,$start"
fi
streaming=$(<Scripts/Petrograd/M4Streaming.args)
exec "${launch[@]}" "$PWD/IronFelix.uproject" /Game/Maps/Petrograd/Main/Petrograd_Blockout \
    -game -NoLoadingScreen -NoStartupMovies -windowed -ResX=1280 -ResY=720 \
    -DeviceProfile=IronFelix_M4_Development "-GameUserSettingsIni=$review/GameUserSettings.ini" -nosplash -nop4 \
    "$streaming" \
    "-abslog=$review/game.log" "-ExecCmds=$start"
