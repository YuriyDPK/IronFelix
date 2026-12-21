"""Blender-only export recipes for Shpalernaya. Geometry can also be inspected offline."""

from math import ceil, dist
import json
from modules import Wall, Batch, ROAD, STONE, SLATE, PLASTER, RIVER
from continuous import build_lot
from north import fence
from north_plan import strip, point, drawing_rings, divide, TILE
from north_surfaces import EARTH, PAVING, quay
from plan_geometry import edges
from liteiny import aligned
from znamenskaya import recipe
import taurida_landmarks as forms
import taurida_plan as district

LANDMARKS = {
    "FExtTPalace": forms.palace,
    "FExtTInstitute": forms.institute,
    "FExtTCathedral": forms.cathedral,
    "FExtTTower": forms.water_tower,
}


def build(key, roof, slab, party):
    if key in LANDMARKS:
        return LANDMARKS[key](roof, slab)
    b = build_lot(
        key,
        roof,
        slab,
        lots=district.LOTS,
        rings=district.rings,
        gates=district.gates,
        party=party,
        detail=forms.decoration,
    )
    if key == "FExtTConvent":
        forms.convent(b)
    return b


def block(keys, roof, slab, parties):
    result = Batch()
    for k in keys:
        forms.append(result, build(k, roof, slab, parties[k]))
    return result


def terrain(slab):
    batches = {}
    for xy, polys in district.pads().items():
        b = batches[xy] = Batch()
        for poly in polys:
            slab(b, drawing_rings(poly), -0.485, -0.035, ROAD, True)

    def cell(x, y):
        ij = x // 2, y // 2
        return batches[ij] if ij in batches else batches[min(batches, key=lambda k: dist(k, ij))]

    for (x, y), a, c in divide(district.COAST):
        w = Wall(cell(x, y), point(*a), point(*c))
        if a[0] < 3460:
            quay(w)
        else:
            # The later granite river wall is not appropriate for the whole eastern shore.
            w.block(-0.018, w.length + 0.018, -0.22, 0.22, -3.85, 0.18, SLATE, True)
            w.block(0, w.length, -0.16, 0.16, 0.17, 1, STONE, True, False)
            w.block(0, w.length, -0.12, 0.12, 0.87, 1.02, SLATE)
            n = ceil(w.length / 2.95)
            for i in range(n):
                t = i * w.length / n
                w.block(t - 0.075, t + 0.075, -0.09, 0.09, 0.16, 1.08, SLATE)

    def ribbon(line, width, d, z, mat):
        outline = strip(line, width, d)
        for i, (a, c) in enumerate(zip(line, line[1:])):
            n = ceil(dist(a, c) / 48)

            def interp(p, q, t):
                return tuple(x + (y - x) * t / n for x, y in zip(p, q))

            for j in range(n):
                e, north = interp(a, c, j + 0.5)
                corners = [interp(outline[i], outline[i + 1], t) for t in (j, j + 1)]
                corners += [interp(outline[-i - 1], outline[-i - 2], t) for t in (j + 1, j)]
                cell(int(e // TILE), int(north // TILE)).face([(*point(*v), z) for v in corners], mat)

    for i, (_, line, width) in enumerate(district.ROADS):
        z = 0.032 + i * 0.00127
        ribbon(line, width, 0, z, PAVING)
        for sign in (-1, 1):
            ribbon(line, 0.19, sign * (width / 2 + 0.1), z + 0.001, PLASTER)
    for line in district.ALLEYS:
        ribbon(line, 2.4, 0, 0.026, EARTH)
    for polygon in district.SQUARES:
        x, y = polygon[0]
        slab(cell(int(x // TILE), int(y // TILE)), drawing_rings([polygon]), -0.012, 0.017, EARTH, False)
    return batches


def garden(slab):
    b = Batch()
    slab(b, drawing_rings([district.GARDEN]), -0.03, -0.014, EARTH, False)
    for i, pond in enumerate(district.PONDS):
        # Continuous support under the frozen ponds. The island remains distinct.
        slab(b, drawing_rings(pond), -0.01, 0.018 + i * 0.002, RIVER, False)
        for ring in pond:
            for a, c in edges(ring):
                w = Wall(b, point(*a), point(*c))
                w.block(0, w.length, -0.28, 0.28, -0.05, 0.1, STONE)
    for i, line in enumerate(district.PATHS):
        for a, c in zip(line, line[1:]):
            w = Wall(b, point(*a), point(*c))
            w.block(-0.31, w.length + 0.31, -1.59, 1.59, -0.017, 0.001 + i * 0.00042, PAVING)
    # Low timber footbridge to the island. Approximate alignment.
    w = Wall(b, point(3557, 1040), point(3557, 1087))
    w.block(0, w.length, -1.59, 1.59, 0.04, 0.135, SLATE, True)
    for s in (-1, 1):
        for z in (0.54, 1.14):
            w.block(0, w.length, s * 1.52 - 0.07, s * 1.52 + 0.07, z, z + 0.104, SLATE)
        for j in range(19):
            x = j * w.length / 18
            w.block(x - 0.09, x + 0.09, s * 1.52 - 0.09, s * 1.52 + 0.09, 0.08, 1.26, SLATE)
    for a, c in [
        ((3104, 743), (3240, 739)),
        ((3253, 738), (3418, 735)),
        ((3432, 734), (3540, 731)),
        ((3555, 731), (3650, 728)),
        ((3662, 735), (3665, 821)),
        ((3666, 836), (3670, 945)),
        ((3670, 959), (3673, 1032)),
        ((3103, 758), (3106, 846)),
        ((3107, 862), (3109, 910)),
    ]:
        fence(Wall(b, point(*a), point(*c)), False)
    return b


def works():
    # Low filtration beds. The extent of the historic utility yard is provisional.
    b = Batch()
    for x, y, m, n in district.BEDS:
        w = aligned(b, x, y)
        w.block(0, m, 0, n, -0.084, 0.51, STONE, True)
        count = ceil(n / 25)
        for j in range(count):
            w.block(0.74, m - 0.74, j * n / count + 0.52, (j + 1) * n / count - 0.52, 0.5, 0.56, SLATE)
        for i in range(0, m, 9):
            w.block(i, i + 0.28, 0, n, 0.5, 0.91, STONE)
    return b


def reuse_trees(points, xyz, template, *, anchor=None):
    # Reuse the exact BC mesh, hash and collision. Only transforms belong to T.
    origin = point(*(anchor if anchor is not None else points[0][:2]))
    x, y, _ = xyz(origin[0] - 200, origin[1] - 26, 0)
    instances = []
    for e, n, yaw, scale in points:
        u, v = point(e, n)
        a, c, _ = xyz(u - origin[0], v - origin[1], 0)
        instances.append([100 * a, -100 * c, 0, yaw, scale])
    return dict(template, location=[100 * x, -100 * y, 0], instances=instances, shared="FExtBTrees")


def generate(stage, export, roof, slab, xyz, cache):
    assert stage == "T"
    out = {}
    base = recipe(build, block, forms.append)
    ordinary = recipe(forms.decoration, forms.drum, forms.onion, aligned, forms.radial)
    for key, keys in district.clusters().items():
        origin = point(*district.rings(keys[0])[0][0])
        parties = {k: [i for i in range(len(district.rings(k)[0])) if district.blocked(k, i)] for k in keys}
        plan = [(k, district.LOTS[k], district.gates(k), parties[k]) for k in keys]
        code = (
            recipe(
                LANDMARKS[key],
                forms.body,
                forms.colonnade,
                forms.bell,
                forms.drum,
                forms.onion,
                aligned,
                forms.radial,
            )
            if key in LANDMARKS
            else ordinary
        )
        if key == "FExtTConvent":
            code += recipe(forms.convent, forms.bell)
        out[key] = cache.asset(
            key, (base, code, plan), lambda: export(key, block(keys, roof, slab, parties), origin)
        )
    cached = cache.wrap(export)
    for (x, y), b in terrain(slab).items():
        key = district.pad(x, y)
        out[key] = cached(key, b, point((2 * x + 1) * TILE, (2 * y + 1) * TILE))
    river = Batch()
    # Work in tile-local metres. Float CDT at 5 km otherwise loses area along the long shore.
    for (x,y),tile in district.tiles([district.WATER]):
        ox,oy=point(x*TILE,y*TILE)
        local=[[(a-ox,b-oy)for a,b in ring]for ring in drawing_rings(tile)]
        first=len(river.verts)
        slab(river,local,-3.58,-3.50,RIVER,False)
        river.verts[first:]=[(a+ox,b+oy,z)for a,b,z in river.verts[first:]]
    out["FStreetExtTNeva"] = cached("FStreetExtTNeva", river, point(3890, 1710))
    out["FExtTGarden"] = cached("FExtTGarden", garden(slab), point(3400, 955))
    out["FExtTWorks"] = cached("FExtTWorks", works(), point(4090, 1785))
    source = cache.folder.parents[1] / "BC/Build/manifest.json"
    template = json.loads(source.read_text())["assets"]["FExtBTrees"]
    for key, points in district.trees().items():
        out[key] = reuse_trees(points, xyz, template)
    assert out.keys() == district.expected()
    return out
