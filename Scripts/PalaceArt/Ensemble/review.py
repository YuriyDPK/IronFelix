"""Read back saved World Partition assets. No edits to the map."""

import json
import math
import time
import traceback

import place
import unreal as u
from pathway import points

project, out = globals()["project"], globals()["out"]
st = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
layout = [
    json.loads((project / "Saved" / s / "layout.json").read_text())
    for s in ("WinterPalace/Exterior", "GeneralStaff", "Admiralty")
]
shells = {
    "PWinter": (0, "Shell"),
    "PAdmiralty": (2, "Shell"),
    "PArch": (1, "ShellArch"),
    **{"PStaff" + s: (1, "Shell" + s) for s in ("East", "West", "Return")},
}
carriers = {"NEV_" + label: layout[b]["models"][k] for label, (b, k) in shells.items()}
cuts = layout[1]["legacy"]["indices"]
assert place.lv.load_level(place.main)
world = place.editor.get_editor_world()
assert world.get_path_name().startswith(place.main + ".")
descs = place.wp.get_actor_descs()


def near(d):
    b = d.bounds
    return b.min.x < 76000 and b.max.x > -25000 and b.max.y > -68000 and b.min.y < 37500


def actor(d):
    label = str(d.label)
    return (
        label in carriers
        or label in cuts
        or label.startswith(("GS17_", "AD17_", "WP17_"))
        or (
            near(d)
            and (
                label.startswith(("NEV_", "PA17_"))
                or "Cloud" in label
                or "NavMesh" in label
            )
        )
    )


selected = [d for d in descs if actor(d)]
place.wp.load_actors([d.guid for d in selected])
rows = {a.get_actor_label(): a for a in place.ed.get_all_level_actors()}
hlods = {str(d.actor_package): str(d.label) for d in descs if "HLOD" in str(d.name)}
reg = u.AssetRegistryHelpers.get_asset_registry()
opt = u.AssetRegistryDependencyOptions()
for key in ("include_soft_package_references", "include_hard_package_references"):
    opt.set_editor_property(key, True)


def meta(d):
    return dict(
        name=str(d.name),
        package=str(d.actor_package),
        label=str(d.label),
        guid=d.guid.export_text(),
        grid=str(d.runtime_grid),
    )


def hlod(d):
    return [
        hlods[str(r)]
        for r in (reg.get_referencers(d.actor_package, opt) or [])
        if str(r) in hlods
    ]


def read(a, k):
    try:
        return str(a.get_editor_property(k))
    except Exception:
        return "n/a"


result = dict(
    carriers={},
    groups={},
    legacy={},
    nearHLOD=[meta(d) for d in descs if near(d) and str(d.actor_package) in hlods],
    missing=[],
    issues=[],
)
ready = {str(d.label): d for d in selected}
print("ENSEMBLE_LOADED", len(selected), len(hlods), len(result["nearHLOD"]))
for label, model in carriers.items():
    d = ready[label]
    a = rows[label]
    c = a.static_mesh_component
    m = c.static_mesh
    pos = a.get_actor_location()
    scale = a.get_actor_scale3d()
    p = model["places"][0]
    distance = (pos - u.Vector(*p[:3])).length()
    materials = [v.get_name() if v else None for v in c.get_materials()]
    obj = dict(
        **meta(d),
        mesh=m.get_path_name(),
        spatial=read(a, "is_spatially_loaded"),
        layer=read(a, "hlod_layer"),
        auto=read(a, "enable_auto_lod_generation"),
        HLODrefs=hlod(d),
        nanite=st.get_nanite_settings(m).enabled,
        ucx=st.get_convex_collision_count(m),
        profile=str(c.get_collision_profile_name()),
        materials=materials,
        lods=m.get_num_lods(),
        tris=m.get_num_triangles(0),
        cm=[pos.x, pos.y, pos.z],
        error_cm=distance,
        scale=[scale.x, scale.y, scale.z],
        yaw=a.get_actor_rotation().yaw,
    )
    result["carriers"][label] = obj
    if not (
        distance < 0.24
        and (scale - u.Vector(1, 1, 1)).length() < 1e-4
        and abs(obj["yaw"] - p[3]) < 0.02
        and obj["ucx"] == model["collision"]
        and all(materials)
        and materials
        and c.get_collision_enabled() != u.CollisionEnabled.NO_COLLISION
        and m.get_name() == model["name"]
        and sum(1 for t in selected if str(t.label) == label) == 1
    ):
        result["issues"].append(label)
batch = place.make_batches()
for name, indices in cuts.items():
    c = rows[name].get_component_by_class(u.InstancedStaticMeshComponent)
    result["legacy"][name] = [len(batch[name][3]), len(indices), c.get_instance_count()]
    if c.get_instance_count() != len(batch[name][3]) - len(indices):
        result["issues"].append(name)
for d in selected:
    name = str(d.label)
    if name not in rows:
        result["missing"].append(name)
        continue
    if not name.startswith(("GS17_", "AD17_", "WP17_")):
        continue
    a = rows[name]
    c = a.get_component_by_class(u.InstancedStaticMeshComponent)
    if not c or not c.get_instance_count():
        continue
    m = c.static_mesh
    if (
        not all(c.get_materials())
        or name in result["groups"]
        or c.get_collision_enabled() != u.CollisionEnabled.NO_COLLISION
    ):
        result["issues"].append(name)
    result["groups"][name] = dict(
        count=c.get_instance_count(),
        mesh=m.get_path_name(),
        lods=m.get_num_lods(),
        nanite=st.get_nanite_settings(m).enabled,
        spatial=read(a, "is_spatially_loaded"),
        cull=read(c, "instance_end_cull_distance"),
    )


def flush():
    (out / "audit.json").write_text(json.dumps(result, indent=2))


flush()
print("ENSEMBLE_AUDIT", len(result["groups"]), result["issues"][:6])


def check_route():
    route = dict(steps=0, probes=0, unsupported=[], blocked=[], metres=0)
    args = [u.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], u.DrawDebugTrace.NONE, False]
    opts = [
        [u.ObjectTypeQuery.OBJECT_TYPE_QUERY1, u.ObjectTypeQuery.OBJECT_TYPE_QUERY2],
        False,
        [],
        u.DrawDebugTrace.NONE,
        False,
    ]
    quay = rows.get("NEV_PQuay")
    if quay:
        c = quay.static_mesh_component
        route["quay"] = [
            str(quay.get_actor_bounds(True)),
            str(c.get_collision_enabled()),
            str(c.get_collision_profile_name()),
            c.static_mesh.get_name(),
            st.get_convex_collision_count(c.static_mesh),
        ]

    def query(p, hi, lo, objects=False):
        a = p + u.Vector(0, 0, hi)
        b = p - u.Vector(0, 0, lo)
        if objects:
            return u.SystemLibrary.line_trace_single_for_objects(world, a, b, *opts)
        return u.SystemLibrary.line_trace_single(world, a, b, *args)

    def describe_hit(hit):
        return hit.export_text() if hit else None

    p0 = u.Vector(*points[0], 0)
    route["test"] = [describe_hit(query(p0, 220, 500, o)) for o in (False, True)]
    print("ENSEMBLE_SURFACE", route.get("quay"), route["test"])
    for i, (a, b) in enumerate(zip(points, points[1:])):
        length = math.dist(a, b)
        route["metres"] += length / 100.0
        n = math.ceil(length / 50)
        for j in range(n + 1):
            x, y = (a[k] + (b[k] - a[k]) * j / n for k in (0, 1))
            route["steps"] += 1
            for offset in (-125, 0, 125):
                p = u.Vector(
                    x - offset * (b[1] - a[1]) / length,
                    y + offset * (b[0] - a[0]) / length,
                    0,
                )
                route["probes"] += 1
                if not query(p, 55, 50) and not query(p, 55, 50, True):
                    route["unsupported"].append([i, j, offset])
        hit = u.SystemLibrary.capsule_trace_single(
            world, u.Vector(*a, 115), u.Vector(*b, 115), 42, 90, *args
        )
        if hit:
            route["blocked"].append([i, describe_hit(hit)])
    result["route"] = route
    flush()
    print(
        "ENSEMBLE_ROUTE",
        route["steps"],
        len(route["unsupported"]),
        str(route["blocked"])[:230],
    )


shots = [
    ("Panorama", (-3210, 18780, 20616), (21900, -10900, 900)),
    ("Winter", (24437, -3375, 171), (35057, -6289, 1240)),
    ("Staff", (21940, 4350, 173), (16148, 8651, 1630)),
    ("Admiralty", (3973, -35372, 179), (9327, -39516, 2850)),
]
u.EditorPythonScripting.set_keep_python_script_alive(True)
clock = time.monotonic()
counter = 0
busy = False


def capture(dt):
    global counter, busy
    if busy:
        return
    busy = True
    try:
        index = counter // 74
        if index >= len(shots) or time.monotonic() - clock > 720:
            u.unregister_slate_post_tick_callback(handle)
            u.EditorPythonScripting.set_keep_python_script_alive(False)
            u.SystemLibrary.execute_console_command(world, "QUIT_EDITOR")
            return
        label, eye, aim = shots[index]
        if counter == 42:
            check_route()
        if counter % 74 == 73 and not (out / (label + ".png")).exists():
            return
        if counter % 74 == 1:
            v = u.Vector(*eye)
            place.editor.set_level_viewport_camera_info(
                v, u.MathLibrary.find_look_at_rotation(v, u.Vector(*aim))
            )
        if counter % 74 == 60:
            u.AutomationLibrary.take_high_res_screenshot(
                1920, 1080, str(out / (label + ".png"))
            )
            print("ENSEMBLE_VIEW", label)
        counter += 1
    except Exception:
        print("ENSEMBLE_VIEW_ERROR", traceback.format_exc())
        counter = 100000
    finally:
        busy = False


handle = u.register_slate_post_tick_callback(capture)
