"""One V batch, reusing the accepted district and two abutment actors."""

from math import ceil, dist
import json
from modules import Wall, Batch, SLATE, PLASTER, STONE, RIVER
from continuous import build_lot
from north_plan import point, tiles, drawing_rings, TILE
from north_surfaces import PAVING, EARTH
from taurida import reuse_trees
from taurida_landmarks import append
from palace_forms import rod, solid
from znamenskaya import recipe
from isaac_landmarks import cross
import peterside
import palace
import vasilyevsky_forms as forms
import vasilyevsky_plan as v


def lot(k, roof, slab, party):
    if k == "FExtVExchange":
        return forms.exchange()
    b = build_lot(
        k,
        roof,
        slab,
        lots=v.LOTS,
        rings=v.rings,
        gates=v.gates,
        party=party,
        detail=forms.detail,
    )
    forms.finish(b, k[5:])
    return b


def bridge_spans(key, axis_length):
    if key == "Exchange":
        # Mazurov's timber bridge. The central 14 m opening has two leaves.
        bay = (axis_length - 14) / 24
        return [bay] * 12 + [14] + [bay] * 12
    if key == "Palace":
        return [38.63, 47.12, 9.2 + 58.6 + 9.2, 47.12, 38.63]
    assert key == "Nicholas"
    # Seven cast-iron spans, a pivot support and a right-bank opening.
    # The 6.6 m remainder is provisionally assigned to the pivot assembly.
    return [32.1, 36.9, 42.9, 46.8, 42.9, 36.9, 32.1, 6.6 + 21]


def crossing(key):
    title, a, c, width = v.BRIDGES[key]
    b = Batch()
    w = Wall(b, point(*a), point(*c))
    h, L = width / 2, w.length
    wood = key == "Exchange"
    palace_deck = key == "Palace"
    w.block(-2.2, L + 2.2, -h, h, -0.62, 0.054, PAVING, True)
    spans = bridge_spans(key, L)
    x = 0 if wood else (L - sum(spans)) / 2
    # Keep the survey road endpoints. Fill the bank returns with masonry
    # instead of stretching the arches to match the current embankments.
    if not wood:
        for lo, hi in [(-2.2, x), (L - x, L + 2.2)]:
            w.block(lo, hi, -h - 0.39, h + 0.39, -4, -0.54, STONE)
            w.block(lo, hi, -h - 0.47, h + 0.47, -0.81, -0.63, PLASTER)
    for i, length in enumerate(spans):
        if i and wood:
            for j in range(5):
                w.ring(x, -h + 1.5 + j * (h - 1.5) / 2, -4, -0.54, 0.29, 0.27, STONE, 8)
            w.block(x - 0.45, x + 0.45, -h, h, -1.2, -0.6, SLATE)
            for s in (-1, 1):
                for d in (-h + 1, h - 1):
                    rod(w, (x, d, -3.3), (x + 3.8 * s, d, -0.7), 0.184, SLATE)
        elif i:
            if not palace_deck and i == 7:
                w.ring(x, 0, -4, -0.56, h + 3, h + 3, STONE, 32)
                # Chapel on the pivot pier by the Vasilievsky bank.
                d = h + 1.34
                w.block(x - 1.58, x + 1.58, d - 1.5, d + 1.5, -1, 3.98, PLASTER, True)
                w.ring(x, d, 3.9, 5.08, 2.38, 1.1, SLATE, 8)
                w.ring(x, d, 5.07, 5.9, 0.76, 0.76, STONE, 8)
                solid(w, x, d, 6.45, 0.82, 0.82, 0.96, SLATE)
                cross(w, x, d, 7.19, 1.24)
            else:
                w.block(x - 2, x + 2, -h, h, -4, -0.57, STONE)
                for s in (-1, 1):
                    w.ring(x, h * s, -4, -0.57, 2.26, 2, STONE, 14)
        draw = i == (12 if wood else 2 if palace_deck else 7)
        for s in (-1, 1):
            d = s * (h - 0.2)
            if draw or wood:
                offset = (
                    9.2 if draw and palace_deck else 6.6 if draw and not wood else 0
                )
                if offset:
                    w.block(x, x + offset, d - 0.56, d + 0.56, -3.94, -0.59, STONE)
                    if palace_deck:
                        w.block(
                            x + length - offset,
                            x + length,
                            d - 0.56,
                            d + 0.56,
                            -3.94,
                            -0.59,
                            STONE,
                        )
                leaf = (
                    (58.6 if palace_deck else 21 if not wood else 14) / 2
                    if draw
                    else length
                )
                for side in range(2 if draw else 1):
                    a0 = x + offset + side * leaf + 0.066
                    w.block(
                        a0,
                        a0 + leaf - 0.132,
                        d - 0.16,
                        d + 0.16,
                        -1.34,
                        -0.21,
                        SLATE,
                    )
            else:
                for j in range(24):
                    l, r = [x + length * t / 24 for t in (j, j + 1)]

                    def z(u):
                        return -0.73 - 2.27 * (2 * (u - x) / length - 1) ** 2

                    w.plane(
                        [
                            (l, d, z(l)),
                            (r, d, z(r)),
                            (r, d, z(r) - 0.31),
                            (l, d, z(l) - 0.31),
                        ]
                    )
                    if j % 2 == 0:
                        w.block(
                            l, l + 0.14, d - 0.115, d + 0.115, z(l) - 0.14, -0.6, SLATE
                        )
        x += length
    sidewalk = 2 if palace_deck or wood else 3.2
    for sign in (-1, 1):
        d = sign * (h - 0.16)
        w.block(0, L, d - 0.16, d + 0.16, -0.5, 1.15, STONE, True, False)
        w.block(0, L, *sorted((sign * (h - sidewalk), sign * h)), 0.051, 0.15, STONE)
        for z in (0.14, 0.68, 1.14):
            w.block(0, L, d - 0.085, d + 0.085, z, z + 0.104, SLATE)
        n = ceil(L / (2.07 if wood or palace_deck else 0.84))
        for j in range(n):
            u, j1 = L * j / n, L * (j + 1) / n
            w.block(u - 0.07, u + 0.07, d - 0.08, d + 0.08, 0, 1.24, SLATE)
            if wood or palace_deck:
                rod(w, (u, d, 0.2), (j1, d, 1.09), 0.053, SLATE)
                rod(w, (u, d, 1.09), (j1, d, 0.2), 0.053, SLATE)
            else:
                rod(w, (u, d, 0.55), ((u + j1) / 2, d, 1.04), 0.038, SLATE)
                rod(w, (j1, d, 0.55), ((u + j1) / 2, d, 1.04), 0.038, SLATE)
        if not palace_deck:
            for j in range(1, 13):
                x = L * j / 13
                w.ring(x, d, 0, 5.82, 0.15, 0.091, SLATE)
                solid(w, x, d, 6.14, 0.28, 0.28, 0.39, PLASTER)
        for d in (1.42, 2.95):
            w.block(0, L, sign * d - 0.049, sign * d + 0.049, 0.053, 0.069, SLATE)
    return b


def approaches(slab):
    # Keep approved pivots. Cut only the closed railing intervals.
    return {
        "PQuay": (palace.quay(palace.survey(), slab, palace_bridge=True), (0, -202)),
        "FPadExtPN2_4": (
            peterside.terrain(
                slab, extra={"Exchange": v.BRIDGES["Exchange"]}, selected=(-2, 4)
            )[-2, 4],
            point(-3 * TILE, 9 * TILE),
        ),
    }


def surfaces(slab):
    batches = peterside.terrain(slab, district=v)

    def section(a, b):
        i = (int((a[0] + b[0]) // (4 * TILE)), int((a[1] + b[1]) // (4 * TILE)))
        return (
            batches[i]
            if i in batches
            else batches[min(batches, key=lambda x: dist(i, x))]
        )

    for i, (_, line, width) in enumerate(v.ROADS):
        # Kerbs end before junctions, the carriageway is continuous across the nodes.
        for a, b in zip(line, line[1:]):
            if dist(a, b) < 10:
                continue
            w = Wall(section(a, b), point(*a), point(*b))
            setback = min(6.7, w.length * 0.21)
            for s in (-1, 1):
                x, y = sorted(
                    (
                        s * (width / 2 + 0.24),
                        s * (width / 2 + (1.95 if width > 8 else 1.21)),
                    )
                )
                w.block(
                    setback,
                    w.length - setback,
                    x,
                    y,
                    -0.066,
                    0.084 + 0.00053 * i,
                    PLASTER,
                    True,
                )
    for j, green in enumerate(v.GREEN):
        for (x, y), tile in tiles([green]):
            cell = x // 2, y // 2
            if cell in batches:
                slab(
                    batches[cell],
                    drawing_rings(tile),
                    -0.069,
                    -0.009 - j * 0.002,
                    EARTH,
                    False,
                )
    return batches


def river(slab):
    b = Batch()
    # The upper sheet lies just below the earlier river, never over the roads.
    r = [
        (-1540, -321),
        (-1268, -549),
        (-450, -260),
        (-200, -70),
        (191, 455),
        (83, 844),
        (-514, 1160),
        (-874, 1280),
        (-1762, 1378),
        (-1789, 731),
    ]
    for (x, y), tile in tiles([r]):
        origin = point(x * TILE, y * TILE)
        rings = [
            [(a - origin[0], c - origin[1]) for a, c in ring]
            for ring in drawing_rings(tile)
        ]
        start = len(b.verts)
        slab(b, rings, -3.92, -3.736, RIVER, False)
        b.verts[start:] = [
            (p + origin[0], q + origin[1], z) for p, q, z in b.verts[start:]
        ]
    return b


def generate(stage, export, roof, slab, xyz, cache):
    assert stage == "V"
    out = {}
    shared = recipe(lot, append, forms.detail)
    for key, group in v.clusters().items():
        parties = {
            k: [i for i in range(len(v.rings(k)[0])) if v.blocked(k, i)] for k in group
        }
        name = key[5:]
        special = (
            recipe(
                forms.finish,
                forms.drum,
                forms.ray,
                forms.aligned,
                forms.turned,
            )
            if name in v.TITLES
            else ""
        )
        custom = {
            "Exchange": forms.exchange,
            "Cathedral": forms.church,
            "Collegia": forms.colleges,
        }.get(name)

        def cluster():
            b = Batch()
            for k in group:
                append(b, lot(k, roof, slab, parties[k]))
            return export(key, b, point(*v.rings(group[0])[0][0]))

        out[key] = cache.asset(
            key,
            (
                shared,
                special,
                recipe(custom) if custom else "",
                [(k, v.LOTS[k], v.gates(k), parties[k]) for k in group],
            ),
            cluster,
        )
    cached = cache.wrap(export)
    for k, (_, a, _, _) in v.BRIDGES.items():
        key = "FExtVBridge" + k
        out[key] = cached(key, crossing(k), point(*a))
    for (x, y), b in surfaces(slab).items():
        k = v.pad(x, y)
        out[k] = cached(k, b, point((2 * x + 1) * TILE, (2 * y + 1) * TILE))
    for k, (b, o) in approaches(slab).items():
        out[k] = cached(k, b, o)
    out["FExtVSpit"] = cached("FExtVSpit", forms.spit(), point(-355, 735))
    out["FStreetExtVWater"] = cached("FStreetExtVWater", river(slab), point(-918, 441))
    tree = json.loads((cache.folder.parents[1] / "BC/Build/manifest.json").read_text())[
        "assets"
    ]["FExtBTrees"]
    for k, pts in v.trees().items():
        out[k] = reuse_trees(pts, xyz, tree)
    assert out.keys() == v.expected()
    return out
