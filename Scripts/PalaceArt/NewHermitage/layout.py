"""Spatial contract and CPU checks, independent of Blender/Unreal."""

import json
from pathlib import Path
from math import degrees, radians, sin, cos, atan2, dist
import sys

src = Path(__file__).resolve().parent
root = src.parents[2]
nev = root / "Scripts/Petrograd/Nevsky"
out = root / "Saved/NewHermitage"
sys.path[:0] = [str(src), str(nev)]
from modules import Wall
from palace_data import survey
import atelier as art
import fabric
import ledger, atlantes, statuary

legacy = ledger.cut()

spec = json.loads((src / "survey.json").read_text())
ring = survey()[spec["id"]][0]
origin = tuple(sum(v) * 0.5 for v in zip(*(ring[i] for i in spec["basis"])))
basis = Wall(None, *(ring[i] for i in spec["basis"]))
axis = Wall(None, origin, (origin[0] + basis.c, origin[1] + basis.s))
yaw = 103.3 + degrees(atan2(axis.s, axis.c))


def ue(pos):
    x, y, z = pos
    x -= 200
    y -= 26
    a = radians(13.3)
    return [100 * (-sin(a) * x - cos(a) * y), 100 * (cos(a) * x - sin(a) * y), z * 100]


def world(x, y, z):
    return ue(axis.at(x, y, z))


def pivot(p):
    return tuple((a - b) / 100 for a, b in zip(world(*p), spec["original"]["xyz_cm"]))


def compose():
    fabric.build()
    art.place("Shell", 0, 0)
    art.models.update(statuary.build())
    art.models.update(atlantes.build())
    pediment = art.models["Patronage"]
    pediment.slots = ["Spelter"] * len(pediment.slots)
    assert set(art.models) == set(art.poses), set(art.models) ^ set(art.poses)
    assert set(json.loads((src / "finishes.json").read_text())) == set(
        m for b in art.models.values() for m in b.slots
    )
    return art.models, art.poses


def check():
    shell = art.models["Shell"]
    assert dist(ue((*ring[0], 0)), spec["original"]["xyz_cm"]) < 0.01
    anchors = []
    for i, x, y in [
        (3, -54.765, 3.094),
        (7, -31.6229, 0),
        (16, 31.6229, 0),
        (20, 53.67, 2.968),
        (26, 53.4019, -113.2518),
        (27, 30.2747, -113.628),
        (32, -33.302, -119.7794),
        (33, -53.1913, -120.1622),
    ]:
        error = dist(axis.at(x, y, 0), (*ring[i], 0))
        anchors.append(dict(index=i, xyz_cm=world(x, y, 0), offset_m=error))
        assert error < 0.002, (i, error)
    for i, j in [(26, 17), (27, 16), (32, 9), (33, 8)]:
        assert dist(ring[i], survey()["POld"][0][j]) < 0.001
    assert len(art.poses["Canal"]) == 17 and len(art.poses["Base"]) == 10
    assert all(len(art.poses[f"Master{i:02}"]) == 1 for i in range(1, 29))
    for i in range(1, 11):
        k = f"Atlas{i:02}"
        assert len(art.poses[k]) == 1
        x, y, z, yaw, *_ = art.poses[k][0]
        assert (
            abs(z + 5.26 - 8.60) < 0.0001
            and abs(min(u[2] for u in art.models[k].verts)) < 0.001
        )
        assert (x, y, 2.10, yaw, 1, 1, 1) in art.poses["Base"]
    assert all(
        len(h) == 8 and max(v[2] for v in h) > min(v[2] for v in h) for h in shell.hulls
    )

    def overlaps(a, b):
        return all(max(i, k) < min(j, l) - 1e-5 for (i, j), (k, l) in zip(a, b))

    boxes = [[(min(u), max(u)) for u in zip(*h)] for h in shell.hulls]
    routes = {
        "electric": ((-29.39, -26.61), (-93, -46), (0.23, 3.32)),
        "traverse": ((-19, 19), (-50.39, -47.61), (0.15, 3.32)),
        "canal": ((19, 59), (-111.39, -108.61), (0.26, 3.32)),
        "west": ((-61.13, -57.47), (-100, 8), (0.23, 3.12)),
        "road": ((-55, 54), (13.33, 22.17), (0.13, 4.35)),
        "entrance": ((-0.93, 0.93), (0.8, 8.52), (2.20, 5.87)),
    }
    for k, p in routes.items():
        assert not any(overlaps(p, h) for h in boxes), (
            k,
            [h for h in boxes if overlaps(p, h)],
        )
    positive = [
        [(x, y, 1.8), (x, y, -0.4)]
        for x, y in [
            (-44, 7),
            (45, 7),
            (55, -29),
            (55, -110),
            (-31.71, -96),
            (28.13, -95),
            (-26, -87),
        ]
    ]
    positive.extend(
        [
            [(0, 4, 4), (0, 4, 1)],
            [(46, 6, 2.22), (46, 0, 2.22)],
            [(58, -56, 2.21), (51, -56, 2.21)],
            [(-60, -31, 2.11), (-52, -31, 2.11)],
        ]
    )
    contacts = []
    for i, x, y in [
        (13, -64.3886, -5.151),
        (15, -64.313, -9.944),
        (17, -63.6323, -54.039),
        (19, -63.518, -61.29),
    ]:
        err = dist(axis.at(x, y, 0), (*survey()["PSmall"][0][i], 0))
        mesh_error = min(dist((x, y), p[:2]) for p in shell.verts)
        assert err < 0.003 and mesh_error < 0.0001, (i, err, mesh_error)
        contacts.append(dict(index=i, offset_m=err, xyz_cm=world(x, y, 0)))
    return dict(
        gallery_contacts=contacts,
        control=anchors,
        passages_m=routes,
        solid_rays_m=positive,
        apertures=shell.apertures,
        legacy={k: len(v) for k, v in legacy.items()},
    )


if __name__ == "__main__":
    compose()
    print(check())
