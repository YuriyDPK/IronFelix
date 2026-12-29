"""Same city, four fixed street views, warm-up excluded. No global setting changes."""

import json, sys, time
from pathlib import Path

src = Path(__file__).resolve().parent
sys.path[:0] = [str(src.parent / "City"), str(src.parent / "Ensemble")]
from lease import lease
from scheduling import options
import benchmark as b

b.views = {
    "Kazan": "-14322 54638 175 11 -162 0",
    "Blood": "29075 71700 188 19 12 0",
    "Court": "15324 92095 178 9 5 0",
    "Garden": "33650 94730 178 7 -174 0",
}
b.samples = 192
folder = b.root / "Saved/Trio" / sys.argv[1]


def quiet():
    # Do not let a transient spike from a different application decide an A/B
    # test. Measure the actual background load during capture as well.
    deadline = time.monotonic() + 120
    consecutive = 0
    while True:
        state = b.load()
        assert not state["unreal"], state
        if state["build_cpu"] < 15 and state["blender"] < 5 and state["other_cpu"] < 235:
            consecutive += 1
            if consecutive == 3:
                return
        else:
            consecutive = 0
        if time.monotonic() > deadline:
            raise TimeoutError(f"Busy machine before capture: {state}")
        time.sleep(2)


if "--read" not in sys.argv:
    with lease("Trio/measure"):
        b.quiet = quiet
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
                *options(sys.argv),
            ],
            cold_cache=True,
        )
b.report(folder)
load = [json.loads(line) for line in (folder / "load.jsonl").read_text().splitlines()]
print(
    "Unreal / Blender / build peaks",
    *[max(r[key] for r in load) for key in ("unreal", "blender", "build_cpu")],
)
