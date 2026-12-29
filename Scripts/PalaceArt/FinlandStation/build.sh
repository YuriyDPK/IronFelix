#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../../.."
test "$(git branch --show-current)" = feat/finland-station
dir=Scripts/PalaceArt/FinlandStation
out="$PWD/Saved/FinlandStation"
mkdir -p "$out"
df -h .
python="${PYTHON:-python3}"
if [[ "${1:-}" != --reserved-source ]]; then
    if [[ "${1:-}" == source ]]; then
        exec "$python" -B "$dir/produce.py" --source-only
    fi
    exec "$python" -B "$dir/produce.py"
fi
blender="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
mkdir "$out/session.lock" || { echo "FS17 check in progress"; exit 1; }
trap 'rmdir "$out/session.lock"' EXIT
"$python" -B "$dir/tiles.py"
"$blender" -b --factory-startup -t 3 --python-exit-code 1 --python "$dir/build.py" > "$out/blend.log" 2>&1
grep 'FS17 export' "$out/blend.log"
"$python" -B "$dir/preflight.py"
"$python" -B "$dir/motion_check.py"
