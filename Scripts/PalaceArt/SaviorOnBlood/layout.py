"""Nevsky drawing metres, PA conversion to cm. Local fbx -Y is +Y in UE."""

from pathlib import Path
import json
from math import *

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "Saved/SaviorOnBlood"
DOC = ROOT / "Docs/Historical/SaviorOnBlood"
DEST = "/Game/Environment/PalaceArt/SaviorOnBlood"
DEMO = DEST + "/Demo/SB17_Church"
survey = json.loads(Path(__file__).with_name("survey.json").read_text())
origin = (829.0, -512.9)
tilt = radians(-2)
ANGLE = 103.3 + degrees(tilt)


def survey_point(x, y, z):
    a = radians(13.3)
    x -= 200
    y -= 26
    return [
        round(100 * t, 5)
        for t in (-sin(a) * x - cos(a) * y, cos(a) * x - sin(a) * y, z)
    ]


def point(x, y, z):
    return survey_point(
        origin[0] + x * cos(tilt) + y * sin(tilt),
        origin[1] + x * sin(tilt) - y * cos(tilt),
        z,
    )


def local(q):
    x, y = [a - b for a, b in zip(q, origin)]
    return (x * cos(tilt) + y * sin(tilt), x * sin(tilt) - y * cos(tilt))


def rows(placements):
    for zone, k, x, y, z, a, sx in placements:
        yield dict(
            id=k,
            zone=zone,
            at=point(x, y, z),
            yaw=round(ANGLE - degrees(a), 7),
            scale=[round(sx, 7), 1, 1],
        )


# Each path is walked in plan metres with a 42 cm capsule. Z denotes floor level.
def routes():
    paths = {
        "Circuit": [
            (-28.63, -20.71, 0),
            (35, -20.71, 0),
            (35, 20.71, 0),
            (-28.63, 20.71, 0),
            (-28.63, -20.71, 0),
        ],
        "Clergy": [(34.9, 0, 0), (32.42, 0, 0.155), (32.2, 0, 0.31)],
    }
    for side in (-1, 1):
        for west in [False, True]:

            def pos(l, z):
                return (
                    (-19.2 - l, 13.89 * side, z)
                    if west
                    else (-17.58, side * (12.27 + l), z)
                )

            paths[("West" if west else "Quay") + ("S" if side < 0 else "N")] = [
                pos(l, z)
                for l, z in [
                    (8.4, 0),
                    (6.96, 0),
                    (6.245, 0.23),
                    (5.5, 0.465),
                    (4.5, 0.91),
                    (4.35, 0.96),
                    (3.1, 0.96),
                    (1.6, 0.96),
                    (0, 0.96),
                ]
            ]
    for label, route in list(paths.items()):
        if label.startswith("Quay"):
            paths[label + "B"] = [(-38.4 - x, y, z) for x, y, z in route]
        if label.startswith("West"):
            paths[label + "B"] = [
                (x, (24.54 if y > 0 else -24.54) - y, z) for x, y, z in route
            ]
    paths["GardenAxis"] = [(35, 0, 0), (57, 0, 0)]
    paths["GardenNorth"] = [(4, 49.24, 0), (11, 49.24, 0)]
    return paths


def views():
    def view(p, q, f):
        x, y, z = [a - b for a, b in zip(q, p)]
        return (
            point(*p),
            ANGLE - degrees(atan2(y, x)),
            degrees(atan2(z, hypot(x, y))),
            f,
        )

    return dict(
        South=view((-37, -126, 1.67), (0, 0, 37), 65),
        North=view((30, 106, 1.67), (0, 0, 34), 73),
        Porch=view((-24.2, -28.3, 1.67), (-18, -15, 5.25), 81),
        Top=view((-28, -19, 155), (0, 0, 0), 66),
        Canal=view((-72, 30, 1.67), (-7, 0, 30), 87),
    )
