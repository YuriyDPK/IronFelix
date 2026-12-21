"""X delivery. One cache, persistent ground and decks, independent facade clusters."""

from collections import defaultdict
import json
from math import ceil, dist
from modules import Wall, Batch, ROAD, STONE, SLATE, PLASTER, RIVER
from north_plan import strip, point, drawing_rings, TILE, tiles
from north_surfaces import EARTH, PAVING, quay
from taurida import reuse_trees
from taurida_landmarks import append
from znamenskaya import recipe
from palace_forms import rod
from taurida_landmarks import drum, onion
from southwest import segments
import liteiny
import industrial_plan as s
import industrial_forms as forms


def deck(definition):
    _, a, c, width, kind = definition
    b = Batch()
    w = Wall(b, point(*a), point(*c))
    L = w.length
    d = width / 2
    w.block(0, L, -d, d, -0.59, 0.05, PAVING, True)
    spans = {"swing": 6, "three": 3, "bascule": 2, "piles": 13}.get(
        kind, max(1, round(L / 17))
    )
    pivot = kind == "swing"
    cuts = [L * i / spans for i in range(spans + 1)]
    if pivot:
        # The short turn span faced the Liteiny shore. The colliding deck
        # overlaps both approaches, unlike the visible five arch spans.
        toe = (L - 407.8) / 2
        pivot_end = toe + 19.8
        cuts = [toe] + [pivot_end + (407.8 - 19.8) * i / 5 for i in range(6)]
        w.ring(pivot_end, 0, -4.25, -0.53, 5.3, 5.25, STONE, 24)
    for x in cuts[1:-1]:
        if kind in ("timber", "piles"):
            for j in range(5):
                w.ring(x, (j - 2) * d * 0.43, -4.2, -0.44, 0.22, 0.21, SLATE, 8)
        else:
            r = 3.62 if pivot else 1.24
            w.block(x - r, x + r, -d, d, -4.24, -0.56, STONE)
            for sign in (-1, 1):
                w.ring(x, sign * d, -4.24, -0.56, r, r * 0.94, STONE, 14)
    for sign in (-1, 1):
        y = sign * (d - 0.18)
        if width > 5:
            w.block(0, L, *sorted((y, y - sign * 1.41)), 0.035, 0.112, PLASTER)
        if pivot:
            for offset in (0.79, 2.31):
                w.block(
                    0,
                    L,
                    sign * offset - 0.045,
                    sign * offset + 0.045,
                    0.045,
                    0.089,
                    SLATE,
                )
        margin = min(2, L * 0.08)
        w.block(margin, L - margin, y - 0.14, y + 0.14, 0.01, 1.14, STONE, True, False)
        w.block(margin, L - margin, y - 0.135, y + 0.135, 0.02, 0.22, STONE)
        w.block(margin, L - margin, y - 0.09, y + 0.09, 1.03, 1.14, SLATE)
        n = ceil((L - 2 * margin) / (0.66 if pivot else 0.84))
        for i in range(n + 1):
            x = margin + (L - 2 * margin) * i / n
            w.block(x - 0.043, x + 0.043, y - 0.05, y + 0.05, 0.22, 1.04, SLATE)
        for i, (l, r) in enumerate(zip(cuts, cuts[1:])):
            if pivot and not i:
                continue
            if kind in ("three", "swing"):
                for j in range(18):
                    x = l + (r - l) * (j + 0.5) / 18
                    h = -0.83 - 2.95 * ((j + 0.5) / 9 - 1) ** 2
                    w.block(
                        x - (r - l) / 36,
                        x + (r - l) / 36,
                        y - 0.29,
                        y + 0.29,
                        h,
                        -0.55,
                        SLATE,
                    )
            if kind == "piles":
                w.block(l, r, y - 0.12, y + 0.12, -1.03, -0.56, SLATE)
                for x, z in [(l, l + 3), (r, r - 3)]:
                    rod(w, (x, y, -3.3), (z, y, -0.6), 0.155)
        for x in cuts[1:-1]:
            if pivot or kind == "three":
                w.block(x - 0.46, x + 0.46, y - 0.46, y + 0.46, 0.04, 1.4, STONE, True)
                w.ring(x, y, 1.35, 4.27, 0.146, 0.069, SLATE, 8)
                w.ring(x, y, 4.27, 4.85, 0.29, 0.2, STONE, 8)
                w.ring(x, y, 4.83, 5.08, 0.32, 0.03, SLATE, 8)
    return b


def surfaces(slab):
    out = defaultdict(Batch)
    for q, polys in s.pads().items():
        for r in polys:
            slab(out[q], drawing_rings(r), -0.55, -0.043, ROAD, True)

    def locate(p, solid=False):
        q = s.cell(p)
        if q in s.pads() and (s.pads()[q] or not solid):
            return out[q]
        return out[min((k for k in s.pads() if s.pads()[k]), key=lambda k: dist(k, q))]

    for a, c in s.BANK:
        for i, j in segments(a, c, s.BRIDGES):
            quay(Wall(locate(i, True), point(*i), point(*j)))
    from plan_geometry import inside

    pond = s.SHEETS["b"]["pond"][1]
    for r in s.GREEN:
        if all(inside(p, r) for p in pond):
            slab(locate(r[0]), drawing_rings([r, pond]), -0.07, -0.016, EARTH, False)
        else:
            for _, tile in tiles([r]):
                slab(
                    locate(tile[0][0]), drawing_rings(tile), -0.07, -0.016, EARTH, False
                )

    def ribbon(r, width, z, material, offset=0):
        line = strip(r, width, offset)
        for j, a in enumerate(r[:-1]):
            corners = (line[j], line[j + 1], line[-j - 2], line[-j - 1])
            locate(a).face([(*point(*v), z) for v in corners], material)

    for i, (_, r, w) in enumerate(s.ROADS):
        ribbon(r, w + 2.55, -0.005 + 0.000018 * i, PLASTER)
        ribbon(r, w + 0.34, 0.005 + 0.000018 * i, ROAD)
        ribbon(r, w, 0.016 + 0.000052 * i, PAVING)
    for r in s.PATHS:
        ribbon(r, 2.6, 0.02, EARTH)
    for r in s.RAILS:
        ribbon(r, 2.56, 0.04, SLATE)
        for a, b in zip(r, r[1:]):
            w = Wall(locate(a), point(*a), point(*b))
            for j in range(ceil(w.length / 1.26)):
                x = (j + 0.5) * w.length / ceil(w.length / 1.26)
                w.plane(
                    [
                        (x - 0.12, -1.25, 0.049),
                        (x + 0.12, -1.25, 0.049),
                        (x + 0.12, 1.25, 0.049),
                        (x - 0.12, 1.25, 0.049),
                    ],
                    ROAD,
                )
        for u in (-0.762, 0.762):
            ribbon(r, 0.095, 0.065, STONE, u)
    return out


def generate(stage, export, roof, slab, xyz, cache):
    out = {}
    cached = cache.wrap(export)
    assert stage == "X"
    # Reopen the two parapet sections at the southern abutment only.
    old = liteiny.terrain(
        slab, lambda a, b: segments(a, b, {"Foundry": s.BRIDGES["Foundry"]})
    )
    for q in [(7, 5), (8, 5)]:
        key = liteiny.pad(*q)
        out[key] = cached(key, old[q], point(*[(2 * x + 1) * TILE for x in q]))
    for q, b in surfaces(slab).items():
        key = s.surface_name(q)
        assert b.verts and bool(b.hulls) == bool(s.pads()[q]), key
        out[key] = cached(key, b, point(*[(4 * x + 2) * TILE for x in q]))
    for k, row in s.BRIDGES.items():
        key = "FPadExtXBridge" + k
        out[key] = cached(key, deck(row), point(*row[1]))
    for j, r in enumerate(s.WATER):
        key = "FStreetExtXWater" + str(j)
        b = Batch()
        z = (
            -0.63
            if r == s.SHEETS["b"]["pond"][1] or r == s.SHEETS["b"]["pond"][1][::-1]
            else -3.69 - 0.001 * j
        )
        for _, tile in tiles([r]):
            slab(b, drawing_rings(tile), z - 0.1, z, RIVER, False)
        out[key] = cached(key, b, point(*s.centre(r)))
    out["FExtXNarva"] = cached("FExtXNarva", forms.narva(), point(*s.GATE[:2]))
    for k, cranes in [
        ("FExtXCranes", s.CRANES[:-2]),
        ("FExtXYardCranes", s.CRANES[-2:]),
    ]:
        out[k] = cached(k, forms.cranes(cranes), point(*s.centre(cranes)))
    tree = json.loads((cache.folder.parents[1] / "BC/Build/manifest.json").read_text())[
        "assets"
    ]["FExtBTrees"]
    for k, pts in s.trees().items():
        out[k] = reuse_trees(pts, xyz, tree)
    signature = recipe(forms.lot, forms.wall, forms.bay, forms.shed_roof, append)
    accents = recipe(
        forms.finish, forms.chimney, forms.belfry, forms.lantern, drum, onion
    )
    for key, group in s.clusters().items():
        parties = {
            k: [i for i in range(len(s.rings(k)[0])) if s.blocked(k, i)] for k in group
        }

        def assemble():
            b = Batch()
            for k in group:
                append(b, forms.lot(k, roof, slab, parties[k]))
            return export(key, b, point(*s.rings(group[0])[0][0]))

        args = [(k, s.LOTS[k], s.gates(k), parties[k]) for k in group]
        out[key] = cache.asset(
            key,
            (
                signature,
                (
                    accents
                    if any(
                        k in s.TITLES or s.LOTS[k]["ref"].startswith("estimate_")
                        for k in group
                    )
                    else ""
                ),
                args,
            ),
            assemble,
        )
    assert out.keys() == s.expected(), out.keys() ^ s.expected()
    return out
