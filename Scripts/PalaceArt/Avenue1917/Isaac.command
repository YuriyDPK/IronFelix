#!/bin/zsh
set -eu
cd "${0:A:h:h:h:h}"
exec python3 -B - <<'PY'
import sys, runpy
sys.path.insert(0,"Scripts/PalaceArt/Districts")
import city_views
city_views.exterior["IsaacSquare"]="-41500 -42050 161 10 66 0"
sys.argv=["visit.py","IsaacSquare"]
runpy.run_path("Scripts/PalaceArt/Districts/visit.py",run_name="__main__")
PY
