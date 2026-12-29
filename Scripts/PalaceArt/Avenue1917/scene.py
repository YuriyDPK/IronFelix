from pathlib import Path
import os, json, sys, math, hashlib, shutil
import unreal as u

src = Path(__file__).resolve().parent
repo = Path(os.environ["AV_ROOT"])
out = Path(os.environ["AV_OUT"])
mode = os.environ["AV_MODE"]


def read(f):
    return json.loads(f.read_text())


def dump(n, r):
    (out / (n + ".json")).write_text(json.dumps(r, indent=2, ensure_ascii=False))


lock = read(repo / "Saved/Architecture/Integration.lock")
assert lock["pid"] == os.getppid() and lock["owner"] == "FullCity"
V = u.Vector
ed = u.get_editor_subsystem(u.EditorActorSubsystem)
lv = u.get_editor_subsystem(u.LevelEditorSubsystem)
editor = u.get_editor_subsystem(u.UnrealEditorSubsystem)
wp = u.WorldPartitionBlueprintLibrary
lib = u.EditorAssetLibrary
save = u.EditorLoadingAndSavingUtils


def dirty():
    return list(save.get_dirty_map_packages()) + list(save.get_dirty_content_packages())


main = "/Game/Maps/Petrograd/Main/Petrograd_Blockout"
assert not dirty() and not lv.is_in_play_in_editor() and lv.load_level(main)
world = editor.get_editor_world()
assert world.get_path_name().split(".")[0] == main


def wanted(n):
    return n.startswith(
        (
            "InteractionTestActor",
            "NEV_I0",
            "NEV_I1",
            "NEV_IRoad",
            "NEV_IFr",
            "NEV_I20",
            "NW17_",
            "IFStreet_P",
            "AV17_",
            "NG17_",
        )
    )


def near(q):
    if (
        str(q.label).startswith("HLOD_")
        or q.native_class
        and "WorldPartitionHLOD" in q.native_class.get_name()
    ):
        return False
    a, b = q.bounds.min, q.bounds.max
    return any(
        a.x < h and b.x > l and a.y < r and b.y > t
        for l, h, t, r in [
            (-13900, 12000, -23100, 34000),
            (-68000, -11000, -64000, -32000),
        ]
    )


descs = [q for q in wp.get_actor_descs() if wanted(str(q.label)) or near(q)]
wp.load_actors([a.guid for a in descs])
allactors = ed.get_all_level_actors()
actors = {a.get_actor_label(): a for a in allactors if wanted(a.get_actor_label())}
assert len(actors) == sum(wanted(a.get_actor_label()) for a in allactors)


def xyz(v):
    return [round(float(i), 2) for i in [v.x, v.y, v.z]]


def guid(a):
    return a.get_editor_property("actor_guid").export_text()


def comp(a):
    return a.get_component_by_class(u.StaticMeshComponent)


def info(a):
    c = comp(a)
    inf = dict(
        guid=guid(a),
        tags=list(map(str, a.tags)),
        position=xyz(a.get_actor_location()),
        bounds=list(map(xyz, a.get_actor_bounds(False))),
        hidden=a.get_editor_property("hidden"),
    )
    if c and c.static_mesh:
        inf.update(
            mesh=c.static_mesh.get_path_name(),
            names=list(map(str, c.get_material_slot_names())),
            materials=[m.get_path_name() if m else None for m in c.get_materials()],
            visible=c.is_visible(),
        )
    if isinstance(a, u.StreetPedestrian):
        inf.update(
            path=[xyz(v) for v in a.get_editor_property("pavement")],
            runtime=a.get_name(),
            clip=a.get_editor_property("walk_and_rest").get_name(),
            rig=a.get_component_by_class(u.SkeletalMeshComponent)
            .get_skeletal_mesh_asset()
            .get_name(),
        )
    return inf


dump("snapshot", {k: info(a) for k, a in actors.items()})
print("AV17: loaded", len(descs), len(actors))
assert not dirty()
if mode != "survey":
    exec((src / "apply.py").read_text(), globals())
print("AV17: DONE", mode)
