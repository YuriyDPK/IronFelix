"""Blender background. Work in the city's drawing frame, retain the original building pivots."""

from pathlib import Path
import ast, math, sys, os, json, hashlib, bpy
from math import sin, cos, pi
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

repo = Path(os.environ.get("AV_ROOT", Path(__file__).resolve().parents[3]))
base = repo / "Scripts/Petrograd/Nevsky"
sys.path.insert(0, str(base))
import isaac as sector
from modules import Wall, Batch, BOX, PLASTER, STONE, GLASS, SLATE
from plan_geometry import inside
from east_landmarks import turned

sys.path.insert(0, str(repo / "Scripts/PalaceArt/StroganovPalace"))
import siteplan as stg

bpy.ops.wm.read_factory_settings(use_empty=True)
OUT = repo / "Saved/Avenue1917/Build"
OUT.mkdir(exist_ok=True, parents=True)
# build.py runs a full city export on import. Reuse just its five pure building/export routines.
driver = base / "build.py"
defs = {"triangulate", "roof", "xyz", "mesh", "export"}
nodes = [
    s
    for s in ast.parse(driver.read_text()).body
    if isinstance(s, ast.FunctionDef) and s.name in defs
]
assert len(nodes) == len(defs)
exec(compile(ast.Module(body=nodes, type_ignores=[]), str(driver), "exec"))
isaac = True
castle = mikhail = palace = extension = False
PALETTE = [
    (x, 0.5)
    for x in [
        "Facade",
        "Order",
        "Lights",
        "Zinc",
        "Sash",
        "Dressed",
        "Bronze",
        "Polished",
        "Oak",
        "Curtain",
    ]
]
mats = [bpy.data.materials.new(name) for name, _ in PALETTE]
SASH, BASE, CAST, SHAFT, DOOR, DRAPE = range(4, 10)
d = sector.survey()
cfg = sector.load("isaac.json")
boxes = []
for k in [*cfg, "I01"]:
    r = d[k][0]
    x, y = zip(*r)
    boxes.append((min(x), max(x), min(y), max(y), r))


class StreetWall(Wall):
    def opening(
        self, x, w, b, t, top, arch=0, door=False, through=False, trim=True, divs=2
    ):
        super().opening(x, w, b, t, top, arch, door, through, trim, divs)
        if through:
            return
        a, c = x - w * 0.5, x + w * 0.5
        rec = -0.34 if door else -0.22
        spring = t - arch
        cross = b + (spring - b) * 0.69
        # The old mesh has one horizontal rail but no stiles. New joinery fits inside the rebate.
        for center, rad in ((x, 0.04), (a + 0.04, 0.04), (c - 0.04, 0.04)):
            self.block(
                center - rad,
                center + rad,
                rec + 0.01,
                rec + 0.115,
                b,
                t if center == x else spring,
                SASH,
            )
        for z in (b, cross):
            self.block(a, c, rec + 0.02, rec + 0.123, z, z + 0.09, SASH)
        for y in (a, c):
            side = 1 if y == c else -1
            r = y + 0.057 * side
            self.block(r - 0.057, r + 0.057, -0.045, 0.077, b, spring, STONE)
            self.block(r - 0.033, r + 0.033, 0.076, 0.109, b, spring, STONE)
        if door:
            for i in (-1, 1):
                m = x + i * w * 0.25
                self.block(
                    m - w * 0.23,
                    m + w * 0.23,
                    rec + 0.012,
                    rec + 0.081,
                    b,
                    b + 0.87,
                    DOOR,
                )
                self.block(
                    m - w * 0.19,
                    m + w * 0.19,
                    rec + 0.08,
                    rec + 0.108,
                    b + 0.09,
                    b + 0.78,
                    DOOR,
                )
                self.block(
                    x + i * 0.097 - 0.016,
                    x + i * 0.097 + 0.016,
                    rec + 0.10,
                    rec + 0.17,
                    b + 0.88,
                    b + 1.12,
                    CAST,
                )
        if arch:
            # Elliptical archivolt with individual voussoirs
            for j in range(13):
                left = pi * (j + 0.018) / 13
                right = pi * (j + 0.982) / 13
                pts = [
                    self.at(
                        x + (w / 2 + r) * cos(q), depth, spring + (arch + r) * sin(q)
                    )
                    for depth in (-0.02, 0.13 + (0.073 if j == 6 else 0))
                    for q, r in ((left, 0), (right, 0), (right, 0.175), (left, 0.175))
                ]
                self.b.add(pts, BOX, STONE)
        else:
            self.block(a - 0.148, c + 0.148, -0.025, 0.108, t, t + 0.135, STONE)
            self.block(a - 0.158, c + 0.158, 0.075, 0.139, t + 0.09, t + 0.148, STONE)
        if key == "I08" and 5.4 < b < 8:
            # Oval escutcheon under the sill. No speculative text or hotel branding.
            for radius, depth, mat in [
                (0.325, 0.125, BASE),
                (0.252, 0.163, STONE),
                (0.196, 0.19, BASE),
            ]:
                points = [
                    self.at(
                        x + radius * cos(i * pi / 10),
                        y,
                        b - 0.531 + radius * 1.14 * sin(i * pi / 10),
                    )
                    for y in (0.006, depth)
                    for i in range(20)
                ]
                self.b.add(
                    points,
                    [(i, (i + 1) % 20, 20 + (i + 1) % 20, 20 + i) for i in range(20)]
                    + [tuple(range(39, 19, -1))],
                    mat,
                )


def embassy(rings):
    """The short chamfer (12) used to carry the complete order. Use the long square frontage."""
    batch = Batch()
    for ri, ring in enumerate(rings):
        for i, p in enumerate(ring):
            w = StreetWall(batch, p, ring[(i + 1) % len(ring)])
            if ri or i != 13:
                midpoint = w.at(w.length / 2, 1.2, 0)[:2]
                visible = not ri and not any(
                    other is not ring and inside(midpoint, other) for *_, other in boxes
                )
                sector.front(w, cfg[key], visible, False, "")
                continue
            L = w.length
            assert 46 < L < 47
            margin = 2.27
            pitch = (L - 2 * margin) / 13
            assert pitch > 2.9
            w.block(0, L, -0.39, 0.015, -0.15, 16.5, STONE, True, False)
            w.block(0, L, -0.32, 0.17, -0.16, 0.52, BASE)
            for x0, x1 in ((0, margin), (L - margin, L)):
                w.block(x0, x1, -0.28, 1.6, 0.5, 16.55, PLASTER, True)
            for j in range(13):
                mid = margin + (j + 0.5) * pitch
                for level, (bottom, top) in enumerate(
                    ((0.52, 5.2), (5.2, 11.2), (11.2, 15.43))
                ):
                    door = level == 0 and j == 6
                    span = (2.24 if door else 1.77) / 2
                    sill = 0.045 if door else bottom + 0.54
                    head = top - 0.54
                    w.panel(mid - pitch / 2, mid - span, bottom, top)
                    w.panel(mid + span, mid + pitch / 2, bottom, top)
                    w.panel(mid - span, mid + span, bottom, sill)
                    w.opening(
                        mid, 2 * span, sill, head, top, door=door, trim=False, divs=1
                    )
                    if level == 1:
                        w.block(
                            mid - 1.09,
                            mid + 1.09,
                            0.025,
                            0.27,
                            head + 0.13,
                            head + 0.3,
                            STONE,
                        )
                if j != 6:
                    w.block(
                        mid - pitch / 2, mid + pitch / 2, 0.01, 1.8, 0, 0.81, BASE, True
                    )
                    w.block(
                        mid - pitch / 2, mid + pitch / 2, 0.14, 1.89, 0.81, 1.01, STONE
                    )
            for j in range(14):
                x = margin + j * pitch
                turned(
                    w,
                    x,
                    1.06,
                    [
                        (0.03, 0.96),
                        (0.91, 0.96),
                        (1.04, 0.91),
                        (1.19, 0.79),
                        (1.29, 0.715),
                        (4, 0.695),
                        (14.41, 0.577),
                        (14.49, 0.62),
                        (14.68, 0.632),
                        (14.94, 0.76),
                        (15.03, 0.819),
                    ],
                    SHAFT,
                    24,
                )
                w.block(x - 0.81, x + 0.81, 0.22, 1.89, 15, 15.33, STONE)
                w.block(x - 0.77, x + 0.77, 0.17, 1.86, 0.02, 15.22, STONE, True, False)
            for z0, z1, dep in [
                (15.3, 15.6, 1.96),
                (15.6, 16.66, 1.86),
                (16.66, 16.81, 2.1),
                (16.81, 17, 2.32),
                (17, 17.13, 2.18),
            ]:
                w.block(-0.05, L + 0.05, -0.51, dep, z0, z1, STONE)
    roof(batch, rings, 16.5, 2.3, False)
    return batch


sector.Wall = StreetWall
records = {}


def write(key, b, origin):
    for i, face in enumerate(b.faces):
        if (
            b.slots[i] == PLASTER
            and max(b.verts[j][2] for j in face) <= 9.82
            and key == "I08"
        ):
            b.slots[i] = BASE
    rec = export("AV17_" + key, b, origin)
    file = OUT / (rec["mesh"] + ".fbx")
    sys.path.insert(0, str(Path(__file__).parent))
    from frames import finish

    finish(rec, file)
    records[key] = rec


for key in ["I02", "I07", "I08", "I09", "I10"]:
    rings = d[key]
    b = (
        embassy(rings)
        if key == "I10"
        else sector.building(key, cfg[key], rings, boxes, roof)
    )
    write(key, b, rings[0][0])
# Drawn jamb axes of Stroganov Palace. Insert a winter lining inside existing window rebates.
doc = json.loads((repo / "Docs/Historical/Union/STG17.json").read_text())
assert (
    len(stg.NEV) == 21
    and max(abs(x - y) for x, y in zip(doc["lots"]["axes_m"]["Nevsky"], stg.NEV))
    < 0.001
)


def sheet(n, e):
    a = math.radians(13.3)
    return (
        e / 100 * cos(a) - n / 100 * sin(a) + 200,
        -e / 100 * sin(a) - n / 100 * cos(a) + 26,
    )


b = Batch()
for m, r, bot, head in [
    ("Salon", 0.766, 6.037, 9.392),
    ("Rustic", 0.753, 0.965, 2.994),
    ("Pediment", 0.753, 0.965, 2.994),
    ("French", 0.766, 5.095, 9.392),
]:
    for x, y, z, yaw, *scale in doc["models"][m]["poses_cm_yaw_scale"]:
        if abs(yaw - stg.yaw) > 0.01:
            continue
        origin = sheet(x, y)
        a = math.radians(yaw)
        w = Wall(b, origin, sheet(x + 100 * cos(a), y + 100 * sin(a)))
        assert scale == [1, 1, 1] and abs(z) < 0.1
        w.panel(-r + 0.058, r - 0.058, bot + 0.063, head, -0.287, DRAPE)
assert len(b.faces) == 36, len(b.faces)
write("STG", b, sheet(*stg.ue(stg.C, 0)[:2]))
(OUT / "assets.json").write_text(json.dumps(records, indent=2))
