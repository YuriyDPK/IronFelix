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
    assert lib.does_asset_exist(
        data["level"]
    ), "Mount the content plugin before staging"
    for m in data["models"].values():
        assert lib.does_asset_exist(m["path"]), m["path"]
    editor = u.get_editor_subsystem(u.UnrealEditorSubsystem)
    actors = u.get_editor_subsystem(u.EditorActorSubsystem)
    world = editor.get_editor_world()
    path = world.get_path_name().split(".")[0]
    # The main city must retain the original carriers, IDs and World Partition GUIDs.
    # This operation is for a clean, explicitly named integrator staging map only.
    expected = os.getenv("SG17_STAGE", "")
    if blank is not None:
        assert world == blank and path.startswith("/Temp/")
    elif not expected or path != expected:
        u.log("SG17 preflight only. Active world " + path)
        return
    elif not (
        path.startswith("/Game/Maps/Tests/SG17_") and "Petrograd_Blockout" not in path
    ):
        raise RuntimeError("Only an isolated test map may be staged")
    matches = []
    for a in actors.get_all_level_actors():
        if a.get_path_name().startswith(data["level"] + "."):
            continue
        if a.get_actor_label() == "SG17_Buildings":
            assert isinstance(a, u.LevelInstance)
            assert a.get_editor_property("world_asset") == u.load_object(
                None, data["level"] + ".L_SG17_Buildings"
            )
            matches.append(a)
        elif isinstance(
            a, (u.StaticMeshActor, u.LevelInstance)
        ) or a.get_actor_label().startswith(("NEV_", "PA17_", "SG17_")):
            raise RuntimeError("Occupied staging map: " + a.get_actor_label())
    assert len(matches) <= 1
    if matches:
        assert matches[0].get_actor_location().length() < 0.01
        u.log("SG17 already staged")
        return
    level = u.load_object(None, data["level"] + ".L_SG17_Buildings")
    assert level
    with u.ScopedEditorTransaction("Place SG17 buildings at surveyed coordinates"):
        a = actors.spawn_actor_from_class(
            u.LevelInstance, u.Vector(0, 0, 0), u.Rotator()
        )
        a.set_actor_label("SG17_Buildings")
        a.set_editor_property("world_asset", level)
    u.log("SG17 staged at identity. No packages saved.")


if __name__ == "__main__":
    if "-SG17StageTest" in u.SystemLibrary.get_command_line():
        editor = u.get_editor_subsystem(u.UnrealEditorSubsystem)
        assert (
            editor.get_editor_world().get_path_name().startswith("/Engine/Maps/Entry.")
        )
        blank = u.EditorLoadingAndSavingUtils.new_blank_map(False)
        assert blank
        integrate(blank)
        integrate(blank)
        # A local regeneration check when the export cache is available.
        if (src.parents[2] / "Saved/SingerHouse/layout.json").is_file():
            import runpy

            runpy.run_path(str(src / "install.py"))
            verify(
                Path(
                    u.Paths.convert_relative_path_to_full(u.Paths.project_dir())
                ).resolve()
            )
        u.log("SG17 DONE")
    else:
        integrate()
