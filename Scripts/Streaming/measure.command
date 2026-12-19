#!/bin/zsh
# Run a staged Mac Development build. All profiler captures stay local.
set -eu
cd "${0:A:h:h:h}"
stage=${1:-M4Final}
tag=${2:-Trial}
shift $(( $# > 2 ? 2 : $# ))
bin="$PWD/Saved/Streaming/$stage/Mac/IronFelix.app/Contents/MacOS/IronFelix"
if [[ ! -x "$bin" || "$tag" == */* || -e Saved/Streaming/"$tag".out ]]; then
    print -u2 "Нужны каталог сборки и свободное имя отчёта."
    exit 1
fi
"$bin" /Game/Maps/Petrograd/Main/Petrograd_Blockout -CityMeasure \
    -DeviceProfile=IronFelix_M4_Development -windowed -ResX=1280 -ResY=720 \
    -ForceRes -unattended -NoSound -nosplash -nop4 "$@" >"Saved/Streaming/$tag.out" 2>&1
python3 -B Scripts/Streaming/report.py "$tag"
