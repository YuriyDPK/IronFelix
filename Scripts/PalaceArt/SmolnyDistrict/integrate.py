"""Load via UE Python. Default check only. No package is saved by this script."""

from pathlib import Path
import sys, os
import unreal as u

src = Path(__file__).resolve().parent
sys.path.insert(0, str(src))
from handoff import verify


def integrate(blank=None):
    data = verify(
        Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    )
    lib = u.EditorAssetLibrary
    mode = os.getenv("SMI17_VARIANT", "Interior")
    if mode not in ("Exterior", "Interior"):
        raise ValueError(mode)
    excluded = "Closure" if mode == "Interior" else "Story"
    layers = {k: v for k, v in data["levels"].items() if k != excluded}
    packages = set(data["levels"].values())
    targets = {}
    for k, path in layers.items():
        assert lib.does_asset_exist(path), path
        targets["SMI17_Section_" + k] = u.load_object(
            None, path + "." + path.rsplit("/", 1)[1]
        )
    assert all(targets.values())
    for m in data["models"].values():
        assert lib.does_asset_exist(m["path"]), m["path"]
    editor = u.get_editor_subsystem(u.UnrealEditorSubsystem)
    actors = u.get_editor_subsystem(u.EditorActorSubsystem)
    world = editor.get_editor_world()
    path = world.get_path_name().split(".")[0]
    # The main city must retain the original carriers, IDs and World Partition GUIDs.
    # This operation is for a clean, explicitly named integrator staging map only.
    expected = os.getenv("SMI17_STAGE", "")
    if blank is not None:
        assert world == blank and path.startswith("/Temp/")
    elif not expected or path != expected:
        u.log("SMI17 preflight only. Active world " + path)
        return
    elif not (
        path.startswith("/Game/Maps/Tests/SMI17_") and "Petrograd_Blockout" not in path
    ):
        raise RuntimeError("Only an isolated test map may be staged")
    found = set()
    for a in actors.get_all_level_actors():
        if a.get_path_name().split(".")[0] in packages:
            continue
        label = a.get_actor_label()
        if label in targets:
            assert isinstance(a, u.LevelInstance) and label not in found
            assert a.get_editor_property("world_asset") == targets[label]
            assert a.get_actor_location().length() < 0.01
            v = a.get_actor_scale3d()
            assert max(abs(c - 1) for c in [v.x, v.y, v.z]) < 0.0001
            r = a.get_actor_rotation()
            assert max(abs(c) for c in [r.pitch, r.roll, r.yaw]) < 0.001
            found.add(label)
        elif isinstance(a, (u.StaticMeshActor, u.LevelInstance)) or label.startswith(
            ("NEV_", "PA17_", "SMI17_")
        ):
            raise RuntimeError("Occupied staging map: " + label)
    if found:
        assert found == set(targets), "Partial assembly, check the staging level"
        u.log("SMI17 already staged " + str(len(found)))
        return
    with u.ScopedEditorTransaction(
        "Place SMI17 independent levels at city coordinates"
    ):
        for label, target in targets.items():
            a = actors.spawn_actor_from_class(
                u.LevelInstance, u.Vector(0, 0, 0), u.Rotator()
            )
            a.set_actor_label(label)
            a.set_editor_property("world_asset", target)
    u.log("SMI17 staged at identity. No packages saved.")


if __name__ == "__main__":
    if "-SMI17StageTest" in u.SystemLibrary.get_command_line():
        editor = u.get_editor_subsystem(u.UnrealEditorSubsystem)
        assert (
            editor.get_editor_world().get_path_name().startswith("/Engine/Maps/Entry.")
        )
        blank = u.EditorLoadingAndSavingUtils.new_blank_map(False)
        assert blank
        integrate(blank)
        integrate(blank)
        # A local regeneration check when the export cache is available.
        if (src.parents[2] / "Saved/SmolnyDistrict/layout.json").is_file():
            import runpy

            runpy.run_path(str(src / "install.py"))
            verify(
                Path(
                    u.Paths.convert_relative_path_to_full(u.Paths.project_dir())
                ).resolve()
            )
        u.log("SMI17 DONE")
    else:
        integrate()
