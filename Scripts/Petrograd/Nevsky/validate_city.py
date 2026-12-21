"""Run in the full editor on Petrograd_Blockout. No generation or FBX reimport."""
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import time
import traceback
import unreal as u

project = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
saved = project / "Saved"
editor = u.get_editor_subsystem(u.UnrealEditorSubsystem)
levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
stage = os.environ["NEV_ADDITION"]
refresh = u.SystemLibrary.parse_param(u.SystemLibrary.get_command_line(), "CityRefreshBounds")
world = editor.get_editor_world()
assert world.get_path_name().split(".")[0] == "/Game/Maps/Petrograd/Main/Petrograd_Blockout"
phase, started = 0, time.monotonic()


def command(cmd):
    u.SystemLibrary.execute_console_command(world, cmd)


def audit():
    wp = u.WorldPartitionBlueprintLibrary
    descriptors = wp.get_actor_descs()
    assert descriptors
    texture = u.EditorAssetLibrary.load_asset("/Game/Interface/T_CityPlan")
    digest = hashlib.sha256((saved / "Interface/T_CityPlan.png").read_bytes()).hexdigest()
    command("Editor.AsyncTextureCompilationFinishAll")
    print("CITY_PLAN", texture.blueprint_get_size_x(), digest == u.EditorAssetLibrary.get_metadata_tag(texture, "IronAtlasSource"))
    assert digest == u.EditorAssetLibrary.get_metadata_tag(texture, "IronAtlasSource")
    assert texture.blueprint_get_size_x() == texture.blueprint_get_size_y() == 8192
    if refresh:
        # A rebuilt Nanite fallback may change the union represented by a WP descriptor.
        # Touch only managed actors whose saved bounds actually moved.
        fallback = u.SystemLibrary.parse_param(u.SystemLibrary.get_command_line(), "CityRecentFallback")
        recent = u.SystemLibrary.parse_param(u.SystemLibrary.get_command_line(), "CityRecentBasis")
        log_file = "Polish/FixCity.log" if recent else "Validation/Repair.log"
        log = (saved / ("Polish/FixFallback.log" if fallback else log_file)).read_text()
        done = re.search(r"BASIS_DONE (\d+) (\d+) False", log)
        assert done and (recent or done[1] == done[2])
        if recent:
            assert stage == 'X' and not re.search(r'CITY_REPAIR .*remaining=[1-9]',log)
            assert int(done[1]) == log.count('CITY_SOURCE ')
        changed = set(re.findall(r"BASIS_FALLBACK_BOUNDS_CM (/Game/Environment/Nevsky/Meshes/\S+) ", log))
        if fallback:
            assert stage == 'X' and "LogPython: Error" not in log
            audit_log = (saved / "Polish/Audit.log").read_text()
            targets = set(re.findall(r"CITY_BAD_BASIS (\S+) ", audit_log))
            clean = set(re.findall(r"CITY_REPAIR (\w+) remaining=0", log))
            assert {p.split(".")[-1] for p in targets} == clean
            assert changed <= targets
        if fallback or u.SystemLibrary.parse_param(u.SystemLibrary.get_command_line(), "CityBoundsOnly"):
            if not fallback:
                report = (saved / "Validation/FinalAudit.log").read_text()
                assert "affected=0 bad=0" in report and "CITY_VALIDATION " in report
                targets = changed
            registry = u.AssetRegistryHelpers.get_asset_registry()
            registry.wait_for_completion()
            refs = set()
            opts = u.AssetRegistryDependencyOptions(include_hard_package_references=True, include_soft_package_references=False)
            for path in targets:
                refs.update(map(str, registry.get_referencers(path.split(".")[0], opts) or []))
            affected = [d.guid for d in descriptors if str(d.actor_package) in refs]
            print("CITY_REFERENCES", len(affected))
            assert len(affected) >= len(targets)
            wp.load_actors(affected)
            command("Editor.AsyncStaticMeshCompilationFinishAll")
            actors = u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
            managed = [a for a in actors if any(str(t).startswith("NEV_ID_") for t in a.tags)]
            if fallback:
                installed = json.loads((saved / "Continuous/X/Full/imported.json").read_text())
                found = set()
                for actor in managed:
                    comp = actor.get_component_by_class(u.StaticMeshComponent)
                    if not comp or not comp.static_mesh or comp.static_mesh.get_path_name() not in targets:
                        continue
                    key, = [str(t)[7:] for t in actor.tags if str(t).startswith("NEV_ID_")]
                    info = installed[key]
                    mesh = comp.static_mesh
                    assert info["path"] == mesh.get_path_name().split(".")[0]
                    assert info["hash"] == u.EditorAssetLibrary.get_metadata_tag(mesh,"NevskySource")
                    agg = mesh.get_editor_property("body_setup").get_editor_property("agg_geom")
                    assert len(agg.get_editor_property("convex_elems")) == info["hulls"]
                    found.add(mesh.get_path_name())
                assert found == targets, targets-found
                command("IronFelix.AuditCityMeshes")
                print("CITY_RELOADED",len(found))
            refresh_bounds(descriptors, managed, changed)
            return
    wp.load_actors([d.guid for d in descriptors])
    proxies = sum(1 for d in descriptors if d.native_class and "WorldPartitionHLOD" in d.native_class.get_name())
    policy = runpy.run_path(str(project / "Scripts/Streaming/infill_policy.py"))
    rows = policy["preflight"]()
    assert proxies and not policy["support"](True)
    command("IronFelix.AuditCityMeshes")
    entries = json.loads((saved / "Continuous" / stage / "Full/imported.json").read_text())
    assert entries.keys() <= rows.keys()
    total = 0
    for key, entry in entries.items():
        actor = rows[key]
        if "Nevsky_Manual" in map(str, actor.tags):
            continue
        component = actor.get_component_by_class(u.StaticMeshComponent)
        mesh = component.static_mesh
        assert mesh.get_path_name().split(".")[0] == entry["path"], key
        assert u.EditorAssetLibrary.get_metadata_tag(mesh, "NevskySource") == entry["hash"], key
        shape = mesh.get_editor_property("body_setup").get_editor_property("agg_geom")
        count = len(shape.get_editor_property("convex_elems"))
        assert count == entry["hulls"], (key, count, entry["hulls"])
        total += count
        if count:
            assert component.get_collision_enabled() != u.CollisionEnabled.NO_COLLISION, key
    print("CITY_VALIDATION", len(rows), proxies, len(entries), total)
    if refresh:
        refresh_bounds(descriptors, rows.values(), changed)


def refresh_bounds(descriptors, actors, changed):
    touched = set()
    lookup = {str(d.name): d.bounds for d in descriptors}
    dirty = []
    for actor in actors:
        if "Nevsky_Manual" in map(str, actor.tags):
            continue
        mesh = actor.get_component_by_class(u.StaticMeshComponent).static_mesh
        if not mesh or mesh.get_path_name() not in changed:
            continue
        touched.add(mesh.get_path_name())
        old = lookup[actor.get_name()]
        center, size = actor.get_actor_bounds(False)
        delta = max((old.min - (center - size)).length(), (old.max - (center + size)).length())
        if delta >= 1:
            dirty.append(actor)
    print("CITY_BOUNDS", len(changed), len(dirty))
    assert changed == touched, changed - touched
    for actor in dirty:
        actor.modify()
    if dirty:
        assert levels.save_current_level()


def tick(dt):
    global phase
    try:
        if phase == 0:
            audit()
            phase = 1
            return
        if refresh:
            u.unregister_slate_post_tick_callback(handle)
            command("QUIT_EDITOR")
            return
        if time.monotonic() - started > 1200:
            raise TimeoutError("Navigation did not settle")
        if u.NavigationSystemV1.is_navigation_being_built_or_locked(world):
            return
        if phase == 1:
            command("BuildPaths")
            phase = 2
            return
        assert levels.save_current_level()
        print("CITY_NAV_SAVED", round(time.monotonic() - started, 2))
    except Exception:
        u.log_error(traceback.format_exc())
    u.unregister_slate_post_tick_callback(handle)
    command("QUIT_EDITOR")


handle = u.register_slate_post_tick_callback(tick)
