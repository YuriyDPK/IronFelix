"""Correct two legacy finishes found on the paired camera views without moving a collider."""

from pathlib import Path
import os, json, hashlib
import unreal as u

root = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
editor = u.get_editor_subsystem(u.UnrealEditorSubsystem)
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
meshes = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
wp = u.WorldPartitionBlueprintLibrary
lib = u.EditorAssetLibrary
sav = u.EditorLoadingAndSavingUtils
level = "/Game/Maps/Petrograd/Main/Petrograd_Blockout"
assert (
    json.loads((root / "Saved/Architecture/Integration.lock").read_text())["pid"]
    == os.getppid()
)
world = editor.get_editor_world()
assert world.get_path_name().split(".")[0] == level


def asset(path):
    value = lib.load_asset(path)
    assert value and value.get_path_name().split(".")[0] == path, path
    return value


tiles = ["NEV_FPadExtVN2_2", "NEV_FPadExtVN2_1", "NEV_FPadExtVN3_1", "NEV_FPadExtVN3_2"]
targets = ["NEV_ITrees", *tiles]
guids = {str(x.label): x.guid for x in wp.get_actor_descs() if str(x.label) in targets}
assert set(guids) == set(targets), guids
wp.load_actors(list(guids.values()))
rows = {
    a.get_actor_label(): a
    for a in actors.get_all_level_actors()
    if a.get_actor_label() in targets
}
assert set(rows) == set(targets)
a = rows["NEV_ITrees"]
c = a.get_component_by_class(u.InstancedStaticMeshComponent)
assert c and c.get_instance_count()
old = asset("/Game/Environment/Nevsky/Meshes/12eeffc4d444/SM_Nev_ITrees")
base = "/Game/Environment/PalaceArt/City"
branch = base + "/SM_CI17_SquareElm"
source = "/Game/Environment/PalaceArt/Kits/f3e6c7579a7944/SM_PA_ParkElm"
assert c.static_mesh in (
    old,
    lib.load_asset(branch) if lib.does_asset_exist(branch) else None,
)


def collision(m):
    return m.get_editor_property("body_setup").get_editor_property("agg_geom")


def shapes(m):
    return collision(m).export_text()


def positions():
    return [
        c.get_instance_transform(i, True).export_text()
        for i in range(c.get_instance_count())
    ]


poses = positions()
print(
    "CITY_ELM",
    len(poses),
    old.get_name(),
    meshes.get_convex_collision_count(old),
    len(shapes(old)),
)
assert meshes.get_convex_collision_count(old) > 0
if not lib.does_asset_exist(branch):
    elm = lib.duplicate_asset(source, branch)
    assert elm
    body = elm.get_editor_property("body_setup")
    body.modify()
    body.set_editor_property("agg_geom", collision(old))
    assert shapes(elm) == shapes(old)
    assert lib.save_loaded_asset(elm, False)
elm = asset(branch)
assert shapes(elm) == shapes(old) and meshes.get_convex_collision_count(
    elm
) == meshes.get_convex_collision_count(old)
if c.static_mesh != elm:
    a.modify()
    c.modify()
    c.set_editor_property("override_materials", [])
    assert c.set_static_mesh(elm)
    a.tags = list(a.tags) + ["CI17_Winter"]
assert poses == positions()
paver = asset(base + "/MI_CI17_Setts")
walk = asset(base + "/MI_CI17_Walk")
changes = {}
for key in tiles:
    obj = rows[key]
    mesh = obj.get_component_by_class(u.StaticMeshComponent)
    assert mesh.static_mesh.get_name() == "SM_Nev_" + key[4:]
    assert not obj.get_editor_property("is_spatially_loaded")
    for slot in range(mesh.get_num_materials()):
        name = mesh.static_mesh.get_material(slot).get_name()
        if name != "MI_Nev_Lime":
            continue
        # The old 8.4 cm strip crosses the axis of the new approach. Keep the stone rise
        # and give the older strips a weathered granite finish matching the junction.
        target = paver if key.endswith("N2_2") else walk
        if mesh.get_material(slot) != target:
            assert mesh.get_material(slot).get_name() == name
            obj.modify()
            mesh.modify()
            mesh.set_material(slot, target)
        assert mesh.get_material(slot) == target
        changes[key] = [slot, name, target.get_name()]
assert "NEV_FPadExtVN2_2" in changes
dirty = list(sav.get_dirty_map_packages()) + list(sav.get_dirty_content_packages())
print("CITY_FINISH", changes, len(dirty))
assert len(dirty) <= len(targets) and all(
    t.get_path_name().startswith(
        "/Game/__ExternalActors__/Maps/Petrograd/Main/Petrograd_Blockout/"
    )
    for t in dirty
)
if dirty:
    assert sav.save_packages(dirty, True)
out = root / "Saved/FullCity" / os.environ["CITY_TAG"]
(out / "summary.json").write_text(
    json.dumps(
        dict(
            poses=len(poses),
            shape_sha256=hashlib.sha256(shapes(elm).encode()).hexdigest(),
            tiles=changes,
            actors={k: v.export_text() for k, v in guids.items()},
        ),
        indent=2,
    )
)
# Only our branch of the material library can change.
import sys

sys.path[:0] = [
    str(Path(__file__).parent),
    str(Path(__file__).parent.parent),
    str(root / "Scripts/Petrograd/Nevsky"),
]
import paving

paving.finishes()
print("CITY_OK finish")
