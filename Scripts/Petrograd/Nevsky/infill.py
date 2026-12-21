"""Generate blocks on the existing city ground. Each lot owns its gates, court and roof."""

from collections import defaultdict
from math import ceil, dist, pi, sin, cos

from infill_plan import LOTS, walls, streets, tunnels, gate_axis, apron, edge_support, quarter_ground, quarter_roads
from north_plan import point, strip, TILE
from modules import Wall, Batch, PLASTER, STONE, SLATE, GLASS
from north import arch, portico
from north_surfaces import PAVING, EARTH
from isaac import front
from isaac_landmarks import cross, dome
from plan_geometry import inside, edges


def drawn(loop):
    return [point(*xy) for xy in loop]


def shared_height(key, wall):
    # Cull only faces behind a verified, continuous party wall. Preserve the top step.
    samples = [point(*wall.at(wall.length * t, 0.12, 0)[:2]) for t in (0.04, 0.35, 0.65, 0.96)]
    for other, cfg in LOTS.items():
        # Neighbours added later must never change a delivered mesh hash.
        if other == key or (other.startswith("FBlock") and not key.startswith("FBlock")):
            continue
        r = walls(other)[0]
        if dist(samples[0], r[0]) > 195:
            continue
        if all(inside(p, r) for p in samples):
            return sum(cfg["levels"])
    return 0


def shop(w, cfg, corner=False, entrance=False):
    """The Guards' department store has deep rectangular glazing between vertical piers."""
    n = max(1, round(w.length / cfg["spacing"]))
    h = sum(cfg["levels"])
    step = w.length / n
    w.block(0, w.length, -0.32, 0, -0.15, h, PLASTER, True, False)
    for i in range(n):
        cx = (i + 0.5) * step
        half = step * 0.401
        z = 0
        for j, level in enumerate(cfg["levels"]):
            door = not j and (entrance if corner else i in (1, n // 2, n - 2))
            bot = z + (0.02 if door else 0.54)
            head = z + level - 0.52
            w.panel(cx - half, cx + half, z, bot, mat=SLATE if not j else PLASTER)
            w.opening(
                cx,
                half * 2,
                bot,
                head,
                z + level,
                arch=0.52 if corner and j == 4 else 0,
                door=door,
                trim=False,
                divs=2 if corner else 3,
            )
            z += level
        for d in (-1, 1):
            x, y = sorted((cx + d * half, cx + d * step / 2))
            w.panel(x, y, 0, h)
    for i in range(n + 1):
        x = i * step
        size = 0.12 if corner else 0.27
        w.block(x - size, x + size, -0.11, 0.41, 0, h + 0.5, STONE)
        w.block(x - size - 0.1, x + size + 0.1, -0.06, 0.53, h - 0.61, h + 0.07, STONE)
    if corner:
        w.block(0, w.length, 0.02, 0.89, 4.76, 4.98, STONE)
        w.block(0, w.length, 0.02, 0.39, 10.45, 10.76, STONE)
    w.cornice(h)


def accents(batch, key, h):
    r = drawn(walls(key)[0])

    def edge(i):
        return Wall(batch, r[i], r[(i + 1) % len(r)])

    if key == "FGuards":
        w = edge(13)
        x, y = w.length - 2.7, -3.42
        w.ring(x, y, h - 0.52, h + 3.1, 4.76, 4.76, PLASTER, 16)
        w.ring(x, y, h + 2.9, h + 3.3, 4.98, 4.98, STONE, 16)
        dome(w, x, y, h + 3.3, 4.82, 3.8, 12)
        w.ring(x, y, h + 6.9, h + 8.24, 1.35, 1.1, STONE)
        w.ring(x, y, h + 8.2, h + 17.9, 1.06, 0.065, SLATE)
        for i in range(12):
            t = i * pi / 6
            w.ring(x + 4.74 * cos(t), y + 4.74 * sin(t), h + 0.08, h + 3, 0.17, 0.14, STONE, 8)
    elif key == "FKon08D":
        w = edge(11)
        x = w.length / 2
        portico(w, x, 4, 3.43, 0.34, h - 0.34, 1.97, True)
        w.ring(x, -9, h + 0.39, h + 4.6, 4.81, 4.81, PLASTER, 24)
        w.ring(x, -9, h + 4.43, h + 4.9, 5.08, 5.08, STONE, 24)
        dome(w, x, -9, h + 4.9, 5.04, 4.42, 14)
        cross(w, x, -9, h + 9.32, 1.8)
    elif key == "FPost09":
        for i in (11, 15):
            w = edge(i)
            portico(w, w.length / 2, 4, 3.54, 0.34, h - 0.52, 1.3, False)
    elif key == "FMil27":
        w = edge(8)
        w.balcony(w.length * 0.5, 4.68, 9.12, 1.19)
        for i in range(12):
            u = (i + 0.5) * w.length / 12
            w.block(u - 0.4, u + 0.4, -0.17, 0.23, h, h + 1.24, STONE)
        w.block(0, w.length, -0.23, 0.08, h, h + 0.8, PLASTER)
    elif key == "FChoir":
        # The projecting central pavilion overlooks the courtyard off the Moika.
        w = edge(33)
        x = w.length / 2
        w.block(x - 4.3, x + 4.3, -4.75, 0.23, h - 0.23, h + 2.84, PLASTER)
        w.pediment(x, h + 2.76, 8.7, 1.84, 0.5)
        for j in range(3):
            u = x + 2.38 * (j - 1)
            w.panel(u - 0.71, u + 0.71, h + 0.3, h + 2.39, 0.26, GLASS)
            w.block(u - 0.05, u + 0.05, 0.24, 0.35, h + 0.26, h + 2.4, STONE)


def vault(batch, way):
    vault_between(batch, gate_axis(way))


def vault_between(batch, line):
    a, b = line[0], line[-1]
    w = Wall(batch, point(*a), point(*b))
    for sign in (-1, 1):
        u, v = sorted((sign * 1.77, sign * 2.08))
        w.block(0.23, w.length - 0.23, u, v, -0.15, 4.13, PLASTER, True)
        for j in range(1, round(w.length / 4.5)):
            x = w.length * j / round(w.length / 4.5)
            w.block(x - 0.12, x + 0.12, *sorted((sign * 1.68, sign * 1.81)), 0, 2.77, STONE)
    for i in range(12):

        def p(x, j):
            return (x, -1.77 * cos(j * pi / 12), 2.79 + 1.1 * sin(j * pi / 12))

        w.plane([p(0.19, i), p(0.19, i + 1), p(w.length - 0.19, i + 1), p(w.length - 0.19, i)], PLASTER)
    w.block(0.19, w.length - 0.19, -1.78, 1.78, 3.89, 4.08, STONE, True, False)
    w.block(-0.1, w.length + 0.1, -1.77, 1.77, -0.064, 0.018, PAVING)


def make(key, roof, slab):
    batch = Batch()
    cfg = LOTS[key]
    h = sum(cfg["levels"])
    mouths = defaultdict(list)
    for way, pair in tunnels(key).items():
        vault(batch, way)
        for j, i, x in pair:
            mouths[j, i].append(x)
    rings = [drawn(r) for r in walls(key)]
    for j, r in enumerate(rings):
        if j:
            slab(batch, [r[::-1]], -0.08, 0.013, EARTH, False)
        for i, (a, b) in enumerate(edges(r)):
            w = Wall(batch, a, b)
            gates = sorted(mouths[j, i])
            limit = shared_height(key, w) if not j and not gates else 0
            if limit:
                w.block(0, w.length, -0.26, 0, -0.15, h, PLASTER, True, False)
                w.block(0, w.length, -0.26, 0, min(h, limit) - 0.15, h, PLASTER)
                continue
            if key == "FGuards" and 13 <= i <= 19:
                shop(w, cfg, 13 < i < 19, i == 16)
                continue
            params = cfg if not j else dict(cfg, style="plain", spacing=3.63)
            lo = 0
            for x in gates:
                front(Wall(batch, w.at(lo, 0, 0)[:2], w.at(x - 1.77, 0, 0)[:2]), params, True, False, "")
                arch(w, x, cfg["levels"])
                lo = x + 1.77
            tail = Wall(batch, w.at(lo, 0, 0)[:2], b) if gates else w
            front(tail, params, True, tail.length > (10 if j else 19), "")
            if j and tail.length > 12 and not gates:
                tail.block(0.12, tail.length - 0.12, 0, 0.54, -0.055, 0.128, STONE)
                tail.block(0.12, tail.length - 0.12, 0.53, 0.61, 0.038, 0.16, SLATE)
                for x in (0.45, tail.length - 0.45):
                    tail.ring(x, 0.24, 0.13, h - 0.28, 0.074, 0.074, SLATE, 8)
    roof(batch, rings, h, cfg["rise"], False)
    accents(batch, key, h)
    return batch


def edge_pad(key, ring, slab):
    bed = Batch()
    slab(bed, [drawn(ring)], -0.55, -0.044, EARTH, True)
    if key == "FPadMil":
        from infill_plan import palace_seam
        from north_surfaces import quay
        from modules import RIVER

        bank, water, (start, end, width) = palace_seam()
        slab(bed, [drawn(water)], -3.84, -3.72, RIVER, False)
        for a, b in zip(bank, bank[1:]):
            quay(Wall(bed, point(*a), point(*b)))
        # Match north_surfaces: 13 m carriageway, 2.15 m footways starting
        # 6 m inside the first segment. Only the missing interval is filled.
        road = Wall(bed, point(*start), point(*end))
        half = width / 2
        road.block(0, road.length, -half, half, -.10, .014, PAVING, True)
        for side in (-1, 1):
            d = side * half
            road.block(0, road.length + 6, *sorted((d, d + side * 2.15)), -.12, .106, PLASTER, True)
            road.block(0, road.length + 6, d - .115, d + .115, .08, .14, STONE)
    return bed


def generate(export, roof, slab, xyz):
    result = {k: export(k, make(k, roof, slab), point(*walls(k)[0][0])) for k in LOTS}
    # Surface ribbons already have structural ground below. Never layer wheel colliders.
    support = Batch()
    slab(support, [drawn(apron())], -0.55, -0.046, PAVING, True)
    result["FVolynGround"] = export("FVolynGround", support, point(450, 103))
    for key, ring in edge_support().items():
        result[key] = export(key, edge_pad(key, ring, slab), point(*ring[0]))
    for key, ring in quarter_ground().items():
        bed = Batch()
        slab(bed, [drawn(ring)], -0.58, -0.052, EARTH, True)
        result[key] = export(key, bed, point(*ring[0]))
    result.update(paving(export, streets(), "FStreet"))
    result.update(paving(export, quarter_roads(), "FStreetMore"))
    return result


def paving(export, paths, prefix):
    result = {}
    roads = defaultdict(Batch)
    heights = {name: 0.039 + 0.001 * i for i, name in enumerate(sorted(set(p[0] for p in paths)))}
    for i, (name, path, width) in enumerate(paths):
        ring = strip(path, width)
        for j, (a, b) in enumerate(zip(path, path[1:])):
            z = 0.024 + 0.002 * (6 if i == 2 else i - 1 if i > 2 else i)
            if prefix.startswith("FStreetExt"):
                z = heights[name] + .025
            elif prefix == "FStreetMore":
                z = heights[name]
            corners = [ring[j], ring[j + 1], ring[-j - 2], ring[-j - 1]]
            if prefix == "FStreet":
                tile = tuple(int((x + y) // (2 * TILE)) for x, y in zip(a, b))
                roads[tile].face([(*point(*v), z) for v in corners], PAVING)
                continue
            # Split long spans with matching left/right cuts for cell streaming.
            n = ceil(dist(a, b) / 64)
            left, right = corners[0], corners[3]
            for t in range(1, n + 1):
                ends = [tuple(x + (y - x) * t / n for x, y in zip(start, end))
                        for start, end in ((corners[0], corners[1]), (corners[3], corners[2]))]
                tile = tuple(int((x + y) // (2 * TILE)) for x, y in zip(left, ends[1]))
                roads[tile].face([(*point(*v), z) for v in (left, *ends, right)], PAVING)
                left, right = ends
    for (x, y), b in roads.items():
        key = f"{prefix}{x}_{y}".replace("-", "N")
        result[key] = export(key, b, point(x * TILE, y * TILE))
    return result
