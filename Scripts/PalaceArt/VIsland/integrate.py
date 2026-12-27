"""Offline inspection by default. In UE only the coordinator can stage the changes in an open WP world.
No map opening, auto-save, bridge, ground or water placement.
"""

import json, sys, os, math
from pathlib import Path

src = Path(__file__).resolve().parent
sys.path.insert(0, str(src))
from site_data import (
    repo,
    doc,
    out,
    sha,
    keys,
    base,
    geography,
    reference,
    cm,
    v,
    palette,
)

if not __debug__:
    raise RuntimeError("VI17 requires enabled safety checks")


INSTANCE_LAYER = "/Game/Environment/Streaming/HLOD_Instances"


def inventory(data, record=False):
    """Fingerprint the deliverables separately from the FBX and the preview context."""
    file = doc / "packages.json"
    root = "/Game/Environment/PalaceArt"
    parents = {m["parent"] for m in data["materials"].values()}
    shared = parents | {
        root + "/M_PA_Masonry",
        "/Game/Environment/Nevsky/BP_NevskyInstances",
    }
    for m in parents:
        tile = palette[m.split("MI_PA_")[1]][0]
        shared.update(
            root + f"/Tiles/T_PA_{tile}_{suffix}" for suffix in ("C", "N", "ORM")
        )
    assets = {
        m["path"] for group in ("models", "materials") for m in data[group].values()
    }
    assert len(assets) == len(data["models"]) + len(data["materials"])

    def fingerprint(path):
        filename = (
            repo
            / "Content"
            / (
                path.removeprefix("/Game/")
                + (".umap" if path == data["level"] else ".uasset")
            )
        )
        with filename.open("rb") as f:
            assert f.read(4) == bytes.fromhex("c1832a9e"), filename
        return sha(filename)

    packages = {"schema": "VI17.1", "manifest_sha256": sha(doc / "manifest.json")}
    for label, paths in (("transfer", assets), ("shared", shared)):
        packages[label] = {k: fingerprint(k) for k in sorted(paths)}
    preview = (repo / ".git").is_file()
    if preview:
        packages["study"] = {data["level"]: fingerprint(data["level"])}
    layer = reference / "Content" / (INSTANCE_LAYER[6:] + ".uasset")
    if record or layer.is_file():
        packages["coordinator"] = {INSTANCE_LAYER: sha(layer)}
    if record:
        assert preview and os.getenv("VI17_INTEGRATION", "verify") == "verify"
        file.write_text(json.dumps(packages, indent=1) + "\n")
    expected = json.loads(file.read_text())
    for group, value in packages.items():
        assert value == expected[group], ("VI17 package revision mismatch", group)
    print("VI17 packages", len(assets), "shared", len(shared), "study", int(preview))


def verify():
    data = json.loads((doc / "manifest.json").read_text())
    assert __debug__ and data["id"] == "VI17"
    for file, h in data["inputs"].items():
        assert sha(repo / file) == h, file
    assert set(data["legacy"]) == {"FExtV" + s for s in keys}
    assert not set(data["legacy"]) & set(data["preview_only"])
    if (reference / data["shared_manifest"]["file"]).is_file():
        for key, value in geography().items():
            assert json.loads(json.dumps(value)) == data[key], key
    for k, m in data["models"].items():
        assert m["path"] == base + "/Meshes/" + m["hash"] + "/SM_VI17_" + k
        f = out / m["file"]
        if f.is_file():
            assert sha(f) == m["sha256"]
        assert len({tuple(p["transform"]) for p in m["instances"]}) == len(
            m["instances"]
        )
        assert all(p["owner"] in data["legacy"] for p in m["instances"])
        if k in keys:
            assert len(m["instances"]) == 1
            assert m["instances"][0]["transform"] == [
                round(a, 6) for a in data["legacy"]["FExtV" + k]["location"]
            ] + [0, 1, 1, 1]
    atlas = json.loads((repo / "Content/Cartography/Atlas.json").read_text())
    # Several districts have a port customs house. Names alone are not unique.
    for k in keys + list(v.SOURCE["rostral"]):
        if k not in v.TITLES:
            continue
        x, y, _ = cm(v.centre(k))
        hits = [
            r
            for r in atlas["points"]
            if r[2] == v.TITLES[k] and math.dist((y / 100, -x / 100), r[:2]) < 0.001
        ]
        assert len(hits) == 1, k
    print(
        "VI17 verified",
        len(data["legacy"]),
        "carriers",
        len(data["models"]),
        "mesh assets",
    )
    return data


def stage(data, apply=False):
    import unreal as u
    from scene import groups, check_group, group_actor, label, own, ed, editor, matches
    from materials import asset, lib

    main = "/Game/Maps/Petrograd/Main/Petrograd_Blockout"
    assert editor.get_editor_world().get_path_name().startswith(main + ".")
    project = Path(
        u.Paths.convert_relative_path_to_full(u.Paths.project_dir())
    ).resolve()
    lock = project / "Saved/Architecture/Integration.lock"
    assert repo == project and (project / ".git").is_dir() and lock.exists()
    assert (
        os.environ["VI17_TOKEN"]
        and json.loads(lock.read_text())["token"] == os.environ["VI17_TOKEN"]
    )
    sv = u.EditorLoadingAndSavingUtils

    def clean():
        assert not sv.get_dirty_map_packages() and not sv.get_dirty_content_packages()
        assert not u.get_editor_subsystem(u.LevelEditorSubsystem).is_in_play_in_editor()

    clean()
    meshes = {}
    for k, m in data["models"].items():
        mesh = meshes[k] = asset(m["path"])
        assert mesh and lib.get_metadata_tag(mesh, "VI17") == m["hash"], k
        for j, s in enumerate(mesh.get_editor_property("static_materials")):
            assert mesh.get_material(j) == asset(
                data["materials"][str(s.get_editor_property("material_slot_name"))][
                    "path"
                ]
            )
    layer = asset(INSTANCE_LAYER)
    assert layer and lib.get_metadata_tag(layer, "IronCity") == "1"
    batches = groups(data)
    expected = {label(*q) for q in batches}
    required = {"NEV_" + id for id in data["legacy"]}
    wp = u.WorldPartitionBlueprintLibrary
    desc = [
        a
        for a in wp.get_actor_descs()
        if str(a.label) in required or str(a.label).startswith("VI17_")
    ]
    wp.load_actors([a.guid for a in desc])
    names = {str(a.label) for a in desc}
    actors = {
        a.get_actor_label(): a
        for a in ed.get_all_level_actors()
        if a.get_actor_label() in names
    }
    assert (
        len(actors) == len(desc) and required <= names and names <= required | expected
    )
    pending = []
    for id, m in data["legacy"].items():
        a = actors["NEV_" + id]
        c = a.static_mesh_component
        tags = set(map(str, a.tags))
        assert {
            "NEV_ID_" + id,
            "NEV_HASH_" + m["hash"][:12],
        } <= tags and "Nevsky_Manual" not in tags, id
        assert matches(a.get_actor_transform(), m["location"] + [0, 1, 1, 1]), id
        assert not c.get_editor_property("override_materials"), id
        mesh = meshes[id[5:]]
        if c.static_mesh == mesh:
            assert own in tags
        else:
            assert own not in tags and c.static_mesh == asset(m["path"]), id
            assert lib.get_metadata_tag(c.static_mesh, "NevskySource") == m["hash"], id
            pending.append((a, c, mesh))

    def streaming(k, owner):
        carrier = actors["NEV_" + owner]
        spatial = carrier.get_editor_property("is_spatially_loaded")
        # Carry facade openings and the orders into CityDistance. Keep the fine
        # railings, gravel paths and short chimneys in the near set only.
        distant = bool(spatial and k not in ("Chimney", "GardenWalk", "Railing"))
        properties = dict(
            runtime_grid=carrier.get_editor_property("runtime_grid"),
            is_spatially_loaded=spatial,
            enable_auto_lod_generation=distant,
        )
        if distant:
            properties["hlod_layer"] = layer
        return properties

    for (k, owner), pts in batches.items():
        a = actors.get(label(k, owner))
        if a:
            check_group(a, pts, meshes[k])
            for prop, value in streaming(k, owner).items():
                assert a.get_editor_property(prop) == value, (k, owner, prop)
    clean()
    print("VI17 substitutions", len(pending), "new groups", len(expected - names))
    if not apply:
        return
    with u.ScopedEditorTransaction("VI17 Strelka 1917"):
        for a, c, mesh in pending:
            a.modify()
            c.modify()
            assert c.set_static_mesh(mesh)
            a.tags = list(a.tags) + [u.Name(own)]
        for (k, owner), pts in batches.items():
            if label(k, owner) in names:
                continue
            a = group_actor(data, k, owner, pts, meshes[k])
            for prop, value in streaming(k, owner).items():
                a.set_editor_property(prop, value)
                assert a.get_editor_property(prop) == value, (k, owner, prop)
    print(
        "VI17 staged only. Coordinator must verify streaming, traces and external packages before saving."
    )


if __name__ == "__main__":
    data = verify()
    mode = os.getenv("VI17_INTEGRATION", "verify")
    assert mode in ("verify", "check", "stage")
    inventory(data, sys.argv[1:] == ["--record"])
    if mode != "verify":
        stage(data, mode == "stage")
