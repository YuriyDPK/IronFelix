"""NG17 activation in the coordinator's map. Only new and matched external actors may be saved."""

import re, os, sys, math, json, hashlib
from pathlib import Path
import unreal as u

src = Path(__file__).resolve().parent
repo = src.parents[2]
assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == repo
sys.path.insert(0, str(src.parent / "NevskyGates"))
import wp_policy as policy
from walk import probes, world as coords

mode = os.environ["GATES_MODE"]
out = repo / "Saved/Gates" / os.environ["GATES_TAG"]
lock = json.loads((repo / "Saved/Architecture/Integration.lock").read_text())
assert lock["pid"] == os.getppid() and lock["owner"] == "FullCity"
d = json.loads((repo / "Saved/NevskyGates/NG17.json").read_text())
layout = json.loads((repo / "Saved/NevskyGates/layout.json").read_text())


def dump(key, value):
    (out / (key + ".json")).write_text(json.dumps(value, indent=1, ensure_ascii=False))


ed = u.get_editor_subsystem(u.EditorActorSubsystem)
lv = u.get_editor_subsystem(u.LevelEditorSubsystem)
editor = u.get_editor_subsystem(u.UnrealEditorSubsystem)
wp = u.WorldPartitionBlueprintLibrary
lib = u.EditorAssetLibrary
save = u.EditorLoadingAndSavingUtils
V = u.Vector
main = "/Game/Maps/Petrograd/Main/Petrograd_Blockout"


def dirty():
    return list(save.get_dirty_map_packages()) + list(save.get_dirty_content_packages())


def clean():
    assert not dirty(), [x.get_path_name() for x in dirty()][:6]


clean()
assert lv.load_level(main)
world = editor.get_editor_world()
assert world.get_path_name().split(".")[0] == main
old = {k: "NEV_" + k for k in d["replace_by_id"]}
keep = ["NEV_PStaffReturn", "NEV_PAlexander"]
trim = d["legacy_trim"]["groups"]
target = set(old.values()) | set(keep) | set(trim)


def wanted(desc):
    name = str(desc.label)
    if (
        name.startswith("HLOD_")
        or desc.native_class
        and "WorldPartitionHLOD" in desc.native_class.get_name()
    ):
        return False
    if name in target or name.startswith(("NG17_", "IFStreet_", "NT17_", "IFCarriage_")):
        return True
    b = desc.bounds
    return any(
        b.min.x < h and b.max.x > l and b.min.y < r and b.max.y > q
        for l, h, q, r in [
            (-4800, 13800, -27000, -7600),
            (30500, 48000, 1800, 20400),
            (8800, 34500, -21700, 6200),
        ]
    )


descs = [x for x in wp.get_actor_descs() if wanted(x)]
wp.load_actors([x.guid for x in descs])
allActors = ed.get_all_level_actors()
actors = {a.get_actor_label(): a for a in allActors}
print("GATES_LOAD", len(descs), len(actors))
assert target <= actors.keys(), target - actors.keys()
clean()


def component(a):
    return a.get_component_by_class(u.StaticMeshComponent)


def guid(a):
    return a.get_editor_property("actor_guid").export_text()


def tr(p):
    t = u.Transform()
    t.translation = V(*p[:3])
    t.rotation = u.Rotator(yaw=p[3]).quaternion()
    t.scale3d = V(*p[4:])
    return t


def fields(t):
    p = t.translation
    r = t.rotation
    z = t.scale3d
    return [p.x, p.y, p.z, r.x, r.y, r.z, r.w, z.x, z.y, z.z]


def snapshot(keys):
    return {
        k: dict(
            guid=guid(actors[k]),
            position=fields(actors[k].get_actor_transform()),
            mesh=component(actors[k]).static_mesh.get_path_name(),
            tags=list(map(str, actors[k].tags)),
        )
        for k in keys
    }


ident = snapshot(sorted(target))
dump("before", ident)
olds = {k: actors[n] for k, n in old.items()}
shared = {k: component(actors[k]) for k in trim}
present = {k: a for k, a in actors.items() if k.startswith("NG17_")}
assert len(present) == sum(a.get_actor_label().startswith("NG17_") for a in allActors)
expected = policy.groups(d)
patch = policy.retained_trim(shared, d)
changed = set()
print(
    "GATES_PLAN",
    len(present),
    len(patch),
    [(k, shared[k].get_instance_count(), len(v)) for k, v in patch.items()],
)
for k, a in olds.items():
    c = component(a)
    prior = d["replace_by_id"][k]
    assert c.static_mesh.get_path_name().split(".")[0] == prior["path"]
    assert (a.get_actor_location() - V(*prior["location"])).length() < 0.3
    assert "NEV_ID_" + k in map(str, a.tags)
    print("GATES_PREVIOUS", k, list(map(str, a.tags)), c.is_visible())
if not present:
    assert mode in ("audit", "apply") and set(patch) == set(trim)
    assert sum(shared[k].get_instance_count() - len(v) for k, v in patch.items()) == 465
    assert (repo / "Saved/Gates/BeforeState/sha256.json").is_file()
    for k, row in d["seams"]["before"].items():
        for key in ("actor", "proxy"):
            ref = row[key]
            assert hashlib.sha256((repo / ref["package"]).read_bytes()).hexdigest() == ref["sha256"]
    for k, a in olds.items():
        assert "Nevsky_Manual" not in map(str, a.tags) and component(a).is_visible(), k
        c = component(a)
        a.modify()
        c.modify()
        changed.add(old[k])
        a.set_actor_hidden_in_game(True)
        a.set_actor_enable_collision(False)
        c.set_visibility(False, True)
        c.set_collision_profile_name("NoCollision")
        a.set_editor_property("enable_auto_lod_generation", False)
        a.set_editor_property("is_editor_only_actor", True)
        a.tags = list(a.tags) + ["NG17", "Nevsky_Manual", "Replaced"]
    for label, items in patch.items():
        a = actors[label]
        c = shared[label]
        a.modify()
        c.modify()
        c.clear_instances()
        if items:
            c.add_instances(items, False, True, True)
        assert c.get_instance_count() == len(items)
        for i, t in enumerate(items):
            actual = fields(c.get_instance_transform(i, True))
            p = fields(t)
            assert (
                math.dist(actual[:3], p[:3]) < 0.2
                and math.dist(actual[7:], p[7:]) < 0.01
                and abs(sum(x * y for x, y in zip(actual[3:7], p[3:7]))) > 0.99998
            )
        changed.add(label)
    bp = lib.load_blueprint_class("/Game/Environment/Nevsky/BP_NevskyInstances")
    for label, (k, count) in expected.items():
        m = d["models"][k]
        single = k.startswith("Shell")
        poses = [
            p
            for p in m["poses_cm_yaw_scale"]
            if label == f"NG17_{k}_{int(p[0] // 12800)}_{int(p[1] // 12800)}"
        ]
        assert len(poses) == count
        t = tr(poses[0])
        a = ed.spawn_actor_from_class(
            u.StaticMeshActor if single else bp,
            t.translation,
            t.rotation.rotator() if single else u.Rotator(),
            False,
        )
        a.set_actor_label(label)
        a.tags = ["NG17", k, label]
        a.root_component.set_mobility(u.ComponentMobility.STATIC)
        c = component(a)
        c.set_mobility(u.ComponentMobility.STATIC)
        mesh = lib.load_asset(m["path"])
        assert mesh
        c.set_static_mesh(mesh)
        c.set_collision_profile_name("BlockAll" if m["collision_per_mesh"] else "NoCollision")
        if not single:
            assert not c.get_instance_count()
            c.add_instances([tr(p) for p in poses], False, True, True)
            c.set_cull_distances(0, 0)
        a.set_actor_tick_enabled(False)
        actors[label] = present[label] = a
        changed.add(label)
    policy.configure(present, olds, lock["token"], verify_only=False)
assert not policy.retained_trim(shared, d)
policy.configure(present, olds, lock["token"])
assert snapshot(keep) == {k: ident[k] for k in keep}
assert all(guid(actors[k]) == ident[k]["guid"] for k in target)
u.SystemLibrary.execute_console_command(world, "Editor.AsyncAssetCompilationFinishAll")


parked = [a for k,a in actors.items() if k.startswith("NT17_")]
moving = [a for k,a in actors.items() if k.startswith(("IFCarriage_", "IFStreet_"))]
def trace(x, y, z=90, low=-18):
    return u.SystemLibrary.line_trace_single(
        world,
        V(x, y, z),
        V(x, y, low),
        u.TraceTypeQuery.ECC_VISIBILITY,
        False,
        parked + moving,
        u.DrawDebugTrace.NONE,
        False,
    )


def sweep(a, b, rad=42):
    return u.SystemLibrary.capsule_trace_single(
        world,
        V(*a),
        V(*b),
        rad,
        90,
        u.TraceTypeQuery.ECC_VISIBILITY,
        False,
        parked + moving,
        u.DrawDebugTrace.NONE,
        False,
    )


by_name = {v.get_name(): k for k, v in actors.items()}


def hit_info(hit):
    raw = hit.export_text()
    m = re.search(r"ImpactPoint=\(X=[^,]+,Y=[^,]+,Z=([-+.\d]+)", raw)
    name = re.search(r"Component=.*?PersistentLevel\.([^.]+)\.", raw)
    return [round(float(m[1]), 2) if m else 0.0, by_name.get(name[1], name[1]) if name else "?"]


steps = 0
bad = []
floors = {}
for key, p, q in probes():
    a, b = [coords(layout, t) for t in (p, q)]
    ground = trace(*b[:2])
    if not ground:
        bad.append([key, b[:2], "missing"])
        continue
    z, name = hit_info(ground)
    floors[name] = floors.get(name, 0) + 1
    hit = sweep([*a[:2], z + 98], [*b[:2], z + 98])
    if hit:
        bad.append([key, b[:2], hit_info(hit)])
    steps += 1
dump("trace", dict(steps=steps, bad=bad, floors=floors))
print("GATES_TRACE", steps, len(bad), bad[:2])
dump("actors", snapshot(sorted(set(present) | target)))
dump("retained", {k: shared[k].get_instance_count() for k in trim})
if (src / "routes.py").exists():
    exec((src / "routes.py").read_text(), globals())
packages = dirty()
allowed = ("/Game/__ExternalActors__/Maps/Petrograd/Main/Petrograd_Blockout/",)
dump("dirty", [p.get_path_name() for p in packages])
assert all(p.get_path_name().startswith(allowed) for p in packages), [
    p.get_path_name() for p in packages if not p.get_path_name().startswith(allowed)
][:3]
assert len(packages) <= len(changed), (len(packages), len(changed))
if mode == "crowd" and packages:
    assert len(changed) <= 30 and all(k.startswith(("IFStreet_", "NT17_")) for k in changed)
    assert save.save_packages(packages, True)
    clean()
if mode == "apply" and packages:
    assert not any(b[2] == "missing" or b[2][1].startswith("NG17_") for b in bad), bad[:3]
    assert save.save_packages(packages, True)
    clean()
if mode in ("verify", "verifycrowd"):
    clean()
print("GATES_DONE", mode, len(packages))
