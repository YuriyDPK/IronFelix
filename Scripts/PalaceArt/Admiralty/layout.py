"""Spatial contract and CPU checks, independent of Blender/Unreal."""

import json
from pathlib import Path
from math import degrees, radians, sin, cos, atan2, dist
import sys

src = Path(__file__).resolve().parent
root = src.parents[2]
nev = root / "Scripts/Petrograd/Nevsky"
out = root / "Saved/Admiralty"
sys.path[:0] = [str(src), str(nev)]
from modules import Wall, Batch
from palace_data import survey
import atelier as art
import fabric
import lantern
import sculpture

spec = json.loads((src / "survey.json").read_text())
ring = survey()[spec["id"]][0]
origin = tuple(sum(v) * 0.25 for v in zip(*(ring[i] for i in spec["tower"])))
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


def local(p):
    u, v, z = world(*p)
    return [u, v, z]


def compose():
    fabric.build()
    art.place("Shell", 0, 0)
    models, poses = lantern.build()
    art.models.update(models)
    for k, locations in poses.items():
        for p in locations:
            art.place(k, *p)
    parts = sculpture.build()
    parts.update(sculpture.pediments())
    for k in ("Frieze", "Navigation", "Industry", "Science", "Trophies"):
        relief = Batch()
        art.attach(relief, parts[k], sx=-1)
        parts[k] = relief
    art.models.update(parts)
    for i, p in enumerate(lantern.statue_poses()):
        k = "Element" + str(i % 14)
        art.models[k].slots = ["Zinc"] * len(art.models[k].slots)
        scale = 2.35 / 2.8
        art.place(k, *p, scale, scale, scale)
    for k in ["Fame", "Nymphs"]:
        part = Batch()
        art.attach(part, parts[k], sx=-1)
        art.models[k + "Mirror"] = part
    art.poses["NymphsMirror"] = [art.poses["Nymphs"].pop(0)]
    if "FameHorn" in parts:
        part = Batch()
        art.attach(part, parts["FameHorn"], sx=-1)
        art.models["FameHornMirror"] = part
        for side in ("", "Mirror"):
            points = art.poses["Fame" + side]
            art.poses["FameHorn" + side] = [p for p in points if p[1] < -140]
            art.poses["Fame" + side] = [p for p in points if p[1] >= -140]
    assert set(art.models) == set(art.poses), set(art.models) ^ set(art.poses)
    return art.models, art.poses


def check():
    shell = art.models["Shell"]
    assert dist(ue((*ring[0], 0)), spec["original"]["xyz_cm"]) < 0.01
    anchors = []
    for i, x, y in [
        (93, -fabric.HALF, 10.4),
        (137, fabric.HALF, 10.4),
        (115, 0, 11.92),
    ]:
        error = dist(axis.at(x, y, 0), (*ring[i], 0))
        anchors.append(dict(index=i, xyz_cm=world(x, y, 0), offset_m=error))
        assert error < 1.6, (i, error)
    assert art.counts == {"Doric6": 8, "Doric12": 4, "Doric5": 4}
    assert len(art.poses["Doric"]) == 116 and len(art.poses["LanternIonic"]) == 28
    assert all(len(art.poses[f"Element{i}"]) == 2 for i in range(14))
    assert all(
        len(art.poses[k]) == 1
        for k in ("Warrior", "ElementHero1", "ElementHero2", "ElementHero3")
    )
    assert all(len(h) == 8 for h in shell.hulls)

    def overlaps(a, b):
        return all(max(i, k) < min(j, l) - 1e-5 for (i, j), (k, l) in zip(a, b))

    boxes = [[(min(u), max(u)) for u in zip(*h)] for h in shell.hulls]
    routes = {
        "axial": ((-2.69, 2.69), (-62, 18), (0.05, 4.04)),
        "west": ((-209, -172), (-72.57, -69.58), (0.05, 3.21)),
        "shops": ((-117, -113), (-62, -22), (0.05, 2.5)),
    }
    for s in (-1, 1):
        x = s * fabric.RIVER
        routes[str(s) + "_Neva"] = ((x - 4.9, x + 4.9), (-163, -11), (0.05, 4.70))
    for k, p in routes.items():
        assert not any(overlaps(p, h) for h in boxes), k
    assert all(min(p[2] for p in h) < max(p[2] for p in h) for h in shell.hulls)
    return dict(
        control=anchors, passages_m=routes, orders=art.counts, apertures=shell.apertures
    )


if __name__ == "__main__":
    compose()
    print(check())
