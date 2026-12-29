"""Survey registration for KC17. Local axes point to liturgical west and north."""

import math, json
from pathlib import Path
from geography import local, load

src = Path(__file__).resolve().parent
BASE = "ac7f5fc7ac392db936527429586149c2ea4050b5"
OFFSET = (71.31259812982518, -188.65448138852693)
GEO_SHA = "0fc0efabb44dc79b2ce3152fb21a9692579c4f82e9076ea3e39ad6bf448ba5a8"
PILOT = ("East/Build",)
raw = json.loads((src / "site.json").read_text())
east = {f["id"]: f["geometry"]["coordinates"] for f in load("east.geojson")["features"]}


def mean(ps):
    return tuple(sum(k) / len(k) for k in zip(*ps))


ORIGIN = mean(map(local, east["Drum"][0][:-1]))
barclay, kutuzov = [local(raw[str(k)]) for k in (318501570, 318501546)]
e, n = (b - a for a, b in zip(kutuzov, barclay))
a = math.atan2(e, n)
yaw = math.degrees(a)
c, s = math.cos(a), math.sin(a)


def uv(p):
    e, n = [v - o for v, o in zip(p, ORIGIN)]
    return n * c + e * s, e * c - n * s


def en(x, y):
    return ORIGIN[0] + s * x + c * y, ORIGIN[1] + c * x - s * y


def ue(x, y, z=0):
    e, n = en(x, y)
    return [(n + OFFSET[0]) * 100, (e + OFFSET[1]) * 100, z * 100]


def path(name):
    return [uv(local(p)) for p in raw[name]]


park = [uv(local(p)) for p in east["Park"][0][:-1]]
pool = mean(path("101292107")[:-1])
monuments = {"Barclay": uv(barclay), "Kutuzov": uv(kutuzov)}


def collect(project):
    old = json.loads((project / "Saved/East/Build/imported.json").read_text())
    old = {k: old[k] for k in ("EKazan", "EColonnade")}
    assert len(old["EColonnade"]["instances"]) == 96
    ring = [uv(local(p)) for p in east["EKazan"][0][:-1]]
    assert min(math.dist(ue(x, y), old["EKazan"]["location"]) for x, y in ring) < 0.3
    return dict(
        survey=ring,
        entries=[[0, 28.35, 1.2], [41.2, 0, 1.2], [0, -28.35, 1.2]],
        monuments=monuments,
        pool=pool,
        fence=path("151672020"),
        park=park,
        joins={
            k: dict(local_m=v, en_m=en(*v[:2]), ue_cm=ue(*v))
            for k, v in {
                "Nevsky": (*uv(local(east["Park"][0][38])), 0.165),
                "KazanStreet": (*path("145320643")[0], 0.055),
                "CatherineCanal": (
                    *min(
                        [uv(local(p)) for p in east["left"]],
                        key=lambda p: abs(p[1] - 52),
                    ),
                    0.165,
                ),
                "NorthSteps": (0, 43.6, 0.09),
                "SouthSteps": (0, -39.55, 0),
                "WestSteps": (56, 0, 0),
            }.items()
        },
    ), old
