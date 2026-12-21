"""One-shot dedicated Editor process. Never run this script in a working editor."""

if not __debug__:
    raise RuntimeError("Run with Python assertions enabled for the generation checks.")

import runpy
import hashlib
import json
import os
import sys
import time
import traceback
from pathlib import Path
import unreal as u

base = "/Game/Maps/Petrograd/"
sector = os.environ.get("NEV_SECTOR", "west")
assert sector in ("east", "west", "palace", "isaac", "mikhail", "castle", "infill")
infill = sector == "infill"
castle = sector == "castle"
mikhail = sector == "mikhail"
isaac = sector == "isaac"
palace = sector == "palace"
extension = sector != "west"
target = {
    "sandbox": base
    + (
        "Tests/Castle_Sandbox"
        if castle
        else "Tests/Mikhail_Sandbox"
        if mikhail
        else (
            "Tests/Isaac_Sandbox"
            if isaac
            else (
                "Tests/Palace_Sandbox"
                if palace
                else "Tests/East_Sandbox" if extension else "Tests/Nevsky_Sandbox"
            )
        )
    ),
    "main": base + "Main/Petrograd_Blockout",
}[os.environ["NEV_TARGET"]]
root = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir())) / (
    "Infill/Build" if infill else "Castle/Build"
    if castle
    else "Mikhail/Build"
    if mikhail
    else (
        "Isaac/Build"
        if isaac
        else "Palace/Build" if palace else "East/Build" if extension else "Nevsky/Build"
    )
)
addition = os.getenv("NEV_ADDITION")
if addition:
    assert infill and addition in ("A","BC","Z","L","T","P","V","W","S","X")
    root = root.parents[1] / "Continuous" / addition / "Full"
    project_dir = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
    sys.path.insert(0, str(project_dir / "Scripts/Petrograd/Nevsky"))
tag = (
    "IronFelix_Infill" if infill else "IronFelix_Castle"
    if castle
    else "IronFelix_Mikhail"
    if mikhail
    else (
        "IronFelix_Isaac"
        if isaac
        else (
            "IronFelix_NevskyPalace"
            if palace
            else "IronFelix_NevskyEast" if extension else "IronFelix_Nevsky"
        )
    )
)
old = "IronFelix_Petrograd_Generated"
lock = "Nevsky_Manual"
levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
editor = u.get_editor_subsystem(u.UnrealEditorSubsystem)
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
save = u.EditorLoadingAndSavingUtils
lib = u.EditorAssetLibrary
stage = "init"
start = time.monotonic()
started_frame = u.SystemLibrary.get_frame_count()


def component(a):
    if isinstance(a, u.StaticMeshActor):
        return a.static_mesh_component
    return a.get_component_by_class(u.InstancedStaticMeshComponent)


def instance_revision(info):
    return "NEV_LAYOUT_" + hashlib.sha256(json.dumps(info["instances"]).encode()).hexdigest()[:14]


def instances(comp, items):
    comp.clear_instances()
    transforms = []
    for x, y, z, yaw, scale in items:
        tm = u.Transform()
        tm.translation = u.Vector(x, y, z)
        tm.rotation = u.Rotator(yaw=yaw).quaternion()
        tm.scale3d = u.Vector(scale, scale, 1)
        transforms.append(tm)
    comp.add_instances(transforms, False, False, True)
    assert comp.get_instance_count() == len(items)


def add_distance_lod(mesh, key):
    if mesh.get_num_lods() != 1:
        return
    settings = u.StaticMeshReductionOptions()
    settings.set_editor_property("auto_compute_lod_screen_size", False)
    settings.set_editor_property(
        "reduction_settings",
        [
            u.StaticMeshReductionSettings(percent_triangles=1.0, screen_size=1.0),
            u.StaticMeshReductionSettings(percent_triangles=0.52, screen_size=0.14),
        ],
    )
    subsystem = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    result = subsystem.set_lods_with_notification(mesh, settings, True)
    print("EAST_LOD", key, result, mesh.get_num_lods())
    assert result == 2 and lib.save_loaded_asset(mesh, False)


def index():
    rows = {}
    legacy = []
    others = {}
    for a in actors.get_all_level_actors():
        tags = list(map(str, a.tags))
        if old in tags:
            assert tag not in tags and isinstance(a, (u.StaticMeshActor, u.TargetPoint))
            legacy.append(a)
        elif tag in tags:
            (key,) = [s[7:] for s in tags if s.startswith("NEV_ID_")]
            assert key not in rows and component(a), key
            rows[key] = a
        else:
            p = a.get_actor_location()
            r = a.get_actor_rotation()
            others[a.get_path_name()] = (a.get_actor_label(), p.x, p.y, p.z, r.pitch, r.yaw, r.roll)
    return rows, legacy, others


southwest_nav_tag = "IronFelix_Nav_Southwest"


def fit_southwest_navigation(primary, extra):
    # Keep the W rectangle. Extending it across the full width would reserve
    # 1,101,849 Recast tiles, including empty space south of the eastern districts.
    p = primary.get_actor_location()
    scale = primary.get_actor_scale3d()
    south = p.x - scale.x * 100
    assert abs(south + 107000) < .1 or abs(south + 224000) < .1, south
    assert len(extra) <= 1
    changed = False
    if extra:
        wing = extra[0]
    else:
        wing = actors.duplicate_actor(primary, editor.get_editor_world(), u.Vector(0, 0, 0))
        assert isinstance(wing, u.NavMeshBoundsVolume) and wing != primary
        wing.set_actor_label("Petrograd_Nav_Southwest")
        wing.tags = list(wing.tags) + [u.Name(southwest_nav_tag)]
        changed = True
    # UE centimetres. The two volumes overlap by 20 m across the join.
    for volume, x0, x1, y0, y1 in (
        (primary, -107000, p.x + scale.x * 100, p.y - scale.y * 100, p.y + scale.y * 100),
        (wing, -224000, -105000, -205000, 56000),
    ):
        pos = u.Vector((x0 + x1) / 2, (y0 + y1) / 2, p.z)
        size = u.Vector((x1 - x0) / 200, (y1 - y0) / 200, scale.z)
        if (volume.get_actor_location() - pos).length() > .1 or (
            volume.get_actor_scale3d() - size
        ).length() > .0001:
            volume.modify()
            volume.set_actor_scale3d(size)
            volume.set_actor_location(pos, False, False)
            changed = True
        centre, radius = volume.get_actor_bounds(False)
        assert abs(centre.x - pos.x) < 1 and abs(centre.y - pos.y) < 1
        assert abs(radius.x - size.x * 100) < 1 and abs(radius.y - size.y * 100) < 1
    if changed:
        after = index()[2]
        for volume in (primary, wing):
            original[volume.get_path_name()] = after[volume.get_path_name()]
    print("SOUTHWEST_NAV_BOUNDS", changed, primary.get_actor_label(), wing.get_actor_label())
    return changed


def apply():
    global original, expected, geometry_changed
    assert editor.get_editor_world().get_path_name().split(".")[0] == target
    assert not levels.is_in_play_in_editor()
    assert not save.get_dirty_content_packages() and not save.get_dirty_map_packages()
    data = json.loads((root / "imported.json").read_text())
    manifest = json.loads((root / "manifest.json").read_text())["assets"]
    assert {k: {x: y for x, y in d.items() if x != "path"} for k, d in data.items()} == manifest
    banks=[]
    if infill:
        assert target == base + "Main/Petrograd_Blockout" and not os.getenv("NEV_ONLY")
        assert all(k.startswith("F") for k in data) and "FVolynGround" in data
        assert {"FGuards","FChoir","FMil27","FPost09","FMoika12"} <= set(data)
        policy = runpy.run_path(str(Path(u.Paths.project_dir()) / "Scripts/Streaming/infill_policy.py"))
        existing=policy["preflight"]()
        if addition in ("BC","Z","L","T","P","V","W","S","X"):
            patches={"DGround13_0":json.loads((root/"shore.json").read_text())}
            if addition in ("P", "V", "W", "S", "X"):
                patches.update(json.loads((root/"trinity.json").read_text()))
            if addition in ("V","W","S","X"):
                patches["PQuay"]=json.loads((root/"island.json").read_text())["PQuay"]
            for k,patch in patches.items():
                bank=existing[k]
                bank_mesh=lib.load_asset(patch["path"])
                assert bank_mesh and lib.get_metadata_tag(bank_mesh,"NevskySource")==patch["hash"]
                assert (bank.get_actor_location()-u.Vector(*patch["location"])).length()<.5
                assert (bank.get_actor_scale3d()-u.Vector(1,1,1)).length()<.001
                assert max(abs(getattr(bank.get_actor_rotation(),n)) for n in ("yaw","pitch","roll"))<.01
                banks.append((bank,bank_mesh,patch))
    elif castle:
        assert all(k.startswith("D") for k in data)
        assert {"D01", "D10", "D11", "D12", "D15", "D16", "D17", "DEngineer6", "DKlenovaya2", "DStables", "DFokin", "DCircus", "DApproachEast", "DApproachSouth"} <= data.keys()
        assert any(k.startswith("DGround") for k in data)
        assert any(k.startswith("DWater") for k in data)
        for other, count in (("IronFelix_Nevsky", 17), ("IronFelix_NevskyEast", 37),
                             ("IronFelix_NevskyPalace", 20), ("IronFelix_Isaac", 91),
                             ("IronFelix_Mikhail", 66)):
            assert sum(other in map(str, a.tags) for a in actors.get_all_level_actors()) == count
        project_dir = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
        saved = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir()))
        terrain = json.loads((project_dir / "Scripts/Petrograd/Nevsky/castle_terrain.json").read_text())
        for name, digest in terrain["mask_sha256"].items():
            assert hashlib.sha256((saved / "Completion" / (name + ".bin")).read_bytes()).hexdigest() == digest, name
        audit = json.loads((saved / "Completion/audit.json").read_text())
        checked = 0
        for actor in actors.get_all_level_actors():
            for actor_tag in map(str, actor.tags):
                if not actor_tag.startswith("NEV_ID_"):
                    continue
                key = actor_tag[7:]
                if key not in audit:
                    continue
                current = component(actor)
                expected_row = audit[key]
                assert current and current.static_mesh.get_path_name() == expected_row["parts"][0]["path"], key
                pivot = u.Vector(*expected_row["pivot"])
                assert (actor.get_actor_location() - pivot).length() < 0.5, (key, "moved since terrain survey")
                rotation, scale = actor.get_actor_rotation(), actor.get_actor_scale3d()
                assert max(abs(rotation.pitch), abs(rotation.yaw), abs(rotation.roll)) < 0.01, (key, "rotated")
                assert (scale - u.Vector(1, 1, 1)).length() < 0.001, (key, "rescaled")
                checked += 1
        assert checked == 231, checked
    elif mikhail:
        assert len(data) == 66 and all(k.startswith("C") for k in data)
        assert {
            "C01",
            "C02",
            "C03",
            "C04",
            "C05",
            "C06",
            "C11",
            "C12",
            "C13",
            "C14",
            "CWater",
            "CTrees",
        } <= data.keys()
        assert not {"C07", "C15", "C16"}.intersection(data)
        for other, count in (
            ("IronFelix_Nevsky", 17),
            ("IronFelix_NevskyEast", 37),
            ("IronFelix_NevskyPalace", 20),
            ("IronFelix_Isaac", 91),
        ):
            assert sum(other in map(str, a.tags) for a in actors.get_all_level_actors()) == count
    elif isaac:
        assert all(k.startswith("I") for k in data)
        assert {"I01","I02","I03","I04","I05","I12","IRoad","IMoika"} <= data.keys()
        for other, count in (("IronFelix_Nevsky",17),("IronFelix_NevskyEast",37),("IronFelix_NevskyPalace",20)):
            assert sum(other in map(str,a.tags) for a in actors.get_all_level_actors()) == count
    else:
        assert len(data) == (20 if palace else 37 if extension else 17)
    rows, legacy, original = index()
    assert (
        set(rows) == set(data)
        and not legacy
        or (
            (castle or infill) and bool(rows) and set(rows) < set(data) and not legacy
            and os.getenv("NEV_EXTEND") == "1"
            and lib.does_asset_exist(base + ("Tests/Petrograd_BeforeInfill" if infill else "Tests/Petrograd_BeforeCastle"))
        )
        or (
            extension
            and not rows
            and not legacy
            and os.getenv("NEV_EXTEND") == "1"
            and lib.does_asset_exist(
                base
                + (
                    "Tests/Petrograd_BeforeInfill" if infill else "Tests/Petrograd_BeforeCastle"
                    if castle
                    else "Tests/Petrograd_BeforeMikhail"
                    if mikhail
                    else (
                        "Tests/Petrograd_BeforeIsaac"
                        if isaac
                        else "Tests/Petrograd_BeforePalace07" if palace else "Tests/Petrograd_BeforeEast07"
                    )
                )
            )
            and (
                not palace
                or sum("IronFelix_NevskyEast" in map(str, a.tags) for a in actors.get_all_level_actors())
                == 37
            )
            and sum("IronFelix_Nevsky" in map(str, a.tags) for a in actors.get_all_level_actors()) == 17
        )
        or (
            not extension
            and not rows
            and len(legacy) == 193
            and os.getenv("NEV_MIGRATE") == "1"
            and lib.does_asset_exist(base + "Tests/Petrograd_BeforeNevsky07")
        )
    )
    volumes = [a for a in actors.get_all_level_actors() if isinstance(a, u.NavMeshBoundsVolume)]
    extra = [a for a in volumes if southwest_nav_tag in map(str, a.tags)]
    if addition == "X":
        from industrial_checks import bounds_tag, VOLUMES
        tags = {bounds_tag(k) for k in VOLUMES if k != "Central"}
        extra = [a for a in volumes if tags.intersection(map(str, a.tags))]
    (nav,) = [a for a in volumes if a not in extra]
    nav_changed = False
    only = os.getenv("NEV_ONLY")
    assert not only or (only in data and rows and (not castle or set(rows)==set(data)))
    if extension:
        bp = lib.load_blueprint_class("/Game/Environment/Nevsky/BP_NevskyInstances")
        assert bp
    changes = {}
    expected = {}
    for key, info in data.items():
        a = rows.get(key)
        if a and (lock in map(str, a.tags) or only and only != key):
            expected[key] = component(a).static_mesh.get_path_name()
            continue
        m = lib.load_asset(info["path"])
        assert isinstance(m, u.StaticMesh) and lib.get_metadata_tag(m, "NevskySource") == info["hash"]
        expected[key] = m.get_path_name()
        loc = u.Vector(*info["location"])
        if a:
            if isaac or mikhail or castle or infill:
                assert (a.get_actor_location()-loc).length()<0.5, "Moved manually, add "+lock
                assert max(abs(t) for t in (a.get_actor_rotation().roll,a.get_actor_rotation().pitch,a.get_actor_rotation().yaw))<.01, "Rotated manually, add "+lock
                assert (a.get_actor_scale3d()-u.Vector(1,1,1)).length()<0.001, "Rescaled manually, add "+lock
            prev = component(a).static_mesh
            rev = lib.get_metadata_tag(prev, "NevskySource")
            assert rev and "NEV_HASH_" + rev[:12] in map(str, a.tags), "Manual mesh, add " + lock
            if prev == m and ("instances" not in info or instance_revision(info) in map(str, a.tags)):
                continue
        changes[key] = (m, loc, info["hash"][:12])
    if (mikhail or castle or infill) and os.getenv("NEV_LODS") == "1":
        configure = runpy.run_path(str(Path(u.Paths.project_dir()) / "Scripts/Petrograd/Nevsky/cluster_meshes.py"))["configure"]
        configure(data,{k:row[0] for k,row in changes.items()})
    elif extension and os.getenv("NEV_LODS") == "1":
        for key in (
            tuple(k for k in data if data[k]["triangles"] > 18000 and k not in ("IRoad","IMoika")) if isaac else (
                "PWinter",
                "PAdmiralty",
                "PStaffWest",
                "PStaffEast",
                "PStaffReturn",
                "PNew",
                "PTheatre",
                "PSmall",
                "PGuard",
                "PTrees",
            )
            if palace
            else ("E28", "E35", "EKazan", "E36", "EGallery", "EColonnade")
        ):
            if key in changes:
                add_distance_lod(changes[key][0], key)
    rules = None
    if target == base + "Main/Petrograd_Blockout" and u.EditorAssetLibrary.does_asset_exist("/Game/Environment/Streaming/HLOD_Blocks"):
        rules = runpy.run_path(str(Path(u.Paths.project_dir()) / "Scripts/Streaming/layers.py"))
    with u.ScopedEditorTransaction("Nevsky 1917"):
        for key, (mesh, loc, rev) in changes.items():
            a = rows.get(key)
            if not a:
                a = actors.spawn_actor_from_class(
                    bp if "instances" in data[key] else u.StaticMeshActor, loc, u.Rotator(), False
                )
                a.set_actor_label("NEV_" + key)
                a.set_folder_path(
                    "Petrograd/Infill" if infill else "Petrograd/Castle"
                    if castle
                    else "Petrograd/Mikhail"
                    if mikhail
                    else (
                        "Petrograd/Isaac"
                        if isaac
                        else "Nevsky/Palace" if palace else "Nevsky/East" if extension else "Nevsky"
                    )
                )
            a.modify()
            comp = component(a)
            if "instances" in data[key]:
                a.root_component.set_mobility(u.ComponentMobility.STATIC)
                comp.set_mobility(u.ComponentMobility.STATIC)
            comp.modify()
            comp.set_static_mesh(mesh)
            assert comp.static_mesh == mesh
            if "instances" in data[key]:
                instances(comp, data[key]["instances"])
                a.tags = [t for t in a.tags if not str(t).startswith("NEV_LAYOUT_")] + [
                    u.Name(instance_revision(data[key]))
                ]
            if key not in rows:
                comp.set_collision_profile_name("BlockAll")
            a.tags = [t for t in a.tags if not str(t).startswith("NEV_HASH_")] + [
                u.Name("NEV_HASH_" + rev)
            ]
            if key not in rows:
                if rules:
                    name = rules["policy"][rules["category"](key)]
                    if name:
                        asset = u.EditorAssetLibrary.load_asset(rules["folder"] + "/HLOD_" + name)
                        assert asset, name
                        a.set_editor_property("hlod_layer", asset)
                    a.set_editor_property("enable_auto_lod_generation", bool(name))
                    a.set_editor_property("is_spatially_loaded", key not in rules["skyline"])
                a.tags = list(a.tags) + [u.Name(tag), u.Name("NEV_ID_" + key)]
        for a in legacy:
            assert actors.destroy_actor(a)
        if addition == "X":
            from industrial_checks import fit
            nav_changed, fitted = fit(nav, extra, actors, editor.get_editor_world())
            if nav_changed:
                after = index()[2]
                for volume in fitted:
                    original[volume.get_path_name()] = after[volume.get_path_name()]
        elif addition == "S":
            nav_changed = fit_southwest_navigation(nav, extra)
        elif (castle or infill) and not only:
            p, scale = nav.get_actor_location(), nav.get_actor_scale3d()
            x0,y0 = p.x-scale.x*100,p.y-scale.y*100
            x1,y1 = p.x+scale.x*100,p.y+scale.y*100
            # Retain existing bounds and cover the western end of the Lines.
            west = -248000 if addition in ("V","W","S","X") else -96000 if infill and any(k.startswith("FBlock") for k in data) else y0
            east = 179000 if 'FExtCSheremetev' in data else 170000
            south = x0
            north = 267000 if addition in ("W", "S", "X") else 252000 if addition in ("P", "V", "W", "S", "X") else 227000 if addition == "T" else 155000 if addition == "L" else 141000
            if addition in ("Z", "L", "T", "P", "V", "W", "S", "X"):
                east, south = (482000 if addition in ("T", "P", "V", "W") else 289000), min(x0, -107000 if addition == "W" else -98000)
            if x1 < north - .1 or y1 < east - 0.1 or y0 > west + 0.1 or x0 > south + 0.1:
                x0 = south
                y0 = min(y0, west)
                nav.modify()
                x1,y1 = max(north,x1),max(east,y1)
                nav.set_actor_location(u.Vector((x0+x1)/2,(y0+y1)/2,p.z),False,False)
                nav.set_actor_scale3d(u.Vector((x1-x0)/200,(y1-y0)/200,scale.z))
                original[nav.get_path_name()] = index()[2][nav.get_path_name()]
        support_changes = policy["support"]() if infill else 0
        for bank,bank_mesh,patch in banks:
            if bank.static_mesh_component.static_mesh == bank_mesh:
                continue
            bank.modify()
            comp=bank.static_mesh_component
            comp.modify()
            comp.set_static_mesh(bank_mesh)
            assert comp.static_mesh==bank_mesh
            bank.tags=[t for t in bank.tags if not str(t).startswith("NEV_HASH_")]+[u.Name("NEV_HASH_"+patch["hash"][:12])]
            support_changes+=1
        if extension and not rows and not mikhail and not castle and not infill:
            nav.modify()
            nav.set_actor_location(
                u.Vector(-3000, 16000, 500) if isaac else u.Vector(8500, 16000, 500) if palace else u.Vector(-20000, 44000, 500), False, False
            )
            nav.set_actor_scale3d(u.Vector(990, 1160, 25) if isaac else u.Vector(825, 1160, 25) if palace else u.Vector(490, 790, 20))
            original[nav.get_path_name()] = index()[2][nav.get_path_name()]
        if legacy:
            nav.modify()
            nav.set_actor_scale3d(u.Vector(230, 300, 20))
    print("NEV_APPLY", target, len(changes), len(legacy), len(original))
    geometry_changed = bool(changes or support_changes)
    return geometry_changed or nav_changed


def go(s):
    global start, stage, started_frame
    print("CITY_STEP_SECONDS",stage,round(time.monotonic()-start,2))
    stage = s
    started_frame = u.SystemLibrary.get_frame_count()
    start = time.monotonic()


def cmd(c):
    u.SystemLibrary.execute_console_command(editor.get_editor_world(), c)


def finish():
    u.unregister_slate_post_tick_callback(handle)
    cmd("QUIT_EDITOR")


def load_generated_world():
    # A partial editor view would make the generator duplicate unloaded actors.
    wp = u.WorldPartitionBlueprintLibrary
    descriptors = wp.get_actor_descs()
    assert descriptors, "World Partition actor index unavailable"
    wp.load_actors([a.guid for a in descriptors])


def advance(dt):
    try:
        t = time.monotonic() - start
        if stage == "init" and t > 5:
            assert not save.get_dirty_map_packages() and not save.get_dirty_content_packages()
            if addition and os.getenv("NEV_BATCH_IMPORT")=="1":
                folder=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))/"Scripts/Petrograd/Nevsky"
                runpy.run_path(str(folder/"import_assets.py"))
                from continuous_install import combine
                combine(addition)
            if editor.get_editor_world().get_path_name().split(".")[0] != target:
                assert levels.load_level(target)
            load_generated_world()
            go("apply")
        elif stage == "apply" and t > 4:
            if apply() or os.getenv("NEV_REBUILD"):
                go("build")
            else:
                go("verify")
        elif stage == "build" and t > 4:
            # A fresh partition can hold AsyncLoadLock until the last mesh finishes.
            # BuildPaths returns immediately in that case, even with a clean MapCheck.
            world = editor.get_editor_world()
            if infill and u.NavigationSystemV1.is_navigation_being_built_or_locked(world):
                if t > (7200 if addition in ("V","W","S","X") else 3600 if addition in ("L","T","P","V","W","S","X") else 1800):
                    raise TimeoutError("Navigation still busy or locked after the batch timeout")
                return
            if addition == "S" and geometry_changed:
                from southwest_checks import verify_support
                verify_support(world,index()[0])
            if addition == "X" and geometry_changed:
                from industrial_checks import verify_support
                verify_support(world, index()[0])
            print("NEV_BUILD_PATHS", round(t, 2))
            cmd("BuildPaths")
            go("save")
        elif stage == "save" and t > 23:
            if addition == "S":
                from southwest_checks import verify_paths
                verify_paths(editor.get_editor_world())
            if addition == "X":
                from industrial_checks import verify_paths
                verify_paths(editor.get_editor_world())
            assert save.save_dirty_packages(True, True) and levels.save_current_level()
            go("reload")
        elif stage == "reload" and t > 5:
            assert levels.load_level(target)
            load_generated_world()
            go("verify")
        elif stage == "verify" and t > 4:
            rows, legacy, others = index()
            assert (
                not legacy
                and {k: component(a).static_mesh.get_path_name() for k, a in rows.items()} == expected
            )
            if extension:
                for k, info in json.loads((root / "imported.json").read_text()).items():
                    if "instances" in info and lock not in map(str, rows[k].tags):
                        count = component(rows[k]).get_instance_count()
                        print("EAST_INSTANCES", k, count)
                        assert len(info["instances"]) == count
            diff = [x for x, v in original.items() if others.get(x) != v]
            assert not diff, diff
            if os.environ["NEV_TARGET"] == "sandbox":
                assert not apply(), "Second run proposed duplicate or changed actors"
            if infill:
                policy = runpy.run_path(str(Path(u.Paths.project_dir()) / "Scripts/Streaming/infill_policy.py"))
                policy["preflight"]()
                assert not policy["support"](True)
                assert not apply(), "Second pass must not change accepted actors or add duplicates"
                if addition == "X":
                    # Check the serialized Recast tiles too, including a resumed save.
                    from industrial_checks import verify_paths
                    verify_paths(editor.get_editor_world())
            if (castle or infill) and os.environ["NEV_TARGET"]=="main" and not os.getenv("NEV_ONLY"):
                runpy.run_path(str(Path(u.Paths.project_dir()) / "Scripts/Petrograd/Nevsky/castle_import_atlas.py"))
            if addition:
                receipt = root / "installed.tmp"
                receipt.write_text(json.dumps(sorted(rows)))
                receipt.replace(root / "installed.json")
            print("NEV_VERIFIED", target, len(rows), len(others))
            finish()
    except Exception:
        u.log_error(traceback.format_exc())
        finish()


busy = False


def tick(dt):
    global busy
    # Slate slow tasks can tick recursively while WP releases dirty actors.
    # Wall time alone may expire inside that same engine frame.
    if busy or (stage == "reload" and u.SystemLibrary.get_frame_count() - started_frame < 5):
        return
    busy = True
    try:
        advance(dt)
    finally:
        busy = False


handle = u.register_slate_post_tick_callback(tick)
