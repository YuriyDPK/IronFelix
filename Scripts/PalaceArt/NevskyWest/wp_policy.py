"""Coordinator hook for materialised WP actors. Never loads, replaces or saves a city map."""

from collections import Counter
import json
from pathlib import Path


LAYER = "/Game/Environment/Streaming/HLOD_Instances"


def groups(manifest):
    rows = {}
    seen = Counter()
    for model, label, count in manifest["actors"]:
        assert label.startswith("NW17_" + model + "_") and label not in rows
        rows[label] = model, count
    for model, m in manifest["models"].items():
        for x, y, *_ in m["poses_cm_yaw_scale"]:
            label = f"NW17_{model}_{int(x // 12800)}_{int(y // 12800)}"
            seen[label] += 1
    assert {k: n for k, (_, n) in rows.items()} == dict(seen)
    assert {row[0] for row in rows.values() if row[0].startswith("Shell")} == {
        v["shell"] for v in manifest["lots"]["survey"].values()
    }
    return rows


def configure(replacements, retired, token, *, verify_only=True):
    """Call after descriptor load and Union's retire_previous, before coordinator save.
    Both arguments are dictionaries containing only this package's actors.
    Retired keys are the thirteen legacy NEV_ID suffixes. New keys are the original NW17 labels.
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
        (Path(__file__).resolve().parents[3] / "Saved/NevskyWest/NW17.json").read_text()
    )
    rows = groups(manifest)
    assert (
        set(retired)
        == set(manifest["replace_by_id"])
        == set(
            (
                "03",
                "04",
                "05",
                "06",
                "07-09",
                "08",
                "10",
                "11",
                "12",
                "13",
                "15",
                "16",
                "18",
            )
        )
    )
    assert set(rows) == set(replacements)
    layer = u.EditorAssetLibrary.load_asset(LAYER)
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
        props = dict(
            is_spatially_loaded=True, enable_auto_lod_generation=True, hlod_layer=layer
        )
        for key, value in props.items():
            if not verify_only and a.get_editor_property(key) != value:
                a.modify()
                a.set_editor_property(key, value)
            assert a.get_editor_property(key) == value, (label, key)
    return manifest["seams"][
        "before"
    ]  # Coordinator must invalidate the old shared HLODs.
