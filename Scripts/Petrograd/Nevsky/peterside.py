"""One incremental P export. Existing shores retain their actor identities."""

from math import ceil, dist
import json
from modules import Wall, Batch, ROAD, SLATE, PLASTER, STONE, RIVER
from continuous import build_lot
from north_plan import strip, point, drawing_rings, divide, TILE, tiles
from north_surfaces import PAVING, EARTH, quay, surfaces
from palace_forms import rod, solid
from taurida import reuse_trees
from taurida_landmarks import append
from znamenskaya import recipe
import peterside_plan as p
import peterside_landmarks as forms


def lot(k, roof, slab, party):
    b = build_lot(
        k,
        roof,
        slab,
        lots=p.LOTS,
        rings=p.rings,
        gates=p.gates,
        party=party,
        detail=forms.detail,
    )
    forms.landmark(b, k[5:])
    return b


def bridge(key):
    name, a, c, width = p.BRIDGES[key]
    b = Batch()
    w = Wall(b, point(*a), point(*c))
    L = w.length
    h = width / 2
    main = key == "Trinity"
    stone = key == "John"
    # Centred tangential nibs overlap ground without adding a vertical step in the lane.
    w.block(-1.75, L + 1.75, -h, h, -0.69, 0.041, PAVING, True)
    if main:
        sizes = [27.9, 27.3, 52, 76, 96, 76, 52] + [(L - 407.2) / 3] * 3
        for sign in (-1, 1):
            for j in (1.1, 2.63):
                w.block(0, L, sign * j - 0.049, sign * j + 0.049, 0.04, 0.055, SLATE)
            x, d = 2.1, sign * (h - 1.42)
            w.block(x - 1, x + 1, d - 1, d + 1, 0, 1.96, STONE, True)
            w.ring(x, d, 1.95, 10.96, 1.19, 0.57, PLASTER, 4)
            w.ring(x, d, 10.92, 11.38, 0.83, 0.88, SLATE, 4)
            solid(w, x, d, 11.83, 0.56, 0.47, 0.59, SLATE)
            for s in (-1, 1):
                rod(w, (x, d + s * 0.93, 3.8), (x, d - s * 0.95, 6.52), 0.11, SLATE)
    else:
        sizes = [L / (15 if stone else 3)] * (15 if stone else 3)
    x = 0
    for i, length in enumerate(sizes):
        arch = main and i >= 2 or stone and (i < 3 or i > 11)
        stonework = main and i >= 7 or stone and arch
        if i:
            if not main and not stonework:
                for d in (-h + 0.6, 0, h - 0.6):
                    w.ring(x, d, -3.93, -0.62, 0.28, 0.28, SLATE, 8)
                for s in (-1, 1):
                    rod(
                        w, (x, -s * (h - 0.52), -3.36), (x, s * (h - 0.52), -0.69), 0.18
                    )
            elif main and i == 1:
                w.ring(x, 0, -3.8, -0.52, 8.6, 8.1, STONE, 32)
                w.ring(x, 0, -0.96, -0.68, 8.28, 8.28, SLATE, 32)
            else:
                r = 2 if main else 0.83
                w.block(x - r, x + r, -h - 0.14, h + 0.14, -3.88, -0.52, STONE)
                for sign in (-1, 1):
                    w.ring(x, sign * h, -3.92, -0.54, r, r * 0.91, STONE, 16)
        for sign in (-1, 1):
            d = sign * (h - 0.23)
            if arch:
                for j in range(24):
                    l, r = [x + length * t / 24 for t in (j, j + 1)]
                    z, y = [-0.95 - 2.36 * (t / 12 - 1) ** 2 for t in (j, j + 1)]
                    if stonework:
                        w.plane(
                            [(l, d, z), (r, d, y), (r, d, -0.5), (l, d, -0.5)], STONE
                        )
                    else:
                        rod(w, (l, d, z), (r, d, y), 0.22)
                        rod(w, (l, d, -0.52), (r, d, y), 0.102)
                        w.block(
                            l - 0.083, l + 0.083, d - 0.096, d + 0.096, z, -0.52, SLATE
                        )
            elif main:
                w.block(x, x + length, d - 0.15, d + 0.15, -1.35, -0.3, SLATE)
        x += length
    assert abs(x - L) < 0.001
    for sign in (-1, 1):
        d = sign * (h - 0.16)
        w.block(-0.4, L + 0.4, d - 0.18, d + 0.18, -0.21, 1.11, STONE, True, False)
        for z in (0.14, 1.07):
            w.block(0, L, d - 0.085, d + 0.085, z, z + 0.104, SLATE)
        if main:
            w.block(0, L, *sorted((sign * (h - 2.9), sign * h)), 0, 0.143, STONE)
            for j in range(1, 21):
                u = j * L / 21
                w.ring(u, d, 0, 1.6, 0.33, 0.23, SLATE)
                w.ring(u, d, 1.52, 6.93, 0.171, 0.089, SLATE)
                for k in (-1, 0, 1):
                    rod(w, (u, d, 5.04), (u + k * 1.25, d, 6.19), 0.08)
                    solid(
                        w,
                        u + k * 1.25,
                        d,
                        7.23 if not k else 6.51,
                        0.304,
                        0.304,
                        0.45,
                        PLASTER,
                    )
        N = ceil(L / (1.59 if main else 2.45))
        for j in range(N):
            u, v = j * L / N, (j + 1) * L / N
            w.block(u - 0.064, u + 0.064, d - 0.087, d + 0.087, 0.12, 1.23, SLATE)
            if main:
                rod(w, (u, d, 0.28), ((u + v) / 2, d, 1.07), 0.038)
                rod(w, (v, d, 0.28), ((u + v) / 2, d, 1.07), 0.038)
            else:
                rod(w, (u, d, 0.18), (v, d, 1.09), 0.054)
    return b


def near_bridge(a, b, margin=0, decks=None):
    # Split long edges where necessary so only the deck mouths interrupt the rail.
    x, y = [(u + v) / 2 for u, v in zip(a, b)]
    for _, c, d, w in (decks or p.BRIDGES).values():
        dx, dy = [(v - u) / dist(c, d) for u, v in zip(c, d)]
        if (
            -3 - margin < (x - c[0]) * dx + (y - c[1]) * dy < dist(c, d) + 3 + margin
            and abs((x - c[0]) * dy - (y - c[1]) * dx) < w / 2 + 1.4 + margin
        ):
            return True
    return False


def terrain(slab, district=p, extra=None, selected=None):
    decks = {**district.BRIDGES, **(extra or {})}
    batches = {}
    for xy, polys in district.pads().items():
        b = batches[xy] = Batch()
        if selected and xy != selected:
            continue
        for tile in polys:
            slab(b, drawing_rings(tile), -0.485, -0.035, ROAD, True)

    def cell(x, y):
        idx = x // 2, y // 2
        return (
            batches[idx]
            if idx in batches
            else batches[min(batches, key=lambda k: dist(k, idx))]
        )

    for j, r in enumerate(district.BANKS):
        for (x, y), a, c in divide(r + [r[0]] if j and district is p else r):
            b = cell(x, y)
            if selected and b is not batches[selected]:
                continue
            w = Wall(b, point(*a), point(*c))
            w.block(-0.012, w.length + 0.012, -0.19, 0.19, -3.92, 0.025, SLATE)
            steps = (
                ceil(w.length / 2.5)
                if near_bridge(a, c, w.length / 2, decks)
                else 1
            )
            for i in range(steps):
                u, v = [
                    tuple(s + (t - s) * m / steps for s, t in zip(a, c))
                    for m in (i, i + 1)
                ]
                if near_bridge(u, v, decks=decks):
                    continue
                rail = Wall(b, point(*u), point(*v))
                if not j and u[0] > 700:
                    quay(rail)
                else:
                    rail.block(
                        0, rail.length, -0.13, 0.13, 0.02, 1.11, STONE, True, False
                    )
                    rail.block(0, rail.length, -0.15, 0.15, 0, 0.24, STONE)
                    rail.block(0, rail.length, -0.074, 0.074, 0.97, 1.09, SLATE)
                    for m in range(ceil(rail.length / 2.83)):
                        q = m * rail.length / ceil(rail.length / 2.83)
                        rail.block(
                            q - 0.065, q + 0.065, -0.076, 0.076, 0.23, 1.04, SLATE
                        )
    for i, (_, r, w) in enumerate(district.ROADS + [("", r, 2.78) for r in district.PATHS]):
        # Mitre the individual road edges rather than clipping across a concave junction.
        path = strip(r, w)
        z = 0.011 + i * 0.00048
        for k, (a, c) in enumerate(zip(r, r[1:])):
            x = int((a[0] + c[0]) // (2 * TILE))
            y = int((a[1] + c[1]) // (2 * TILE))
            b = cell(x, y)
            if selected and b is not batches[selected]:
                continue
            q = [path[k], path[k + 1], path[-k - 2], path[-k - 1]]
            b.face([(*point(*v), z) for v in q], PAVING if w >= 4 else EARTH)
            if w > 5:
                for side in (-1, 1):
                    u = strip(r, 0.185, side * (w / 2 + 0.103))
                    b.face(
                        [
                            (*point(*v), z + 0.001)
                            for v in (u[k], u[k + 1], u[-k - 2], u[-k - 1])
                        ],
                        PLASTER,
                    )
    return batches


def water(slab):
    b = Batch()
    # Tile-local triangulation avoids float loss along both banks of the moat.
    for i, r in enumerate(p.WET):
        for (x, y), tile in tiles([r]):
            ox, oy = point(x * TILE, y * TILE)
            start = len(b.verts)
            local = [
                [(u - ox, v - oy) for u, v in loop] for loop in drawing_rings(tile)
            ]
            slab(b, local, -3.69, -3.5 - 0.014 * i, RIVER, False)
            b.verts[start:] = [(u + ox, v + oy, z) for u, v, z in b.verts[start:]]
    return b


def generate(stage, export, roof, slab, xyz, cache):
    assert stage == "P"
    out = {}
    shared = recipe(
        lot,
        forms.detail,
        forms.landmark,
        forms.ray,
        append,
        forms.aligned,
        forms.drum,
        forms.onion,
        forms.radial,
    )
    for key, group in p.clusters().items():
        parties = {
            k: [i for i in range(len(p.rings(k)[0])) if p.blocked(k, i)] for k in group
        }
        extra = (
            recipe(forms.clock, forms.cathedral)
            if key == "FExtPCathedral"
            else recipe(forms.mosque)
            if key == "FExtPMosque"
            else ""
        )

        def cluster():
            b = Batch()
            for k in group:
                append(b, lot(k, roof, slab, parties[k]))
            return export(key, b, point(*p.rings(group[0])[0][0]))

        out[key] = cache.asset(
            key,
            (shared, extra, [(p.LOTS[k], p.gates(k), parties[k]) for k in group]),
            cluster,
        )
    cached = cache.wrap(export)
    for key, r in p.FORT.items():
        k = "FExtP" + key
        out[k] = cached(k, forms.fort(key, slab), point(*r[0][0]))
    for key, (_, a, c, _) in p.BRIDGES.items():
        k = "FExtPBridge" + key
        out[k] = cached(k, bridge(key), point(*a))
    for (x, y), b in terrain(slab).items():
        k = p.pad(x, y)
        out[k] = cached(k, b, point((2 * x + 1) * TILE, (2 * y + 1) * TILE))
    k = "FStreetExtPWater"
    out[k] = cached(k, water(slab), point(560, 1420))
    out.update(surfaces(cached, slab, open_trinity=True))
    tree = json.loads((cache.folder.parents[1] / "BC/Build/manifest.json").read_text())[
        "assets"
    ]["FExtBTrees"]
    for key, points in p.trees().items():
        out[key] = reuse_trees(points, xyz, tree)
    assert out.keys() == p.expected(), out.keys() ^ p.expected()
    return out
