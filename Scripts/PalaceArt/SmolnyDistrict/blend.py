"""Create an editable metre-based Blender scene. Repeated objects share mesh data."""

from pathlib import Path
import math, os, sys, json, hashlib, time
import bpy

src = Path(__file__).resolve().parent
sys.path.insert(0, str(src))
from blocks import generate, SURVEY

sys.path.insert(0, str(src.parent))
from palette import palette

out = src.parents[2] / "Saved/SmolnyDistrict"
stamp = out / "scene.json"
target = out / "SmolnyDistrict.blend"
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
layout = json.loads((out / "layout.json").read_text())
signature = hashlib.sha256(
    repr(
        [
            bpy.app.version,
            sha(src / "blend.py"),
            sha(src / "finishes.json"),
            sha(out / "layout.json"),
            palette,
        ]
    ).encode()
).hexdigest()


def scene():
    start = time.monotonic()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    view = bpy.context.scene
    view.unit_settings.system = "METRIC"
    view.unit_settings.scale_length = 1
    view["frame"] = json.dumps(SURVEY["frame"])
    materials = json.loads((src / "finishes.json").read_text())
    mats = {}
    rows, models = generate()
    cache = {}

    def mesh(k):
        if k in cache:
            return cache[k]
        g = models[k]
        m = bpy.data.meshes.new(k)
        m.from_pydata([(x, -y, z) for x, y, z in g.v], [], [f[::-1] for f in g.f])
        m.update()
        slots = sorted(set(g.slots))
        for s in slots:
            if s not in mats:
                _, rgb, r, b, _ = (
                    materials[s]
                    if s in materials
                    else (None, palette[s][1], *palette[s][3:6])
                )
                col = [(v / 255) ** 2.2 for v in bytes.fromhex(rgb)] + [1]
                mat = bpy.data.materials.new(s)
                mat.diffuse_color = col
                mat.use_nodes = True
                node = mat.node_tree.nodes.get("Principled BSDF")
                for key, v in [("Base Color", col), ("Roughness", r), ("Metallic", b)]:
                    node.inputs[key].default_value = v
                mats[s] = mat
            m.materials.append(mats[s])
        m.polygons.foreach_set("material_index", [slots.index(x) for x in g.slots])
        cache[k] = m
        return m

    collections = {}
    for k, r in rows.items():
        group = r["section"]
        if group not in collections:
            col = collections[group] = bpy.data.collections.new(group)
            view.collection.children.link(col)
            col.hide_viewport = col.hide_render = group in ("Closure", "Guard", "VRC")
        col = collections[group]

        def add(name, x=0, y=0, z=0, a=0, u=1, v=1, h=1):
            ob = bpy.data.objects.new(k + "_" + name, mesh(name))
            col.objects.link(ob)
            ob.location = (x + r["pivot_cm"][0] / 100, -y - r["pivot_cm"][1] / 100, z)
            ob.rotation_euler.z = -math.radians(a)
            ob.scale = (u, v, h)
            ob["UE_cm"] = r["pivot_cm"]
            ob["Reference"] = r["ref"]

        add(k)
        for part, instances in r["groups"].items():
            for p in instances:
                add(part, *p)
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            space = area.spaces.active
            space.clip_end = 16000
            space.clip_start = 0.08
            space.region_3d.view_distance = 392
            space.region_3d.view_location = (1210, -4450, 11)
            space.shading.color_type = "MATERIAL"
            space.overlay.show_floor = False
    assert len(cache) == len(models)
    assert len(view.objects) == sum(
        1 + sum(len(v) for v in r["groups"].values()) for r in rows.values()
    )
    assert "FINISHED" in bpy.ops.wm.save_as_mainfile(
        filepath=str(target), compress=True
    )
    stamp.write_text(
        json.dumps(
            dict(
                signature=signature,
                blend_sha256=sha(target),
                seconds=time.monotonic() - start,
                objects=len(view.objects),
            ),
            indent=2,
        )
    )
    print(stamp.read_text())


if (
    stamp.exists()
    and target.exists()
    and json.loads(stamp.read_text())["signature"] == signature
    and json.loads(stamp.read_text())["blend_sha256"] == sha(target)
):
    print("SMI17 cached scene")
else:
    scene()
