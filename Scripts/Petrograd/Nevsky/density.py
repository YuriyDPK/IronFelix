"""One cached package of infill, crossing surfaces and vaulted lots."""

from collections import defaultdict
import json
from modules import Batch, ROAD, PLASTER
from north_plan import strip, drawing_rings, point, TILE
from north_surfaces import EARTH, PAVING
from continuous import build_lot
from taurida import reuse_trees
from taurida_landmarks import append
from znamenskaya import recipe
import density_plan as w
import density_forms as forms


def lot(key, roof, slab, party):
    b = build_lot(
        key,
        roof,
        slab,
        lots=w.LOTS,
        rings=w.rings,
        gates=w.gates,
        detail=forms.detail,
        party=party,
    )
    forms.finish(b, key[5:])
    return b


def surfaces(slab, pads=None):
    out = defaultdict(Batch)
    for cell, tiles in (w.pads() if pads is None else pads).items():
        for tile in tiles:
            slab(out[cell], drawing_rings(tile), -0.526, -0.047, ROAD, True)
    for j, r in enumerate(w.GREEN):
        slab(out[w.tile(r[0], r[2])], drawing_rings([r]), -0.077, -0.004, EARTH, False)
    for i, (title, line, width) in enumerate(w.ROUTES):
        # Continuous flush footways below the road surface. Junctions never
        # acquire a kerb across the driving line. Collision comes from the ground.
        bands = [(width, 0.046 + i * 0.00042, PAVING if title else EARTH)]
        if width > 4:
            bands.extend(
                [
                    (
                        w.paved_width(title, width),
                        0.007 + i * 0.00039,
                        PLASTER,
                    ),
                    (width + 0.34, 0.034 + i * 0.00018, ROAD),
                ]
            )
        for size, z, mat in bands:
            path = strip(line, size)
            for k, (a, c) in enumerate(zip(line, line[1:])):
                vertices = (path[k], path[k + 1], path[-k - 2], path[-k - 1])
                out[w.tile(a, c)].face([(*point(*v), z) for v in vertices], mat)
    return out


def generate(stage, export, roof, slab, xyz, cache):
    assert stage == "W"
    out = {}
    base = recipe(lot, append, forms.detail)
    special = recipe(
        forms.finish, forms.crown, forms.drum, forms.ray, forms.aligned, forms.onion
    )
    for key, group in w.clusters().items():
        parties = {
            k: [i for i in range(len(w.rings(k)[0])) if w.blocked(k, i)] for k in group
        }

        def cluster():
            b = Batch()
            for k in group:
                append(b, lot(k, roof, slab, parties[k]))
            return export(
                key, b, point(*w.LOTS[group[0]].get("pivot", w.rings(group[0])[0][0]))
            )

        out[key] = cache.asset(
            key,
            (
                base,
                special if key[5:] in w.TITLES else "",
                [(k, w.LOTS[k], w.gates(k), parties[k]) for k in group],
            ),
            cluster,
        )
    cached = cache.wrap(export)
    for (x, y), b in surfaces(slab).items():
        key = w.pad(x, y)
        if (x, y) not in w.pads():
            key = key.replace("FPad", "FStreet")
        out[key] = cached(key, b, point((2 * x + 1) * TILE, (2 * y + 1) * TILE))
    tree = json.loads((cache.folder.parents[1] / "BC/Build/manifest.json").read_text())[
        "assets"
    ]["FExtBTrees"]
    # Keep the original survey anchors when the planting layout changes.
    anchors = {
        "FExtWGarden0Trees": (-1084.9987745145827, -629.1223481654293),
        "FExtWGarden1Trees": (3014.2518618031772, -36.40042520134271),
    }
    for k, pts in w.trees().items():
        out[k] = reuse_trees(pts, xyz, tree, anchor=anchors[k])
    assert out.keys() == w.expected(), out.keys() ^ w.expected()
    return out
