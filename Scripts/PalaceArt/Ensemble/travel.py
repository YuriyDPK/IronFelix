"""Targeted -game route check. Reposition between stations, restore walking, then press W."""

import json
import math
import re
import sys

import benchmark as b
from pathway import points


def stations():
    for a, c in zip(points, points[1:]):
        yaw = math.degrees(math.atan2(c[1] - a[1], c[0] - a[0]))
        count = math.ceil(math.dist(a, c) / 4000)
        for i in range(count):
            yield (
                *(round(a[k] + (c[k] - a[k]) * i / count) for k in (0, 1)),
                round(yaw, 3),
            )
    yield *points[-1], 144


def report(folder, previous=None):
    log = (folder / "game.log").read_text(errors="replace")
    b.verify_game(log)
    groups = re.split("BugItGo to: X=", log)[1:]
    if previous:
        before = (previous / "game.log").read_text(errors="replace")
        b.verify_game(before)
        assert json_equal(previous, folder)
        groups = (
            re.split("BugItGo to: X=", before)[
                1 : 1 + len(list(stations())) - len(groups)
            ]
            + groups
        )
    result = []
    assert len(groups) == len(list(stations())), len(groups)
    for (x, y, yaw), t in zip(stations(), groups):
        assert t.startswith(f"{x:.3f} Y={y:.3f} ")
        modes = re.findall(r"MovementMode = (MOVE_\w+)", t)
        positions = [
            list(map(float, h))
            for h in re.findall(
                r"LastUpdateLocation = \(X=([-\d.]+),Y=([-\d.]+),Z=([-\d.]+)", t
            )
        ]
        result.append(
            dict(
                point=[x, y],
                modes=modes,
                positions=positions,
                travel=round(math.dist(positions[0][:2], positions[-1][:2]), 1)
                if len(positions) >= 2
                else None,
            )
        )
    (folder / "route.json").write_text(json.dumps(result, indent=2))
    for row in result:
        assert row["modes"] == ["MOVE_Walking"], row
        assert len(row["positions"]) == 2 and row["travel"] > 5, row
    print(
        "ENSEMBLE_TRAVEL",
        len(result),
        sum(
            bool(s["modes"]) and all("Walking" in m for m in s["modes"]) for s in result
        ),
        sum((s["travel"] or 0) > 5 for s in result),
    )


def json_equal(first, second):
    a, b = (json.loads((d / "protocol.json").read_text()) for d in (first, second))
    return a["profile"] == b["profile"] and a["hashes"] == b["hashes"]


if __name__ == "__main__":
    folder = b.out / sys.argv[1]
    prev = (
        b.out / sys.argv[sys.argv.index("--resume") + 1]
        if "--resume" in sys.argv
        else None
    )
    done = 0
    if prev:
        parts = re.split(
            "BugItGo to: X=", (prev / "game.log").read_text(errors="replace")
        )[1:]
        for t in parts:
            if (
                t.count("LastUpdateLocation = (X=") != 2
                or "MovementMode = MOVE_Walking" not in t
            ):
                break
            done += 1
    if "--report-only" not in sys.argv:
        cmds = []
        for i, (x, y, yaw) in enumerate(list(stations())[done:]):
            f = 125 + i * 69
            seq = {
                0: f"BugItGo {x} {y} 140 0 {yaw} 0",
                1: "Walk",
                25: "getall CharacterMovementComponent LastUpdateLocation",
                26: "Input.+key W true",
                43: "Input.-key W",
                62: "getall CharacterMovementComponent MovementMode",
                63: "getall CharacterMovementComponent LastUpdateLocation",
            }
            cmds.extend(f"{f + t}:{v}" for t, v in seq.items())
        assert len(",".join(cmds)) < 15000  # leave headroom in UE's 16 KiB command line
        b.capture(folder, cmds, [], f + 110, [])
    report(folder, prev)
