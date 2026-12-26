"""Blender-only QA. Read back the FBX, check UCX, UV and camera visibility."""

from pathlib import Path
import hashlib
import time
import json
import bpy
import numpy as np
from mathutils import Vector

src = Path(__file__).resolve().parent
out = src.parents[2] / "Saved/NewHermitage"
data = json.loads((out / "layout.json").read_text())
started = time.monotonic()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def readback(k, record):
    path = out / record["file"]
    assert digest(path) == record["sha256"]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if hasattr(bpy.ops.wm, "fbx_import"):
        bpy.ops.wm.fbx_import(filepath=str(path))
    else:
        bpy.ops.import_scene.fbx(filepath=str(path), use_anim=False)
    obs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    col = [o for o in obs if o.name.startswith("UCX_" + record["name"] + "_")]
    assert len(col) == record["collision"] and len(obs) == 1 + len(col), (
        k,
        len(obs),
        len(col),
    )
    for hull in col:
        assert len(hull.data.vertices) == 8
    obj = next(o for o in obs if o not in col)
    m = obj.data
    assert obj.name == record["name"] and len(m.polygons) == record["triangles"], (
        k,
        len(m.polygons),
    )
    assert sorted(s.name for s in m.materials) == record["slots"], (
        k,
        [s.name for s in m.materials],
    )
    assert len(m.uv_layers) > 0 and len(m.loops) == 3 * len(m.polygons)
    a = np.empty(2 * len(m.loops), dtype=np.float32)
    m.uv_layers.active.uv.foreach_get("vector", a)
    u = a.reshape((-1, 3, 2)).astype(float)
    p, q = u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]
    cross = p[:, 0] * q[:, 1] - p[:, 1] * q[:, 0]
    assert np.isfinite(u).all() and (abs(cross) > 1e-12).all(), (
        k,
        np.sum(abs(cross) <= 1e-12),
    )
    points = [obj.matrix_world @ Vector(p) for p in obj.bound_box]
    bounds = [[f(a) for a in zip(*points)] for f in (min, max)]
    delta = float(
        np.max(np.abs(np.array(bounds) - np.array(record["bounds_blender_m"])))
    )
    assert delta < 0.001, (k, bounds, record["bounds_blender_m"])
    print("NH17_READ", k, len(m.polygons), delta, flush=True)
    return delta


def passage_tests():
    target = out / "NewHermitage1917.blend"
    assert data["blend_sha256"] == digest(target)
    bpy.ops.wm.open_mainfile(filepath=str(target))
    scene = bpy.context.scene
    deps = bpy.context.evaluated_depsgraph_get()
    assert len(scene.objects) == data["counts"]["instances"]
    assert all(im.packed_file for im in bpy.data.images if im.name.startswith("T_PA_"))

    def ray(a, b):
        x, y = Vector(a), Vector(b)
        hit, pt, normal, idx, ob, matrix = scene.ray_cast(
            deps, x, (y - x).normalized(), distance=(y - x).length
        )
        return ob.name if hit else ""

    samples = 0
    for name, (xs, ys, zs) in data["checks"]["passages_m"].items():
        for u in [-0.88, 0, 0.88]:
            for h in (zs[0] + 0.23, zs[0] + 1.56, zs[1] - 0.12):
                if xs[1] - xs[0] > ys[1] - ys[0]:
                    y = -(sum(ys) + u * (ys[1] - ys[0])) / 2
                    a, b = (xs[0], y, h), (xs[1], y, h)
                else:
                    x = (sum(xs) + u * (xs[1] - xs[0])) / 2
                    a, b = (x, -ys[0], h), (x, -ys[1], h)
                hit = ray(a, b)
                assert not hit, (name, hit, a, b)
                samples += 1
    # Ground contact / solid jambs on every leg.
    for a, b in data["checks"]["solid_rays_m"]:

        def as_blender(p):
            return (p[0], -p[1], p[2])

        assert ray(as_blender(a), as_blender(b)), (a, b)
    # From street to both stair landings and along each sloping carriage route.
    for sign in (-1, 1):
        for j in range(12):
            for x, y, z in [
                (sign * (2.33 + 0.379 * (j + 0.5)), 7.69, 2.1 - j * (2.1 - 0.152) / 12),
                (
                    sign * (10.14 + 18.28 * (j + 0.5) / 12),
                    3.12 + 3.526 * (j + 0.5) / 12,
                    2.1 - (2.1 - 0.152) * (j + 0.5) / 12,
                ),
            ]:
                hit, pt, normal, *_ = scene.ray_cast(
                    deps, Vector((x, -y, z + 0.77)), Vector((0, 0, -1)), distance=0.79
                )
                assert hit and abs(z - pt.z) < 0.002 and normal.z > 0.97, (x, y, z, pt)
    return samples


errors = [readback(k, record) for k, record in data["models"].items()]
report = dict(
    sha256=digest(out / "layout.json"),
    models=len(errors),
    worst_extent_m=max(errors),
    clear_rays=passage_tests(),
    positive_rays=len(data["checks"]["solid_rays_m"]),
    stair_samples=48,
    seconds=round(time.monotonic() - started, 2),
)
(out / "validation.json").write_text(json.dumps(report, indent=2))
print("NH17_VALIDATED", report)
