"""STG17. +X follows Nevsky from No. 19 towards the Police Bridge. +Y faces the street."""

import math, json
from geography import local, load

BASE = "ac7f5fc7ac392db936527429586149c2ea4050b5"
OFFSET = (71.31259812982518, -188.65448138852693)
GEO_SHA = "0fc0efabb44dc79b2ce3152fb21a9692579c4f82e9076ea3e39ad6bf448ba5a8"
PILOT = ("East/Build",)
east = {f["id"]: f["geometry"]["coordinates"] for f in load("east.geojson")["features"]}
modern = {
    f["id"]: f["geometry"]["coordinates"] for f in load("modern.geojson")["features"]
}
ring, hole = east["E17"]
ORIGIN = local(ring[6])
corner = local(ring[0])
yaw = math.degrees(math.atan2(corner[0] - ORIGIN[0], corner[1] - ORIGIN[1]))
s, c = math.sin(math.radians(yaw)), math.cos(math.radians(yaw))


def uv(p):
    e, n = [v - o for v, o in zip(p, ORIGIN)]
    return n * c + e * s, e * c - n * s


def en(x, y):
    return ORIGIN[0] + s * x + c * y, ORIGIN[1] + c * x - s * y


def ue(x, y, z=0):
    e, n = en(x, y)
    return [(n + OFFSET[0]) * 100, (e + OFFSET[1]) * 100, z * 100]


OUT = [uv(local(p)) for p in ring[:7]]
IN = [uv(local(p)) for p in hole[:-1]]
L = math.dist(ORIGIN, corner)
M = math.dist(OUT[0], OUT[1])
C = L / 2
DEPTH = -(IN[1][1] + (C - IN[1][0]) * (IN[2][1] - IN[1][1]) / (IN[2][0] - IN[1][0]))
# Coordinates digitised relative to the exterior jambs in the measured elevation.
NEV = [
    (v - 27) * L / 846
    for v in [
        56,
        86,
        116,
        147,
        177,
        218,
        254,
        289,
        324,
        374,
        450,
        526,
        576,
        611,
        646,
        682,
        723,
        753,
        784,
        814,
        844,
    ]
]
MOI = [
    M * (v - 47) / 561
    for v in [
        77,
        108,
        139,
        170,
        201,
        232,
        268,
        298,
        327,
        357,
        387,
        427,
        460,
        493,
        524,
        553,
        584,
    ]
]


def coord(a, b, s, d=0):
    p, q = [(j - i) / math.dist(a, b) for i, j in zip(a, b)]
    return a[0] + s * p - d * q, a[1] + s * q + d * p


def gate_y(x):
    a, b = IN[1:3]
    return a[1] + (x - a[0]) * (b[1] - a[1]) / (b[0] - a[0])


# Authoring points for a future interior, with local outward normals.
entries = {}


def entry(k, p, angle, kind):
    entries[k] = dict(
        local_m=[*p, 0.12], ue_cm=ue(*p, 0.12), normal_yaw_deg=yaw + angle, usage=kind
    )


for i, n in ((2, "EastEntrance"), (18, "ParadeEntrance")):
    entry(n, (NEV[i], 0), 90, "street")
entry("VaultWest", (C + 2.10, -6.69), 180, "vestibule")
entry("VaultEast", (C - 2.10, -6.69), 0, "vestibule")


def courtyard(k, a, b, t):
    x, y = IN[a], IN[b]
    entry(
        k,
        coord(x, y, t * math.dist(x, y)),
        90 + math.degrees(math.atan2(y[1] - x[1], y[0] - x[0])),
        "court",
    )


courtyard("GardenHall", 15, 17, (C - IN[15][0]) / (IN[17][0] - IN[15][0]))
courtyard("SphinxSteps", 20, 21, 0.5)
courtyard("EastWing", 6, 8, 0.5)
courtyard("CourtStair", 0, 1, 0.5)
courtyard("Gallery", 1, 2, 0.75)


def collect(project):
    old = json.loads((project / "Saved/East/Build/imported.json").read_text())
    assert old["E17"]["hash"].startswith("6a8de955ac2c")
    assert math.dist(old["E17"]["location"], ue(0, 0)) < 0.2

    def point(tag, i):
        return (*uv(local(modern[tag][i])), 0.055)

    joints = {
        "PoliceBridge": (*uv(local(modern["NEV-bridge"][0][1])), 0.055),
        "Moika": point("quay-1577261399", -2),
        "Nevsky": point("nevsky-766029014", -1),
        "No19": (0, 0, 0.165),
        "Passage": (C, 0, 0.165),
        "Court": (C, -DEPTH, 0.12),
    }
    return dict(
        survey=OUT,
        court=IN,
        entries=entries,
        axes_m={"Nevsky": NEV, "Moika": MOI},
        through=[[C, 0], [C, -DEPTH]],
        frontage_m=[L, M],
        joins={
            k: dict(local_m=v, en_m=en(*v[:2]), ue_cm=ue(*v)) for k, v in joints.items()
        },
    ), {"E17": old["E17"]}
