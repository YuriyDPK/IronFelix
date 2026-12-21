"""Streaming changes for the main map only. Keep the driveable surface and its exact collision together."""

from pathlib import Path
import json, os
import unreal as u

GROUND = {"Shore", "IRoad", "EEast", "EWest", "CEast", "CWest", "PQuay", "FVolynGround"}
DECKS = {"Bridge", "I04", "I12", "C12", "C13", "C14"} | {f"D{i}" for i in range(15, 21)}
PINNED = {"PAdmiralty", "PWinter", "EKazan", "EColonnade", "I01", "C01", "C02"}
SAVED = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir()))
LIB = u.EditorAssetLibrary


def keys():
    rows = {}
    car = []
    for actor in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors():
        if isinstance(actor, u.DriveableCar):
            car.append(actor)
        for tag in map(str, actor.tags):
            if tag.startswith("NEV_ID_"):
                key = tag[7:]
                assert key not in rows, key
                rows[key] = actor
    assert len(car) == 1 and not car[0].get_editor_property("is_spatially_loaded"), "Check car pin"
    return rows


def preflight():
    assert LIB.does_asset_exist("/Game/Maps/Petrograd/Tests/Petrograd_BeforeInfill")
    rows = keys()
    old = json.loads((SAVED / "Completion/audit.json").read_text())
    north = json.loads((SAVED / "Castle/Build/imported.json").read_text())
    subset = {k: v for k, v in old.items() if v["parts"] and v["parts"][0]["name"].startswith("SM_Nev_")}
    assert len(subset) == 231 and len(north) == 286
    accepted = set(subset) | set(north)
    stage = os.getenv("NEV_ADDITION")
    base = SAVED / "Infill/Build"
    if stage:
        assert stage in ("A", "BC", "Z", "L", "T", "P", "V", "W", "S", "X")
        base = SAVED / "Continuous" / stage / "Full"
    new = json.loads((base / "imported.json").read_text())
    assert not accepted.intersection(new)
    actual = set(rows)
    assert accepted <= actual <= (accepted | set(new)), "Unknown key or accepted actor missing"
    if stage:
        # Apply the same guard on the second pass. A missing base layer must
        # never be mistaken for an empty world that is safe to repopulate.
        previous = set(json.loads((base / "previous.json").read_text()))
        assert len(previous) >= 554 and previous < new.keys()
        receipt = base / "installed.json"
        installed = set(json.loads(receipt.read_text())) if receipt.exists() else previous
        assert previous <= installed <= new.keys(), "Refusing to remove installed actors"
        assert actual in (accepted | installed, accepted | set(new)), "Partial generation"
        island = json.loads((base / "island.json").read_text()) if stage in ("V","W","S","X") else None
        joints = json.loads((base / "southwest.json").read_text()) if (base / "southwest.json").is_file() else {}
        for k in previous:
            a = rows[k]
            if k in joints or (island and k == "FPadExtPN2_4"):
                assert "Nevsky_Manual" not in map(str, a.tags)
                assert (a.get_actor_location() - u.Vector(*new[k]["location"])).length() < 0.5
            if "Nevsky_Manual" in map(str, a.tags):
                continue
            comp = (a.static_mesh_component if isinstance(a, u.StaticMeshActor)
                    else a.get_component_by_class(u.InstancedStaticMeshComponent))
            if "instances" in new[k]:
                assert comp.get_instance_count() == len(new[k]["instances"]), k
            paths = {new[k]["path"]}
            if k in joints:
                paths.add(joints[k]["path"])
            if island and k == "FPadExtPN2_4":
                paths.add(island["prior_pad"]["path"])
            assert comp.static_mesh.get_path_name().split(".")[0] in paths, k
    elif actual not in (accepted, accepted | set(new)):
        if any(k.startswith("FBlock") for k in new):
            previous = {k for k in new if not k.startswith(("FBlock", "FPadr", "FStreetMore"))}
            assert len(previous) == 126, "Unexpected layout before quarter extension"
            for k in previous:
                a = rows[k]
                if "Nevsky_Manual" not in map(str, a.tags):
                    assert a.static_mesh_component.static_mesh.get_path_name().split(".")[0] == new[k]["path"], k
        else:
            previous = set(json.loads((SAVED / "Infill/First/imported.json").read_text()))
        assert actual == accepted | previous, "Incomplete previous delivery"
    for k in accepted:
        a = rows[k]
        comp = (
            a.static_mesh_component
            if isinstance(a, u.StaticMeshActor)
            else a.get_component_by_class(u.InstancedStaticMeshComponent)
        )
        if k in north:
            info = north[k]
            paths={info["path"]}
            if stage in ("BC", "Z", "L", "T", "P", "V", "W", "S", "X") and k=="DGround13_0":
                assert "Nevsky_Manual" not in map(str,a.tags)
                paths.add(json.loads((base/"shore.json").read_text())["path"])
            if stage in ("P", "V", "W", "S", "X") and k in ("DGround7_7", "DGround7_8"):
                assert "Nevsky_Manual" not in map(str,a.tags)
                paths.add(json.loads((base/"trinity.json").read_text())[k]["path"])
            assert comp.static_mesh.get_path_name().split(".")[0] in paths,k
            loc = info["location"]
            count = len(info.get("instances", [None]))
        else:
            info = subset[k]
            if stage in ("V","W","S","X") and k == "PQuay":
                assert "Nevsky_Manual" not in map(str, a.tags)
                assert comp.static_mesh.get_path_name().split(".")[0] in {
                    info["parts"][0]["path"].split(".")[0], island[k]["path"]
                }
            else:
                assert comp.static_mesh.get_path_name() == info["parts"][0]["path"], k
            loc = info["pivot"]
            count = info["parts"][0]["instances"]
        assert (a.get_actor_location() - u.Vector(*loc)).length() < 0.5, k
        if isinstance(comp, u.InstancedStaticMeshComponent):
            assert comp.get_instance_count() == count, k
        if k in PINNED:
            assert not a.get_editor_property("is_spatially_loaded"), k
    print("INFILL_PREFLIGHT", len(accepted), len(rows))
    return rows


def proxy_layers(verify):
    changed = 0
    for suffix in ("Blocks", "Monuments"):
        layer = LIB.load_asset("/Game/Environment/Streaming/HLOD_" + suffix)
        assert layer and LIB.get_metadata_tag(layer, "IronCity") == "1"
        settings = layer.get_editor_property("hlod_builder_settings")
        merge = settings.get_editor_property("mesh_merge_settings")
        assert not merge.get_editor_property("merge_materials")
        nanite = merge.get_editor_property("nanite_settings")
        if not nanite.enabled:
            assert not verify
            layer.modify()
            settings.modify()
            nanite.enabled = True
            nanite.keep_percent_triangles = 1.0
            nanite.trim_relative_error = 0.0
            nanite.fallback_percent_triangles = 1.0
            nanite.fallback_relative_error = 0.0
            nanite.position_precision = 4
            merge.set_editor_property("nanite_settings", nanite)
            settings.set_editor_property("mesh_merge_settings", merge)
            changed += 1
        check = settings.get_editor_property("mesh_merge_settings").get_editor_property("nanite_settings")
        assert check.enabled and check.keep_percent_triangles == 1 and check.fallback_relative_error == 0
        print("INFILL_PROXY", suffix, check.enabled, check.position_precision)
    return changed


def support(verify=False):
    rows = keys()
    required = GROUND | DECKS | {k for k in rows if k.startswith(("DGround", "DApproach"))}
    assert len(required) == 130 and required <= set(rows)
    required.update({"FExtBBridge","FExtCBridge"} & rows.keys())
    required.update(k for k in rows if k.startswith(("FPad", "FExtPBridge", "FExtVBridge")))
    changed = 0
    for k in sorted(required):
        a = rows[k]
        assert isinstance(a, u.StaticMeshActor) and "Nevsky_Manual" not in map(str, a.tags), k
        for prop in ("is_spatially_loaded", "enable_auto_lod_generation"):
            if a.get_editor_property(prop):
                assert not verify, (k, prop)
                a.modify()
                a.set_editor_property(prop, False)
                assert not a.get_editor_property(prop), k
                changed += 1
    print("INFILL_SUPPORT", len(required), changed)
    return changed + proxy_layers(verify)
