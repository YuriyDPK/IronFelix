"""UE hook in Union/place.py. Keep legacy city IDs while disabling their old mesh layers."""


def policy(key, row):
    fixed = key.startswith(
        (
            "MP17_GardenSnow_",
            "MP17_GardenBridge_",
            "MP17_Parterre_",
            "KC17_ShellArcade_",
            "SB17_Porch_",
        )
    )
    far = not fixed and (
        not row["ism"]
        or row["collision"] == "BlockAll"
        or key.startswith(
            (
                "SB17_SideDrum_",
                "SB17_Crown_",
                "SB17_Lantern_",
                "SB17_UpperLight_",
                "SB17_LowerLight_",
                "KC17_DrumOrder_",
                "KC17_Tympanum_",
            )
        )
    )
    return fixed, far


def trio_wp(a, key, row):
    fixed, far = policy(key, row)
    a.set_editor_property("is_spatially_loaded", not fixed)
    a.set_editor_property("enable_auto_lod_generation", far)
    if far:
        a.set_editor_property(
            "hlod_layer", load("/Game/Environment/Streaming/HLOD_Instances")
        )


plan = layout["plan"]
marker = "Trio1917"
aliases = {}
prior = layout["legacy"]
assert not lv.is_in_play_in_editor()
clean()
installed = {n for n in actors if n.startswith(tuple(p + "_" for p in levels))}
assert installed == set(src_rows) or (not installed and mode != "verify"), sorted(
    installed ^ set(src_rows)
)[:10]
for name, r in (prior | layout["retained"]).items():
    assert descs[name].guid.export_text() == r["guid"], name
    a = actors[name]
    row = snap(a)
    assert row["mesh"] == r["mesh"], name
    if name not in prior:
        continue
    assert same(row["actor"], r["actor"]), name
    if "count" in r:
        assert len(row["instances"]) == r["count"]
    assert "NEV_ID_" + name[4:] in map(str, a.tags), name
    if not installed:
        assert "Nevsky_Manual" not in map(str, a.tags) and marker not in map(
            str, a.tags
        ), name
        assert r["collision"] == row["collision"], name
cluster["bind"](src_rows, variants, actors, installed, mode, component, marker)
if not installed:
    bp = lib.load_blueprint_class("/Game/Environment/Nevsky/BP_NevskyInstances")
    assert bp
    retire_previous()
    for key, row in src_rows.items():
        write_one(key, row)
for name in old:
    a = actors[name]
    assert marker in map(str, a.tags) and a.get_editor_property(
        "is_editor_only_actor"
    ), name
    assert not a.get_actor_enable_collision() and not component(a).is_visible(), name
    assert not a.get_editor_property("enable_auto_lod_generation"), name
validate_rows()
resident = 0
eligible = 0
for name, row in src_rows.items():
    a = actors[name]
    fixed, far = policy(name, row)
    assert a.get_editor_property("is_spatially_loaded") == (not fixed), name
    assert a.get_editor_property("enable_auto_lod_generation") == far, name
    if far:
        assert a.get_editor_property("hlod_layer") == load(
            "/Game/Environment/Streaming/HLOD_Instances"
        ), name
    resident += int(fixed)
    eligible += int(far)
print("UNION_PARTITION", len(src_rows), resident, eligible)
# The very first DDC build can finish after the editor has started ticking.
u.SystemLibrary.execute_console_command(world, "Editor.AsyncAssetCompilationFinishAll")
run_probes()
