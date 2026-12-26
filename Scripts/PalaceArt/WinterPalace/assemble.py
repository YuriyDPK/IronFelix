"""Called by install.py after mesh/slot/collision verification, on one level only."""

import math, time, os, json
import unreal as u
import place
from materials import root, asset, project, overrides
from winter_finishes import SHELL_MAP
from pathlib import Path

assert __debug__
# Values injected by the import entry point.
if not all(k in globals() for k in ("data", "undo", "old", "meshes", "out")):
    raise RuntimeError("Run WinterPalace/install.py")
data, undo, old, meshes = (
    globals()[name] for name in ("data", "undo", "old", "meshes")
)
models = data["models"]
out = globals()["out"]
is_exterior = bool(globals().get("full", False))
materials = globals().get("mats", {})
assert is_exterior == ("legacy" in data)
ex_path = project / "Saved/WinterPalace/Exterior/layout.json"
ex_record = (
    data
    if is_exterior
    else (json.loads(ex_path.read_text()) if ex_path.is_file() else {})
)
pilot_record = json.loads((project / "Saved/WinterPalace/layout.json").read_text())

start = time.monotonic()
cx, cy, _ = data["center"]
yaw = data["yaw"]
c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))


def local(p):
    x, y = p[0] - cx, p[1] - cy
    return (x * c + y * s, y * c - x * s)


def affected(p):
    x, y = local(p)
    return abs(x) < 100 * data["extent"] and -150 < y < 125


def transform(p):
    t = u.Transform()
    t.translation = u.Vector(*p[:3])
    t.rotation = u.Rotator(yaw=p[3]).quaternion()
    t.scale3d = u.Vector(*(p[4:] if len(p) == 7 else (p[4],) * 3))
    return t


def component(a):
    return a.get_component_by_class(u.InstancedStaticMeshComponent)


def check(comp, points):
    assert comp.get_instance_count() == len(points)
    for i, p in enumerate(points):
        actual = comp.get_instance_transform(i, True)
        expected = transform(p)
        assert (actual.translation - expected.translation).length() < 0.24, (
            i,
            p,
            actual,
        )
        assert (actual.scale3d - expected.scale3d).length() < 0.015, (i, p, actual)
        assert abs((actual.rotation.rotator().yaw - p[3] + 180) % 360 - 180) < 0.15


def assign(a, m, pts):
    comp = component(a)
    a.modify()
    comp.modify()
    comp.clear_instances()
    if comp.static_mesh != m:
        comp.set_static_mesh(m)
    if pts:
        comp.add_instances([transform(p) for p in pts], False, True, True)
    check(comp, pts)
    return comp


# Filter only the verified PA17 emissions for PWinter. Other buildings may
# contribute to the very same ISM actor, including their doors and transoms.
groups = {}
offsets = ex_record.get("legacy", {})
if offsets:
    from ledger import cut

    assert offsets == cut() and sum(offsets.values()) == 3381
ledger_groups = {}
source_layout = json.loads((project / "Saved/Art/Fbx/layout.json").read_text())
for key, count in offsets.items():
    record = source_layout[key]
    for t in record["placements"][:count]:
        label = f"PA17_{key}_{int(t[0] // 19200)}_{int(t[1] // 19200)}"
        ledger_groups.setdefault(label, []).append(t)
for label, (key, mesh, col, pts) in place.make_batches().items():
    if key not in {
        "Grille",
        "Archivolt",
        "Sill",
        "Crown",
        "Capital",
        "Parapet",
        "Cartouche",
        "Transom",
        "Casement",
        "Vase",
        "Drain",
    }:
        continue
    pilot = [p for p in pts if key == "Drain" or not affected(p)]
    count = len(ledger_groups.get(label, []))
    assert pts[:count] == ledger_groups.get(label, [])
    if count or len(pilot) != len(pts):
        assert not col
        groups[label] = (mesh, pts, pilot, pts[count:])
assert sum(len(pts) - len(pilot) for _, pts, pilot, _ in groups.values()) == 117
print("WP17_CUT", len(groups), sum(offsets.values()) if is_exterior else 117)
assert place.lv.load_level(place.main)
world = place.editor.get_editor_world()
assert (
    world.get_path_name().startswith(place.main + ".")
    and not place.lv.is_in_play_in_editor()
)
target = "NEV_PWinter"
prefix = "WP17_South_"
desc = [
    a
    for a in place.wp.get_actor_descs()
    if str(a.label) in groups
    or str(a.label) == target
    or str(a.label).startswith(prefix)
]
place.wp.load_actors([a.guid for a in desc])
labels = set(str(a.label) for a in desc)
rows = {
    a.get_actor_label(): a
    for a in place.ed.get_all_level_actors()
    if a.get_actor_label() in labels
}
assert len(rows) == len(desc) and set(groups) <= set(rows)
house = rows[target]
comp = house.static_mesh_component
assert "NEV_ID_PWinter" in list(map(str, house.tags)) and "NEV_HASH_" + data[
    "original"
] in list(map(str, house.tags))
assert (
    house.get_actor_location() - u.Vector(*models["Shell"]["places"][0][:3])
).length() < 0.05
assert comp.static_mesh == old or comp.static_mesh.get_path_name().startswith(
    root + "/WinterPalace/Meshes/"
)
known = set(pilot_record["models"]) | set(ex_record.get("models", {}))
assert set(rows) - set(groups) - {target} <= {prefix + k for k in known}
pending = {}
for label, (mesh, pts, pilot, exterior) in groups.items():
    a = rows[label]
    assert (
        "PalaceArt1917" in list(map(str, a.tags)) and component(a).static_mesh == mesh
    )
    existing = next(
        (
            items
            for items in (pts, pilot, exterior)
            if len(items) == component(a).get_instance_count()
        ),
        None,
    )
    assert existing is not None, ("external group conflict", label)
    check(component(a), existing)
    desired = pts if undo else exterior if is_exterior else pilot
    if existing != desired:
        pending[label] = (mesh, desired)
for label, a in rows.items():
    if label.startswith(prefix):
        assert "WinterPortico1917" in list(map(str, a.tags))
        assert (
            component(a).static_mesh.get_path_name().startswith(root + "/WinterPalace/")
        )
before = {
    str(k): comp.get_material(i) for i, k in enumerate(comp.get_material_slot_names())
}
previous = {
    k: asset(root + "/Finishes/MI_PA_" + v) for k, v in overrides["PWinter"].items()
}
assert all(
    before[k] == v
    or before[k].get_path_name().startswith(root + "/WinterPalace/Materials/MI_WP17_")
    for k, v in previous.items()
)
save_rows = {target: house}
with u.ScopedEditorTransaction("Winter Palace 1917"):
    house.modify()
    comp.modify()
    comp.set_static_mesh(old if undo else meshes["Shell"])
    for i, k in enumerate(comp.get_material_slot_names()):
        wanted = materials[SHELL_MAP[str(k)]] if is_exterior else previous[str(k)]
        assert wanted
        comp.set_material(i, wanted)
    for label, (mesh, desired) in pending.items():
        a = save_rows[label] = rows[label]
        assign(a, mesh, desired)
        tags = [
            str(t)
            for t in a.tags
            if str(t) not in ("WinterPorticoCut", "WP17ExteriorCut")
        ]
        if len(desired) < len(groups[label][1]):
            tags.append("WP17ExteriorCut" if is_exterior else "WinterPorticoCut")
        a.tags = [u.Name(t) for t in tags]
    for key in sorted(known - {"Shell"}):
        label = prefix + key
        a = rows.get(label)
        if undo or key not in models:
            if a and component(a).get_instance_count():
                assign(a, component(a).static_mesh, [])
                save_rows[label] = a
            continue
        info = models[key]
        if not a:
            a = place.ed.spawn_actor_from_class(
                place.bp, u.Vector(*data["center"]), u.Rotator(), False
            )
            a.set_actor_label(label)
            a.set_folder_path("Petrograd/PalaceArt")
            rows[label] = a
        save_rows[label] = a
        a.modify()
        a.set_editor_property("enable_auto_lod_generation", False)
        a.set_editor_property(
            "is_spatially_loaded",
            key
            not in [
                "Portico",
                "Lower",
                "Giant",
                "Composite",
                "Crest",
                "Draped",
                "Bearded",
                "Urn",
                "Armature",
                "Grille",
                "OpenLeaf",
                "Covers",
                "Semaphore",
                "Chapel",
                "Lantern",
                "Rail",
                "CrestVase",
                "StatueA",
                "StatueB",
                "StatueC",
            ],
        )
        a.root_component.set_mobility(u.ComponentMobility.STATIC)
        obj = assign(a, meshes[key], info["places"])
        obj.set_mobility(u.ComponentMobility.STATIC)
        for i, k in enumerate(obj.get_material_slot_names()):
            shade = meshes[key].get_material(i)
            if is_exterior and key in data["painted"] and str(k) == "Patina":
                shade = materials["StoneTrim"]
            if obj.get_material(i) != shade:
                obj.set_material(i, shade)
        obj.set_collision_profile_name("NoCollision")
        obj.set_cull_distances(0, 0)
        a.tags = [u.Name("WinterPortico1917"), u.Name("WP17_" + info["hash"])]
    print(
        "WP17_ASSEMBLED",
        len(rows),
        sum(len(m["places"]) for m in models.values()) - 1,
        round(time.monotonic() - start, 2),
    )

    def point(x, y, z):
        return u.Vector(cx + 100 * (x * c - y * s), cy + 100 * (x * s + y * c), 100 * z)

    def hit(a, b):
        return u.SystemLibrary.line_trace_single(
            world,
            point(*a),
            point(*b),
            u.TraceTypeQuery.TRACE_TYPE_QUERY1,
            False,
            [],
            u.DrawDebugTrace.NONE,
            False,
        )

    if not undo:
        for x in (-1.08, 0, 1.08):
            for z in (0.52, 2.1):
                assert hit((x, 2, z), (x, -25, z)) is None, ("blocked", x, z)
        for x in [-12, -7.76, -4, 4, 7.76, 12]:
            assert hit((x, 2, 1.4), (x, -2, 1.4)), ("missing", x)
        print("WP17_PASSAGE_OK")
    if is_exterior:
        for x, y, nx, ny in [
            (-40, -185, -40, -170),
            (-116, -23, -100, -23),
            (18, -30, 18, -20),
            (2, -125, 2, -140),
            (120, -29, 107, -29),
            (-59, 0, -59, -11),
        ]:
            assert hit((x, y, 1.55), (nx, ny, 1.55)), ("wall integrity", x, y)
        print("WP17_WALLS_OK")
    assert not place.save.get_dirty_content_packages()
    place.persist(save_rows)
    (out / "placed.json").write_text(
        json.dumps(
            {label: a.get_package().get_path_name() for label, a in save_rows.items()},
            indent=2,
        )
    )
print("WP17_SAVED", undo, round(time.monotonic() - start, 2))

if not undo and os.getenv("WINTER_NO_VIEWS") != "1":
    import runpy

    runpy.run_path(str(Path(__file__).with_name("views.py")))
