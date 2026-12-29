"""Identify VSM contributors on the first frame after a fast cut, outside timed samples."""

from pathlib import Path
import sys
import re
from collections import Counter

src = Path(__file__).resolve().parent
sys.path[:0] = [str(src.parent / "City"), str(src.parent / "Ensemble")]
from lease import lease
import benchmark as b

folder = b.root / "Saved/Trio" / sys.argv[1]
if "--read" not in sys.argv:
    with lease("Trio/shadow"):

        def ready():
            state = b.load()
            assert (
                not state["unreal"] and state["build_cpu"] < 15 and state["blender"] < 5
            )

        b.quiet = ready
        commands = [
            "113:r.Shadow.Virtual.NonNanite.LargeInstancePageAreaThreshold 8",
            "114:r.Shadow.Virtual.NonNanite.NumPageAreaDiagSlots -1",
            "115:BugItGo -14322 54638 175 11 -162 0",
            "155:r.Shadow.Virtual.NonNanite.NumPageAreaDiagSlots 0",
            "365:BugItGo 32537 -3463 146 12 -36.08 0",
            "620:r.Shadow.Virtual.NonNanite.NumPageAreaDiagSlots -1",
            "621:BugItGo -22819 51184 139 8 -162.829 0",
            "662:r.Shadow.Virtual.NonNanite.NumPageAreaDiagSlots 0",
        ]
        b.capture(
            folder,
            commands,
            [],
            780,
            [
                "-NoCityUI",
                "-ExecCmds=r.VolumetricCloud.ViewRaySampleMaxCount 48,r.VolumetricCloud.Shadow.ViewRaySampleMaxCount 6",
            ],
            cold_cache=True,
        )
log = (folder / "game.log").read_text(errors="replace")
b.verify_game(log)
largest = Counter()
for area, label in re.findall(
    r"Non-Nanite VSM page overlap performance Warning, (\d+), ([^,]+),", log
):
    largest[label] = max(largest[label], int(area))
print("VSM queue overflows", log.count("Non-Nanite Marking Job Queue overflow"))
print("Casters", len(largest), largest.most_common(24))
