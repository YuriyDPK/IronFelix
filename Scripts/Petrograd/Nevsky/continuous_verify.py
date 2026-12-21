"""Read-only Unreal Python commandlet for the saved continuous infill delivery."""

import json
import os
from collections import Counter
from pathlib import Path
import runpy
import unreal as u

project = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
stage = os.environ["NEV_ADDITION"]
assert stage in ("A", "BC", "Z", "L", "T", "P", "V", "W", "S", "X")
import sys

sys.path.insert(0, str(project / "Scripts/Petrograd/Nevsky"))
from continuous_install import expected_keys

work = project / "Saved/Continuous" / stage
main = "/Game/Maps/Petrograd/Main/Petrograd_Blockout"
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(main)
wp = u.WorldPartitionBlueprintLibrary
desc = wp.get_actor_descs()
assert desc
wp.load_actors([a.guid for a in desc])
policy = runpy.run_path(str(project / "Scripts/Streaming/infill_policy.py"))
rows = policy["preflight"]()
policy["support"](True)
assets = json.loads((work / "Build/imported.json").read_text())
# HLOD are editor-hidden and omitted by EditorActorSubsystem in commandlets.
proxies = {
    str(d.actor_package)
    for d in desc
    if d.native_class and "WorldPartitionHLOD" in d.native_class.get_name()
}
print(
    "CONTINUOUS_DESCRIPTORS",
    len(desc),
    len(proxies),
    Counter(d.native_class.get_name() for d in desc if d.native_class).most_common(8),
)
owners = {}
actors = u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
for a in actors:
    comp = (
        a.static_mesh_component
        if isinstance(a, u.StaticMeshActor)
        else a.get_component_by_class(u.InstancedStaticMeshComponent)
    )
    if comp:
        m = comp.static_mesh
        if m:
            owners.setdefault(m.get_path_name().split(".")[0], []).append(a.get_path_name())
assert proxies and set(assets) == expected_keys(stage)
layers = {}
for k, v in assets.items():
    a = rows[k]
    if "Nevsky_Manual" in map(str, a.tags):
        layers[k] = "manual"
        continue
    pinned = k.startswith(("DGround", "FPad", "FExtPBridge", "FExtVBridge")) or k in ("PQuay", "FExtBBridge", "FExtCBridge")
    assert a.get_editor_property("is_spatially_loaded") != pinned, k
    if v.get("shared"):
        assert a.get_path_name() in owners[v["path"]]
        assert a.get_component_by_class(u.InstancedStaticMeshComponent).get_instance_count() == len(v["instances"])
    else:
        assert owners.get(v["path"]) == [a.get_path_name()], k
    mesh = (
        a.static_mesh_component.static_mesh
        if isinstance(a, u.StaticMeshActor)
        else a.get_component_by_class(u.InstancedStaticMeshComponent).static_mesh
    )
    assert u.EditorAssetLibrary.get_metadata_tag(mesh, "NevskySource") == v["hash"], k
    assert (a.get_actor_location() - u.Vector(*v["location"])).length() < 0.5, k
    generated = a.get_editor_property("enable_auto_lod_generation")
    assert generated == (not pinned and not k.startswith("FStreet")), k
    layers[k] = a.get_editor_property("hlod_layer").get_name() if generated else "surface"
# Visibility at run time is a separate measurement. This checks saved source ownership.
report = dict(actors=len(rows), hlod=len(proxies), layers=layers)
(work / "ownership.json").write_text(json.dumps(report, indent=2))
print("CONTINUOUS_VERIFIED", len(rows), len(proxies), len(layers))
