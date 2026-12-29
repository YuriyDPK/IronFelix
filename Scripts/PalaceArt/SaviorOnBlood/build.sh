#!/bin/bash
# Invoke from the sparse SB17 worktree. Does not configure Git, Zen, the engine or the project.
set -euo pipefail
cd "$(dirname "$0")/../../.."
test "$(git branch --show-current)" = feat/savior-on-blood
common=$(git rev-parse --path-format=absolute --git-common-dir)
if [[ -e "$(dirname "$common")/Saved/Architecture/Integration.lock" ]]; then
    echo "Architecture integration in progress"
    exit 1
fi
dir=Scripts/PalaceArt/SaviorOnBlood
out="$PWD/Saved/SaviorOnBlood"
mkdir -p "$out"
df -h .
test -f Binaries/Mac/libUnrealEditor-IronFelix.dylib
test -f Config/DefaultEngine.ini
test -s Content/Environment/PalaceArt/M_PA_Masonry.uasset
engine="${UE_ROOT:-/Users/Shared/Epic Games/UE_5.9}"
editor="$engine/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor"
python="${PYTHON:-python3}"
blender="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
mkdir "$out/session.lock" || { echo "SB17 session already reserved"; exit 1; }
trap 'rmdir "$out/session.lock"' EXIT
"$python" -B "$dir/tiles.py"
"$blender" -b --factory-startup -t 4 --python-exit-code 1 --python "$dir/build.py" > "$out/blend.log" 2>&1
grep 'SB17 export' "$out/blend.log"
"$editor" "$PWD/IronFelix.uproject" /Engine/Maps/Entry "-ExecutePythonScript=$PWD/$dir/install.py" \
    -EnablePlugins=PythonScriptPlugin -RenderOffScreen -unattended -NoSound -nop4 -nosplash \
    -NoLiveCoding -ModelContextProtocolPort=18727 -culture=en "-GameUserSettingsIni=$out/User.ini" \
    "-abslog=$out/editor.log" > "$out/editor.stdout" 2>&1
grep 'SB17 FINISH' "$out/editor.log"
if [[ "${1:-}" = capture ]]; then
    "$python" -B "$dir/capture.py" all --wait-idle 900
    "$python" -B "$dir/measure.py"
    "$python" -B "$dir/sheet.py"
    "$python" -B "$dir/elevation.py"
    "$python" -B "$dir/handoff.py"
    "$python" -B "$dir/integrate.py"
fi
