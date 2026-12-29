#!/bin/zsh
# Open the current project in game mode. Start on Nevsky looking towards the colonnade.
set -eu
cd "${0:A:h:h:h:h}"
if [[ -f Saved/Architecture/Integration.lock ]] || pgrep -x UnrealEditor >/dev/null || pgrep -x UnrealEditor-Cmd >/dev/null; then
    echo "Unreal уже запущен или идёт обновление города. Второй сеанс не открыт."
    exit 1
fi
editor="${UE_ROOT:-/Users/Shared/Epic Games/UE_5.9}/Engine/Binaries/Mac/UnrealEditor.app"
review="$PWD/Saved/Trio/Review"
mkdir -p "$review"
if [[ ! -e "$review/GameUserSettings.ini" && -f Saved/Trio/After02/GameUserSettings.ini ]]; then
    cp -n Saved/Trio/After02/GameUserSettings.ini "$review/GameUserSettings.ini"
fi
pose='BugItGo -14322 54638 175 11 -162 0,Walk'
streaming=$(<Scripts/Petrograd/M4Streaming.args)
exec /usr/bin/open -n -a "$editor" --args "$PWD/IronFelix.uproject" \
    /Game/Maps/Petrograd/Main/Petrograd_Blockout -game -NoLoadingScreen -NoStartupMovies \
    -windowed -ResX=1280 -ResY=720 -nosplash -nop4 -DeviceProfile=IronFelix_M4_Development \
    "$streaming" \
    "-GameUserSettingsIni=$review/GameUserSettings.ini" "-abslog=$review/game.log" \
    "-ExecCmds=r.VolumetricCloud.ViewRaySampleMaxCount 48,r.VolumetricCloud.Shadow.ViewRaySampleMaxCount 6,$pose"
