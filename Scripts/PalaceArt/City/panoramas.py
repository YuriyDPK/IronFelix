"""Game camera panoramas and scene counters. Not used for frame-rate comparisons."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from profile import b, folder

views = {
    "North": "76542 -34526 6300 -23 145",
    "Senate": "-8222 -61324 2550 -13 -121",
    "Palace": "18046 -10490 10500 -19 -44",
    "Neva": "54744 -46730 1620 -9 94",
    "Spit": "53192 -44236 4120 -11 -41",
    "City": "-9780 -98002 16300 -16 29",
}
cmds = ["32:ShowFlag.SkeletalMeshes 0"]
shots = []
f = 138
for name, pose in views.items():
    cmds.extend([f"{f}:BugItGo {pose} 0", f"{f + 234}:shot"])
    shots.append(name)
    f += 254
cmds.extend(
    [
        f"{f}:ShowFlag.SkeletalMeshes 1",
        f"{f + 3}:DisableAllScreenMessages",
        f"{f + 4}:stat display -font=tiny",
        f"{f + 7}:stat hier -group=SceneRendering -maxdepth=0 -sortby=name",
    ]
)
f += 15
for key in ("Winter", "Isaac", "Senate", "Bridge", "Spit"):
    cmds.extend([f"{f}:BugItGo {b.views[key]}", f"{f + 260}:shot showui"])
    shots.append("Draw_" + key)
    f += 276
cmds.extend(
    [
        f"{f}:stat none",
        f"{f + 8}:stat scenerendering",
        f"{f + 103}:shot showui",
        f"{f + 115}:stat none",
        f"{f + 122}:stat RHI",
        f"{f + 228}:shot showui",
    ]
)
shots.extend(["Draw_Flat", "Draw_RHI"])
# First load of distant HLOD meshes can exceed the 30s transfer limit in editor.
# Warm the actual destination in a separate process, outside all reported FPS samples.
cmds.extend(
    [
        f"{f + 248}:stat none",
        f"{f + 260}:BugItGo 107500 451300 1320 -10 0 0",
        f"{f + 1090}:shot",
    ]
)
shots.append("Smolny")
b.capture(
    folder,
    cmds,
    shots,
    f + 1160,
    [
        "-NoCityUI",
        "-ExecCmds=r.VolumetricCloud.ViewRaySampleMaxCount 48,r.VolumetricCloud.Shadow.ViewRaySampleMaxCount 6",
    ],
    cold_cache=True,
)
