"""Validate the integrated city with the real pawn, hardware renderer and the current module."""

import sys, math, json, re
from pathlib import Path

src = Path(__file__).resolve().parent
root = src.parents[2]
sys.path[:0] = [str(src.parent / "City"), str(src.parent / "Ensemble")]
from lease import lease
from scheduling import options
import benchmark as b

folder = root / "Saved/CityUnion" / sys.argv[1]
routes = json.loads((root / "Docs/Historical/Union/Deployment.json").read_text())[
    "plan"
]["routes"]
trio = "--trio" in sys.argv
shadows = "--shadows" in sys.argv
assert not shadows or trio
assert "--focus" not in sys.argv or shadows
if trio:
    folder = root / "Saved/Trio" / sys.argv[1]
    routes = (
        routes
        | json.loads((root / "Docs/Historical/Trio/Site.json").read_text())["plan"][
            "routes"
        ]
    )


def motion(key, step=0, back=0, pitch=4):
    a, end = routes[key][step : step + 2]
    angle = math.atan2(end[1] - a[1], end[0] - a[0])
    return f"{round(a[0] - back * math.cos(angle))} {round(a[1] - back * math.sin(angle))} {round(a[2] + 130)} {pitch} {math.degrees(angle):.3f} 0"


def stations():
    if trio:
        routes["FromSquare"] = list(reversed(routes["KC17_north"]))
        points = {
            "Colonnade": motion("FromSquare", back=115, pitch=8),
            "Temple": motion("SB17_Circuit", pitch=7),
            "AxisGate": motion("SB17_GardenAxis", back=-1480),
            "NorthGate": motion("SB17_GardenNorth"),
            "Service": motion("MP17_Service", back=-750),
            "Footbridge": motion("MP17_Bridge", step=6),
            "Portico": motion("MP17_Portico", pitch=8),
        }
        if shadows:
            if "--focus" in sys.argv:
                # Approach the same stairs, pass through the new proxy's source
                # street, then force the previous hall-to-assembly transition.
                points = {
                    "Colonnade": points["Colonnade"],
                    "Stroganov": motion("STG17_axis", back=135, pitch=11),
                }
            points.update(Hall=motion("TP17_Enfilade"), Duma=motion("TP17_Rake"))
        return points
    if "--hall" in sys.argv:
        return {
            "Hall": motion("TP17_Enfilade"),
            "Duma": motion("TP17_Rake"),
        }
    return {
        "Stroganov": motion("STG17_axis", back=135, pitch=11),
        "Singer": motion("SG17_Passage", pitch=5),
        "Anichkov": motion("AP17_Carriage", pitch=7),
        "Tauride": motion("TP17_FrontStair", pitch=8),
        "Hall": motion("TP17_Enfilade"),
        "Duma": motion("TP17_Rake"),
        "John": motion("PF17_Bridge0", back=-960, pitch=4),
        "Peter": "159031 29235 130 11 -113.429 0",
        "Spit": "62874 -51311 160 6 139 0",
    }


def capture():
    looks = {
        "StroganovView": "-6350 28254 166 14 -167 0",
        "SingerView": "-15089 56530 166 21 3.92 0",
        "AnichkovView": "-39472 139954 166 11 -118 0",
        "FortressView": "132431 -4965 3700 6 26 0",
    }
    if "--hall" in sys.argv:
        sys.path.insert(0, str(src.parent / "Tauride"))
        from tp_common import world, YAW

        def view(x, y, h, pitch, yaw):
            return " ".join(str(v) for v in [*world(x, y, h), pitch, YAW + yaw, 0])

        looks = {
            "Catherine": view(-29, -47.33, 2.64, 4, -2.5),
            "Assembly": view(0, -69, 5.452, -5, -90),
            "Tribune": view(-5, -87, 3.247, 6, 64.8),
        }
    if trio:
        looks = {}
    cmds = []
    shots = []
    frame = 105
    for name, pose in stations().items():
        steps = {
            0: "BugItGo " + pose,
            147: "BugItGo " + pose,
            149: "Walk",
            235: "getall CharacterMovementComponent LastUpdateLocation",
            237: "Input.+key W true",
            262: "Input.-key W",
            280: "getall CharacterMovementComponent MovementMode",
            282: "getall CharacterMovementComponent LastUpdateLocation",
        }
        if (
            name in ("Peter", "Duma", "Tauride", "Singer", "Anichkov", "Stroganov")
            or "--hall" in sys.argv
            or name in ("AxisGate", "Service", "Colonnade")
        ):
            steps[225] = "shot"
            shots.append(name)
        cmds.extend(f"{frame + n}:{steps[n]}" for n in sorted(steps))
        frame += 307
    for name, pose in looks.items():
        cmds.extend([f"{frame}:BugItGo {pose}", f"{frame + 183}:shot"])
        shots.append(name)
        frame += 207
    with lease("Union/game"):

        def quiet():
            state = b.load()
            assert (
                not state["unreal"] and state["blender"] < 5 and state["build_cpu"] < 15
            ), state

        b.quiet = quiet
        b.capture(
            folder,
            cmds,
            shots,
            frame + 25,
            [
                "-UseFixedTimeStep",
                "-FPS=20",
                "-NoCityUI",
                *options(sys.argv),
                "-ExecCmds=r.VolumetricCloud.ViewRaySampleMaxCount 48,r.VolumetricCloud.Shadow.ViewRaySampleMaxCount 6"
                + (
                    ",r.Shadow.Virtual.NonNanite.NumPageAreaDiagSlots -1,r.Shadow.Virtual.NonNanite.LargeInstancePageAreaThreshold 32"
                    if shadows and "--no-area-diag" not in sys.argv
                    else ""
                ),
            ],
            cold_cache=True,
        )


def check():
    text = (folder / "game.log").read_text(errors="replace")
    b.verify_game(text)
    assert "METAL_SM6" in text
    groups = text.split("BugItGo to: X=")[2::2]
    data = {}
    for (key, pose), block in zip(stations().items(), groups):
        x, y = map(float, pose.split()[:2])
        assert block.startswith(f"{x:.3f} Y={y:.3f} ")
        modes = re.findall(r"MovementMode = (MOVE_\w+)", block)
        pts = [
            list(map(float, v))
            for v in re.findall(
                r"LastUpdateLocation = \(X=([-\d.]+),Y=([-\d.]+),Z=([-\d.]+)", block
            )
        ]
        moved = round(math.dist(pts[0][:2], pts[-1][:2]), 1) if len(pts) == 2 else 0
        rise = pts[-1][2] - pts[0][2] if moved else 0
        data[key] = dict(
            ok=modes == ["MOVE_Walking"]
            and moved > (390 if trio else 35)
            and min(p[2] for p in pts) > 50
            and (key not in ("Portico", "Colonnade") or rise > 85),
            rise=round(rise, 1),
            modes=modes,
            cm=moved,
            points=pts,
        )
        print(key, modes, moved)
    (folder / "walk.json").write_text(json.dumps(data, indent=1))
    assert len(data) == len(stations()) and all(v["ok"] for v in data.values())
    if shadows:
        assert "[VSM]" not in text, "VSM warning during camera cuts"


if __name__ == "__main__":
    if "--read" not in sys.argv:
        capture()
    check()
