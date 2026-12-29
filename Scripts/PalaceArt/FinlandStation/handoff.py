"""Reproducible, offline package inventory and integration data."""

from layout import *
from collections import Counter
import hashlib


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def save(p, d):
    t = json.dumps(d, ensure_ascii=False, indent=2) + "\n"
    if not p.exists() or p.read_text() != t:
        p.write_text(t)


def load(k):
    return json.loads((OUT / (k + ".json")).read_text())


def bounds(data, placements):
    def corners(p):
        a = radians(p["yaw"])
        lo, hi = data[p["id"]]["bounds"]
        for x in [lo[0], hi[0]]:
            for y in [lo[1], hi[1]]:
                for z in [lo[2], hi[2]]:
                    b = radians(p["pitch"])
                    dx = x * p["scale"][0] * cos(b) - z * sin(b)
                    dz = x * p["scale"][0] * sin(b) + z * cos(b)
                    yield [
                        p["at"][0] + cos(a) * dx - sin(a) * y,
                        p["at"][1] + sin(a) * dx + cos(a) * y,
                        p["at"][2] + dz,
                    ]

    axes = list(zip(*(pt for p in placements for pt in corners(p))))
    return {
        k: [round(fn(a), 3) for a in axes]
        for k, fn in [("lo", min), ("hi", max), ("size", lambda a: max(a) - min(a))]
    }


def build():
    DOC.mkdir(exist_ok=True, parents=True)
    data, imported, checks, places = map(
        load, ["source", "import", "checks", "placement"]
    )
    for k, v in data.items():
        ucx = v.pop("ucx")
        v.update(imported[k])
        v["instances"] = sum(p["id"] == k for p in places)
        v["ucx_blender_m"] = ucx
    assert len(places) == checks["instances"]
    assert set(checks["clear_corridors"]) == set(routes())
    counts = Counter(p["zone"] for p in places)
    totals = {
        zone: dict(
            instances=counts[zone],
            bounds_cm=bounds(data, [p for p in places if p["zone"] == zone]),
            lod=[
                sum(data[p["id"]]["lod"][j] for p in places if p["zone"] == zone)
                for j in range(3)
            ],
            convex=sum(data[p["id"]]["ucx"] for p in places if p["zone"] == zone),
        )
        for zone in counts
    }
    legacy = json.loads(Path(__file__).with_name("legacy.json").read_text())
    assert (
        dist(
            legacy["FExtXFinland"]["pivot"],
            point(*section(*survey["lots"]["FExtXFinland"]["loops"][0][0])),
        )
        < 0.001
    )
    from dispatch import payload

    save(DOC / "rail.json", payload())
    assert len(places) == len(set((p["id"], tuple(p["at"]), p["yaw"]) for p in places))
    interfaces = joins()
    save(DOC / "interfaces.json", interfaces)
    assert len(interfaces["routes_cm"]) == len(checks["clear_corridors"])
    folder = ROOT / "Content" / DEST[6:]
    levels = load("layers")
    paths = {DEST + "/BP_FS17_Instances", DEMO, *(x["level"] for x in levels.values())}
    for model in data.values():
        paths.add(model["path"])
        paths.update(model["materials"])
    paths.update(DEST + "/Materials/" + Path(k).stem for k in load("textures")["files"])
    packets = [
        ROOT
        / "Content"
        / (p[6:] + (".umap" if "/Levels/" in p or p == DEMO else ".uasset"))
        for p in paths
    ]
    assert all(p.is_file() and folder in p.parents for p in packets)
    master = folder.parent / "M_PA_Masonry.uasset"
    hashes = lambda ps: {str(p.relative_to(ROOT)): sha(p) for p in sorted(ps)}
    views = DOC / "Views"
    views.mkdir(parents=True, exist_ok=True)
    names = [k + ".png" for k in [*checks["cameras"], "FarLOD0", "FarLOD2"]]
    assert load("capture")["shots"] == names
    for name in names:
        raw = (OUT / name).read_bytes()
        assert raw[:8] == bytes.fromhex("89504e470d0a1a0a")
        dest = views / name
        if not dest.is_file() or dest.read_bytes() != raw:
            dest.write_bytes(raw)
    info = dict(
        code="FS17",
        source="3456c5d6b8f697fae82094fc16d4463e6dfdcd2c",
        epoch="1917-12 OS",
        units="UE cm, yaw degrees, scale XYZ. Geometry and UCX in Blender metres. Bounds enclose rotated local boxes.",
        demo=DEMO,
        source_levels=levels,
        template=DEST + "/BP_FS17_Instances",
        rolling_stock=dict(
            level=levels["Stock"]["level"],
            rig="rail.json",
            models={
                key: data[key]["path"]
                for key in sorted({p["id"] for p in places if p["zone"] == "Stock"})
            },
        ),
        dependent_on="/Game/Environment/PalaceArt/M_PA_Masonry",
        published=False,
        source_anchor=dict(
            sheet=SHEET,
            origin_EN_m=en(0, 0),
            world_cm=point(0, 0),
            yaw=ANGLE,
            rail_grade_cm=6.5,
        ),
        legacy=legacy,
        policy=dict(
            replace_geometry_only=["FExtXFinland"],
            partial_only={
                "FExtXBlock10_9": ["FExtXTrainHall0"],
                "FPadExtX4_4": "only first spans of rails 0-5 in industrial_a",
            },
            retain=[
                "land support",
                "bridges",
                "streets",
                "other 17 lots in FExtXBlock10_9",
                "tracks beyond north seam",
            ],
            streaming={
                "Terminal": ["city ground"],
                "Yard": ["city ground"],
                "District": ["city ground"],
                "Halls": ["Terminal", "Yard"],
                "Stock": ["Yard"],
            },
            keep_world_transforms=True,
            rollback="Keep NEV_ID and GUID. Restore accepted meshes at old pivots and undo FS17 batches as a unit. Do not mix level and ISM deployment.",
        ),
        estate_bounds_cm=bounds(data, [p for p in places if p["zone"] != "Test"]),
        totals=totals,
        joins=interfaces,
        assets=data,
        placements=[p for p in places if p["zone"] != "Test"],
        demo_only=[p for p in places if p["zone"] == "Test"],
        checks=checks,
        clearance=dict(capsule_radius_cm=42, capsule_half_height_cm=96, floor_trace_cm=17, check_spacing_m=0.39),
        stock_animation=dict(fps=24,frames=961,brake=46,arrival=916),
        profile_capture=load("capture"),
        profile=load("bench"),
        motion=load("motion"),
        practical_lights_cm=[point(x, y, z - 0.43) for x, y, z in lamps()],
        geometry_inputs=[SHEET, "legacy.json"],
        geometry_attribution="© OpenStreetMap contributors · ODbL 1.0 · https://www.openstreetmap.org/copyright",
        profile_setup=dict(
            level=DEMO,
            view="Square",
            profile="IronFelix_M4_Development",
            shader="METAL_SM6",
            resolution=[1600, 900],
            quality_pct=75,
            warmup_frames=118,
            target_ms=1000 / 60,
            mode="static, automatic LOD",
        ),
        views=hashes(
            DOC / "Views" / (name + ".png")
            for name in [*checks["cameras"], "FarLOD0", "FarLOD2"]
        ),
        materials=load("textures"),
        bytes=sum(p.stat().st_size for p in packets),
        packages=hashes(packets),
        inputs=hashes(
            [
                *Path(__file__).parent.resolve().glob("*.py"),
                Path(__file__).resolve().with_name("build.sh"),
                Path(__file__).resolve().with_name("legacy.json"),
                master,
                *master.parent.glob("Tiles/T_PA_Cast_*.uasset"),
                ROOT / SHEET,
                DOC / "Source/FS17.blend",
                DOC / "rail.json",
                DOC / "interfaces.json",
            ]
        ),
    )
    save(DOC / "manifest.json", info)
    print(json.dumps(totals, indent=1), info["bytes"])


if __name__ == "__main__":
    build()
