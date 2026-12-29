"""Join the three independently authored CI17 datasets without changing their datum."""

from pathlib import Path
import math, sys, hashlib, json

src = Path(__file__).resolve().parent
repo = src.parents[2]
doc = repo / "Docs/Historical"
here = doc / "Trio"
sys.path[:0] = [
    str(src.parent / i)
    for i in ("Union", "Mikhailovsky", "KazanCathedral", "SaviorOnBlood")
]
from mp_common import local, world, validate_frame, read
from walk import routes as cathedral_routes, world as cathedral_world
from layout import point
from plan import footprint

tag = sys.argv[1]
folder = repo / "Saved/Trio" / tag
before = read(folder / "before.json")
rows = read(folder / "sources.json")
K = read(here / "KC17.json")
M = read(doc / "Mikhailovsky/integration.json")
S = read(doc / "SaviorOnBlood/manifest.json")
survey = read(doc / "Mikhailovsky/survey.json")
g = read(doc / "Mikhailovsky/seam.json")
f = S["joins"]["garden"]
assert validate_frame()
assert len(g["points"]) == len(f["points"]) == 34
delta = max(map(math.dist, g["points"], f["points"]))
assert (
    delta < 0.1
    and math.dist(f["gate"], M["seams_cm"]["SpasNorth"]) < 0.1
    and math.dist(f["axis_gate"], M["seams_cm"]["SpasSouth"]) < 0.1
)
levels = {
    "KC17": [K["level"]],
    "MP17": [M["level"]],
    "SB17": [a["level"] for a in S["source_levels"].values()],
}
assert {a["level"] for a in rows.values()} == set(
    x for group in levels.values() for x in group
)
assert {b: c for _, b, c in K["actors"]} == {
    k: len(v.get("instances", [0])) for k, v in rows.items() if k.startswith("KC17")
}
assert set(read(doc / "Mikhailovsky/actors.json")) == {
    k for k in rows if k.startswith("MP17_")
}
for layer in S["source_levels"].values():
    items = [v for v in rows.values() if v["level"] == layer["level"]]
    assert (
        len(items) == layer["groups"]
        and sum(len(r["instances"]) for r in items) == layer["instances"]
    )
legacy = {}
for key in sorted(set(K["replace_by_id"]) | set(M["legacy"]) | set(S["legacy"])):
    name = "NEV_" + key
    r = before[name]
    assert "NEV_ID_" + key in r["tags"] and "Nevsky_Manual" not in r["tags"], name
    if key in M["legacy"]:
        assert r["mesh"] == M["legacy"][key]
    if key in K["replace_by_id"]:
        assert r["mesh"] == K["replace_by_id"][key]["path"]
    if key in S["legacy"]:
        assert r["mesh"].split("/")[-1] == S["legacy"][key]["mesh"]
    legacy[name] = {k: v for k, v in r.items() if k != "instances"}
# Only retire a complete previous grove when each trunk still belongs to the two transferred lots.
trees = before["NEV_CTrees"]["instances"]
origin = survey["legacy"]["CTrees"]["location"]
expected = survey["legacy"]["CTrees"]["instances"]
assert len(trees) == len(expected) == 542
for p, q in zip(trees, expected):
    assert math.dist(p[:3], [a + b for a, b in zip(q, origin)]) < 0.5
    assert any(
        footprint(*local(*p[:2]), survey["rings"][k][0]) for k in ("C03", "C04")
    ), p
legacy["NEV_CTrees"]["count"] = len(trees)
keep = {
    k: dict(mesh=before[k]["mesh"], guid=before[k]["guid"])
    for k in [
        "NEV_ECanal",
        "NEV_EWest",
        "NEV_EEast",
        "NEV_E28",
        "NEV_CEast",
        "NEV_CWest",
        "NEV_CWater",
    ]
}
routes = {f"KC17_{k}": v["ue_cm"] for k, v in K["seams"]["routes"].items()}
routes.update({"SB17_" + k: line for k, line in S["joins"]["routes"].items()})
stairs = {}
frame = dict(yaw=K["frame"]["yaw"], center=K["frame"]["center_ue_cm"])
for street, nodes in {
    # The survey markers lie on the fence and parapet, not on walkable axes.
    # Use the central opening and go around the pool, not over the railings.
    "Nevsky": [
        (-23.82739, 133, 0.165),
        (0, 133, 0.165),
        (0, 99, 0.1),
        (-7, 87, 0.1),
        (-7, 78, 0.1),
        (0, 65, 0.1),
        (0, 43.86, 0.09),
    ],
    "KazanStreet": [(59, 12, 0), (56.26, 0, 0)],
    # Keep to the clear aisle between the stair stringer (51.47) and the outer
    # plinth (52.93). A straight line from the bank would hit the side of the steps.
    "CatherineCanal": [
        (-58.8, 49.57244, 0),
        (-52.20, 49, 0),
        (-52.20, 54.5, 0),
        (-48.9, 54.5, 0),
        (-48.9, 56.9, 0),
    ],
}.items():
    head = [K["seams"]["joins"][street]["ue_cm"]] if street == "KazanStreet" else []
    routes["Join_" + street] = head + [cathedral_world(frame, p) for p in nodes]
for k, line in cathedral_routes(0.5).items():
    if k == "perimeter":
        continue
    stairs["KC17_" + k] = [
        cathedral_world(frame, p)
        for p in (
            line[2:-1]
            if len(line) == 11
            else line[25:32]
            if "gallery" in k
            else line[2:]
        )
    ]
for name, a, b, c, d in [
    ("Main", 0, 114, 0, 35),
    ("Court", 51, 53, -135, 53),
    ("West", -89, 64, -89, -28),
    # FExtXEw1229081785 ends at 94.7 m. The opposite wing begins at 109.1 m.
    ("East", 47, 45, 102, 45),
    ("Service", 102, 45, 102, -56),
    ("Facade", -53, -36, 70, -36),
    ("Garden", 0, -36, 0, -227),
    ("North", -148, -146, -212, -146),
    ("Axis", -148, -99, -166, -99),
]:
    routes["MP17_" + name] = [world(a, b, 0.17), world(c, d, 0.17)]
routes["MP17_Bridge"] = [
    world(x, -79, 0.198 + 1.66 * max(0, 1 - ((x - 128) / 20) ** 2))
    for x in range(101, 156)
]
stairs["MP17_Portico"] = [
    world(0, 34.166 - 0.442 * i, 0.04 + 1.34 * (i + 1) / 9) for i in range(9)
]
stairs["MP17_Loggia"] = [
    world(0, -32.578 + 0.382 * i, max(0.171, -0.07 + 1.081 * (i + 1) / 7))
    for i in range(7)
]
routes["MP17_Portico"] = [
    world(0, 35, 0.165),
    *stairs["MP17_Portico"],
    world(0, 27, 1.381),
]
routes["MP17_Loggia"] = [
    world(0, -36, 0.171),
    *stairs["MP17_Loggia"],
    world(0, -28, 1.011),
]
for name, x, y in [("North", -148, -146), ("Axis", -148, -99)]:
    # Continue through both gates into the adjoining MP17 walks.
    a, b = routes["SB17_Garden" + name]
    routes["Join_" + name] = [a, b, world(x, y, 0.171)]
blocks = {}
for i, (x, y, a, b) in enumerate(
    [
        (12, 89, 12, 95),
        (25, 26, 25, 20),
        (35, -25, 35, -20),
        (72, 40, 78, 40),
        (-89, 72, -89, 78),
        (124, -79, 124, -75),
        (34.02, -237, 34.02, -244),
    ]
):
    z = 2.83 if y == -79 else 2.21
    blocks["MP17_" + str(i)] = [world(x, y, z), world(a, b, z)]
rays = {}
for k, p, q in [
    ("Memorial", (-28.9, 0, 2), (-26, 0, 2)),
    ("Nave", (0, -17, 1), (0, -12, 1)),
    ("Clergy", (33, 0, 1.58), (30, 0, 1.58)),
    ("Sanctuary", (34, 5, 1.5), (27, 5, 1.5)),
    ("PorchS", (-19.2, -12, 2.1), (-19.2, -9, 2.1)),
    ("PorchN", (-19.2, 12, 2.1), (-19.2, 9, 2.1)),
    ("Iveron", (-16, 94, 1.55), (0, 94, 1.55)),
]:
    rays["SB17_" + k] = [point(*p), point(*q)]
for key, r in rows.items():
    if key.startswith("KC17_Corinthian_"):
        for i, (x, y, z, *_) in enumerate(r["instances"]):
            rays[key + "_" + str(i)] = [[x - 108, y, z + 167], [x + 108, y, z + 167]]
assert len(rays) == 143
data = dict(
    base="3456c5d6",
    snapshot=tag,
    levels=levels,
    seam_delta_cm=delta,
    legacy=legacy,
    retained=keep,
    snapshot_sha256=hashlib.sha256(
        json.dumps(rows, sort_keys=True).encode()
    ).hexdigest(),
    plan=dict(routes=routes, stairs=stairs, blocks=blocks, rays=rays),
)
print(
    "TRIO_PLAN",
    len(rows),
    len(routes),
    sum(len(v) for v in stairs.values()),
    len(blocks) + len(rays),
    delta,
)
(here / "Site.json").write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")
