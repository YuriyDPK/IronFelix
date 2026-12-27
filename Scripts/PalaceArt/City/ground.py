"""Blender background. Clip survey ribbons against one shared arrangement before meshing.
The received CI17.1 stays immutable. Every derived surface uses the city tangent plane."""

import bpy, json, time, hashlib
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
from pathlib import Path
from collections import defaultdict
from math import dist, cos, sin, pi, floor

start = time.monotonic()
root = Path(__file__).resolve().parents[3]
doc = root / "Docs/Historical/FullCity"
out = root / "Saved/FullCity/Fbx"
out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
ci = json.loads((doc / "CI17.json").read_text())
sd = json.loads((doc / "SD17.json").read_text())
ax, ay = ci["frame"]["offset"]


def ue(p, z=0):
    return [round(100 * t, 4) for t in (p[1] + ax, p[0] + ay, z)]


def unit(p, q):
    l = dist(p, q)
    return ((q[0] - p[0]) / l, (q[1] - p[1]) / l)


def at(p, u, x, y=0):
    return p[0] + x * u[0] - y * u[1], p[1] + x * u[1] + y * u[0]


def polyline(l):
    for p, q in zip(l, l[1:]):
        if dist(p, q) > 0.02:
            yield p, q, unit(p, q), dist(p, q)


def rect(p, u, l, r, y=0, x=0):
    return [at(p, u, t, y + s) for t, s in ((x, -r), (l, -r), (l, r), (x, r))]


def det(p, q, r):
    return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])


def face(poly, tag):
    a = []
    for p in poly:
        if not a or dist(a[-1], p) > 0.003:
            a.append(p)
    if dist(a[0], a[-1]) < 0.003:
        a.pop()
    if len(a) < 3:
        return
    if sum(p[0] * q[1] - p[1] * q[0] for p, q in zip(a, a[1:] + a[:1])) < 0:
        a.reverse()
    polys.append(list(range(len(points), len(points) + len(a))))
    points.extend(Vector(p) for p in a)
    tags.append(tag)


def strip(line, r, tag):
    for p, q, u, d in polyline(line):
        face(rect(p, u, d, r), tag)
    for p in line[1:-1]:
        face(
            [
                (p[0] + r * cos(i * pi / 10), p[1] + r * sin(i * pi / 10))
                for i in range(20)
            ],
            tag,
        )


def foot(p, a, b):
    u = unit(a, b)
    return dist(
        p,
        at(a, u, max(0, min(dist(a, b), (p[0] - a[0]) * u[0] + (p[1] - a[1]) * u[1]))),
    )


def bounds(p):
    return (floor(p[0] / 180), floor(p[1] / 180))


def triangle(p, q, r, k, water=False):
    if abs(det(p, q, r)) < 0.000005:
        return
    if det(p, q, r) < 0:
        q, r = r, q
    t = tuple((a + b + c) / 3 for a, b, c in zip(p, q, r))
    g = ("Ice" if water else "Pave", *bounds(t))

    def surface(v):
        z = height[k]
        return (*v, z)

    f = [surface(v) for v in [p, q, r]]
    bins[g].append((k, f))
    if not water:
        for i, v in enumerate(f):
            w = f[(i + 1) % 3]
            edge = tuple(sorted((v[:2], w[:2])))
            borders[edge].append((g, v, w))


def solve(water=False):
    vs, _, ts, _, _, fs = delaunay_2d_cdt(points, [], polys, 0, 0.001, True)
    # Overlapping, collinear strip ends can flood CDT face origins. Classify
    # each constrained triangle in the input polygons at its own centroid.
    cells = defaultdict(list)
    step = 24
    for poly, tag in zip(polys, tags):
        ring = [tuple(points[i]) for i in poly]
        xx, yy = zip(*ring)
        edges = [
            (a, b, c, d) for (a, b), (c, d) in zip(ring, ring[1:] + ring[:1]) if b != d
        ]
        for i in range(floor(min(xx) / step), floor(max(xx) / step) + 1):
            for j in range(floor(min(yy) / step), floor(max(yy) / step) + 1):
                cells[i, j].append((rank.index(tag), tag, edges))
    for f in ts:
        tri = [tuple(vs[i]) for i in f]
        x, y = [sum(v) / 3 for v in zip(*tri)]
        winner = -1
        mat = None
        for priority, tag, edges in cells[floor(x / step), floor(y / step)]:
            if (
                priority > winner
                and sum(
                    (b > y) != (d > y) and x < a + (c - a) * (y - b) / (d - b)
                    for a, b, c, d in edges
                )
                % 2
            ):
                winner = priority
                mat = tag
        if mat != "Cut" and mat:
            triangle(*tri, mat, water)


def clear():
    points.clear()
    polys.clear()
    tags.clear()


points = []
polys = []
tags = []
bins = defaultdict(list)
borders = defaultdict(list)
height = {
    "Setts": 0.061,
    "EndGrain": 0.061,
    "Cobbles": 0.061,
    "Walk": 0.165,
    "Kerb": 0.167,
    "Rille": 0.062,
    "Neva": -3.47,
    "Lane": 0.039,
    "Apron": 0.043,
}
rank = [
    "Neva",
    "Lane",
    "Walk",
    "Kerb",
    "Rille",
    "Cobbles",
    "Setts",
    "EndGrain",
    "Cut",
    "Apron",
]
layers = ci["parcels"]
roads = {a["id"]: a for a in ci["roads"]}
guards = sd["seams"]["suggestion_only"]
assert not guards["crossings"] and guards["minimum_distance_m"] > 10.5
# Senate already covers the first 58m of the amended boulevard.
roads["Guards"]["axis"] = guards["axis"][1:]
# Follow the measured road rather than the chord across the houses on Bolshaya Morskaya.
atlas = json.loads((root / "Content/Cartography/Atlas.json").read_text())
street = [
    [round(x - ay, 3), round(-y - ax, 3)]
    for name, x, y, xx, yy in atlas["roads"]
    if name == "Большая Морская улица" and 78 < x - ay < 298 and -345 < -y - ax < -104
]
roads["Sea"]["axis"][1:2] = sorted(street, key=lambda p: p[1])
roads["IsaacE"]["axis"][1:] = [
    [-230, -375],
    [-216.6, -376],
    [-217.65, -396],
    [-219, -438],
]
roads["Gallery"]["width"] = 6.4
roads["Gallery"]["walk_each"] = 1.15
roads["Million"]["axis"][0] = [289, 266]
roads["CanalE"]["axis"] = [
    [267.4, 598.1],
    [291, 567],
    [366, 471],
    [371, 464],
    [412, 415],
]
roads["PalaceQuay"]["axis"] += [[728, 884], [836, 943], [912, 986], [980, 1001]]
roads["Million"]["axis"] += [[748, 780], [832, 841], [956, 900]]
for key, r in roads.items():
    line = r["axis"]
    w = r["width"] / 2
    for radius, k in [
        (w + r["walk_each"], "Walk"),
        (w + 0.29, "Kerb"),
        (w + 0.07, "Rille"),
        (w, {"Wood": "EndGrain"}.get(r["skin"], r["skin"])),
    ]:
        strip(line, radius, k)
for k in ("Fence", "Square", "PAlexander", "Pool", "Fountain"):
    face(layers[k][0], "Cut")
for k in [
    "PWinter",
    "PAdmiralty",
    "PGuard",
    "PNew",
    "PTheatre",
    "PReserve",
    "PSmall",
    "POld",
    "PStaffWest",
    "PStaffEast",
    "I01",
]:
    face(layers[k][0], "Cut")
for k, v in sd["lots"].items():
    # Provide courtyard and arch floors on the Senate/Synod side up to the property line.
    if "rings_en" in v:
        face(v["rings_en"][0], "Lane" if v["anchor_en"][0] < -570 else "Cut")
    for gate in v.get("passages", []):
        line = gate["en"]
        if k in ("FExtASenate", "FBlockw147400352", "FBlockw97805766"):
            # Extend both ends past the exact portal planes. The threshold cannot terminate on a triangle edge.
            line = [at(line[0], unit(*line), -2.25), at(line[-1], unit(*line), 2.25)]
        strip(line, gate["width"] * 0.52, "Lane")
for key in ("AdmiraltyQuay", "Gallery", "Guards", "Senate"):
    line = roads[key]["axis"]
    for a, b in ((line[0], line[1]), (line[-1], line[-2])):
        face(rect(a, unit(a, b), 0.25, roads[key]["width"] * 0.5, x=-0.75), "Lane")
# Do not pave the water below a bridge or cantilever over the canal.
a, b = ci["bridges"]["Palace"]["en"]
u = unit(a, b)
face(rect(a, u, dist(a, b) + 2.19, 14.05, x=-2.19), "Cut")
for offset in (-4.2, dist(a, b) + 1.98):
    face(rect(a, u, offset + 2.22, 13.63, x=offset), "Apron")
for k in ("Bridge", "First"):
    face(layers[k][0], "Cut")
face(layers["Canal"][0], "Cut")
# The eastern shore of the canal ends here, before the post-1917 second bridge.
channel = ci["bank"] + list(reversed(ci["island"]))
face(channel, "Cut")
# Traffic on the Pevchesky span remains on its original crown and railings.
face([(386, 287), (412, 286), (416, 329), (389, 330)], "Cut")
solve()
from collections import Counter

surfaces = Counter(k for rows in bins.values() for k, t in rows)
print("CITY_MATERIALS", surfaces)
assert surfaces["Walk"] > 150 and surfaces["Rille"] > 150 and surfaces["Apron"] > 0
for records in borders.values():
    assert len(records) <= 2
    g, v, w = max(records, key=lambda r: r[1][2])
    low = min(r[1][2] for r in records) if len(records) == 2 else -0.045
    if low >= v[2] - 0.003:
        continue
    a, b = (*v[:2], low), (*w[:2], low)
    bins[g].extend([("Kerb", [v, a, w]), ("Kerb", [w, a, b])])
clear()
face(channel, "Neva")
face(layers["Canal"][0], "Neva")
# Sample distance-to-bank across the surface for the winter ice lead.
for x in range(-800, 501, 32):
    for y in range(-160, 811, 32):
        points.append(Vector((x, y)))
solve(True)
wet = [s for l in (ci["bank"], ci["island"], layers["Canal"][0]) for s in polyline(l)]
shore = {}


def bank(v):
    if v not in shore:
        shore[v] = min(1, min(foot(v[:2], a, b) for a, b, _, _ in wet) / 96)
    return shore[v]


materials = {k: bpy.data.materials.new(k) for k in height}
layout = {}
miss = 0
for (typ, e, n), tris in sorted(bins.items()):
    name = (
        "SM_CI17_"
        + typ
        + "_"
        + str(e).replace("-", "W")
        + "_"
        + str(n).replace("-", "S")
    )
    pivot = ((e + 0.5) * 180, (n + 0.5) * 180)
    verts = {}
    faces = []
    slots = sorted(set(k for k, f in tris))
    for _, f in tris:
        faces.append([verts.setdefault(p, len(verts)) for p in f])
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(y - pivot[1], pivot[0] - x, z) for x, y, z in verts], [], faces)
    for k in slots:
        mesh.materials.append(materials[k])
    uv = mesh.uv_layers.new(name="Surface")
    flow = mesh.uv_layers.new(name="Bank")
    for f, (k, t) in zip(mesh.polygons, tris):
        f.material_index = slots.index(k)
        # Local planar basis per face. Preserve tangent precision even on sliver cuts.
        a, b, c = map(Vector, t)
        tangent = max([b - a, c - a], key=lambda v: v.length_squared).normalized()
        bitangent = (b - a).cross(c - a).normalized().cross(tangent)
        tu = max(abs((p - a).dot(tangent)) for p in (b, c))
        tv = max(abs((p - a).dot(bitangent)) for p in (b, c))
        for j, (x, y, z) in zip(f.loop_indices, t):
            delta = Vector((x, y, z)) - a
            uv.data[j].uv = (
                delta.dot(tangent) / max(0.000001, tu),
                delta.dot(bitangent) / max(0.000001, tv),
            )
            flow.data[j].uv = (bank((x, y, z)) if typ == "Ice" else 0, 0)
    mesh.update()
    assert not mesh.validate(), name
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    digest = hashlib.sha256(repr((tris, slots, "ci17.fbx.5")).encode()).hexdigest()[:14]
    f = out / (name + "_" + digest + ".fbx")
    if not f.exists():
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        assert "FINISHED" in bpy.ops.export_scene.fbx(
            filepath=str(f),
            use_selection=True,
            object_types={"MESH"},
            apply_unit_scale=True,
            axis_forward="-Y",
            axis_up="Z",
            mesh_smooth_type="FACE",
            use_tspace=False,
            bake_anim=False,
        )
        miss += 1
    layout[name] = dict(
        hash=digest,
        file=f.name,
        slots=slots,
        triangles=len(tris),
        position=ue(pivot),
        collision=typ != "Ice",
        path="/Game/Environment/PalaceArt/City/" + digest + "/" + name,
    )
    bpy.data.objects.remove(obj, do_unlink=True)
(out / "layout.json").write_text(json.dumps(layout, indent=1))
(doc / "Streets.json").write_text(
    json.dumps(
        dict(
            roads=roads,
            walkableAxes={
                "MoikaW": roads["MoikaW"]["axis"][:-1],
                "MoikaNE": roads["MoikaNE"]["axis"][1:],
            },
            boulevard=guards,
            coast=ci["bank"],
            offset=[ax, ay],
            tiles=layout,
        ),
        ensure_ascii=False,
        indent=1,
    )
)
print(
    "SURFACES",
    len(layout),
    "NEW",
    miss,
    "TRIS",
    sum(r["triangles"] for r in layout.values()),
    "SECONDS",
    round(time.monotonic() - start, 2),
)
