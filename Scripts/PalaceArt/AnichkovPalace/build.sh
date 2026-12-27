#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../../.."
test "$(git branch --show-current)" = feat/anichkov-palace
dir=Scripts/PalaceArt/AnichkovPalace
out="$PWD/Saved/AnichkovPalace"
mkdir -p "$out"
df -h .
python="${PYTHON:-python3}"
blender="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
mkdir "$out/session.lock" || { echo "AP17 check in progress"; exit 1; }
trap 'rmdir "$out/session.lock"' EXIT
"$python" -B "$dir/tiles.py"
"$blender" -b --factory-startup -t 3 --python-exit-code 1 --python "$dir/build.py" > "$out/blend.log" 2>&1
grep 'AP17 export' "$out/blend.log"
"$python" -B "$dir/preflight.py"
"$python" -B "$dir/plan.py"
if [[ "${1:-}" = capture ]]; then
    "$python" -B "$dir/run_editor.py" all --wait-idle 3600
    "$python" -B "$dir/measure.py"
    "$python" -B "$dir/handoff.py"
    "$python" -B "$dir/integrate.py"
elif [[ "${1:-}" != source ]]; then
    "$python" -B "$dir/run_editor.py" --wait-idle 3600
fi
