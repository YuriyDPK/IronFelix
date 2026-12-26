"""Blender-only QA. Read back the FBX, check UCX, UV and camera visibility."""

from pathlib import Path
import hashlib
import time
import json
import bpy
import numpy as np
from mathutils import Vector

src = Path(__file__).resolve().parent
out = src.parents[2] / "Saved/Admiralty"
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
    print("AD17_READ", k, len(m.polygons), delta, flush=True)
    return delta


def passage_tests():
    target = out / "Admiralty1917.blend"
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
            for h in (0.5, 1.9, 2.4):
                if name == "west":
                    y = -(sum(ys) + u * (ys[1] - ys[0])) / 2
                    a, b = (xs[0], y, h), (xs[1], y, h)
                else:
                    x = (sum(xs) + u * (xs[1] - xs[0])) / 2
                    a, b = (x, -ys[0], h), (x, -ys[1], h)
                hit = ray(a, b)
                assert not hit, (name, hit, a, b)
                samples += 1
    # Ground contact / solid jambs on every leg.
    for a, b in [
        ((8, -24, 1), (8, 1, 1)),
        ((-8, -24, 1), (-8, 1, 1)),
        ((82, -18, 1), (82, 5, 1)),
        ((-89, -18, 1), (-89, 5, 1)),
        ((222, 44, 1), (190, 44, 1)),
        ((-222, 37, 1), (-190, 37, 1)),
        ((184, 168, 1), (184, 140, 1)),
        ((-184, 168, 1), (-184, 140, 1)),
        ((70, 19, 1), (70, 32, 1)),
        ((-70, 19, 1), (-70, 32, 1)),
    ]:
        assert ray(a, b), (a, b)
    return samples


errors = [readback(k, record) for k, record in data["models"].items()]
report = dict(
    sha256=digest(out / "layout.json"),
    models=len(errors),
    worst_extent_m=max(errors),
    clear_rays=passage_tests(),
    positive_rays=10,
    seconds=round(time.monotonic() - started, 2),
)
(out / "validation.json").write_text(json.dumps(report, indent=2))
print("AD17_VALIDATED", report)
