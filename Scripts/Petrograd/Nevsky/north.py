"""Architectural variations for the north. Metres, late 1917 provisional elevations."""

from math import cos, sin, pi, dist, ceil
from collections import defaultdict

from modules import Wall, Batch, PLASTER, STONE, SLATE, ROAD, GLASS
from palace_forms import solid, rod
from isaac import front
from isaac_landmarks import order, oriented, cross, dome
from instances import repeat_mesh
from north_plan import (
    PASSAGES,
    axis,
    HOUSES,
    outline,
    survey,
    drawing_rings,
    point,
    divide,
    tiles,
    walks,
    garden_point,
)
from north_surfaces import EARTH
from plan_geometry import inside


def portico(w, x, n, gap, z, h, depth, triangle):
    half = 0.5 * (n - 1) * gap + 1.12
    if z > 0.6:
        w.block(x - half, x + half, -0.05, depth + 0.57, -0.1, z, PLASTER, True)
        w.block(x - half - 0.15, x + half + 0.15, 0, depth + 0.9, z - 0.29, z + 0.05, STONE)
        for i in range(n - 1):
            u = x + (i + 1 - n / 2) * gap
            w.block(u - 0.78, u + 0.78, depth + 0.54, depth + 0.60, 0.85, z - 0.83, GLASS)
            w.block(u - 0.045, u + 0.045, depth + 0.59, depth + 0.68, 0.83, z - 0.83, STONE)
            w.block(u - 0.82, u + 0.82, depth + 0.59, depth + 0.68, z - 1.6, z - 1.52, STONE)
            w.block(u - 0.92, u + 0.92, depth + 0.5, depth + 0.78, 0.72, 0.87, STONE)
    else:
        w.block(x - half, x + half, 0, depth + 0.76, -0.07, z, STONE, True)
        w.block(x - half, x + half, depth + 0.76, depth + 1.21, -0.07, z * 0.5, PLASTER, True)
    for i in range(n):
        order(w, x + (i - (n - 1) * 0.5) * gap, depth, z, h, min(0.56, h * 0.058))
    for j, k, d, mat in ((0, 0.22, 0.89, STONE), (0.22, 0.91, 0.64, PLASTER), (0.91, 1.14, 1.0, STONE)):
        w.block(x - half, x + half, -0.1, depth + d, z + h + j, z + h + k, mat)
    if triangle:
        w.pediment(x, z + h + 1.14, half * 2, half * 0.24, depth + 0.89)
    else:
        w.block(x - half + 0.2, x + half - 0.2, -0.25, depth + 0.6, z + h + 1.13, z + h + 2.17, PLASTER)
        w.block(x - half, x + half, -0.25, depth + 0.76, z + h + 2.15, z + h + 2.38, STONE)


def skyline(key, batch, r, h):
    def wall(i, j):
        return Wall(batch, r[i], r[j])

    if key == "D13":
        w = wall(1, 2)
        for x in (14, w.length - 14):
            portico(w, x, 6, 3.54, 4.9, 8.52, 1.84, True)
        portico(w, w.length * 0.5, 12, 3.58, 4.9, 8.52, 2.38, False)
        for i in (0, 1):
            u = w.length * (0.26 + 0.48 * i)
            w.block(u - 3.1, u + 3.1, 0, 0.7, -0.12, 4.6, STONE, True)
            w.block(u - 1.8, u + 1.8, 0.7, 0.74, 0.02, 3.92, GLASS)
            w.block(u - 0.05, u + 0.05, 0.74, 0.77, 0.02, 3.92, SLATE)
    elif key == "D14":
        w = wall(4, 5)
        portico(w, w.length * 0.49, 8, 3.32, 4.25, 8.53, 0.61, True)
        w = wall(10, 26)
        portico(w, w.length * 0.53, 8, 3.58, 4.25, 8.53, 1.35, True)
    elif key == "D06":
        w = Wall(batch, point(1320, 1097), point(1345, 1103))
        for x in (2.5, 8, 17, 22.3):
            w.block(x - 0.52, x + 0.52, -6.8, -5.7, h + 1, h + 5.88, PLASTER)
            w.block(x - 0.64, x + 0.64, -6.92, -5.58, h + 5.67, h + 6.05, STONE)
        w.ring(12.7, -8, h + 4, h + 7, 0.083, 0.05, SLATE)
        w.block(12.63, 13.93, -8.04, -7.96, h + 6.3, h + 6.86, SLATE)
    elif key == "D07":
        w = Wall(batch, point(1369, 967), point(1375, 947))
        portico(w, w.length / 2, 4, 2.6, 0.32, 4.5, 1.3, True)
        dome(w, w.length / 2, -6.5, 6.42, 4.76, 2.58, 10)
    elif key == "D08":
        w = wall(5, 6)
        portico(w, w.length / 2, 4, 2.31, 0.32, 4.02, 1.03, True)
    elif key == "DMarble":
        for i, j in ((0, 1), (8, 9), (11, 0)):
            w = wall(i, j)
            count = round(w.length / 3.78)
            for x in range(count + 1):
                u = x * w.length / count
                w.block(u - 0.45, u + 0.45, -0.58, 0.44, h, h + 1.48, PLASTER)
                w.block(u - 0.55, u + 0.55, -0.66, 0.56, h + 1.46, h + 1.63, STONE)
            w.block(0, w.length, -0.12, 0.08, h, h + 1.1, PLASTER)
            w.block(0, w.length, -0.26, 0.2, h + 1.1, h + 1.23, STONE)
            w.balcony(w.length * 0.5, 5.57, 10.5, 1.41)
    elif key == "DChurch":
        for x, y, z, r in ((1608, 584, 16.9, 6.46), (1589, 582, 21.8, 3.88)):
            w = oriented(batch, point(x, y), -0.32)
            w.ring(0, 0, h - 0.51, z, r, r, PLASTER, 24)
            for i in range(12):
                a = i * pi / 6
                face = oriented(batch, w.at(r * cos(a), r * sin(a), 0)[:2], a - pi / 2)
                face.block(-r * 0.105, r * 0.105, -0.18, 0.03, z - 5.3, z - 1.32, GLASS)
                face.block(-0.04, 0.04, 0.02, 0.1, z - 5.3, z - 1.32, STONE)
            w.ring(0, 0, z - 0.53, z, r + 0.33, r + 0.52, STONE, 24)
            dome(w, 0, 0, z, r + 0.13, r * 0.9, 12)
            w.ring(0, 0, z + r * 0.86, z + r * 0.9 + 1.8, 0.85, 0.7, STONE)
            if r > 5:
                solid(w, 0, 0, z + r * 0.9 + 2.31, 1, 1, 1.22, SLATE, 16)
                cross(w, 0, 0, z + r * 0.9 + 3.3, 2.31)
            else:
                w.ring(0, 0, z + r * 0.9 + 1.8, z + 12, 1.16, 0.045, SLATE)
                cross(w, 0, 0, z + 12, 1.92)
    elif key == "DCourtStables":
        w = wall(15, 16)
        portico(w, w.length / 2, 6, 3.11, 0.42, 8.12, 1.7, True)
        w.ring(14, -8, 9, 13.48, 6.32, 6.32, PLASTER, 24)
        dome(w, 14, -8, 13.48, 6.54, 5.17, 12)
        w.ring(14, -8, 18.63, 20.8, 0.97, 0.72, SLATE)
        cross(w, 14, -8, 20.8, 2.34)
    elif key == "DMil14":
        # The two main levels carry a steep mansard instead of the modern level count.
        w = Wall(batch, point(608, 654), point(587, 638))
        for i in range(5):
            x = (i + 0.5) * w.length / 5
            w.block(x - 0.89, x + 0.89, -2.16, -0.44, h + 0.18, h + 2.56, PLASTER)
            w.block(x - 0.62, x + 0.62, -0.48, -0.41, h + 0.45, h + 2.26, GLASS)
            w.block(x - 0.035, x + 0.035, -0.44, -0.37, h + 0.4, h + 2.27, STONE)
            w.block(x - 1, x + 1, -2.32, -0.32, h + 2.5, h + 2.71, SLATE)
        w.balcony(w.length * 0.5, 5.38, 7.56, 1.22)
    elif key == "DMil21":
        # The 1912 addition belongs to rear wings. Keep the street cornice lower.
        w = Wall(batch, point(542, 649), point(525, 678))
        for d in (3.97, 23.46):
            w.block(0, w.length, d - 2.25, d + 2.25, h - 0.08, h + 3.68, PLASTER)
            w.block(-0.15, w.length + 0.15, d - 2.44, d + 2.44, h + 3.67, h + 4.01, SLATE)
            for i in range(10):
                x = (i + 0.5) * w.length / 10
                for side in (-1, 1):
                    depth = d + side * 2.25
                    w.block(x - 0.74, x + 0.74, depth - 0.037, depth + 0.037, h + 0.85, h + 3.1, GLASS)
                    w.block(x - 0.04, x + 0.04, depth - 0.055, depth + 0.055, h + 0.85, h + 3.1, STONE)
    elif key == "DSalt":
        w = Wall(batch, point(1482, 708), point(1485, 680))
        portico(w, w.length / 2, 6, 3, 0.32, 5.71, 1.44, True)
    elif key == "DStieglitz":
        # Longitudinal glazed vault, 24 x 42 m. Centre and springing are approximate.
        w = oriented(batch, point(1575.2, 634), -1.874)
        for j in range(14):
            for i in range(18):

                def v(a, b):
                    return (-21 + 3 * a, 12 * cos(b * pi / 18), h + 1.54 + 7.86 * sin(b * pi / 18))

                w.plane([v(j, i), v(j + 1, i), v(j + 1, i + 1), v(j, i + 1)], SLATE)
                rod(w, v(j, i), v(j, i + 1), 0.093, STONE)
                if i % 2 == 0:
                    rod(w, v(j, i), v(j + 1, i), 0.055, PLASTER)
                if j in (0, 13):
                    x = -21 if not j else 21
                    w.plane(
                        [(x, 0, h + 1.54), v(0 if not j else 14, i), v(0 if not j else 14, i + 1)][
                            :: 1 if not j else -1
                        ],
                        PLASTER,
                    )
        w.block(-21, 21, -12, 12, h - 0.12, h + 1.55, PLASTER)


def arch(w, center, levels):
    # The opening is also a break in the simple collision.
    h = sum(levels)
    w.opening(center, 3.54, -0.055, 3.89, levels[0], arch=1.1, door=True, through=True)
    w.block(center - 1.77, center + 1.77, -0.32, 0, 2.79, h, STONE, True, False)
    z = levels[0]
    for f in levels[1:]:
        w.panel(center - 1.77, center - 0.83, z, z + f)
        w.panel(center + 0.83, center + 1.77, z, z + f)
        w.panel(center - 0.83, center + 0.83, z, z + 0.78)
        w.opening(center, 1.66, z + 0.78, z + f - 0.73, z + f)
        z += f
    w.block(center - 1.77, center + 1.77, -0.1, 0.35, h - 0.27, h + 0.08, STONE)


def house(key, ref, levels, spacing, style, rise, roof):
    rings = drawing_rings(outline(ref))
    batch = Batch()
    h = sum(levels)
    mouths = []
    for ref_id in PASSAGES.get(key, ()):
        a, b = axis(ref_id)
        tunnel = Wall(batch, point(*a), point(*b))
        for sign in (-1, 1):
            d, e = sorted((sign * 1.77, sign * 2.08))
            tunnel.block(0.09, tunnel.length - 0.09, d, e, -0.2, 4.1, PLASTER, True)
        tunnel.block(0.24, tunnel.length - 0.24, -1.79, 1.79, 3.9, 4.28, STONE, True)
        mouths.extend((point(*a), point(*b)))
    # Merge surveyed nodes along straight window bays, retaining roof outlines.
    for j, ring in enumerate(rings):
        if mouths:
            start = max(
                range(len(ring)),
                key=lambda i: dist(ring[i - 1], ring[i])
                + dist(ring[i], ring[(i + 1) % len(ring)])
                - dist(ring[i - 1], ring[(i + 1) % len(ring)]),
            )
            ring = ring[start:] + ring[:start]
        i = 0
        while i < len(ring):
            a = ring[i]
            last = i + 1
            while last < len(ring):
                d = ring[(last + 1) % len(ring)]
                if dist(a, d) < 0.5 or any(
                    dist(a, p) + dist(p, d) - dist(a, d) > 0.006 for p in ring[i + 1 : last + 1]
                ):
                    break
                last += 1
            b = ring[last % len(ring)]
            w = Wall(batch, a, b)
            outside = point(*w.at(w.length * 0.5, 0.34, 0)[:2])
            shared = not j and any(
                other != ref and inside(outside, outline(other)[0]) for _, other, *_ in HOUSES
            )
            cfg = dict(levels=levels, spacing=spacing if not j else 3.76, style=style if not j else "plain")
            portals = [
                p
                for p in mouths
                if dist(a, p) + dist(p, b) - w.length < 0.008 and min(dist(a, p), dist(b, p)) > 1.8
            ]
            if portals:
                (p,) = portals
                mouths.remove(p)
                center = dist(a, p)
                for lo, hi in ((0, center - 1.77), (center + 1.77, w.length)):
                    front(Wall(batch, w.at(lo, 0, 0)[:2], w.at(hi, 0, 0)[:2]), cfg, True, False, "")
                arch(w, center, levels)
            else:
                front(
                    w,
                    cfg,
                    not shared,
                    w.length > 13 and (j > 0 or w.length > 22 or key in ("D06", "D07", "D08")),
                    "",
                )
            if not shared and w.length < 2.8:
                w.cornice(h)
                w.block(0, w.length, 0, 0.13, -0.13, 0.5, SLATE)
            if not shared and not j and key in ("D06", "DStieglitz", "DMarket", "DChurch"):
                for m in range(round(w.length / spacing) + 1):
                    x = m * w.length / max(1, round(w.length / spacing))
                    w.block(x - 0.168, x + 0.168, -0.05, 0.28, 0.46, h - 0.27, STONE)
            i = last
    assert not mouths, (key, mouths)
    roof(batch, rings, h, rise, key == "DMil14")
    skyline(key, batch, rings[0], h)
    return batch


def sculpture(key):
    b = Batch()
    w = oriented(b, point(*survey()[key]), -0.56)
    seated = key == "D09"
    z = 3.55 if seated else 4.65
    w.block(-2, 2, -2, 2, -0.15, 0.42, STONE, True)
    w.block(-1.78, 1.78, -1.78, 1.78, 0.41, 0.8, PLASTER, True)
    if seated:
        w.block(-1.51, 1.51, -1.51, 1.51, 0.79, z, SLATE, True)
        w.block(-1.64, 1.64, -1.64, 1.64, z - 0.22, z, STONE)
        w.block(-0.82, 0.82, -0.79, 0.31, z, z + 1.23, SLATE)
        solid(w, 0, 0, z + 1.65, 0.71, 0.61, 0.89)
        solid(w, 0, 0.19, z + 2.76, 0.36, 0.33, 0.42)
        for side in (-1, 1):
            rod(w, (0.36 * side, 0, z + 1.23), (0.56 * side, 0.97, z + 0.97), 0.33)
            rod(w, (0.56 * side, 0.97, z + 0.97), (0.54 * side, 1.12, z + 0.14), 0.23)
            rod(w, (0.62 * side, 0.12, z + 2.04), (0.56 * side, 0.91, z + 1.38), 0.2)
        w.block(-0.43, 0.43, 0.69, 1.22, z + 1.27, z + 1.4, STONE)
    else:
        w.ring(0, 0, 0.75, z, 1.4, 1.23, PLASTER, 24)
        w.ring(0, 0, z - 0.27, z, 1.53, 1.53, SLATE, 24)
        w.block(-1.09, 1.09, -1.09, 1.09, 0.75, z, STONE, True, False)
        solid(w, 0, 0, z + 2.07, 0.51, 0.36, 0.81)
        solid(w, 0, 0, z + 3.15, 0.25, 0.25, 0.34)
        for s in (-1, 1):
            rod(w, (0.21 * s, 0, z + 1.64), (0.49 * s, s * 0.35, z + 0.05), 0.19)
            rod(w, (s * 0.33, 0, z + 2.55), (s * 0.9, 0.27, z + 2.55 + s * 0.53), 0.14)
        rod(w, (0.9, 0.27, z + 3.08), (1.14, 0.24, z + 4.57), 0.048)
        solid(w, -0.91, 0.37, z + 1.83, 0.56, 0.11, 0.73)
    return b


def winter_tree():
    b = Batch()
    w = oriented(b, (0, 0), 0)
    w.block(-0.18, 0.18, -0.18, 0.18, -0.16, 4, SLATE, True, False)
    w.ring(0, 0, -0.17, 0.77, 0.45, 0.29, SLATE, 8)
    w.ring(0, 0, 0.76, 4.78, 0.29, 0.2, SLATE, 8)
    rod(w, (0, 0, 4.67), (0.31, 0.18, 10.38), 0.175)
    for i in range(10):
        a = i * 2.399
        z = 3.24 + i * 0.62
        radius = 2.3 - 0.08 * i + 0.5 * sin(a * 3)
        elbow = (radius * 0.66 * cos(a), radius * 0.66 * sin(a), z + 1.95)
        rod(w, (0.03 * max(z - 5, 0), 0.02 * max(z - 5, 0), z), elbow, 0.132 - 0.006 * i)
        for sign in (-1, 1):
            t = a + 0.35 * sign
            fork = (1.19 * radius * cos(t), 1.19 * radius * sin(t), z + 3.57 + 0.56 * sign)
            rod(w, elbow, fork, 0.083 - 0.003 * i)
            for d in (-0.42, 0.37):
                rod(w, fork, (fork[0] + cos(t + d), fork[1] + sin(t + d), fork[2] + 1.4 + d), 0.037)
    return b


def fence(w, high):
    h = 2.91 if high else 1.98
    w.block(0, w.length, -0.23, 0.23, -0.19, 0.41, PLASTER)
    w.block(0, w.length, -0.08, 0.08, -0.14, h, STONE, True, False)
    for z in (0.47, h - 0.37, h - 0.15):
        w.block(0, w.length, -0.065, 0.065, z, z + 0.08, SLATE)
    n = ceil(w.length / 5.87)
    for i in range(n + 1):
        x = i * w.length / n
        if high:
            w.ring(x, 0, 0, h + 0.25, 0.4, 0.32, PLASTER, 10)
            w.ring(x, 0, h + 0.24, h + 0.37, 0.48, 0.48, STONE, 10)
            w.ring(x, 0, h + 0.37, h + 0.78, 0.26, 0.12, STONE, 10)
        else:
            w.block(x - 0.105, x + 0.105, -0.13, 0.13, 0.41, h + 0.16, SLATE)
        if i < n:
            bars = ceil(w.length / n / 0.237)
            for j in range(1, bars):
                t = x + w.length * j / (bars * n)
                w.block(t - 0.024, t + 0.024, -0.024, 0.024, 0.4, h + 0.1, SLATE)


def gardens(export, slab, xyz):
    groups = defaultdict(Batch)
    trees = defaultdict(list)
    result = {}
    data = survey()
    for prefix, rings in (("DField", data["D02"]), ("DGarden", [data["D03"][0], data["D04"][0]])):
        for (x, y), rs in tiles(rings):
            slab(groups[f"{prefix}{x}_{y}"], drawing_rings(rs), -0.067, -0.012, EARTH, False)

    def bed(e, n):
        return groups[f"DGarden{int(e//128)}_{int(n//128)}"]

    for i, (a, b, width) in enumerate(walks()):
        # Split long walks at streaming cell boundaries.
        for xy, start, end in divide([a, b]):
            w = Wall(groups[f"DGarden{xy[0]}_{xy[1]}"], point(*start), point(*end))
            w.block(0, w.length, -width / 2, width / 2, -0.08, 0.001 + min(i, 5) * 0.001, PLASTER)
    for a, b in zip(data["D04"][0], data["D04"][0][1:] + data["D04"][0][:1]):
        w = Wall(bed(*a), point(*a), point(*b))
        w.block(-0.045, w.length + 0.045, -0.38, 0.38, -1.36, 0.17, STONE, True)
        w.block(0, w.length, -0.29, 0.29, 0.16, 0.28, PLASTER)
    # Gates are interruptions in the collision as well as in the bars.
    for a, b, holes, high in ((3, 16, (0.08, 0.73), False), (25, 36, (0.22, 0.77), True)):
        p, q = data["D03"][0][a], data["D03"][0][b]
        length = dist(p, q)
        start = 0
        for stop in [*(f * length - 4.1 for f in holes), length]:

            def pos(t):
                return tuple(x + t / length * (y - x) for x, y in zip(p, q))

            for xy, u, v in divide([pos(start), pos(stop)]):
                fence(Wall(groups[f"DGarden{xy[0]}_{xy[1]}"], point(*u), point(*v)), high)
            start = stop + 8.2
    # Chapel on the central axis of the Neva fence, massing only.
    a, b = data["D03"][0][25], data["D03"][0][36]
    w = Wall(bed(1229, 1103), point(*a), point(*b))
    x = w.length / 2
    w.block(x - 4, x + 4, -7, 0.6, -0.15, 6.6, PLASTER, True)
    w.block(x - 4.32, x + 4.32, -7.2, 0.89, 6.51, 7.03, STONE)
    for j in (-2.53, 0, 2.53):
        w.block(x + j - 0.68, x + j + 0.68, 0.58, 0.67, 0.46, 4.89, GLASS)
        w.pediment(x + j, 5.04, 2.1, 0.94, 0.9)
    w.ring(x, -3.3, 7, 10.85, 4.64, 1.47, SLATE, 8)
    w.ring(x, -3.3, 10.85, 12.58, 1.54, 1.49, PLASTER, 8)
    solid(w, x, -3.3, 13.47, 1.62, 1.62, 1.52, SLATE, 16)
    cross(w, x, -3.3, 14.88, 1.82)
    # Burial area only, without the memorial built after 1917.
    w = oriented(groups["DField8_5"], point(1094, 700), -0.61)
    for x in (-17, 17):
        for j in (-1, 1):
            w.block(x - 1.6, x + 1.6, 9 * j - 6.8, 9 * j + 6.8, -0.06, 0.37, ROAD, True)

    def tree(e, n):
        seq = trees[f"DAlley{int(e//160)}_{int(n//160)}Trees"]
        seq.append(
            (*point(e, n), 0, round((e + n * 7) % 360, 2), round(0.83 + 0.24 * abs(sin(e * 7 + n)), 3))
        )

    for u in (-6, 6, 36, 50, 82, 94, 126, 138, 169, 181, 212):
        for v in range(12, 584, 9):
            if min(abs(v - k) for k in (83, 150, 228, 315, 399, 458, 511, 555)) < 5:
                continue
            if (
                v < 90
                and 5 < u < 82
                or v >= 549
                and u >= 169
                or 392 < v < 440
                and u >= 181
                or 470 < v < 505
                and 128 < u < 165
                or u > 11
                and v < 27
            ):
                continue
            p = garden_point(u, v)
            if inside(p, data["D03"][0]) and inside(garden_point(u + 6, v), data["D03"][0]):
                tree(*p)
    # Palace approach with an open centre line from the pavilions.
    w = Wall(groups["DParade"], point(1506, 102), point(1441, 291))
    for sign in (-1, 1):
        a, b = sorted((sign * 11, sign * 31))
        for lo, hi in ((19, 85), (91, 129), (170, 186)):
            w.block(lo, hi, a, b, -0.06, -0.003, EARTH)
            for d in (a, b):
                w.block(lo, hi, d - 0.11, d + 0.11, -0.06, 0.13, STONE, True)
            for t in range(lo + 4, hi - 2, 9):
                tree(*point(*w.at(t, sign * 24, 0)[:2]))
        fence(Wall(w.b, w.at(17, sign * 10, 0)[:2], w.at(17, sign * 31, 0)[:2]), False)
    for k, b in sorted(groups.items()):
        result[k] = export(k, b, b.verts[0][:2])
    model = winter_tree()
    for k, locations in sorted(trees.items()):
        result[k] = repeat_mesh(export, xyz, k, model, locations)
    return result


def district(export, roof, slab, xyz):
    out = {}
    for key, ref, name, levels, spacing, style, rise in HOUSES:
        b = house(key, ref, levels, spacing, style, rise, roof)
        out[key] = export(key, b, point(*outline(ref)[0][0]))
    for key in ("D09", "D23"):
        out[key] = export(key, sculpture(key), point(*survey()[key]))
    out.update(gardens(export, slab, xyz))
    return out
