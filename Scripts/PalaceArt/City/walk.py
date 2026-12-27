"""Route probes, including all five bridge spans. Unreal -game, simulated W and normal capsule."""

import sys, math, json, re
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from profile import b, folder

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "PalaceBridge"))
import bridge as pb

s = json.loads((b.root / "Docs/Historical/FullCity/Streets.json").read_text())
ci = json.loads((b.root / "Docs/Historical/FullCity/CI17.json").read_text())


def world(p):
    return (round((p[1] + s["offset"][0]) * 100), round((p[0] + s["offset"][1]) * 100))


p, q = ci["bridges"]["Palace"]["en"]


def along(a, b, t):
    return [x + t * (y - x) for x, y in zip(a, b)]


def yaw(a, b):
    return round(math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])), 3)


def stations():
    for k in (
        "Gogol",
        "IsaacE",
        "Guards",
        "Senate",
        "Gallery",
        "AdmiraltyQuay",
        "Admiralty",
        "Nevsky",
        "Drive",
        "PalaceQuay",
        "CanalW",
        "Million",
        "Choir",
        "Moshkov",
        "CanalE",
        "MoikaNE",
    ):
        a, b = max(
            zip(s["roads"][k]["axis"], s["roads"][k]["axis"][1:]),
            key=lambda v: math.dist(*v),
        )
        yield (k, *world(along(a, b, 0.38)), 156, yaw(a, b))
    for j, t in enumerate((-0.02, 0.13, 0.31, 0.49, 0.59, 0.78, 0.96, 1.013)):
        yield ("Bridge" + str(j), *world(along(p, q, t)), 660, yaw(p, q))
    for k in ("Spit", "University"):
        a, b = s["roads"][k]["axis"][:2]
        yield (k, *world(along(a, b, 0.35)), 156, yaw(a, b))
    yield "Winter", 32537, -3463, 146, -36
    yield "Staff", 20388, 5641, 146, 144
    yield "Museum", 48876, 11390, 146, -19
    yield "Arch", -12149, -77465, 153, -148


def report():
    log = (folder / "game.log").read_text(errors="replace")
    b.verify_game(log)
    groups = re.split("BugItGo to: X=", log)[1:]
    data = {}
    for (name, x, y, z, angle), seg in zip(stations(), groups):
        assert seg.startswith(f"{x:.3f} Y={y:.3f} "), seg[:100]
        modes = re.findall(r"MovementMode = (MOVE_\w+)", seg)
        pts = [
            list(map(float, h))
            for h in re.findall(
                r"LastUpdateLocation = \(X=([-\d.]+),Y=([-\d.]+),Z=([-\d.]+)", seg
            )
        ]
        distance = round(math.dist(pts[0][:2], pts[-1][:2]), 1) if len(pts) == 2 else 0
        data[name] = dict(
            modes=modes,
            cm=distance,
            points=pts,
            ok=modes == ["MOVE_Walking"]
            and distance > 35
            and min(p[2] for p in pts) > 50,
        )
    # Independent continuous crossing from the Palace approach, no teleports between banks.
    segment = groups[len(data)]
    path = [
        list(map(float, h))
        for h in re.findall(
            r"LastUpdateLocation = \(X=([-\d.]+),Y=([-\d.]+),Z=([-\d.]+)", segment
        )
    ]
    modes = re.findall(r"MovementMode = (MOVE_\w+)", segment)

    def chain(pt):
        return ((pt[0] - pb.A[0]) * pb.U + (pt[1] - pb.A[1]) * pb.V) / 100 - pb.L / 2

    stations_m = [round(chain(pt), 3) for pt in path]
    test = dict(
        stations_m=stations_m,
        cm=path,
        modes=modes,
        ok=len(path) == 40
        and modes == ["MOVE_Walking"] * 40
        and stations_m[0] < -127.525
        and stations_m[-1] > 127.525
        and all(0 < b - a < 9 for a, b in zip(stations_m, stations_m[1:])),
    )
    (folder / "crossing.json").write_text(json.dumps(test, indent=1))
    print("CITY_CROSS", test["ok"], stations_m[:1], stations_m[-1:])
    (folder / "walk.json").write_text(json.dumps(data, indent=1))
    print("CITY_WALK", len(data), "failed", [k for k, d in data.items() if not d["ok"]])
    assert len(data) == len(list(stations()))


if __name__ == "__main__":
    if "--read" not in sys.argv:
        cmds = []
        shots = []
        f = 130
        for k, x, y, z, angle in stations():
            seq = {
                0: f"BugItGo {x} {y} {z} 0 {angle} 0",
                2: "Walk",
                87: "getall CharacterMovementComponent LastUpdateLocation",
                89: "Input.+key W true",
                114: "Input.-key W",
                138: "getall CharacterMovementComponent MovementMode",
                140: "getall CharacterMovementComponent LastUpdateLocation",
            }
            if k in [
                "Arch",
                "Gallery",
                "Bridge3",
                "PalaceQuay",
                "University",
                "Guards",
                "Million",
            ]:
                seq[82] = "shot"
                shots.append("Eye_" + k)
            for i in sorted(seq):
                cmds.append(f"{f + i}:{seq[i]}")
            f += 149
        start = pb.world(-129, 4, 1.4)
        course = {
            0: "BugItGo " + " ".join(str(x) for x in start) + f" 0 {pb.YAW} 0",
            2: "Walk",
            104: "Input.+key W true",
            1293: "Input.-key W",
        }
        for i in range(40):
            n = 101 + round(1201 * i / 39)
            course[n] = "getall CharacterMovementComponent LastUpdateLocation"
            course[n + 1] = "getall CharacterMovementComponent MovementMode"
        cmds.extend(f"{f + i}:{course[i]}" for i in sorted(course))
        f += 1340
        for k, pose in [
            ("BridgeView", "54744 -46730 1620 -9 94"),
            ("North", "76542 -34526 6300 -23 145"),
            ("Panorama", "18046 -10490 10500 -19 -44"),
            ("SenateView", "-8222 -61324 2550 -13 -121"),
            ("Draws", "32537 -3463 146 12 -36"),
        ]:
            cmds.append(f"{f}:BugItGo {pose} 0")
            if k == "Draws":
                cmds.extend(
                    [
                        f"{f + 85}:stat scenerendering",
                        f"{f + 154}:stat dumpframe",
                        f"{f + 188}:shot showui",
                    ]
                )
            else:
                cmds.append(f"{f + 202}:shot")
            shots.append(k)
            f += 237
        assert len(",".join(cmds)) < 14500
        b.capture(
            folder,
            cmds,
            shots,
            f + 40,
            [
                "-UseFixedTimeStep",
                "-FPS=20",
                "-NoCityUI",
                "-ExecCmds=r.VolumetricCloud.ViewRaySampleMaxCount 48,r.VolumetricCloud.Shadow.ViewRaySampleMaxCount 6",
            ],
            cold_cache=True,
        )
    report()
