"""Coordinator-only, run *inside* the open city editor. Default is a read-only audit.
No package is saved. Exit without saving if preflight, traces or verification fail.
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent))
from place import *


def preflight():
    check = u.get_editor_subsystem(u.LevelEditorSubsystem)
    assert SRC.resolve() == Path(__file__).parent.resolve()
    assert not check.is_in_play_in_editor()
    w = es.get_editor_world()
    assert w.get_path_name().startswith(MAIN + ".")
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == PROJECT == ROOT
    validate_survey()
    data = read(DOC / "layout.json")
    old = read(DOC / "legacy.json")
    manifest = read(DOC / "integration.json")
    for section in ("packages", "dependencies", "sources"):
        for file, digest in manifest[section].items():
            assert sha(ROOT / file) == digest, file
    wp = u.WorldPartitionBlueprintLibrary

    def wanted(s):
        return s in old or s.startswith("PB17_") or s in ("NEV_PQuay", "NEV_FPadExtVN2_2")

    desc = [d for d in wp.get_actor_descs() if wanted(str(d.label))]
    wp.load_actors([d.guid for d in desc])
    matches = [a for a in ed.get_all_level_actors() if wanted(a.get_actor_label())]
    by_label = {a.get_actor_label(): a for a in matches}
    assert len(by_label) == len(matches) and all(str(d.label) in by_label for d in desc)
    assert set(old) | {"NEV_PQuay", "NEV_FPadExtVN2_2"} <= set(by_label)
    rows = rows_by_name()
    assert set(rows) == {s for s in by_label if s.startswith("PB17_")}
    if rows:
        verify(data)
    owners = validate_legacy(old, by_label, bool(rows))
    for k, item in data["models"].items():
        mesh = load(item["path"])
        assert lib.get_metadata_tag(mesh, "PB17") == item["hash"]
    print(
        "PB17_PREFLIGHT", len(owners), len(rows), manifest["sources"]["Docs/PalaceBridge1917/layout.json"]
    )
    return data, owners, rows


def validate_legacy(old, by_label, installed):
    owners = []
    # Only complete legacy groups. Reject additions, changed transforms and partial installs.
    for key, ref in old.items():
        a = by_label[key]
        assert ref["tag"] in map(str, a.tags) and "Nevsky_Manual" not in map(str, a.tags)
        if "instances" in ref:
            c = a.get_component_by_class(u.InstancedStaticMeshComponent)
            assert c.get_instance_count() == len(ref["instances"])
            for i, p in enumerate(ref["instances"]):
                t = c.get_instance_transform(i, True)
                assert (t.translation - u.Vector(*p[:3])).length() < 0.25
                assert (t.scale3d - u.Vector(*p[4:])).length() < 0.005
                assert abs((t.rotation.rotator().yaw - p[3] + 180) % 360 - 180) < 0.05
        else:
            c = a.static_mesh_component
            assert (a.get_actor_location() - u.Vector(*ref["pos"])).length() < 0.25
            assert (a.get_actor_scale3d() - u.Vector(1, 1, 1)).length() < 0.001
            r = a.get_actor_rotation()
            assert max(abs(v) for v in (r.roll, r.pitch, r.yaw)) < 0.01
        assert c.static_mesh.get_path_name().split(".")[0] == ref["mesh"]
        assert a.get_editor_property("hidden") == installed
        assert c.is_visible() != installed
        assert a.get_actor_enable_collision() != installed
        owners.append((a, c))
    return owners


def hide_legacy(owners):
    for a, c in owners:
        a.modify()
        c.modify()
        a.set_actor_hidden_in_game(True)
        c.set_visibility(False, True)
        a.set_actor_enable_collision(False)
        a.set_editor_property("enable_auto_lod_generation", False)


def run(stage=False):
    data, owners, installed = preflight()
    if not stage or installed:
        return
    # The coordinator explicitly opts in through the editor Python console with the shared lock held.
    lock = PROJECT / "Saved/Architecture/Integration.lock"
    assert lock.is_file() and lock.read_text().strip() == f"PB17-stage-{os.getpid()}"
    with u.ScopedEditorTransaction("Stage Palace Bridge 1917"):
        try:
            build_bridge(data)
            verify(data)
            hide_legacy(owners)
            import study

            study.collision(es.get_editor_world(), OUT / "Stage")
            assert preflight()[2]
        except Exception:
            # Keep the transaction undoable. Discard unsaved edits if validation fails.
            u.log_error("PB17 stage rejected. Undo this transaction and do not save any changed package.")
            raise
    print("PB17_STAGED. Review unsaved changes and test the joins before coordinator save.")


if __name__ == "__main__":
    run()
