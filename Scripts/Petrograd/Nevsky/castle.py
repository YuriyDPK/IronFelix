"""Mikhailovsky Castle, its pavilions and north district. See Historical/North.md."""

from math import cos, pi, sin

from east_landmarks import turned
from geography import load
from isaac import building, front
from isaac_landmarks import cross, order, oriented
from modules import Batch, GLASS, PLASTER, SLATE, STONE, Wall
from palace_forms import rod, solid
from plan import drawing
from north_plan import BRIDGES, point
from north_surfaces import surfaces, bridge


def survey():
    features = load("expansion/survey.geojson")["features"]
    result = {}
    for f in features:
        if f["id"] in {"D01", "D11", "D12"} and f["geometry"]["type"] == "Polygon":
            result[f["id"]] = [
                [drawing(point) for point in ring[:-1]] for ring in f["geometry"]["coordinates"]
            ]
    if set(result) != {"D01", "D11", "D12"}:
        raise ValueError("Castle or pavilion footprint is missing")
    return result


def entrance(w, floors):
    """Provisional central south arch with a collision gap."""
    length = w.length
    step = length / 5
    height = sum(floors)
    z = 0.0
    for level, floor in enumerate(floors):
        top = z + floor
        for i in range(5):
            center = (i + 0.5) * step
            door = level == 0 and i == 2
            width = 4.4 if door else min(step * 0.47, 2.48)
            bottom = -0.04 if door else z + 0.85
            head = top - 0.55
            left, right = center - width / 2, center + width / 2
            w.panel(i * step, left, z, top)
            w.panel(right, (i + 1) * step, z, top)
            w.panel(left, right, z, bottom)
            w.opening(
                center,
                width,
                bottom,
                head,
                top,
                arch=1.65 if door else 0,
                door=door,
                through=door,
                trim=True,
            )
            if level == 0:
                # The upper arch remains conservatively blocked by collision.
                w.block(i * step, left, -0.4, 0.0, -0.15, top, STONE, True, False)
                w.block(right, (i + 1) * step, -0.4, 0.0, -0.15, top, STONE, True, False)
                w.block(left, right, -0.4, 0.0, head - 1.65 if door else -0.15, top, STONE, True, False)
        if level > 0:
            w.block(0, length, -0.4, 0.0, z, top, STONE, True, False)
        w.block(0, length, -0.07, 0.2, top - 0.12, top + 0.08)
        z = top
    w.cornice(height)


def walls(batch, rings, floors, spacing, style, south_portal=False):
    cfg = {"levels": floors, "spacing": spacing, "style": style}
    for ring_index, ring in enumerate(rings):
        i = 0
        while i < len(ring):
            p = ring[i]
            portals = {(0, 36): 40, (3, 18): 20}
            portal = south_portal and (ring_index, i) in portals
            j = portals[ring_index, i] if portal else i + 1
            q = ring[j % len(ring)]
            wall = Wall(batch, p, q)
            if portal:
                entrance(wall, floors)
            else:
                front(wall, cfg, wall.length >= 2.8, ring_index == 3 and i in (2, 8, 17), "")
                if wall.length < 2.8:
                    for z, h, d in (
                        (0.03, 0.68, 0.15),
                        (floors[0], 0.26, 0.24),
                        (sum(floors) - 0.44, 0.52, 0.43),
                    ):
                        wall.block(-0.05, wall.length + 0.05, -0.05, d, z, z + h, STONE)
            i = j


def castle(rings, roof):
    batch = Batch()
    # Current OSM footprint has three inner rings. Keep them all open.
    floors = [5.85, 5.6, 4.6, 3.1]
    height = sum(floors)
    walls(batch, rings, floors, 3.0, "palace", south_portal=True)
    roof(batch, rings, height, 3.0, False)

    # Line the passage between the actual centres of the two portal bays.
    south = Wall(batch, rings[0][36], rings[0][40])
    inner = Wall(batch, rings[3][18], rings[3][20])
    mid = south.length / 2
    tunnel = Wall(batch, south.at(mid, 0, 0)[:2], inner.at(inner.length / 2, 0, 0)[:2])
    assert 18 < tunnel.length < 23 and abs(tunnel.s * south.s + tunnel.c * south.c) < 0.06
    for side in (-1, 1):
        a, b = sorted((side * 2.2, side * 2.68))
        tunnel.block(0.15, tunnel.length - 0.15, a, b, -0.18, 5.6, PLASTER, True)
        for i in range(6):
            x = 0.5 + (tunnel.length - 1) * i / 5
            tunnel.block(x - 0.2, x + 0.2, a - 0.12, b + 0.12, 0, 3.72, STONE)
    tunnel.block(0.25, tunnel.length - 0.25, -2.36, 2.36, 5.31, 5.75, STONE, True)
    for i in range(18):

        def section(x, j):
            return (x, -2.22 * cos(pi * j / 18), 3.65 + 1.66 * sin(pi * j / 18))

        tunnel.plane(
            [
                section(0.24, i),
                section(0.24, i + 1),
                section(tunnel.length - 0.24, i + 1),
                section(tunnel.length - 0.24, i),
            ],
            PLASTER,
        )
    # Keystone and a deep reveal above the carriage arch.
    for j in range(18):

        def rim(t, r):
            return mid - r * cos(t * pi / 18), 3.65 + r * 0.75 * sin(t * pi / 18)

        pts = [rim(j, 2.2), rim(j + 1, 2.2), rim(j + 1, 2.53), rim(j, 2.53)]
        south.plane([(u, 0.36, z) for u, z in pts[::-1]], STONE)
    for sign in (-1, 1):
        l, r = sorted((mid + sign * 2.25, mid + sign * 13.9))
        south.block(l, r, -0.09, 2.73, -0.17, 5.7, PLASTER, True)
        for j in range(9):
            south.block(l, r, 2.71, 2.82, j * 0.62, j * 0.62 + 0.55, STONE)
        for x in (4.15, 6.12, 10.48, 12.45):
            order(south, mid + sign * x, 2.05, 5.85, 10.02, 0.58)
        for i in range(3):
            x = l + (i + 0.5) * (r - l) / 3
            south.block(x - 0.86, x + 0.86, 2.80, 2.85, 1.3, 3.85, GLASS)
            south.block(x - 0.99, x + 0.99, 2.79, 3.00, 1.15, 1.34, PLASTER)
            south.block(x - 0.035, x + 0.035, 2.84, 2.9, 1.3, 3.85, STONE)
            south.block(x - 0.9, x + 0.9, 2.84, 2.9, 3.07, 3.14, STONE)
    for z, h, d, mat in (
        (5.52, 0.33, 3.1, STONE),
        (15.87, 1.29, 2.88, PLASTER),
        (17.16, 0.45, 3.18, STONE),
        (17.61, 2.27, 1.1, PLASTER),
        (19.88, 0.27, 1.34, STONE),
    ):
        south.block(0, south.length, -0.18, d, z, z + h, mat)
    south.pediment(mid, 17.58, 28.8, 3.84, 3.12)
    # Terrace above the river, articulated in pairs.
    back = Wall(batch, rings[0][86], rings[0][87])
    back.block(0, back.length, 0, 6.3, -0.12, 1.66, PLASTER, True)
    for i in range(11):
        back.block(
            0.24, back.length - 0.24, 6.28 + i * 0.38, 6.67 + i * 0.38, -0.1, 1.66 - i * 0.15, STONE, True
        )
    for j in range(5):
        for dx in (-0.88, 0.88):
            order(back, 1.8 + j * (back.length - 3.6) / 4 + dx, 4.92, 1.66, 13.9, 0.61)
    back.block(-0.15, back.length + 0.15, -0.15, 6, 15.56, 16.58, PLASTER)
    back.block(-0.35, back.length + 0.35, -0.3, 6.35, 16.58, 16.95, STONE)
    back.block(0, back.length, 5.3, 5.85, 16.95, 17.9, PLASTER)

    # West chapel and spire. The centre is set back over the built wing.
    church = oriented(batch, point(1366, 324), pi / 2 - 0.57)
    church.block(-6.3, 6.3, -4.7, 4.7, height - 0.3, height + 4.2, PLASTER)
    turned(
        church,
        0,
        0,
        [(height + 4.1, 4.3), (height + 6.0, 3.7), (height + 8.3, 1.8)],
        SLATE,
        16,
    )
    church.ring(0, 0, height + 8.3, height + 12.0, 1.35, 1.15, PLASTER, 12)
    turned(
        church,
        0,
        0,
        [(height + 12.0, 1.45), (height + 14.0, 1.0), (height + 29.0, 0.07)],
        SLATE,
        12,
    )
    cross(church, 0, 0, height + 29.0, 2.0)
    return batch


def pavilion_curve(w, floors):
    """Window bays on the short segments that form each curved end."""
    height = sum(floors)
    w.block(0, w.length, -0.35, 0, -0.15, height, STONE, True, False)
    z = 0.0
    for level, floor in enumerate(floors):
        top = z + floor
        width = min(w.length * 0.62, 1.45)
        left, right = (w.length - width) / 2, (w.length + width) / 2
        bottom, head = z + (1.0 if level == 0 else 0.7), top - 0.55
        w.panel(0, left, z, top)
        w.panel(right, w.length, z, top)
        w.panel(left, right, z, bottom)
        w.opening(w.length / 2, width, bottom, head, top, arch=0.45 if level == 0 else 0, trim=True)
        w.block(0, w.length, -0.07, 0.15, top - 0.13, top + 0.06, STONE)
        z = top
    w.cornice(height)


def pavilion(rings, roof, diagonal):
    batch = Batch()
    floors = [4.6, 4.8, 4.0]
    height = sum(floors)
    cfg = {"levels": floors, "spacing": 3.2, "style": "palace"}
    for ring in rings:
        for i, p in enumerate(ring):
            wall = Wall(batch, p, ring[(i + 1) % len(ring)])
            if 1.8 < wall.length < 2.8:
                pavilion_curve(wall, floors)
            else:
                front(wall, cfg, wall.length >= 2.8, False, "")
    roof(batch, rings, height, 2.1, False)
    # Each OSM footprint has a distinct diagonal entrance segment.
    ring = rings[0]
    wall = Wall(batch, ring[diagonal], ring[(diagonal + 1) % len(ring)])
    if not 6.0 < wall.length < 8.5:
        raise ValueError("The pavilion entrance geometry changed")
    for l, r in ((0, wall.length * 0.34), (wall.length * 0.66, wall.length)):
        wall.block(l, r, -0.05, 2.05, -0.11, 4.38, PLASTER, True)
        for j in range(7):
            wall.block(l, r, 2.03, 2.13, j * 0.62, j * 0.62 + 0.56, STONE)
    wall.block(-0.14, wall.length + 0.14, 0, 2.34, 4.3, 4.6, STONE)
    wall.stairs(wall.length / 2, wall.length * 0.32, 3, 0.14, 0.64)
    wall.block(wall.length * 0.34, wall.length * 0.66, 0.02, 0.08, 0.42, 3.92, GLASS)
    for i in range(4):
        order(wall, (i + 0.5) * wall.length / 4, 1.6, 4.6, 8.0, 0.37)
    wall.block(0, wall.length, 0, 2.2, 12.6, 13.15, STONE)
    return batch


def circus_footprints(ring):
    """Return the actual simplified drum and entrance footprints in drawing metres."""
    xs, ys = zip(*ring)
    center = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)
    radius = 24.85
    circle = [
        (center[0] + radius * cos(i * 2 * pi / 48), center[1] + radius * sin(i * 2 * pi / 48))
        for i in range(48)
    ]
    angle = pi / 2 - 0.2321287905
    c, s = cos(angle), sin(angle)
    facade = [
        (center[0] + c * x - s * y, center[1] + s * x + c * y)
        for x, y in ((-15, -29), (15, -29), (15, -23.8), (-15, -23.8))
    ]
    return center, circle, facade


def circus(ring):
    """The 1877 Ciniselli circus, simplified to its 49.7 m main dome."""
    batch = Batch()
    center, _, _ = circus_footprints(ring)
    core = oriented(batch, center, 0)
    radius = 24.85
    core.ring(0, 0, 0, 13.2, radius, radius, PLASTER, 48)
    # The simplified invisible collision prevents passage through the hall.
    for i in range(24):
        a = i * 2 * pi / 24
        p = (center[0] + radius * cos(a), center[1] + radius * sin(a))
        q = (center[0] + radius * cos(a + 2 * pi / 24), center[1] + radius * sin(a + 2 * pi / 24))
        w = Wall(batch, p, q)
        w.block(0, w.length, -0.20, 0.20, 0, 13.2, STONE, True, False)
        w.block(0.65, w.length - 0.65, 0.01, 0.06, 3.0, 9.5, GLASS)
        w.block(0, w.length, -0.1, 0.25, 12.8, 13.2, STONE)
    turned(
        core,
        0,
        0,
        [(13.2, radius), (14.2, 24), (16, 20), (17.5, 14), (18.6, 8), (19.2, 2), (20.2, 0.25)],
        SLATE,
        48,
    )
    # The Fontanka facade faces east. The precise elevation needs archival checking.
    facade = oriented(batch, center, pi / 2 - 0.2321287905)
    facade.block(-15, 15, -29, -23.8, 0, 14.5, PLASTER, True)
    facade.block(-15.3, 15.3, -29.4, -23.6, 14.2, 14.8, STONE)
    for i in range(7):
        x = (i - 3) * 3.6
        facade.block(x - 0.95, x + 0.95, -29.1, -28.9, 5.2, 11.6, GLASS)
        facade.block(x + 1.25, x + 1.65, -29.25, -28.9, 4.7, 12.7, STONE)
    return batch


def peter_footprint(pos):
    angle = -2.13
    c, s = cos(angle), sin(angle)
    return [
        (pos[0] + c * x - s * y, pos[1] + s * x + c * y)
        for x, y in ((-3.2, -2), (3.2, -2), (3.2, 2), (-3.2, 2))
    ]


def peter(pos):
    """Low-detail equestrian silhouette; pedestal and figure heights are sourced."""
    batch = Batch()
    w = oriented(batch, pos, -2.13)
    w.block(-3.2, 3.2, -2.0, 2.0, -0.1, 0.45, STONE, True)
    w.block(-2.6, 2.6, -1.6, 1.6, 0.45, 5.85, PLASTER, True)
    w.block(-2.9, 2.9, -1.85, 1.85, 5.85, 6.2, STONE, True)
    solid(w, -0.3, 0, 8.15, 1.5, 0.5, 0.65, SLATE, 12)
    rod(w, (0.6, 0, 8.1), (1.3, 0, 9.0), 0.42)
    solid(w, 1.47, 0, 9.0, 0.55, 0.27, 0.35, SLATE, 10)
    for side in (-1, 1):
        for x in (-1.2, 0.75):
            rod(w, (x, side * 0.3, 7.95), (x + 0.12, side * 0.35, 6.3), 0.16)
        rod(w, (-0.15, side * 0.3, 9.0), (0.2, side * 0.56, 8.1), 0.14)
    solid(w, -0.05, 0, 9.4, 0.30, 0.32, 0.75, SLATE, 10)
    solid(w, 0, 0, 10.4, 0.22, 0.23, 0.32, SLATE, 10)
    rod(w, (0.1, 0.0, 9.65), (0.85, 0.15, 9.25), 0.12)
    return batch


def approach_lines():
    """Historic road approaches at the east end of Panteleimon Bridge."""
    data = load("../../../Docs/Historical/Completion_A.geojson")["features"]
    wanted = {"w721749466", "w721749467", "w202246653", "w418623323"}
    lines = {
        f["id"]: [drawing(p) for p in f["geometry"]["coordinates"]]
        for f in data
        if f["id"] in wanted and f["geometry"]["type"] == "LineString"
    }
    if set(lines) != wanted:
        raise ValueError("Panteleimon bridge approach data is incomplete")
    return {
        "DApproachEast": [lines[k] for k in ("w721749466", "w721749467", "w202246653")],
        "DApproachSouth": [lines["w418623323"]],
    }


def generate(export, roof, slab, xyz):
    rings = survey()
    result = {
        "D01": export("D01", castle(rings["D01"], roof), rings["D01"][0][0]),
        "D11": export("D11", pavilion(rings["D11"], roof, 24), rings["D11"][0][0]),
        "D12": export("D12", pavilion(rings["D12"], roof, 9), rings["D12"][0][0]),
    }
    features = load("expansion/survey.geojson")["features"]
    for feature in features:
        key = feature["id"]
        if key == "D10" and feature["geometry"]["type"] == "Point":
            pos = drawing(feature["geometry"]["coordinates"])
            result[key] = export(key, peter(pos), pos)
        if key in BRIDGES and feature["geometry"]["type"] == "Polygon":
            ring = [drawing(p) for p in feature["geometry"]["coordinates"][0][:-1]]
            result[key] = export(key, bridge(ring, slab, key), ring[0])
    context = load("../../../Docs/Historical/Castle_B_register.json")["objects"]
    for obj in context:
        if obj["id"] not in {"r1502550", "w28691685", "w28691689", "w105218767", "r1025845"}:
            continue
        outline = [[drawing(p) for p in ring[:-1]] for ring in obj["geometry"]["coordinates"]]
        if obj["id"] != "w28691685":
            settings = {
                "r1502550": ("DEngineer6", [4.6, 4.3, 4.0], "palace"),
                "w28691689": ("DKlenovaya2", [4.5, 4.1], "palace"),
                "w105218767": ("DStables", [4.5, 4.1], "arched"),
                "r1025845": ("DFokin", [4.4, 4.2, 3.9, 3.8, 3.7], "hotel"),
            }
            key, floors, style = settings[obj["id"]]
            cfg = {"levels": floors, "spacing": 3.0, "style": style, "roof": 2.2}
            bounds = []
            for other in (outline, *rings.values()):
                ring = other[0]
                xs, ys = zip(*ring)
                bounds.append((min(xs), max(xs), min(ys), max(ys), ring))
            mesh = building(key, cfg, outline, bounds, roof)
        else:
            key, mesh = "DCircus", circus(outline[0])
        result[key] = export(key, mesh, outline[0][0])
    from north import district

    result.update(surfaces(export, slab))
    result.update(district(export, roof, slab, xyz))
    assert {
        "D01",
        "D10",
        "D11",
        "D12",
        "D15",
        "D16",
        "D17",
        "DEngineer6",
        "DKlenovaya2",
        "DCircus",
        "DStables",
        "DFokin",
        "DApproachEast",
        "DApproachSouth",
    } <= result.keys()
    return result
