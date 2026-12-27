"""Run one Metal pass. Keep camera anchors, stock M4 launch profile and resolution paired."""

from pathlib import Path
import sys, os, json

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "Ensemble"))
import benchmark as b


def game_window():
    # Keep the user's browser and desktop apps running. Track their load separately.
    idle = 0
    while idle < 4:
        state = b.load()
        idle = (
            idle + 1
            if not state["unreal"] and state["build_cpu"] < 10 and state["blender"] < 5
            else 0
        )
        lock = b.out.parent / "Integration.lock"
        if lock.exists():
            rec = json.loads(lock.read_text())
            if (
                rec.get("token") != os.environ.get("CITY_OWNER")
                or rec.get("pid") != os.getppid()
            ):
                idle = 0
        b.time.sleep(1)


b.quiet = game_window
b.views.update(
    Bridge="39490 -34120 165 3 -36.46 0",
    Spit="62874 -51311 160 6 139 0",
    Senate="-22365 -68015 160 7 11 0",
    Embankment="69540 11098 157 6 134 0",
    Isaac=b.city["Isaac"],
    Nevsky="2100 -10100 150 3 102 0",
)
b.samples = 192
folder = b.root / "Saved/FullCity" / sys.argv[1]
if __name__ == "__main__":
    if "--read" not in sys.argv:
        cmds = []
        for i, pose in enumerate(b.views.values()):
            cmds.extend(
                [f"{b.stride * i + 115}:BugItGo {pose}", f"{b.stride * i + 325}:shot"]
            )
        b.capture(
            folder,
            cmds,
            list(b.views),
            len(b.views) * b.stride + 110,
            [
                "-NoCityUI",
                "-ExecCmds=r.VolumetricCloud.ViewRaySampleMaxCount 48,r.VolumetricCloud.Shadow.ViewRaySampleMaxCount 6",
            ],
            cold_cache=True,
        )
    b.report(folder)
