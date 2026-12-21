"""Use the map audit or the latest installed manifests. Save verified fixes via UE."""
import json
from pathlib import Path
import math
import os
import re
import unreal as u

if not __debug__ or not u.SystemLibrary.parse_param(u.SystemLibrary.get_command_line(), "CityRepairBasis"):
    raise RuntimeError("Run explicitly with -CityRepairBasis and checks enabled")
folder = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir())) / "Validation"
incremental = u.SystemLibrary.parse_param(u.SystemLibrary.get_command_line(), "CityRecentBasis")
fallback = u.SystemLibrary.parse_param(u.SystemLibrary.get_command_line(), "CityRecentFallback")
if fallback:
    # A full WP buffer scan can find defects in simplified LODs that produced
    # no warning in the FBX importer. Only operate on current, named packages.
    log = (folder.parent / "Polish/Audit.log").read_text()
    assert "CITY_VALIDATION " in log and "CITY_BOUNDS " in log and "LogPython: Error" not in log
    full = json.loads((folder.parent / 'Continuous/X/Full/imported.json').read_text())
    paths = {v['path']+'.'+v['mesh'] for v in full.values()}
    targets = list(dict.fromkeys(re.findall(r"CITY_BAD_BASIS (/Game/Environment/Nevsky/Meshes/[a-z0-9]+/SM_Nev_\w+\.SM_Nev_\w+) ", log)))
    assert len(targets) == int(re.search(r"CITY_BASIS .*?affected=(\d+)", log)[1])
    assert set(targets) <= paths
elif incremental:
    root = folder.parent / 'Continuous'
    full = json.loads((root / 'X/Full/imported.json').read_text())
    assert (root / 'X/Full/installed.json').is_file()
    targets = []
    for stage in ('S','X'):
        patch = json.loads((root / stage / 'Build/imported.json').read_text())
        warnings = set((root / stage / ('City'+stage+'Main_fbx_warnings.txt')).read_text().splitlines())
        for key,row in patch.items():
            if row.get('shared') or row != full.get(key):
                continue
            assert row['hash'][:12] in row['path']
            if row['mesh'] in warnings:
                targets.append(row['path']+'.'+row['mesh'])
                warnings.remove(row['mesh'])
    assert targets and len(set(targets)) == len(targets)
else:
    log = (folder / "Audit.log").read_text()
    assert "CITY_VALIDATION " in log and "CITY_NAV_SAVED" in log
    targets = list(dict.fromkeys(re.findall(r"CITY_BAD_BASIS (/Game/Environment/Nevsky/Meshes/[a-z0-9]+/SM_Nev_\w+\.SM_Nev_\w+) ", log)))
    assert len(targets) == int(re.search(r"CITY_BASIS .*?affected=(\d+)", log)[1])
targets.sort(key=lambda name: ("FExtW" not in name, name))
selected = os.environ.get("CITY_PROBE")
if selected:
    targets = [p for p in targets if p.split(".")[-1] in selected.split(",")]
    assert len(targets) == len(selected.split(","))
editor = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
lib = u.EditorAssetLibrary
receipt = folder / "Clean.txt"
done = []


def signature(mesh):
    source = lib.get_metadata_tag(mesh, "NevskySource")
    assert source and source[:12] in mesh.get_path_name(), mesh.get_path_name()
    box = mesh.get_bounding_box()
    return (source, editor.get_convex_collision_count(mesh),
            [str(slot.material_slot_name) for slot in mesh.get_editor_property("static_materials")],
            editor.get_nanite_settings(mesh).enabled, editor.get_lod_build_settings(mesh, 0).distance_field_resolution_scale,
            [(q.x, q.y, q.z) for q in (box.min, box.max)])


for i in range(0, len(targets), 10):
    paths = targets[i:i+10]
    group = {p: lib.load_asset(p) for p in paths}
    before = {p: signature(m) for p, m in group.items()}
    receipt.write_text("")
    u.SystemLibrary.execute_console_command(None, "IronFelix.RepairCityMeshes " + " ".join(paths))
    valid = receipt.read_text().splitlines()
    assert set(valid) <= group.keys()
    for path in valid:
        a, b = before[path], signature(group[path])
        assert a[:-1] == b[:-1], (path, a, b)
        # Bounds include the previous simplified fallback. C++ also compares every
        # source position and triangle count across the build before releasing a path.
        delta = max(math.dist(x, y) for x, y in zip(a[-1], b[-1]))
        if delta >= 1:
            print("BASIS_FALLBACK_BOUNDS_CM", path, round(delta, 3))
    if valid and not selected:
        assert lib.save_loaded_assets([group[p] for p in valid], False)
    done.extend(valid)
    print("BASIS_BATCH", i, len(valid), len(paths), len(done), len(targets))
    if not valid and selected:
        break
    if i % 60 == 50:
        u.SystemLibrary.collect_garbage()
print("BASIS_DONE", len(done), len(targets), bool(selected))
