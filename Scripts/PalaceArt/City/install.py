"""Main-only transaction, no blanket replacement of map contents. Run with run.py."""

import sys, os, math, json, re, runpy, time
from pathlib import Path
from collections import defaultdict, Counter
import unreal as u

src = Path(__file__).resolve().parent
root = src.parents[2]
assert (
    Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == root
    and (root / ".git").is_dir()
)
tag = os.environ["CITY_TAG"]
mode = os.environ["CITY_MODE"]
apply = mode == "install"
out = root / "Saved/FullCity" / tag
lock = root / "Saved/Architecture/Integration.lock"
owner = json.loads(lock.read_text())
assert (
    owner["pid"] == os.getppid()
    and owner["token"] == os.environ["VI17_TOKEN"]
    and __debug__
)
sys.path[:0] = [str(src), str(src.parent), str(root / "Scripts/Petrograd/Nevsky")]
import paving
from materials import asset, lib

ed = u.get_editor_subsystem(u.EditorActorSubsystem)
lv = u.get_editor_subsystem(u.LevelEditorSubsystem)
editor = u.get_editor_subsystem(u.UnrealEditorSubsystem)
save = u.EditorLoadingAndSavingUtils
wp = u.WorldPartitionBlueprintLibrary
bp = lib.load_blueprint_class("/Game/Environment/Nevsky/BP_NevskyInstances")
assert bp and not lv.is_in_play_in_editor()


def clean():
    for packages in (save.get_dirty_content_packages(), save.get_dirty_map_packages()):
        assert not packages, [str(p) for p in packages[:6]]


def read(path):
    return json.loads((root / path).read_text())


def dump(name, d):
    (out / (name + ".json")).write_text(json.dumps(d, ensure_ascii=False, indent=1))


def mesh(path):
    obj = asset(path)
    assert obj and obj.get_path_name().split(".")[0] == path, path
    return obj


def name(a):
    return a.get_actor_label()


def comp(a):
    return a.get_component_by_class(u.StaticMeshComponent)


def reload():
    return {
        name(a): a
        for a in ed.get_all_level_actors()
        if name(a).startswith(
            ("NEV_", "SP17_", "CI17_", "PE17_", "SD17_", "PB17_", "VI17_", "PA17_")
        )
    }


def start():
    global world, rows, descs
    clean()
    if apply or mode == "surfaces":
        paving.load()
        clean()
    if mode == "surfaces":
        return
    path = "/Game/Maps/Petrograd/Main/Petrograd_Blockout"
    assert lv.load_level(path)
    world = editor.get_editor_world()
    assert world.get_path_name().split(".")[0] == path
    ds = wp.get_actor_descs()
    descs = {str(x.label): x for x in ds}
    print("CITY_WP", len(ds))

    # Load all managed cells for physical seams, including supporting cells outside the camera.
    def relevant(x):
        if x.native_class and "WorldPartitionHLOD" in x.native_class.get_name():
            return False
        if str(x.label).startswith(
            (
                "NEV_P",
                "NEV_I",
                "PA17_",
                "VI17_",
                "PB17_",
                "PE17_",
                "SD17_",
                "CI17_",
                "SP17_",
            )
        ):
            return True
        b = x.bounds
        return (
            b.min.x < 116000
            and b.max.x > -47000
            and b.min.y < 102000
            and b.max.y > -110000
        )

    wp.load_actors([x.guid for x in ds if relevant(x)])
    rows = reload()
    clean()
    print("CITY_LOADED", len(rows))


def make(label, p, group=False):
    assert label not in rows and apply, label
    a = ed.spawn_actor_from_class(
        bp if group else u.StaticMeshActor,
        u.Vector(*p[:3]),
        u.Rotator(yaw=0 if group else p[3]),
        False,
    )
    assert a, label
    a.set_actor_label(label)
    a.set_folder_path("Petrograd/" + label.split("_")[0])
    a.tags = ["City1917", label]
    a.root_component.set_mobility(u.ComponentMobility.STATIC)
    a.set_editor_property("enable_auto_lod_generation", False)
    rows[label] = a
    return a


def props(a, spatial=False, distant=False):
    a.set_editor_property("is_spatially_loaded", spatial)
    a.set_editor_property("enable_auto_lod_generation", distant and spatial)
    if spatial and distant:
        a.set_editor_property(
            "hlod_layer", mesh("/Game/Environment/Streaming/HLOD_Instances")
        )


def group(
    label, path, poses, solid=False, limit=44000, spatial=True, mat=None, distant=False
):
    obj = mesh(path)
    if label not in rows:
        a = make(label, poses[0], True)
        props(a, spatial, distant)
        c = comp(a)
        c.set_mobility(u.ComponentMobility.STATIC)
        assert c.set_static_mesh(obj)
        if mat:
            c.set_material(0, mesh(mat))
        c.set_collision_profile_name("BlockAll" if solid else "NoCollision")
        if limit:
            c.set_cull_distances(max(0, limit - 3000), limit)
        ts = []
        for x, y, z, yaw, sx, sy, sz in poses:
            t = u.Transform()
            t.translation = u.Vector(x, y, z)
            t.rotation = u.Rotator(yaw=yaw).quaternion()
            t.scale3d = u.Vector(sx, sy, sz)
            ts.append(t)
        c.add_instances(ts, False, True, True)
    c = comp(rows[label])
    assert c.static_mesh == obj and c.get_instance_count() == len(poses), label
    assert all(
        (c.get_instance_transform(i, True).translation - u.Vector(*p[:3])).length()
        < 0.36
        for i, p in enumerate(poses)
    ), label
    counts[label.split("_")[0]] += len(poses)


def static(label, path, p, solid=True, spatial=False):
    obj = mesh(path)
    if label not in rows:
        a = make(label, p)
        props(a, spatial)
        c = comp(a)
        c.set_mobility(u.ComponentMobility.STATIC)
        assert c.set_static_mesh(obj)
        c.set_collision_profile_name("BlockAll" if solid else "NoCollision")
        if label.startswith("CI17_") and solid:
            a.tags = list(a.tags) + ["NEV_ID_FPad" + label]
            c.set_cast_shadow(False)
    a = rows[label]
    if apply and label.startswith("CI17_") and comp(a).static_mesh != obj:
        assert "City1917" in map(str, a.tags)
        a.modify()
        comp(a).modify()
        assert comp(a).set_static_mesh(obj)
    assert (
        comp(a).static_mesh == obj
        and (a.get_actor_location() - u.Vector(*p[:3])).length() < 0.3
    ), label


def replace(label, path, p, old, tag):
    a = rows[label]
    c = a.static_mesh_component
    obj = mesh(path)
    before = c.static_mesh.get_path_name().split(".")[0]
    assert "NEV_ID_" + label[4:] in map(str, a.tags), label
    origin = descs[label].guid.export_text()
    assert "Nevsky_Manual" not in map(str, a.tags), label
    if c.static_mesh != obj:
        assert apply and before in old, (label, before, old)
        assert tag not in map(str, a.tags), label
        if tag == "SD17":
            assert (a.get_actor_location() - u.Vector(*p[:3])).length() < 0.35, label
        a.modify()
        c.modify()
        if c.get_editor_property("override_materials"):
            c.set_editor_property("override_materials", [])
        assert c.set_static_mesh(obj)
        if tag == "PE17":
            a.set_actor_location_and_rotation(
                u.Vector(*p[:3]), u.Rotator(yaw=p[3]), False, True
            )
        c.set_collision_profile_name("BlockAll")
        a.tags = list(a.tags) + [tag]
    assert (
        tag in map(str, a.tags)
        and (a.get_actor_location() - u.Vector(*p[:3])).length() < 0.35
    ), label
    assert abs((a.get_actor_rotation().yaw - p[3] + 180) % 360 - 180) < 0.01, label
    assert (a.get_actor_scale3d() - u.Vector(1, 1, 1)).length() < 0.001, label
    carriers[label] = dict(guid=origin, path=path, source=before)


def senate():
    for k, v in sd["models"].items():
        pts = v["poses_cm_yaw_scale"]
        if k.startswith("Shell"):
            key = k[5:]
            assert len(pts) == 1
            if key in sd["new_lots"]:
                static("SD17_" + k[5:] + "_Body", v["path"], pts[0], True, False)
            else:
                replace(
                    "NEV_" + key,
                    v["path"],
                    pts[0],
                    [sd["replace_by_id"][key]["path"]],
                    "SD17",
                )
        else:
            bins = defaultdict(list)
            for p in pts:
                bins[(int(p[0] // 12800), int(p[1] // 12800))].append(p)
            for (x, y), ps in bins.items():
                far = k in (
                    "Horseman",
                    "JusticePiety",
                    "Corinthian",
                    "Tuscan",
                    "Fame0",
                    "Fame2",
                    "Genius0",
                    "Genius2",
                )
                group(
                    f"SD17_{k}_{x}_{y}",
                    v["path"],
                    ps,
                    bool(v["ucx"]),
                    0 if far else 67000,
                    not far,
                )
    print("CITY_SD", counts["SD17"])


def quay():
    po = read("Docs/Historical/FullCity/PE17poses.json")
    for k, r in pe["addresses"].items():
        if r["mode"] != "candidate":
            continue
        label = r["legacy_label"]
        p = r["pivot_cm"] + [r["yaw"]]
        if label:
            replace(label, r["asset"], p, r["legacy_candidates"], "PE17")
        else:
            static("PE17_" + k + "_Body", r["asset"], p)
        a = math.radians(p[3])
        c, s = math.cos(a), math.sin(a)
        for part, instances in po[k].items():
            assert len(instances) == r["instances"][part]
            pts = [
                [
                    p[0] + 100 * (x * c - y * s),
                    p[1] + 100 * (x * s + y * c),
                    p[2] + 100 * z,
                    p[3] + yaw,
                    sx,
                    sy,
                    sz,
                ]
                for x, y, z, yaw, sx, sy, sz in instances
            ]
            far = part in ("Fan", "Sash")
            group(
                "PE17_" + k + "_" + part,
                pe["models"][part]["path"],
                pts,
                False,
                52000 if far else 19000,
                True,
                None,
                far,
            )
    print("CITY_PE", counts["PE17"])


query = (u.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], u.DrawDebugTrace.NONE, False)


def trace(p, q, r=0, h=90):
    v = u.Vector(*p)
    w = u.Vector(*q)
    if r:
        return u.SystemLibrary.capsule_trace_single(world, v, w, r, h, *query)
    return u.SystemLibrary.line_trace_single(world, v, w, *query)


def support(x, y):
    hit = trace([x, y, 48], [x, y, -49])
    if not hit:
        return None
    match = re.search(r"ImpactPoint=\(X=[^,]+,Y=[^,]+,Z=([-+.\d]+)", hit.export_text())
    return float(match[1]) if match else None


def route(key, points, interval=110, width=65):
    failures = []
    total = 0
    distance = 0
    for a, b in zip(points, points[1:]):
        length = math.dist(a[:2], b[:2])
        distance += length
        if length < 0.1:
            continue
        dx = (b[0] - a[0]) / length
        dy = (b[1] - a[1]) / length
        n = math.ceil(length / interval)
        for i in range(n + 1):
            for j in [-width, 0, width]:
                p = [
                    a[0] + dx * length * i / n - dy * j,
                    a[1] + dy * length * i / n + dx * j,
                ]
                total += 1
                if support(*p) is None:
                    failures.append(["gap", p])
        hit = trace([*a[:2], 119], [*b[:2], 119], 39)
        if hit:
            failures.append(["blocked", a, b, hit.export_text()[:1100]])
    return dict(probes=total, metres=round(distance / 100, 2), errors=failures)


def en(p, z=0):
    return [100 * (p[1] + ax), 100 * (p[0] + ay), z]


def paths():
    # The Apron polygons reach the canal parapet. The last walkable nodes are
    # the turning points onto the two canal lanes, never a post-1917 second bridge.
    result = {
        k: route(k, [en(p) for p in streets["walkableAxes"].get(k, v["axis"])])
        for k, v in roads.items()
    }
    result["MoikaTurnW"] = route(
        "west",
        [
            en(v)
            for v in (
                roads["MoikaW"]["axis"][-3],
                roads["MoikaW"]["axis"][-2],
                roads["CanalW"]["axis"][-2],
            )
        ],
    )
    result["MoikaTurnE"] = route(
        "east",
        [
            en(v)
            for v in (
                roads["MoikaNE"]["axis"][2],
                roads["MoikaNE"]["axis"][1],
                roads["CanalE"]["axis"][-2],
            )
        ],
    )
    for k, v in sd["lots"].items():
        for i, r in enumerate(v.get("passages", [])):
            if "ue_cm" in r:
                result["SD_" + k + str(i)] = route(k, r["ue_cm"], 45, 22)
    for k, v in pe["addresses"].items():
        if v.get("passage_cm") and v["mode"] == "candidate":
            result["PE_" + k] = route(k, v["passage_cm"], 45, 28)
    dump("routes", result)
    print(
        "CITY_ROUTES",
        len(result),
        sum(v["probes"] for v in result.values()),
        [(k, len(v["errors"])) for k, v in result.items() if v["errors"]],
    )
    return result


def street_props():
    # Keep clear of the accepted park/column, held arches and existing street furniture.
    existing = []
    batches = defaultdict(list)
    for label, a in rows.items():
        if not label.startswith("PA17_") or not any(
            k in label
            for k in (
                "Lamp",
                "Candelabrum",
                "Gate",
                "Row",
                "Tree",
                "ParkElm",
                "Linden",
                "WinterIron",
                "Bench",
            )
        ):
            continue
        c = comp(a)
        if isinstance(c, u.InstancedStaticMeshComponent):
            for i in range(c.get_instance_count()):
                t = c.get_instance_transform(i, True).translation
                existing.append((t.x, t.y))
    saved = root / "Docs/Historical/FullCity/Props.json"
    if saved.exists():
        planned = read("Docs/Historical/FullCity/Props.json")
    else:
        assert apply
        planned = []
        diagnostics = Counter()

        def add(k, state, x, y, z, yaw):
            planned.append([k, state, [round(v, 4) for v in [x, y, z, yaw, 1, 1, 1]]])

        for key, r in roads.items():
            if key in [
                "Inner",
                "CanalE",
                "CanalW",
                "Sea",
                "MoikaW",
                "MoikaE",
                "MoikaNE",
                "Gallery",
                "Choir",
                "Volyn",
                "Pea",
                "Gogol",
            ]:
                continue
            line = list(map(en, r["axis"]))
            cursor = 0
            target = 1450
            counter = 0
            for a, b in zip(line, line[1:]):
                l = math.dist(a, b)
                ang = math.atan2(b[1] - a[1], b[0] - a[0])
                c, s = math.cos(ang), math.sin(ang)
                while target < cursor + l:
                    delta = target - cursor
                    target += 2130
                    counter += 1
                    sign = 1 if counter % 2 else -1
                    yaw = math.degrees(ang)
                    if delta < 240 or l - delta < 240:
                        continue

                    def site(rad):
                        return a[0] + c * delta - s * rad * sign, a[
                            1
                        ] + s * delta + c * rad * sign

                    # Flush drainage hardware is only placed on the finished roadway.
                    x, y = site(r["width"] * 50 - 73)
                    high = support(x, y)
                    if high is not None and abs(high - 6.1) < 0.34:
                        add(
                            "Grate" if counter % 4 else "Hatch",
                            "Dirty",
                            x,
                            y,
                            high + 0.24,
                            yaw,
                        )
                    if r["walk_each"] < 2.1:
                        continue
                    for pad in (94, 134, 176):
                        x, y = site(r["width"] * 50 + pad)
                        high = support(x, y)
                        diagnostics[
                            str(round(high, 1)) if high is not None else "absent"
                        ] += 1
                        if high and abs(high - 16.5) < 0.44:
                            break
                    if not high or abs(high - 16.5) > 0.44:
                        continue
                    diagnostics["walk"] += 1
                    if (
                        min(
                            (math.hypot(x - a0, y - b0) for a0, b0 in existing),
                            default=10000,
                        )
                        < 830
                    ):
                        continue
                    diagnostics["separation"] += 1
                    if trace([x, y, 180], [x, y, 380], 101, 119):
                        continue
                    diagnostics["clear"] += 1
                    # Keep intersections clear of furniture.
                    if any(
                        math.hypot(x - a0, y - b0) < 1400
                        for rn, rv in roads.items()
                        if rn != key
                        for a0, b0, _ in map(en, rv["axis"])
                    ):
                        continue
                    k = (
                        ("Backless" if counter % 3 == 0 else "Gas")
                        if key
                        in [
                            "Spit",
                            "AdmiraltyQuay",
                            "PalaceQuay",
                            "Senate",
                            "University",
                        ]
                        else ("Promenade" if counter % 5 == 0 else "Gas")
                    )
                    add(
                        k,
                        "Snow" if counter % 3 == 0 else "Worn",
                        x,
                        y,
                        high,
                        yaw + (180 if sign < 0 else 0),
                    )
                    existing.append((x, y))
                cursor += l
        print("CITY_SITE", diagnostics)
        assert any(k == "Gas" for k, state, pose in planned), diagnostics
        dump("Props", planned)
    for k, state, p in planned:
        batches[(k, state, int(p[0] // 19200), int(p[1] // 19200))].append(p)
    desired = {f"SP17_{k}_{state}_{i}_{j}" for k, state, i, j in batches}
    if apply and not saved.exists():
        for label, a in list(rows.items()):
            if not label.startswith("SP17_") or "City1917" not in map(str, a.tags):
                continue
            if label not in desired:
                retire(a)
                continue
            c = comp(a)
            a.modify()
            c.modify()
            c.clear_instances()
            for k, state, i, j in batches:
                if f"SP17_{k}_{state}_{i}_{j}" != label:
                    continue
                for x, y, z, yaw, sx, sy, sz in batches[(k, state, i, j)]:
                    t = u.Transform()
                    t.translation = u.Vector(x, y, z)
                    t.rotation = u.Rotator(yaw=yaw).quaternion()
                    t.scale3d = u.Vector(sx, sy, sz)
                    c.add_instance(t, True)
    for (k, state, i, j), pts in batches.items():
        rec = sp["assets"][k]
        group(
            f"SP17_{k}_{state}_{i}_{j}",
            rec["path"],
            pts,
            rec["profile"] == "BlockAll",
            22500,
            True,
            sp["states"][state],
        )
    print("CITY_SP", Counter(a[0] for a in planned))


def retire(a):
    # Only preview carriers that this integration created. Their old assets remain available for diagnosis.
    assert "City1917" in map(str, a.tags) and name(a).startswith(("SP17_", "CI17_"))
    if "Superseded" not in map(str, a.tags):
        assert apply
        c = comp(a)
        a.modify()
        c.modify()
        a.set_actor_hidden_in_game(True)
        a.set_actor_enable_collision(False)
        c.set_visibility(False, True)
        c.set_collision_profile_name("NoCollision")
        a.set_editor_property("is_editor_only_actor", True)
        a.tags = ["City1917", "Superseded"]
    assert not a.get_actor_enable_collision() and not comp(a).is_visible()


def run():
    global rows, study, protected
    start()
    if mode == "surfaces":
        return
    watch = [
        "NEV_" + s
        for s in (
            "PWinter",
            "PAdmiralty",
            "PStaffWest",
            "PStaffEast",
            "PStaffReturn",
            "PArch",
            "PAlexander",
            "PNew",
            "PSmall",
            "POld",
            "I01",
            "PGarden",
        )
    ]
    protected = {
        k: (descs[k].guid.export_text(), comp(rows[k]).static_mesh.get_path_name())
        for k in watch
    }
    dump("protected", protected)
    # A two-sided lookup guards against existing replacements and duplicate WB actor labels.
    mapping = {comp(a).get_path_name(): k for k, a in rows.items() if comp(a)}
    dump("components", mapping)
    if mode == "inspect":
        dump(
            "inventory",
            {
                k: [comp(a).static_mesh.get_path_name(), str(a.get_actor_transform())]
                for k, a in rows.items()
                if comp(a) and comp(a).static_mesh
            },
        )
        paths()
        return
    sys.path.insert(0, str(src.parent / "VIsland"))
    island = runpy.run_path(str(src.parent / "VIsland/integrate.py"))
    island["stage"](vi, apply)
    rows = reload()
    import scene  # noqa: F401 - load the VI17 module before the bridge changes sys.path.

    sys.path.insert(0, str(src.parent / "PalaceBridge"))
    bridge = runpy.run_path(str(src.parent / "PalaceBridge/integrate.py"))
    data, owners, installed = bridge["preflight"]()
    if not installed:
        assert apply
        bridge["build_bridge"](data)
        bridge["verify"](data)
        bridge["hide_legacy"](owners)
        assert bridge["preflight"]()[2]
    rows = reload()
    import study

    print("CITY_BRIDGE", len(bridge["rows_by_name"]()))
    senate()
    quay()
    for label, a in rows.items():
        if label.startswith("CI17_") and "SM_" + label not in paving.models:
            retire(a)
    for k, r in paving.models.items():
        static("CI17_" + k[8:], r["path"], r["position"] + [0], r["collision"], False)
    print("CITY_GROUND", len(paving.models))
    wait_physics()


def verify_spit(result):
    # VI17 was authored on a 5.4 cm flat surrogate. Preserve its raw report and
    # resample every out-of-range trace and the entire span at the PB17 elevation.
    import bridge as pb

    assert not result["missed"]
    p, q = vi["joints"]["Palace"]["ends_cm"]
    midpoint = [(x + y) * 0.5 for x, y in zip(p, q)]
    for a, b, hit in result["blocked"]:
        assert math.dist(a, midpoint[:2]) < 0.01 and math.dist(b, q[:2]) < 0.01
        assert any(
            comp(v) and comp(v).get_path_name() in hit
            for k, v in rows.items()
            if k.startswith("PB17_")
        )
    for x, y in result["unsupported"]:
        along = ((x - pb.A[0]) * pb.U + (y - pb.A[1]) * pb.V) / 100 - pb.L / 2
        off = (-(x - pb.A[0]) * pb.V + (y - pb.A[1]) * pb.U) / 100
        assert -0.01 <= along <= pb.L / 2 and abs(off) < 0.86 and pb.z(along) > 0.42, (
            x,
            y,
        )
        height = pb.z(along) * 100
        assert trace([x, y, height + 4], [x, y, height - 4]), (x, y, height)
    steps = math.ceil(pb.L)
    for i in range(steps):
        a, b = [pb.L * 0.5 * j / steps for j in (i, i + 1)]
        assert not trace(
            pb.world(a, 0, pb.z(a) + 1.15), pb.world(b, 0, pb.z(b) + 1.15), 42
        ), i
    print("CITY_SPIT_DECK", len(result["unsupported"]), steps)


def finish():
    street_props()
    for k, ref in protected.items():
        assert (
            descs[k].guid.export_text(),
            comp(rows[k]).static_mesh.get_path_name(),
        ) == ref, k
    dump("carriers", carriers)
    dump("components", {comp(a).get_path_name(): k for k, a in rows.items() if comp(a)})
    result = paths()
    study.collision(world, out)
    import scene

    island = scene.validate(vi)
    dump("island", island)
    verify_spit(island)
    print(
        "CITY_EXCHANGE",
        island["stair_treads"],
        len(island["missed"]),
        len(island["blocked"]),
        len(island["unsupported"]),
    )
    gaps = [k for k, v in result.items() if any(e[0] == "gap" for e in v["errors"])]
    assert not gaps, gaps
    print("CITY_COUNTS", dict(counts))
    if apply:
        dirty = list(save.get_dirty_map_packages()) + list(
            save.get_dirty_content_packages()
        )
        print("CITY_DIRTY", len(dirty))
        allowed = (
            "/Game/__ExternalActors__/Maps/Petrograd/Main/Petrograd_Blockout/",
            "/Game/__ExternalObjects__/Maps/Petrograd/Main/Petrograd_Blockout/",
        )
        foreign = [
            p.get_path_name()
            for p in dirty
            if not p.get_path_name().startswith(allowed)
        ]
        assert not foreign, foreign[:8]
        if dirty:
            assert save.save_packages(dirty, True)
        clean()
        runpy.run_path(str(root / "Scripts/Interface/prepare.py"))["import_plan"]()
        clean()
    else:
        clean()
    print("CITY_MAP_READY", mode)


sd = read("Docs/Historical/FullCity/SD17.json")
pe = read("Docs/Historical/PalaceEmbankment/Manifest.json")
sp = read("Docs/StreetProps/manifest.json")
vi = read("Docs/Historical/VIsland/manifest.json")
streets = read("Docs/Historical/FullCity/Streets.json")
ax, ay = streets["offset"]
roads = streets["roads"]
carriers = {}
counts = Counter()


def wait_physics():
    import traceback

    u.EditorPythonScripting.set_keep_python_script_alive(True)
    frames = 0
    started = time.monotonic()

    def ready(dt):
        nonlocal frames
        frames += 1
        if frames < 12:
            return
        try:
            if time.monotonic() - started < 230 and not all(
                support(*en(p)[:2]) is not None
                for p in (
                    [-701.5, -165.2],
                    [-695, -161],
                    [-744, -150],
                    [-707, -345],
                    [-690, -272],
                )
            ):
                return
            if time.monotonic() - started < 180 and not all(
                trace(
                    study.world(x, 4, study.z(x) + 0.4),
                    study.world(x, 4, study.z(x) - 0.3),
                )
                for x in (-129, -53, -10, 10, 53, 129)
            ):
                return
            print("CITY_PHYSICS", frames, round(time.monotonic() - started, 2))
            finish()
            print("CITY_OK", mode)
        except Exception:
            u.log_error("CITY_FAILURE " + traceback.format_exc())
        u.unregister_slate_post_tick_callback(handle)
        u.EditorPythonScripting.set_keep_python_script_alive(False)

    handle = u.register_slate_post_tick_callback(ready)


run()
if mode in ("inspect", "surfaces"):
    print("CITY_OK", mode)
