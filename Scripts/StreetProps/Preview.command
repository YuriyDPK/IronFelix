#!/bin/zsh
# Preview a single shot, or run the offline capture. No project settings written.
set -eu
cd "${0:A:h:h:h}"
out="$PWD/Saved/StreetProps"
mkdir -p "$out"
# A sparse source checkout can contain local copies of the three startup inputs.
# A normal checkout already has its own character resources and is never remounted.
link=../Saved/StreetProps/Inputs/Characters
if [[ ! -e Content/Characters && ! -L Content/Characters && -d "$out/Inputs/Characters" ]]; then
    ln -s "$link" Content/Characters
    function release_streetprops_inputs() {
        if [[ -L Content/Characters && "$(readlink Content/Characters)" == "$link" ]]; then
            unlink Content/Characters
        fi
    }
    trap release_streetprops_inputs EXIT
fi
editor="${UE_ROOT:-/Users/Shared/Epic Games/UE_5.9}/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor"
case "${1:-Press}" in
    bench|all|shots) python3 Scripts/StreetProps/capture.py "$1" ;;
    import) "$editor" "$PWD/IronFelix.uproject" /Engine/Maps/Entry "-ExecutePythonScript=$PWD/Scripts/StreetProps/install.py" \
      -EnablePlugins=PythonScriptPlugin -RenderOffScreen -unattended -NoSound -nop4 -nosplash -NoLiveCoding \
      -ModelContextProtocolPort=18717 -culture=en -GameUserSettingsIni="$out/User.ini" -abslog="$out/Editor.log" ;;
    Press|Market|Carriage|States|Top)
        shot=${1:-Press}
        actor=$(python3 -c 'import json,sys; print(json.load(open("Docs/StreetProps/manifest.json"))["checks"]["cameras"][sys.argv[1]]["object"])' "$shot")
        "$editor" "$PWD/IronFelix.uproject" '/Game/Environment/StreetProps/Demo/L_SP17_Collection?game=/Script/Engine.GameModeBase' \
          -game -windowed -ResX=1600 -ResY=900 -DeviceProfile=IronFelix_M4_Development -GameUserSettingsIni="$out/GameUserSettings.ini" \
          -nosplash -nop4 -ModelContextProtocolPort=18717 "-ExecCmds=set DefaultPawn bHidden true,defer defer ViewActor $actor" ;;
    *) print -u2 'Press | Market | Carriage | States | Top | import | shots | bench | all'; exit 2 ;;
esac
