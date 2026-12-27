"""Prepare a placeable layer at identity. No operations on the main world or its actors."""

from place import *


def stage_assembly(data, create=False):
    validate_frame()
    assert not es.get_editor_world().get_path_name().startswith(MAIN + ".")
    layers = u.get_editor_subsystem(u.LevelEditorSubsystem)
    for tag, package in (("Exterior", ENSEMBLE), ("Interiors", INTERIORS)):
        only = dict(
            models={k: r for k, r in data["models"].items() if k.startswith("I_") == (tag == "Interiors")}
        )
        layer(layers, only, create, tag, package)


def layer(layers, only, create, tag, target):
    saved = ROOT / "Content" / (target[6:] + ".umap")
    assert target == {
        "Exterior": "/Game/Environment/PalaceArt/Tauride/L_TP17_Exterior_1917_R3",
        "Interiors": "/Game/Environment/PalaceArt/Tauride/L_TP17_Interiors_1917_R2",
    }[tag]
    existing = saved.is_file()
    if existing:
        assert layers.load_level(target)
    else:
        assert create and layers.new_level(target, False)
    assert es.get_editor_world().get_path_name().startswith(target + ".")
    if create and not existing:
        assert not rows_by_name()
        build_ensemble(only)
        verify(only)
        assert es.get_editor_world().get_path_name().split(".")[0] == target
        assert layers.save_current_level()
    matches = verify(only)
    before = {n: a.get_editor_property("actor_guid").export_text() for n, a in matches.items()}
    build_ensemble(only)
    after = {n: a.get_editor_property("actor_guid").export_text() for n, a in verify(only).items()}
    assert before == after and len(set(after.values())) == len(after)
    assert all(len(value) >= 32 and "Struct" not in value for value in after.values())
    if not create:
        assert layers.load_level(target)
        assert after == {
            n: a.get_editor_property("actor_guid").export_text() for n, a in verify(only).items()
        }
    assert not any(
        a.get_actor_label().startswith("Study_") or "PreviewOnly" in map(str, a.tags)
        for a in ed.get_all_level_actors()
    )
    print("TP17_STAGE", len(after), "stable GUIDs")
    write(DOC / ("actors_" + tag + ".json"), after)
    return after
