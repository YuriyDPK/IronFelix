#!/bin/zsh
set -eu
cd "${0:A:h:h:h}"
exec python3 -B Scripts/PalaceArt/Districts/visit.py Title
