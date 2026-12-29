"""Coordinator pass for four checked packages. No deletes or edits to shared materials."""

from pathlib import Path
import os, json, sys, runpy
import unreal as u

src = Path(__file__).resolve().parent
repo = src.parents[2]
mode = os.environ["DISTRICTS_MODE"]
out = repo / "Saved/Districts" / os.environ["DISTRICTS_TAG"]
docs = repo / "Docs/Historical/Districts"


def read(p):
    return json.loads(p.read_text())


def dump(n, data):
    (out / (n + ".json")).write_text(json.dumps(data, indent=2))


lock = read(repo / "Saved/Architecture/Integration.lock")
assert lock["pid"] == os.getppid() and lock["owner"] == "FullCity"
sys.path.insert(0, str(src.parent / "NevskyWest"))
import wp_policy as policy

d = read(repo / "Saved/NevskyWest/NW17.json")
expected = policy.groups(d)
layers = {"DS17_" + k: v for k, v in read(docs / "Inputs.json")["levels"].items()}
prev = read(repo / "Saved/Continuous/X/Full/imported.json")
pf = read(repo / "Docs/Historical/Putilov/Existing.json")
old = set(d["replace_by_id"]) | {
    "FExtTInstitute",
    "FExtTConvent",
    "FExtTBlock42_7",
    "FExtTCathedral",
    "FExtXFinland",
}
old.update(
    k
    for k, v in pf["blocks"].items()
    if not v["keep_in_block"] and k != "FExtXFactoryChurch"
)
keep = {"FExtXFactoryChurch", "01", "02", "PGuard", "PStaffReturn", "E17"}


def coords(v):
    return [v.x, v.y, v.z]


def comp(a):
    return a.get_component_by_class(u.StaticMeshComponent)


def guid(a):
    return a.get_editor_property("actor_guid").export_text()


def asset(a):
    return comp(a).static_mesh.get_path_name().split(".")[0]


def packages():
    return list(save.get_dirty_map_packages()) + list(save.get_dirty_content_packages())


def clean():
    assert not packages(), [p.get_path_name() for p in packages()][:5]


def tr(row):
    t = u.Transform()
    t.translation = V(*row[:3])
    t.rotation = u.Rotator(yaw=row[3]).quaternion()
    t.scale3d = V(*row[4:])
    return t


V = u.Vector
ed = u.get_editor_subsystem(u.EditorActorSubsystem)
lv = u.get_editor_subsystem(u.LevelEditorSubsystem)
editor = u.get_editor_subsystem(u.UnrealEditorSubsystem)
wp = u.WorldPartitionBlueprintLibrary
lib = u.EditorAssetLibrary
save = u.EditorLoadingAndSavingUtils
main = "/Game/Maps/Petrograd/Main/Petrograd_Blockout"
clean()
if mode == "survey":
    runpy.run_path(str(repo / "Scripts/Petrograd/Nevsky/import_assets.py"))
    clean()
joins = read(repo / "Saved/Districts/Build/imported.json")
assert not lv.is_in_play_in_editor() and lv.load_level(main)
world = editor.get_editor_world()
assert world.get_path_name().split(".")[0] == main
target = (
    {"NEV_" + s for s in old | keep | joins.keys()} | layers.keys() | expected.keys()
)
desc = {str(q.label): q for q in wp.get_actor_descs() if str(q.label) in target}


def nearby(q):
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
            (94000, 152000, 429000, 459000),
            (187000, 241000, 211000, 237000),
            (-624000, -536000, -363000, -252000),
            (-11200, 8250, -18000, 23300),
        ]
    )


selected = [q for q in wp.get_actor_descs() if str(q.label) in target or nearby(q)]
wp.load_actors([a.guid for a in selected])
allactors = ed.get_all_level_actors()
actors = {a.get_actor_label(): a for a in allactors if a.get_actor_label() in target}
installed = set(actors) & (layers.keys() | expected.keys())
assert len(actors) == sum(a.get_actor_label() in target for a in allactors)
assert not installed or installed == layers.keys() | expected.keys(), (
    "Partial previous deployment"
)
assert mode != "check" or installed
missing = target - actors.keys() - layers.keys() - expected.keys()
print("DS17_LOAD", len(desc), len(selected), len(actors), "missing", sorted(missing))
dump(
    "survey",
    {
        a.get_actor_label(): dict(
            guid=guid(a),
            mesh=asset(a),
            tags=list(map(str, a.tags)),
            position=coords(a.get_actor_location()),
            visible=comp(a).is_visible(),
        )
        for a in allactors
        if a.get_actor_label().startswith(("NEV_", "PA17_"))
        and comp(a)
        and comp(a).static_mesh
    },
)
assert not missing, missing
clean()
registry = (
    read(docs / "Legacy.json")
    if (docs / "Legacy.json").exists()
    else {
        k: dict(guid=guid(actors["NEV_" + k]), path=asset(actors["NEV_" + k]))
        for k in old | joins.keys()
    }
)
initial = {n: guid(a) for n, a in actors.items()}
changed = set()
for k in sorted(old | joins.keys()):
    a = actors["NEV_" + k]
    record = d["replace_by_id"][k] if k in d["replace_by_id"] else prev[k]
    desired = joins[k] if installed and k in joins else record
    base = registry[k]
    assert guid(a) == base["guid"] and record["path"] == base["path"], k
    assert asset(a) == desired["path"], (k, asset(a), desired["path"])
    assert (a.get_actor_location() - V(*record["location"])).length() < 1, (
        k,
        a.get_actor_location(),
        record["location"],
    )
    assert "NEV_ID_" + k in map(str, a.tags), k
    assert desc["NEV_" + k].guid.export_text() == guid(a)
    if not installed:
        assert comp(a).is_visible() and "Nevsky_Manual" not in map(str, a.tags), k
dump(
    "legacy",
    {
        k: dict(guid=guid(actors["NEV_" + k]), path=asset(actors["NEV_" + k]))
        for k in sorted(old | joins.keys())
    },
)
if mode == "survey":
    print("DS17_DONE", mode)
else:
    exec(compile((src / "activate.py").read_text(), str(src / "activate.py"), "exec"))
