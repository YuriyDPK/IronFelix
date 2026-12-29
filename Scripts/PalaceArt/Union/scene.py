"""Read and place actor components at authored world transforms. No demo lighting or starts."""

import json, os, sys, traceback, math
from pathlib import Path
import unreal as u

root = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
here = root / "Scripts/PalaceArt/Union"
sys.path.insert(0, str(here))
trio = os.environ.get("UNION_SCOPE") == "Trio"
cache = root / "Saved" / ("Trio" if trio else "CityUnion")
mode = os.environ["UNION_MODE"]
out = cache / os.environ["UNION_TAG"]
docs = root / "Docs/Historical"
main = "/Game/Maps/Petrograd/Main/Petrograd_Blockout"
editor = u.get_editor_subsystem(u.UnrealEditorSubsystem)
ed = u.get_editor_subsystem(u.EditorActorSubsystem)
lv = u.get_editor_subsystem(u.LevelEditorSubsystem)
wp = u.WorldPartitionBlueprintLibrary
save = u.EditorLoadingAndSavingUtils
lib = u.EditorAssetLibrary
V = u.Vector


def read(p):
    return json.loads(p.read_text())


def dump(p, d):
    p.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n")


def clean():
    dirty = save.get_dirty_content_packages() + save.get_dirty_map_packages()
    assert not dirty, [p.get_path_name() for p in dirty][:6]


def v(x):
    return [x.x, x.y, x.z]


def pack(t):
    r = t.rotation
    return v(t.translation) + [r.x, r.y, r.z, r.w] + v(t.scale3d)


def snap(a, extra=True):
    name = a.get_actor_label()
    components = [
        c for c in a.get_components_by_class(u.StaticMeshComponent) if c.static_mesh
    ]
    if not components:
        return None
    assert len(components) == 1, name
    c = components[0]
    ism = isinstance(c, u.InstancedStaticMeshComponent)
    row = dict(
        mesh=c.static_mesh.get_path_name().split(".")[0],
        actor=pack(a.get_actor_transform()),
        collision=str(c.get_collision_profile_name()),
        shadow=c.get_editor_property("cast_shadow"),
        overrides=[
            m.get_path_name().split(".")[0] if m else ""
            for m in c.get_editor_property("override_materials")
        ],
        ism=ism,
    )
    if ism and extra:
        row["instances"] = [
            pack(c.get_instance_transform(i, True))
            for i in range(c.get_instance_count())
        ]
        row["cull"] = [
            c.get_editor_property("instance_start_cull_distance"),
            c.get_editor_property("instance_end_cull_distance"),
        ]
    return row


def setup():
    global ap, pf, sg, tp, stg, inside, levels, old, layout, source_file
    layout = read(docs / "Union/Deployment.json")
    source_file = cache / layout["plan"]["snapshot"] / "sources.json"
    ap = read(docs / "AnichkovPalace/manifest.json")
    pf = read(docs / "PeterPaulFortress/Manifest.json")
    tp = read(docs / "Tauride/Exterior.json")
    inside = read(docs / "Tauride/Interiors.json")
    sg = read(docs / "SingerHouse/Manifest.json")
    stg = read(docs / "Union/STG17.json")
    levels = {
        "STG17": [stg["level"]],
        "SG17": [sg["level"]],
        "AP17": [m["level"] for m in ap["source_levels"].values()],
        "TP17": [tp["level"], inside["level"]],
        "PF17": list(pf["levels"].values()),
    }
    old = {k: (d["mesh"], d["pivot_cm"]) for k, d in pf["joints"]["previous"].items()}
    for k in ap["policy"]["replace_geometry_only"]:
        d = ap["legacy"][k]
        old["NEV_" + k] = (d["path"], d["pivot"])
    for k, d in (tp["legacy"]["replace_after_match"] | stg["replace_by_id"]).items():
        old["NEV_" + k] = (d["path"], d["location"])
    old["NEV_E28"] = (
        sg["replace_only_after_approval"]["original"]["path"].split(".")[0],
        None,
    )


def extract():
    rows = {}
    for prefix, paths in levels.items():
        for level in paths:
            clean()
            assert lv.load_level(level), level
            count = 0
            for a in ed.get_all_level_actors():
                n = a.get_actor_label()
                r = snap(a)
                if not r:
                    continue
                assert n.startswith(prefix + "_") and n not in rows, (n, level)
                if prefix == "TP17":
                    assert (tp if level == tp["level"] else inside)["actor_guids"][
                        n
                    ] == a.get_editor_property("actor_guid").export_text(), n
                    if n == "TP17_PortalCaps_01":
                        continue
                r["level"] = level
                rows[n] = r
                count += 1
            print("UNION_SOURCE", level, count)
            assert count
    clean()
    dump(out / "sources.json", rows)


def load_city():
    global world, descs, actors
    clean()
    assert lv.load_level(main)
    world = editor.get_editor_world()
    assert world.get_path_name().split(".")[0] == main
    ds = wp.get_actor_descs()
    descs = {str(d.label): d for d in ds}

    def relevant(d):
        if d.native_class and "WorldPartitionHLOD" in d.native_class.get_name():
            return False
        if str(d.label) in old or str(d.label).startswith(
            ("NEV_FExtP", "NEV_FExtB", "NEV_FExtT", *levels)
        ):
            return True
        b = d.bounds
        return any(
            b.min.x < x + w and b.max.x > x - w and b.min.y < y + h and b.max.y > y - h
            for x, y, w, h in (
                [(-23551, 51733, 13000, 13000), (27000, 93000, 29000, 25700)]
                if trio
                else [
                    (-10000, 44000, 12500, 23000),
                    (151000, 7000, 34000, 51000),
                    (133630, 344072, 18500, 24500),
                    (-44000, 135000, 13000, 12500),
                ]
            )
        )

    wp.load_actors([x.guid for x in ds if relevant(x)])
    actors = {}
    for a in ed.get_all_level_actors():
        name = a.get_actor_label()
        if name.startswith(("NEV_", "CI17_", "VI17_", "PA17_", "SP17_", *levels)):
            assert name not in actors, name
            actors[name] = a
    print("UNION_WORLD", len(actors), len(ds))
    clean()


def before():
    rows = {}
    for label, a in actors.items():
        if label not in descs:
            continue
        if label in old or label.startswith(
            (
                "NEV_FExtBGardens",
                "NEV_FExtBTrees",
                "NEV_FExtPGrove",
                "NEV_FExtTGarden",
                "NEV_FExtBBridge",
            )
        ):
            r = snap(a)
            if r:
                r["guid"] = descs[label].guid.export_text()
                r["tags"] = list(map(str, a.tags))
                rows[label] = r
    dump(out / "before.json", rows)
    dump(
        out / "descs.json",
        {
            n: [v(d.bounds.min), v(d.bounds.max)]
            for n, d in descs.items()
            if n in actors
        },
    )
    validation = {
        k: (
            "missing"
            if k not in rows
            else (
                rows[k]["mesh"] == path,
                math.dist(rows[k]["actor"][:3], loc) if loc else 0,
            )
        )
        for k, (path, loc) in old.items()
    }
    dump(out / "matches.json", validation)
    print(
        "UNION_PRIOR",
        len(old),
        [k for k, x in validation.items() if x == "missing" or not x[0] or x[1] > 1],
    )


def run():
    assert read(root / "Saved/Architecture/Integration.lock")["pid"] == os.getppid()
    if trio:
        exec((here.parent / "Trio/site.py").read_text(), globals())
        return
    setup()
    if mode == "read":
        extract()
        load_city()
        before()
        print("UNION_DONE", mode)
    else:
        assert sorted(p for layer in levels.values() for p in layer) == layout["levels"]
        assert sorted(old) == layout["replaced"]
        global source_file
        if not source_file.exists():
            extract()
            source_file = out / "sources.json"
        load_city()
        exec((here / "place.py").read_text(), globals())


try:
    run()
except Exception:
    u.log_error("UNION_ERROR " + traceback.format_exc())
    raise
