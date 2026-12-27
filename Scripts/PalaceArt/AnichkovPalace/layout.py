"""Nevsky drawing metres, PA conversion to cm. Local fbx -Y is +Y in UE."""

from pathlib import Path
import json
from math import *

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "Saved/AnichkovPalace"
DOC = ROOT / "Docs/Historical/AnichkovPalace"
DEST = "/Game/Environment/PalaceArt/AnichkovPalace"
DEMO = DEST + "/Demo/AP17_Ensemble"
survey = json.loads(Path(__file__).with_name("survey.json").read_text())
ANGLE = 103.3


def survey_point(x, y, z):
    a = radians(13.3)
    x -= 200
    y -= 26
    return [
        round(100 * t, 5)
        for t in (-sin(a) * x - cos(a) * y, cos(a) * x - sin(a) * y, z)
    ]


point = survey_point


def rows(placements):
    for zone, k, x, y, z, a, sx in placements:
        yield dict(
            id=k,
            zone=zone,
            at=point(x, -y, z),
            yaw=round(ANGLE - degrees(a), 7),
            scale=[round(sx, 7), 1, 1],
        )


def routes():
    # z is the theoretical support height above the city, never eye height.
    walk = {
        "Nevsky": [
            (1646.78, 44),
            (1646.78, 82),
            (1641.4, 112.21),
            (1645.67, 151),
            (1645.67, 183),
            (1651, 213),
        ],
        "Quay": [
            (1750, 112.02),
            (1732, 112.02),
            (1715, 112.07),
            (1635.7, 112.09),
            (1635.4, 97),
            (1621.82, 97),
            (1621.65, 112.5),
        ],
        "Carriage": [(1622, 89), (1621.82, 103.75), (1621.65, 121.57), (1622, 135)],
        "NorthCourt": [(1679.8, 112), (1680, 82.01), (1720, 82.01), (1720, 109.64)],
        "SouthCourt": [(1680, 112), (1680, 148), (1713, 148), (1713, 112)],
        "ServiceGate": [
            (1747, 176.86),
            (1732.09, 176.132),
            (1720, 174.59),
            (1697, 174.13),
            (1647, 173.08),
        ],
        "Stables": [
            (1697, 173.85),
            (1696, 196),
            (1681, 197),
            (1681, 210),
            (1707, 210),
            (1707, 195),
            (1696, 196),
        ],
        "Rear": [
            (1651, 213),
            (1657.03, 220),
            (1657.03, 241),
            (1693, 241.55),
            (1724, 244.23),
        ],
        "PowerLane": [(1657.03, 241), (1656.9, 261), (1656, 273), (1619, 273)],
        "Arcade": [(1638, 112.55), (1621.65, 112.55)],
        "GardenEntry": [
            (1576, 51),
            (1573.88, 59.266),
            (1570, 69),
            (1556, 69),
            (1533, 74),
            (1520.24, 79),
            (1519.57, 112.26),
        ],
        "Rossi": [
            (1490, 112.22),
            (1503.12, 112.22),
            (1519.57, 112.26),
            (1569, 111.84),
            (1586.55, 111.61),
        ],
        "SouthLoop": [
            (1519.57, 112.26),
            (1519.4, 142.33),
            (1529.3, 147.45),
            (1529.28, 166.68),
            (1519.23, 177.68),
            (1517.78, 198),
            (1524, 207),
            (1542, 219),
            (1562, 222),
            (1580, 217),
            (1600, 200),
            (1598, 181),
            (1580, 163),
            (1529.28, 160.2),
        ],
    }
    out = {k: [(*p, 0) for p in line] for k, line in walk.items()}
    out.update(
        GardenStairs=[
            (1586.55, 111.61, 0),
            (1589.87, 111.61, 0),
            (1590.20, 111.61, 0.16),
            (1591.37, 111.61, 0.16),
        ],
        ParadeDoor=[
            (1621.73, 112.51, 0),
            (1618.898, 112.51, 0),
            (1617.834, 112.51, 0),
            (1617, 112.51, 0),
        ],
    )
    for k, x, y in [
        ("RossiNorthStairs", 1516.92, 67.18),
        ("RossiSouthStairs", 1517.56, 158.71),
    ]:
        x += 5.86 * cos(pi / 10)
        out[k] = [(x + 4.8, y, 0), (x + 2.403, y, 0), (x + 0.68, y, 0.876)]
    return out


def probes():
    return [
        ("Residence", (1590, 92, 1), (1597, 92, 1)),
        ("Portico", (1587, 109.68, 1.58), (1592, 109.68, 1.58)),
        ("Entry", (1631, 110.92, 1.6), (1625, 110.92, 1.6)),
        ("NorthOffice", (1701, 53, 1.4), (1701, 65, 1.4)),
        ("SouthOffice", (1701, 173, 1), (1701, 164, 1)),
        ("Stables", (1701, 239, 2), (1701, 230, 2)),
        ("ServiceArc", (1629, 195, 1), (1620, 195, 1)),
        ("Power", (1633, 243, 1), (1633, 254, 1)),
        ("Laundry", (1634, 242, 1), (1634, 232, 1)),
        ("RearWing", (1680, 244, 1.7), (1680, 254, 1.7)),
        ("RossiNorth", (1512, 52, 1.5), (1512, 61, 1.5)),
        ("RossiSouth", (1512, 144, 1.5), (1512, 154, 1.5)),
        ("Boundaries", (1540, 51, 1.67), (1540, 60, 1.67)),
        ("Railing", (1496, 92, 1.65), (1507, 92, 1.65)),
        ("Gatehouse", (1651.33, 51, 1.65), (1651.33, 65, 1.65)),
    ]


def views():
    def view(p, q, f):
        x, y, z = [a - b for a, b in zip(q, p)]
        return (
            point(*p),
            ANGLE + degrees(atan2(y, x)),
            degrees(atan2(z, hypot(x, y))),
            f,
        )

    return dict(
        Nevsky=view((1671, 16, 1.67), (1629, 71, 9.52), 61),
        Garden=view((1554, 113.1, 1.67), (1593.5, 111.51, 8.85), 79),
        Parade=view((1652.72, 82.96, 1.67), (1620.16, 111.41, 8.67), 85),
        Fontanka=view((1782, 75, 1.67), (1737, 113, 6.12), 83),
        Rossi=view((1479, 101, 1.67), (1509.2, 70, 4.14), 81),
        Top=view((1655, -12, 353), (1616, 155, 1), 78),
        Far=view((1949, -103, 57), (1622, 140, 6), 54),
    )


def joins():
    routes_here = routes()
    return dict(
        road={
            k: point(*routes_here[k][0])
            for k in ["Nevsky", "Quay", "ServiceGate", "GardenEntry", "Rossi"]
        },
        gates=dict(
            Nevsky=point(1646.78, 57.737, 0),
            Quay=point(1736.4, 112.02, 0),
            ServiceGate=point(1732.09, 176.132, 0),
            GardenEntry=point(1573.88, 59.266, 0),
            Rossi=point(1503.12, 112.22, 0),
            StableYard=point(1645.67, 164.516, 0),
        ),
        bridge_west=[point(*p, 0) for p in survey["Bridge"][:6]],
        shore=[point(*p, 0) for p in survey["Bank"]],
        routes={k: [point(*p) for p in route] for k, route in routes_here.items()},
        interior_reserves=[
            dict(
                purpose=purpose,
                entry_cm=point(*entry),
                centre_cm=point(*centre),
                clear_box_m=box,
                yaw=ANGLE,
            )
            for purpose, entry, centre, box in [
                (
                    "Vestibule",
                    (1616.09, 112.54, 0),
                    (1611.1, 112.48, 2.88),
                    (8, 12, 4.6),
                ),
                (
                    "Garden",
                    (1593.4, 111.59, 0.16),
                    (1598.61, 111.65, 2.84),
                    (8, 11, 4.2),
                ),
                ("Enfilade", (1604.7, 99, 5.51), (1604.7, 111, 8.26), (15, 52, 5.32)),
                (
                    "WinterGarden",
                    (1616.1, 112.5, 5.93),
                    (1621.62, 112.63, 8.44),
                    (9.2, 15.2, 4.99),
                ),
                (
                    "Cabinet",
                    (1702, 74.51, 0.16),
                    (1702.1, 65.72, 2.58),
                    (32, 13.4, 4.61),
                ),
            ]
        ],
    )


def service_bounds():
    return [
        ("Laundry", 1606.09, 221.829, 1653.57, 235.12),
        ("Power", 1601.62, 248.21, 1650.28, 267.896),
    ]
