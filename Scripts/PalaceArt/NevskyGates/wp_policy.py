"""Coordinator hook for materialised WP actors. Never loads, replaces or saves a city map."""

from collections import Counter
import json
from pathlib import Path


def resident(label):
    # install.cells() partitions every mesh type, including shared accessories, in 128 m bins.
    return int(label.rsplit("_", 2)[1]) >= 2


def groups(manifest):
    rows = {}
    seen = Counter()
    for model, label, count in manifest["actors"]:
        assert label.startswith("NG17_" + model + "_") and label not in rows
        rows[label] = model, count
    for model, m in manifest["models"].items():
        for x, y, *_ in m["poses_cm_yaw_scale"]:
            label = f"NG17_{model}_{int(x // 12800)}_{int(y // 12800)}"
            assert resident(label) == (x >= 25000) and (x < 10000 or x > 30000)
            seen[label] += 1
    assert {k: n for k, (_, n) in rows.items()} == dict(seen)
    assert all(
        resident(k) == k.startswith("NG17_ShellGuard_")
        for k in rows
        if k.startswith("NG17_Shell")
    )
    return rows


def configure(replacements, retired, token, *, verify_only=True):
    """Call after descriptor load and Union's retire_previous, before coordinator save.
    Both arguments are dictionaries containing only this package's actors.
    retired keys are 01, 02, PGuard. New keys are the original NG17 labels.
    """
    import unreal as u

    project = Path(
        u.Paths.convert_relative_path_to_full(u.Paths.project_dir())
    ).resolve()
    assert __debug__ and token and (project / "IronFelix.uproject").is_file()
    assert (
        token
        == json.loads((project / "Saved/Architecture/Integration.lock").read_text())[
            "token"
        ]
    )
    assert not u.get_editor_subsystem(u.LevelEditorSubsystem).is_in_play_in_editor()
    manifest = json.loads(
        (
            Path(__file__).resolve().parents[3] / "Saved/NevskyGates/NG17.json"
        ).read_text()
    )
    rows = groups(manifest)
    assert set(retired) == set(manifest["replace_by_id"]) == {"01", "02", "PGuard"}
    assert set(rows) == set(replacements)
    layer = u.EditorAssetLibrary.load_asset(
        "/Game/Environment/Streaming/HLOD_Instances"
    )
    assert layer
    for key, a in retired.items():
        comp = a.get_component_by_class(u.StaticMeshComponent)
        assert (
            comp.static_mesh.get_path_name().split(".")[0]
            == manifest["replace_by_id"][key]["path"]
        )
        assert "NEV_ID_" + key in map(str, a.tags)
        assert (
            a.get_editor_property("is_editor_only_actor")
            and not a.get_actor_enable_collision()
        )
        assert not comp.is_visible() and not a.get_editor_property(
            "enable_auto_lod_generation"
        )
    for label, (model, count) in rows.items():
        a = replacements[label]
        c = a.get_component_by_class(u.StaticMeshComponent)
        m = manifest["models"][model]
        assert (
            a.get_actor_label() == label
            and c.static_mesh.get_path_name().split(".")[0] == m["path"].split(".")[0]
        )
        if not model.startswith("Shell"):
            assert c.get_instance_count() == count
            assert c.get_editor_property("instance_end_cull_distance") == 0
        assert not c.get_editor_property("override_materials")
        for i, k in enumerate(m["slots"]):
            assert c.get_material(i) == c.static_mesh.get_material(i)
            assert c.get_material(i).get_path_name() == manifest["materials"][k]
    for label, a in replacements.items():
        spatial = not resident(label)
        props = dict(is_spatially_loaded=spatial, enable_auto_lod_generation=spatial)
        if spatial:
            props["hlod_layer"] = layer
        for key, value in props.items():
            if not verify_only and a.get_editor_property(key) != value:
                a.modify()
                a.set_editor_property(key, value)
            assert a.get_editor_property(key) == value, (label, key)
    return manifest["seams"][
        "before"
    ]  # Coordinator must invalidate the old shared HLODs.


def retained_trim(components, manifest):
    """Read live PA17 groups. Return retained UE transforms for coordinator batch write.
    No edits here. Call again after coordinator save and expect an empty update map.
    """
    from ownership import subtract

    expected = manifest["legacy_trim"]
    result = {}
    total = 0
    for label, info in expected["groups"].items():
        comp = components[label]
        assert comp.static_mesh.get_name() == info["mesh"]
        assert not comp.get_editor_property("num_custom_data_floats")
        transforms = [
            comp.get_instance_transform(i, True)
            for i in range(comp.get_instance_count())
        ]
        values = []
        for t in transforms:
            pos, rot, scale = t.translation, t.rotation.rotator(), t.scale3d
            assert max(abs(rot.pitch), abs(rot.roll)) < 0.01
            values.append([pos.x, pos.y, pos.z, rot.yaw, scale.x, scale.y, scale.z])
        by_id = {id(v): t for v, t in zip(values, transforms)}
        keep, n = subtract(values, info["world_cm_yaw_scale"])
        if n:
            result[label] = [by_id[id(v)] for v in keep]
            total += n
    assert total in (0, sum(expected["counts"].values())), (
        "Partial prior PA17 removal",
        total,
    )
    return result
