"""Shared-shore tiles, quays and open bridgeheads of the northern district."""

from collections import defaultdict
from math import ceil, dist
from modules import Batch, Wall, STONE, SLATE, ROAD, PLASTER, RIVER
from north_plan import BRIDGES, TILE, geography, tiles, point, divide, drawing_rings, road_axes, strip


PAVING, EARTH = 6, 7


def bridge(ring, slab, key, sides=None):
    batch = Batch()
    slab(batch, [ring], -0.55, 0.045, PAVING, True)
    a, b, _ = sides or BRIDGES[key]
    spans = 3 if sides or key == "D20" else 1
    stone = key in ("D18", "D19", "D20")
    for start, end in (a, b):
        w = Wall(batch, ring[start], ring[end])
        side = (
            1
            if (ring[b[0] if start == a[0] else a[0]][1] - w.y) * w.c
            - (ring[b[0] if start == a[0] else a[0]][0] - w.x) * w.s
            > 0
            else -1
        )
        L = w.length

        def rail(x0, x1, d0, d1, z, h, mat, collision=False):
            u, v = sorted((side * d0, side * d1))
            w.block(x0, x1, u, v, z, h, mat, collision)

        # A continuous raised footway and a simple collision strip for the parapet.
        rail(0, L, -0.03, min(1.7, L * 0.095), -0.25, 0.135, STONE, True)
        rail(0, L, 0, 0.4, 0.13, 0.36, STONE, True)
        if stone:
            rail(0, L, 0.05, 0.35, 0.36, 1.05, PLASTER, True)
            rail(0, L, 0, 0.4, 1.05, 1.17, STONE)
        else:
            rail(0, L, 0.12, 0.28, 1.08, 1.19, SLATE)
            rail(0, L, 0.14, 0.26, 0.48, 0.54, SLATE)
            w.block(0, L, -0.17, 0.17, 0.13, 1.18, STONE, True, False)
            count = ceil(L / 0.38)
            for i in range(count):
                x = (i + 0.5) * L / count
                rail(x - 0.029, x + 0.029, 0.16, 0.24, 0.35, 1.09, SLATE)
        for i in range(spans + 1):
            x = L * i / spans
            rail(x - 0.42, x + 0.42, -0.22, 0.62, -3.66, 1.38, STONE, True)
            rail(x - 0.5, x + 0.5, -0.3, 0.7, 1.37, 1.55, PLASTER)
            if not stone and not sides:
                w.ring(x, side * 0.20, 1.54, 4.52, 0.1, 0.063, SLATE, 10)
                w.ring(x, side * 0.20, 4.52, 5.08, 0.22, 0.33, STONE, 6)
                w.ring(x, side * 0.20, 5.08, 5.4, 0.36, 0.025, SLATE, 6)
        for i in range(spans):
            for j in range(24):

                def pier(t):
                    return L * (i + t) / spans, -0.65 - 2.85 * (2 * t - 1) ** 2

                x, z = pier(j / 24)
                y, h = pier((j + 1) / 24)
                for d in (-0.04, 0.34):
                    pts = [(x, d * side, z), (y, d * side, h), (y, d * side, -0.15), (x, d * side, -0.15)]
                    w.plane(pts if (d > 0) == (side < 0) else pts[::-1], STONE if stone else SLATE)
                w.plane(
                    [(x, -0.04 * side, z), (x, 0.34 * side, z), (y, 0.34 * side, h), (y, -0.04 * side, h)],
                    SLATE,
                )
    return batch


def quay(w):
    # Carry the visible face below water. No duplicated collision under the street.
    w.block(-0.018, w.length + 0.018, -0.22, 0.22, -3.85, 0.13, PLASTER, True)
    w.block(-0.02, w.length + 0.02, -0.31, 0.31, 0.12, 0.29, STONE)
    w.block(0, w.length, -0.16, 0.16, 0.28, 0.98, SLATE, True)
    w.block(-0.015, w.length + 0.015, -0.24, 0.24, 0.97, 1.08, STONE)
    count = max(1, round(w.length / 2.5))
    for j in range(count):
        x = w.length * j / count
        w.block(x - 0.08, x + 0.08, -0.20, 0.20, 0.27, 0.99, STONE)


def surfaces(export, slab, open_simeon=False, open_trinity=False):
    assert not (open_trinity and open_simeon)
    select = {(7, 7), (7, 8)} if open_trinity else {(13, 0)} if open_simeon else None
    out = {}
    groups = defaultdict(Batch)

    def cell(prefix, xy):
        return groups[(prefix, *xy)]

    land, water, banks = geography()
    for prefix, polys in (("DGround", land), ("DWater", water)):
        wet = prefix == "DWater"
        for index, polygon in enumerate(polys):
            for xy, rings in tiles(polygon):
                if select and (wet or xy not in select): continue
                b = cell(prefix, xy)
                level = (-1.1 if index == 4 else -3.50) if wet else -0.035
                slab(
                    b,
                    drawing_rings(rings),
                    level - (0.08 if wet else 0.45),
                    level,
                    RIVER if wet else ROAD,
                    not wet,
                )
    if open_simeon:
        from continuous_plan import DECKS, surveyed
        deck = surveyed(DECKS['C'][0])
        mouths = [(deck[:7]),deck[7:]]
    for line in banks:
        for xy, a, b in divide(line):
            if select and xy not in select:
                continue
            if open_trinity:
                from peterside import near_bridge
                if near_bridge(a, b):
                    continue
            if open_simeon:
                # These segments coincide with the two short sides of the surveyed deck.
                if any(any(dist(a,p)<.01 for p in side) and any(dist(b,p)<.01 for p in side) for side in mouths):
                    continue
            quay(Wall(cell("DGround", xy), point(*a), point(*b)))
    for i, (_, line, width) in enumerate(road_axes()):
        for xy, rings in tiles([strip(line, width)]):
            # Streets cross at slightly staggered heights. Sidewalks stop at junctions.
            if select and xy not in select: continue
            surface = cell("DGround", xy)
            slab(surface, drawing_rings(rings), -0.09, 0.012 + 0.002 * (i % 6), PAVING, False)
        for side in (-1, 1):
            for a, b in zip(line, line[1:]):
                L = dist(a, b)
                if L < 18:
                    continue
                ends = [tuple(x + (y - x) * t for x, y in zip(a, b)) for t in (6 / L, 1 - 6 / L)]
                for xy, p, q in divide(ends):
                    if select and xy not in select: continue
                    w = Wall(cell("DGround", xy), point(*p), point(*q))
                    d = side * width * 0.5
                    w.block(0, w.length, *sorted((d, d + side * 2.15)), -0.12, 0.106, PLASTER, True)
                    w.block(0, w.length, d - 0.115, d + 0.115, 0.08, 0.14, STONE)
    # Keep both B approach pivots. These carry the detailed pavement at each abutment.
    from castle import approach_lines

    for i, (name, paths) in enumerate(() if select else approach_lines().items()):
        batch = Batch()
        _, line, width = road_axes()[i]
        a, b = line[0], line[1]
        w = Wall(batch, point(*a), point(*b))
        w.block(0, w.length, -width / 2, width / 2, -0.21, 0.041 - i * 0.005, PAVING, True)
        out[name] = export(name, batch, paths[0][0])
    for (prefix, x, y), batch in sorted(groups.items()):
        key = f"{prefix}{x}_{y}".replace("-", "N")
        out[key] = export(key, batch, point(x * TILE, y * TILE))
    return out
