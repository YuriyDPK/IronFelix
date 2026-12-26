#!/bin/zsh
# BugItGo leaves Ghost enabled. Return to normal collision before the first playable frame.
set -eu
cd "${0:A:h:h:h:h}"
editor="${UE_ROOT:-/Users/Shared/Epic Games/UE_5.9}/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor"
exec "$editor" "$PWD/IronFelix.uproject" /Game/Maps/Petrograd/Main/Petrograd_Blockout -NoLoadingScreen -NoStartupMovies -game -windowed -ResX=1280 -ResY=720 -DeviceProfile=IronFelix_M4_Development -nosplash -nop4 '-ExecCmds=BugItGo 32537 -3463 146 12 -36.08 0,Walk'
