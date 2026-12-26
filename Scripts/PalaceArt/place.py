"""Install local WP actor overrides and independent ISM batches in a dedicated editor."""

import json, sys, hashlib
import unreal as u
from pathlib import Path

src = (
    Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
    / "Scripts/PalaceArt"
)
sys.path.insert(0, str(src))
from materials import asset, root, lib, out, overrides

main = "/Game/Maps/Petrograd/Main/Petrograd_Blockout"
wp = u.WorldPartitionBlueprintLibrary
ed = u.get_editor_subsystem(u.EditorActorSubsystem)
lv = u.get_editor_subsystem(u.LevelEditorSubsystem)
editor = u.get_editor_subsystem(u.UnrealEditorSubsystem)
save = u.EditorLoadingAndSavingUtils
bp = lib.load_blueprint_class("/Game/Environment/Nevsky/BP_NevskyInstances")


def make_batches():
    kits = json.loads((out / "Fbx/layout.json").read_text())
    groups = {}
    for k, item in kits.items():
        mesh = asset(root + "/Kits/" + item["hash"] + "/" + item["name"])
        assert mesh and lib.get_metadata_tag(mesh, "PARecipe") == item["hash"]
        for p in item["placements"]:
            i, j = [int(v // 19200) for v in p[:2]]
            key = f"PA17_{k}_{i}_{j}"
            groups.setdefault(key, (k, mesh, item["collision"], []))[3].append(p)
    return groups


def install():
    assert not lv.is_in_play_in_editor()
    if not editor.get_editor_world().get_path_name().startswith(main + "."):
        assert lv.load_level(main)
    groups = make_batches()
    needed = {"NEV_" + k for k in overrides}

    def wanted(key):
        return key in needed or key.startswith("PA17_")

    selected = [a for a in wp.get_actor_descs() if wanted(str(a.label))]
    wp.load_actors([a.guid for a in selected])
    loaded = [a for a in ed.get_all_level_actors() if wanted(a.get_actor_label())]
    rows = {a.get_actor_label(): a for a in loaded}
    assert len(loaded) == len(rows) and all(str(a.label) in rows for a in selected)
    assert needed <= rows.keys() and not rows.keys() - needed - groups.keys(), (
        rows.keys() - needed - groups.keys()
    )
    changes = []
    for k, table in overrides.items():
        a = rows["NEV_" + k]
        tags = set(map(str, a.tags))
        assert "NEV_ID_" + k in tags and "Nevsky_Manual" not in tags
        comp = a.static_mesh_component
        assert set(map(str, comp.get_material_slot_names())) == set(table)
        suffix = {"PQuay": "_1", "PGarden": "_2"}.get(k, "")
        for idx, key in enumerate(comp.get_material_slot_names()):
            mi = asset(root + "/Finishes/MI_PA_" + table[str(key)] + suffix)
            assert mi
            if comp.get_material(idx) != mi:
                previous = comp.get_material(idx)
                assert previous.get_name() == "MI_Nev_" + str(
                    key
                ) or previous.get_path_name().startswith(root + "/Finishes/MI_PA_"), k
                changes.append((a, comp, idx, mi))
    for label in rows.keys() - needed:
        assert "PalaceArt1917" in list(map(str, rows[label].tags))
    with u.ScopedEditorTransaction("Palace art, winter 1917"):
        for a, c, i, mi in changes:
            a.modify()
            c.modify()
            c.set_material(i, mi)
            assert c.get_material(i) == mi
        for label, (key, mesh, solid, places) in groups.items():
            finish = {}
            if (
                key == "PipeBand"
                or key == "Rosette"
                and sum(p[0] for p in places) / len(places) < 33000
            ):
                finish = {"Limestone": "WinterFrame", "Rose": "TerraRose"}
            rev = (
                "PA_REV_"
                + hashlib.sha256(
                    (
                        mesh.get_path_name()
                        + json.dumps(places)
                        + (str(finish) if finish else "")
                    ).encode()
                ).hexdigest()[:16]
            )
            a = rows.get(label)
            if a and rev in list(map(str, a.tags)):
                continue
            if not a:
                a = ed.spawn_actor_from_class(
                    bp, u.Vector(*places[0][:3]), u.Rotator(), False
                )
                a.set_actor_label(label)
                a.set_folder_path("Petrograd/PalaceArt")
                rows[label] = a
            a.modify()
            a.set_editor_property("enable_auto_lod_generation", False)
            a.set_editor_property("is_spatially_loaded", True)
            a.root_component.set_mobility(u.ComponentMobility.STATIC)
            c = a.get_component_by_class(u.InstancedStaticMeshComponent)
            c.modify()
            c.set_mobility(u.ComponentMobility.STATIC)
            c.clear_instances()
            c.set_static_mesh(mesh)
            for i, slot in enumerate(c.get_material_slot_names()):
                if str(slot) in finish:
                    c.set_material(
                        i, asset(root + "/Finishes/MI_PA_" + finish[str(slot)])
                    )
            c.set_collision_profile_name("BlockAll" if solid else "NoCollision")
            stop = (
                34000
                if key
                in [
                    "Landing",
                    "Draw",
                    "Elm",
                    "Linden",
                    "Walk",
                    "Candelabrum",
                    "Fence",
                    "Lamp",
                    "Bed",
                    "Row",
                ]
                else 17500
            )
            c.set_cull_distances(stop - 2500, stop)
            tm = []
            for x, y, z, yaw, sx, sy, sz in places:
                t = u.Transform()
                t.translation = u.Vector(x, y, z)
                t.rotation = u.Rotator(yaw=yaw).quaternion()
                t.scale3d = u.Vector(sx, sy, sz)
                tm.append(t)
            c.add_instances(tm, False, True, True)
            assert c.get_instance_count() == len(tm)
            assert (
                c.get_instance_transform(0, True).translation - tm[0].translation
            ).length() < 0.1
            a.tags = [u.Name("PalaceArt1917"), u.Name(rev)]
    for label, (k, m, col, pts) in groups.items():
        c = rows[label].get_component_by_class(u.InstancedStaticMeshComponent)
        assert c.static_mesh == m and c.get_instance_count() == len(pts)
    print(
        "PILOT_APPLIED",
        len(changes),
        len(groups),
        sum(len(rec[3]) for rec in groups.values()),
    )
    return rows


def persist(rows):
    packages = [a.get_package() for a in rows.values()]
    assert len(set(packages)) == len(rows) and all(
        "/__ExternalActors__/" in p.get_path_name() for p in packages
    )
    # The folder created above is a separate WP object, saved in the same transaction.
    folders = [
        p
        for p in save.get_dirty_map_packages()
        if "/__ExternalObjects__/Maps/Petrograd/Main/Petrograd_Blockout/"
        in p.get_path_name()
    ]
    assert len(folders) <= 1
    flags = [
        p
        for p in save.get_dirty_content_packages()
        if p.get_path_name().startswith(root + "/")
    ]
    assert save.save_packages(flags + folders + packages, True)
    dirty = list(save.get_dirty_map_packages()) + list(
        save.get_dirty_content_packages()
    )
    assert not set(packages).intersection(dirty)
    print("PILOT_SAVED", len(packages), "OTHER_DIRTY", len(dirty))


if __name__ == "__main__":
    assert not save.get_dirty_map_packages() and not save.get_dirty_content_packages()
    persist(install())
