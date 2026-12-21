"""Install just the FPadMil revision on the main map. Run in a dedicated editor."""
import json
import math
import os
from pathlib import Path
import runpy
import shutil
import sys
import traceback
import unreal as u

project = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
saved = project / "Saved"
folder = project / "Scripts/Petrograd/Nevsky"
sys.path.insert(0, str(folder))
from infill_plan import edge_support, palace_seam
from north_plan import road_axes

key = "FPadMil"
out = saved / "QuayFix/Build"
levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
lib = u.EditorAssetLibrary


def read(path):
    return json.loads(path.read_text())


def targets():
    # The road and both footways across the old joint and up to the next block.
    _, _, (start, _, width) = palace_seam()
    paths = {name: line for name, line, _ in road_axes()}
    for line, half in (([start] + paths["Дворцовая набережная"][:3], width/2),
                       (paths["Мошков переулок"][:10], 4.5)):
        for a, b in zip(line, line[1:]):
            length = math.dist(a, b)
            x, y = ((v-u)/length for u, v in zip(a, b))
            for i in range(math.ceil(length)):
                for d in (0, half-1, 1-half, half+1, -half-1):
                    yield a[0]+i*x-d*y, a[1]+i*y+d*x
    # Sub-metre coverage on the triangular gap behind the parapet.
    from plan_geometry import inside
    ring = edge_support()[key]
    for i in range(850, 895):
        for j in range(1395, 1455):
            p = (i*.5+.12, j*.5+.08)
            if inside(p, ring):
                yield p


def check(actor, label):
    base = actor.get_actor_location()
    def hit(e, n):
        p = base + u.Vector(100*(n-698), 100*(e-436), 0)
        return bool(u.SystemLibrary.line_trace_single(
            world, p+u.Vector(0,0,45), p-u.Vector(0,0,35), u.TraceTypeQuery.TRACE_TYPE_QUERY1,
            False, [], u.DrawDebugTrace.NONE, False))
    samples = list(targets())
    missing = [v for v in samples if not hit(*v)]
    print("QUAY_TRACE", label, len(samples), len(missing), missing[:3])
    (out / (label + ".json")).write_text(json.dumps(missing))
    return missing


def update_cache(row):
    # The sector combiner consumes Infill/Build. Keep the active W receipt in sync too.
    for path in (saved/"Infill/Build", saved/"Continuous/W/Full"):
        for name in ("manifest", "imported"):
            dest = path / (name + ".json")
            data = read(dest)
            entries = data["assets"] if name == "manifest" else data
            if entries[key]["hash"] == row["hash"]:
                continue
            assert entries[key]["hash"].startswith("480af17826dc")
            entries[key] = row if name == "imported" else {k:v for k,v in row.items() if k != "path"}
            temp = dest.with_suffix(".quay.tmp")
            temp.write_text(json.dumps(data, indent=2))
            temp.replace(dest)
    shutil.copyfile(out/"SM_Nev_FPadMil.fbx", saved/"Infill/Build/SM_Nev_FPadMil.fbx")


def apply():
    assert __debug__ and os.getenv("NEV_QUAY") == "1"
    assert world.get_path_name().split(".")[0] == "/Game/Maps/Petrograd/Main/Petrograd_Blockout"
    assert not levels.is_in_play_in_editor()
    wp = u.WorldPartitionBlueprintLibrary
    names = {"NEV_PQuay", "NEV_FPadMil"} | {f"NEV_DGround{x}_{y}" for x in range(3,6) for y in range(4,8)}
    chosen = [d.guid for d in wp.get_actor_descs() if str(d.label) in names]
    print("QUAY_DESCRIPTORS", len(chosen))
    assert chosen
    wp.load_actors(chosen)
    actors = {a.get_actor_label(): a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
              if a.get_actor_label() in names}
    assert {"NEV_PQuay", "NEV_FPadMil", "NEV_DGround3_5"} <= actors.keys(), list(actors)
    actor = actors["NEV_FPadMil"]
    tags = set(map(str, actor.tags))
    assert "NEV_ID_FPadMil" in tags and "Nevsky_Manual" not in tags
    comp = actor.static_mesh_component
    info = read(out/"manifest.json")["assets"][key]
    old = lib.get_metadata_tag(comp.static_mesh, "NevskySource")
    assert old and old[:12] in ("480af17826dc", info["hash"][:12]) and "NEV_HASH_"+old[:12] in tags
    assert (actor.get_actor_location()-u.Vector(*info["location"])).length() < .5
    assert (actor.get_actor_scale3d()-u.Vector(1,1,1)).length() < .001
    assert all(abs(getattr(actor.get_actor_rotation(), k)) < .01 for k in ("pitch", "roll", "yaw"))
    assert not actor.get_editor_property("is_spatially_loaded")
    assert not actor.get_editor_property("enable_auto_lod_generation")
    assert not u.EditorLoadingAndSavingUtils.get_dirty_map_packages()
    check(actor, "before")
    runpy.run_path(str(folder/"import_assets.py"))
    row = read(out/"imported.json")[key]
    mesh = lib.load_asset(row["path"])
    edit = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    if not edit.get_nanite_settings(mesh).enabled:
        from cluster_meshes import enable_clusters
        enable_clusters(edit, mesh)
    u.SystemLibrary.execute_console_command(world, "Editor.AsyncStaticMeshCompilationFinishAll")
    assert edit.get_convex_collision_count(mesh) == row["hulls"]
    if comp.static_mesh != mesh:
        actor.modify()
        comp.modify()
        comp.set_static_mesh(mesh)
        actor.tags = [t for t in actor.tags if not str(t).startswith("NEV_HASH_")] + [u.Name("NEV_HASH_"+row["hash"][:12])]
    assert comp.static_mesh == mesh
    assert comp.get_collision_enabled() == u.CollisionEnabled.QUERY_AND_PHYSICS
    for channel in (u.CollisionChannel.ECC_PAWN, u.CollisionChannel.ECC_VEHICLE):
        response = comp.get_collision_response_to_channel(channel)
        print("QUAY_COLLISION", channel, response)
        assert response == u.CollisionResponseType.ECR_BLOCK
    assert not check(actor, "after"), "Missing support. Refusing to save."
    assert levels.save_current_level()
    update_cache(row)
    runpy.run_path(str(project/"Scripts/Interface/prepare.py"))["import_plan"]()
    print("QUAY_SAVED", row["path"], row["hulls"])


def tick(dt):
    u.unregister_slate_post_tick_callback(handle)
    try:
        apply()
    except Exception:
        u.log_error(traceback.format_exc())
    u.SystemLibrary.execute_console_command(world, "QUIT_EDITOR")


handle = u.register_slate_post_tick_callback(tick)
