#!/bin/zsh
# Open on the sidewalk facing the approach to Palace Square, clear of both lanes.
set -eu
cd "${0:A:h:h:h:h}"
if [[ "${1:-}" == "--wait" ]]; then
    shift
elif [[ -f Saved/Architecture/Integration.lock ]] || pgrep -x UnrealEditor >/dev/null || pgrep -x UnrealEditor-Cmd >/dev/null; then
    echo "Unreal уже запущен или идёт обновление города. Второй сеанс не открыт."
    exit 1
fi
editor="${UE_ROOT:-/Users/Shared/Epic Games/UE_5.9}/Engine/Binaries/Mac/UnrealEditor.app"
review="$PWD/Saved/Gates/Review"
mkdir -p "$review"
if [[ ! -e "$review/GameUserSettings.ini" && -f Saved/Gates/After03/GameUserSettings.ini ]]; then
    cp -n Saved/Gates/After03/GameUserSettings.ini "$review/GameUserSettings.ini"
fi
pose='BugItGo 5150 -22100 150 -3 109 0,Walk'
streaming=$(<Scripts/Petrograd/M4Streaming.args)
# Keep the same shading and distances as the base profile.
visibility="r.Visibility.FrustumCull.UseOctree 1,r.Visibility.FrustumCull.UseSphereTestFirst 1,"
if [[ "${1:-}" == "--stock" ]]; then visibility=""; fi
# Match capture.py --pipeline. Only adjusts synchronous preparation in uncooked -game.
streaming=${streaming/Editor.AsyncStaticMeshPlayInEditorDistance=100/Editor.AsyncStaticMeshPlayInEditorDistance=60}
exec python3 -B - /usr/bin/open -n -a "$editor" --args "$PWD/IronFelix.uproject" \
    /Game/Maps/Petrograd/Main/Petrograd_Blockout -game -NoLoadingScreen -NoStartupMovies \
    -windowed -ResX=1280 -ResY=720 -nosplash -nop4 -DeviceProfile=IronFelix_M4_Development \
    "$streaming" \
    "-GameUserSettingsIni=$review/GameUserSettings.ini" "-abslog=$review/game.log" \
    "-ExecCmds=r.VolumetricCloud.ViewRaySampleMaxCount 48,r.VolumetricCloud.Shadow.ViewRaySampleMaxCount 6,${visibility}$pose" <<'PY'
from pathlib import Path
import subprocess,sys,time
sys.path.insert(0,"Scripts/PalaceArt/City")
from lease import lease
log=Path("Saved/Gates/Review/game.log")
with lease("Gates/play"):
    start=time.time()
    subprocess.run(sys.argv[1:],check=True)
    for _ in range(120):
        if log.exists() and log.stat().st_mtime>=start:
            text=log.read_text(errors="replace")
            if "Fatal error" in text or "LogExit: Exiting." in text:
                raise RuntimeError("Review failed, see "+str(log))
            if "BugItGo to:" in text and "Bringing World" in text:
                print("Petrograd_Blockout",next(l for l in text.splitlines() if "BugItGo to:" in l))
                break
        time.sleep(1)
    else:
        raise TimeoutError("Check game window and "+str(log))
PY
