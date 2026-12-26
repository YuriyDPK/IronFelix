"""UE Editor readback of the complete ensemble, from saved WP actors only."""

import json
import runpy
import sys
from pathlib import Path

import place
import unreal as u

project, out = globals()["project"], globals()["out"]
src = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(src / "NewHermitage"))
from handoff import groups, stamp

isaac = runpy.run_path(str(src / "IsaacCathedral/assemble.py"))
matches = isaac["matches"]
assets = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
mount = project / "Saved"


def read(relative):
    return json.loads((mount / relative).read_text())


ic = read("IsaacCathedral/layout.json")
nh = read("NewHermitage/layout.json")
state = read("NewHermitage/Integration/state.json")
assert state.pop("checksum") == stamp(state) and state["active"]
expected = groups(nh)
assert expected.keys() == state["groups"].keys()
batches = {
    k: (nh["models"][v["key"]], v["points"], state["groups"][k]["spatial"])
    for k, v in expected.items()
}
for key, spec in ic["models"].items():
    if key != "Shell":
        batches["IC17_I01_" + key] = (spec, spec["places"], False)

carriers = {
    "NEV_PNew": nh["models"]["Shell"],
    "NEV_I01": ic["models"]["Shell"],
}
for directory, mapping in (
    ("WinterPalace/Exterior", {"PWinter": "Shell"}),
    ("GeneralStaff", {"PStaffEast": "ShellEast", "PStaffWest": "ShellWest",
                      "PStaffReturn": "ShellReturn", "PArch": "ShellArch"}),
    ("Admiralty", {"PAdmiralty": "Shell"}),
):
    models = read(directory + "/layout.json")["models"]
    carriers.update({"NEV_" + label: models[key] for label, key in mapping.items()})

# Only request the packages involved. No global load or unpinning the skyline.
assert place.lv.load_level(place.main)
assert place.editor.get_editor_world().get_path_name().startswith(place.main + ".")
all_desc = place.wp.get_actor_descs()
wanted = set(carriers) | set(batches) | set(state["shared"]) | {"NEV_PSmall"}
descs = [d for d in all_desc if str(d.label) in wanted
         or str(d.label).startswith(("IC17_", "NH17_"))]
by_name = {str(d.label): d for d in descs}
assert set(by_name) == wanted and len(descs) == len(wanted), set(by_name) ^ wanted
place.wp.load_actors([d.guid for d in descs])
rows = {a.get_actor_label(): a for a in place.ed.get_all_level_actors()
        if a.get_actor_label() in wanted}
assert rows.keys() == wanted, wanted - rows.keys()

result = dict(carriers={}, groups={}, shared={}, descriptors=len(all_desc))
for name, suffix in (("NEV_I01", "NQFHI1V5BOBMM10ULVC12P"),
                     ("NEV_PNew", "YWR7ZSJ3ED7B34BVUTGG22"),
                     ("NEV_PSmall", "J46L4CVZ3NNON9R81EC0IA")):
    assert str(by_name[name].actor_package).endswith("/" + suffix), name
result["small"] = rows["NEV_PSmall"].static_mesh_component.static_mesh.get_path_name()
assert by_name["NEV_PNew"].guid.export_text() == state["guid"]
assert rows["NEV_PNew"].static_mesh_component.static_mesh.get_path_name() == state["shell"]


def inspect(c, spec):
    m = c.static_mesh
    assert m and m.get_name() == spec["name"], spec["name"]
    assert c.get_materials() and all(c.get_materials()), m.get_name()
    count = assets.get_convex_collision_count(m)
    assert count == spec["collision"], (m.get_name(), count)
    return dict(mesh=m.get_path_name(), ucx=count, lods=m.get_num_lods(),
                nanite=assets.get_nanite_settings(m).enabled)


for label, spec in carriers.items():
    a = rows[label]
    c = a.static_mesh_component
    info = inspect(c, spec)
    pose = spec["places"][0]
    if label == "NEV_PWinter" and len(pose) == 5:
        # WP17 has one uniform scale field, later manifests have XYZ.
        pose = pose[:4] + [pose[4]] * 3
    assert len(pose) == 7 and matches(a.get_actor_transform(), pose), label
    assert c.get_collision_enabled() != u.CollisionEnabled.NO_COLLISION, label
    info.update(guid=by_name[label].guid.export_text(),
                spatial=a.get_editor_property("is_spatially_loaded"),
                profile=str(c.get_collision_profile_name()))
    result["carriers"][label] = info
assert result["carriers"]["NEV_PNew"]["spatial"]
assert result["carriers"]["NEV_PNew"]["nanite"]
assert not result["carriers"]["NEV_I01"]["spatial"]


def instances(label):
    parts = rows[label].get_components_by_class(u.InstancedStaticMeshComponent)
    assert len(parts) == 1, label
    return parts[0]


for label, (spec, points, spatial) in batches.items():
    c = instances(label)
    info = inspect(c, spec)
    active = c.get_collision_enabled() != u.CollisionEnabled.NO_COLLISION
    assert active == bool(spec["collision"]), label
    if active:
        assert str(c.get_collision_profile_name()) == "BlockAll", label
    assert c.get_instance_count() == len(points), label
    assert all(matches(c.get_instance_transform(i, True), p)
               for i, p in enumerate(points)), label
    assert rows[label].get_editor_property("is_spatially_loaded") == spatial, label
    result["groups"][label] = dict(info, count=len(points), spatial=spatial)

pilot = place.make_batches()
for name, cut in state["shared"].items():
    c = instances(name)
    full = pilot[name][3]
    assert by_name[name].guid.export_text() == cut["guid"], name
    assert stamp(full) == cut["baseline"] and c.static_mesh == pilot[name][1], name
    removed = set(cut["indices"])
    # Older Winter Palace cuts can occupy these same cells. Check the surviving
    # sequence, not a naive subtraction from the complete pilot.
    cursor = 0
    for i in range(c.get_instance_count()):
        tm = c.get_instance_transform(i, True)
        while cursor < len(full) and not matches(tm, full[cursor]):
            cursor += 1
        assert cursor < len(full) and cursor not in removed, (name, i, cursor)
        cursor += 1
    result["shared"][name] = len(removed)
assert sum(result["shared"].values()) == 566
assert not place.save.get_dirty_map_packages() and not place.save.get_dirty_content_packages()
(out / "audit.json").write_text(json.dumps(result, indent=2))
print("ENSEMBLE_READBACK", len(carriers), len(batches), len(state["shared"]))
