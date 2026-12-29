#!/bin/zsh
# Launch only this game process with the optional M4 profile.
set -eu
project="${0:A:h:h:h}/IronFelix.uproject"
editor="${UE_ROOT:-/Users/Shared/Epic Games/UE_5.9}/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor"
if [[ ! -x "$editor" || ! -f "$project" ]]; then
    print -u2 "Не найден UnrealEditor или IronFelix.uproject. Проверьте путь UE_ROOT и расположение проекта."
    exit 1
fi
# Use the same mesh scheduling as the city benchmark. Only this process is affected.
streaming=$(<"${project:h}/Scripts/Petrograd/M4Streaming.args")
exec "$editor" "$project" -game -windowed -ResX=1280 -ResY=720 -DeviceProfile=IronFelix_M4_Development \
    "$streaming" -nosplash -nop4
