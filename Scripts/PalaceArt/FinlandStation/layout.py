"""Station section in the industrial_a survey. u increases along the rails towards the Neva."""

from pathlib import Path
from math import *
import json

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "Saved/FinlandStation"
DOC = ROOT / "Docs/Historical/FinlandStation"
DEST = "/Game/Environment/PalaceArt/FinlandStation"
DEMO = DEST + "/Demo/FS17_Terminal"
SHEET = "Scripts/Petrograd/Nevsky/industrial_a.json"
survey = json.loads((ROOT / SHEET).read_text())
rails = survey["rails"]
(e, n), (j, k) = rails[0][:2]
length = hypot(j - e, k - n)
s, c = (j - e) / length, (k - n) / length
ANGLE = degrees(atan2(-s, -c))
E0, N0 = e - 22.6 / c, n


def en(u, v):
    return E0 - s * u + c * v, N0 - c * u - s * v


def section(e, n):
    return -(e - E0) * s - (n - N0) * c, (e - E0) * c - (n - N0) * s


def point(u, v, z=0):
    e, n = en(u, v)
    return [round(100 * t, 5) for t in (n + 71.3125981298256, e - 188.6544813885266, z)]


def local(x, y, z):
    return *section(y / 100 + 188.6544813885266, x / 100 - 71.3125981298256), z / 100


def rows(placements):
    for zone, key, u, v, z, a, sx, *pitch in placements:
        yield dict(
            zone=zone,
            id=key,
            at=point(u, v, z),
            yaw=round((ANGLE - degrees(a) + 180) % 360 - 180, 7),
            scale=[sx, 1, 1],
            pitch=pitch[0] if pitch else 0,
        )


def track(i):
    a, b = rails[i][:2]
    u, v = section(*b)
    w, y = section(*a)
    assert abs(y - v) < 1e-7
    return u, v, 258 if i < 2 else 93


def paths():
    return {
        f"T{i+1}": [point(u, v, 0.065) for u in [start, section(*rails[i][0])[0], end]]
        for i in range(6)
        for start, v, end in [track(i)]
    }


def views():
    def aim(p, q, f):
        o = point(*p)
        x, y, z = [a - b for a, b in zip(point(*q), o)]
        return o, degrees(atan2(y, x)), degrees(atan2(z, hypot(x, y))), f

    return dict(
        Square=aim((60, -32, 1.67), (18, 0, 5.3), 76),
        Tickets=aim((-4.3, 0.46, 2.13), (0.2, 5.6, 2.54), 77),
        Platform=aim((49, 18.3, 2.12), (25, 23.2, 2.95), 76),
        Waiting=aim((-29.8, 13.8, 2.15), (-25, 5.6, 2.4), 86),
        Shed=aim((95, 25, 1.67), (55, 25, 5.3), 67),
        Top=aim((83, -116, 209), (17, 15, 0), 75),
        Far=aim((-174, -39, 31), (-17, 7, 5), 39),
    )


def routes():
    def flat(*p, z=0.5):
        return [(*q, z) for q in p]

    return dict(
        arrival=[
            (0, -32, 0),
            (0, -6, 0),
            (0, -4.5, 0.5),
            *flat((0, -2), (0, 2.8), (4, 2.8), (4, 12), (4, 18), (68, 18)),
        ],
        ticket=flat((-17, 2.5), (-4, 2.5), (0, 3.8)),
        waiting=flat((0, 2.5), (-24, 2.5), (-26.43, 2.5), (-26.43, 18), (-68, 18)),
        buffet=flat((9, 2.5), (26.43, 2.5), (26.43, 18)),
        telegraph=flat((10, 2.5), (10, 8.7), (10, 11.8), (19, 11.8), (19, 18)),
        baggage=flat((-10, 2.5), (-10, 11.8), (-19, 11.8), (-19, 18)),
        staff=flat((19, 18), (4, 18), (4, 10), (-4, 10), (-4, 18), (-19, 18)),
        north=[
            (-40.625, -10, 0),
            (-40.625, -4, 0),
            (-40.625, -2.5, 0.5),
            *flat((-40.625, 6), (-40.625, 18)),
        ],
        south=[
            (40.625, -10, 0),
            (40.625, -4, 0),
            (40.625, -2.5, 0.5),
            *flat((40.625, 6), (40.625, 18)),
        ],
        cross=[
            (60, 18, 0.5),
            (77, 18, 0.5),
            (81, 18, 0),
            (81, 31.43, 0),
            (77, 31.43, 0.5),
            (-61, 31.43, 0.5),
        ],
        finnsky=flat((-6, -74), (-6, -8), (0, -8), z=0),
        forecourt=flat((-75, -9), (75, -9), (101, -10), z=0),
        lower_yard=flat((101, -10), (128, -10), (227, -10), (227, 15), (148, 15), z=0),
    )


def probes():
    return [
        ("Tall", (-47, -5, 1.8), (-47, 1, 1.8)),
        ("Island", (1, 5, 1.4), (1, 7, 1.4)),
        ("Parcels", (-16, 7, 1.4), (-16, 9, 1.4)),
        ("H2", (35, 19, 2.4), (35, 23, 2.4)),
        ("H2", (35, 19, 1.05), (35, 23, 1.05)),
        ("Warehouse", (150, -7, 1), (150, -18, 1)),
        ("Railings", (52, 9, 1), (52, 13, 1)),
        ("Bench", (-24, 6, 1), (-22, 6, 1)),
    ]


def lamps():
    return [
        (u, v, 4.4 if v != 18.8 else 4.9)
        for u, v in [
            (0, 2.1),
            (0, 11),
            (-13, 3),
            (13, 3),
            (-26, 7.6),
            (26, 7.6),
            (-14, 11),
            (14, 11),
            (-40.625, 7),
            (40.625, 7),
        ]
        + [(u, 18.8) for u in (-48, -16, 16, 48)]
    ]


def joins():
    return dict(
        historical_lane_cm=[point(-6, v) for v in [-75, -39, -12, -8]],
        roads_cm={
            name: point(*section(*p))
            for name, p in [
                ("Simbirskaya", (2430, 2005)),
                ("Finnsky", (2425, 2003)),
                ("Botkinskaya", (2407, 2275)),
            ]
        },
        gates_cm=[point(x, y, 0.5) for x, y in [(-40.625, -2), (0, -4), (40.625, -2)]],
        tracks_cm=paths(),
        platform_edges_cm=[
            [point(x, y, 0.5) for x in (-77, 77)] for y in [20.85, 30.30, 32.80]
        ],
        routes_cm={k: [point(*p) for p in v] for k, v in routes().items()},
        markers=[
            dict(name=k, zone=zone, at=point(x, y, z))
            for zone, k, x, y, z in [
                ("Stock", "H2.Smoke", 38, 22.6, 4.32),
                ("Stock", "H2.SteamLeft", 37.55, 21.56, 0.74),
                ("Stock", "H2.SteamRight", 37.55, 23.64, 0.74),
                ("Stock", "H2.RunningGear", 34.8, 22.6, 0.85),
                ("Yard", "T1.Arrival", 40, 22.6, 0.065),
                ("Yard", "T1.Brake", -105, 22.6, 0.065),
                ("Yard", "T2.Pass", -10, track(1)[1], 0.065),
                ("Yard", "Sound.Canopy", 10, 24, 7),
                ("Halls", "Sound.Vestibule", 0, -2, 3.4),
                ("Halls", "Sound.Tickets", 0, 4, 3.5),
                ("Halls", "Passengers", -17, 2.5, 0.5),
                ("Yard", "Porters", -19, 18, 0.5),
                ("District", "Cabs", -29, -18, 0),
            ]
        ],
    )
