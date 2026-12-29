"""Meter placements. Integrate with IronFelix StreetPedestrian without changing its code."""

from pf_common import *
from paths import ground
import statistics

# Job, associated work station, source costume, local gaze, clear floor contacts.
stations = [
    ("watchman", "Entrance", 10, 176, [(17, 85.6)]),
    ("clerk", "Office", 22, -90, [(53, 46), (69, 46)]),
    ("porter", "Cart", 3, 180, [(62, 89), (86, 89)]),
    ("foreman", "Machine", 12, 0, [(111, 85.4), (137, 85.4)]),
    ("turner", "Lathe", 15, -90, [(117.76, 78.67)]),
    ("turner", "Lathe", 3, -90, [(129.5, 78.63)]),
    ("operator", "Drill", 15, 90, [(153, 85.51)]),
    ("smith", "Hearth", 3, 90, [(119.17, 168.42)]),
    ("operator", "Press", 15, -90, [(128, 160.55)]),
    ("foreman", "Smith", 12, 180, [(150, 166.34), (135, 166.34)]),
    ("moulder", "Ladle", 15, -90, [(127.29, 246.97)]),
    ("moulder", "Cupola", 3, -90, [(145, 246.5)]),
    ("porter", "Loading", 3, 0, [(188, 186.65), (212, 186.65)]),
    ("watchman", "Store", 10, 0, [(155, 314), (169, 314)]),
    ("clerk", "Dispatch", 22, 0, [(98, 358), (122, 358)]),
    ("seller", "Counter", 22, 0, [(-29.35, 105)]),
    ("buyer", "Counter", 9, 180, [(-26.7, 100)]),
    ("worker", "Court", 15, 90, [(-61, 86), (-61, 110)]),
    ("porter", "Station", 3, 0, [(225, 397), (254, 397)]),
]


lane_turn = {
    "Office": -90,
    "Cart": 90,
    "Machine": 90,
    "Smith": -90,
    "Loading": 90,
    "Store": 90,
    "Dispatch": 90,
    "Court": -90,
    "Station": -90,
}


def roster():
    people = read(PROJECT / "Docs/Historical/Gates/StreetLife.json")
    lanes = read(PROJECT / "Scripts/PalaceArt/Gates/lanes.json")
    result = []
    for i, (job, spot, idx, angle, pts) in enumerate(stations):
        key = "P%02d" % idx
        cycle = people["cycles"][key]
        path = PROJECT / "Saved/Gates/People" / key
        if not (path / "spec.json").exists():
            return read(DOC / "Stations.json")
        rig = read(path / "unreal.json")
        spec = read(path / "spec.json")
        assert rig["asset"] == spec["sha256"]
        _, height, pace, dwell, delay, _, _ = lanes[idx]
        scale = height / spec["height"]
        floor = statistics.median(spec["floors"][:-1])
        result.append(
            dict(
                label="PF17_%s_%02d" % (job, i + 1),
                role=job,
                target=spot,
                stance="work anchor" if len(pts) == 1 else "lane",
                mesh=rig["mesh"].split(".")[0],
                clip=cycle["clip"],
                scale=scale * rig["units"]["factor"],
                height=height,
                pavement=[world(x, y, ground(x, y)) for x, y in pts],
                pace=pace,
                dwell=dwell,
                start_seconds=delay + i * 0.731,
                stride_length=cycle["stride"],
                # StreetPedestrian::Pose expects an absolute yaw at a single
                # anchor and a relative turn on a walking lane.
                look_yaw=YAW + angle if len(pts) == 1 else lane_turn[spot],
                facing_offset=-90.0,
                sole_offset=-floor * scale,
                stance_lift=(floor - spec["floors"][-1]) * scale,
            )
        )
    return result


def populate():
    from place import u, spawn, load

    for s in read(DOC / "Stations.json"):
        a = spawn(u.StreetPedestrian, s["label"], s["pavement"][0])
        a.tags = ["PF17Crew", "PF17Role_" + s["role"], "PF17Station_" + s["target"]]
        a.set_editor_property("enable_auto_lod_generation", False)
        c = a.get_component_by_class(u.SkeletalMeshComponent)
        cap = a.get_component_by_class(u.CapsuleComponent)
        cap.set_capsule_size(32.0, s["height"] * 0.485, False)
        cap.set_relative_location(u.Vector(0, 0, s["height"] * 0.485), False, True)
        mesh, clip = load(s["mesh"]), load(s["clip"])
        assert mesh.get_editor_property("skeleton") == clip.get_editor_property("skeleton")
        c.set_skeletal_mesh_asset(mesh)
        c.set_animation_mode(u.AnimationMode.ANIMATION_SINGLE_NODE)
        c.override_animation_data(clip, False, False, 1.6, 0.0)
        c.set_relative_scale3d(u.Vector(*([s["scale"]] * 3)))
        c.set_collision_profile_name("NoCollision")
        c.set_relative_location(u.Vector(0, 0, s["sole_offset"] + s["stance_lift"]), False, True)
        c.set_relative_rotation(u.Rotator(yaw=s["look_yaw"] - 90.0), False, True)
        a.set_editor_property("pavement", [u.Vector(*pt) for pt in s["pavement"]])
        a.set_editor_property("walk_and_rest", clip)
        for k in (
            "pace",
            "stride_length",
            "dwell",
            "start_seconds",
            "look_yaw",
            "stance_lift",
            "sole_offset",
            "facing_offset",
        ):
            a.set_editor_property(k, float(s[k]))


if __name__ == "__main__":
    write(DOC / "Stations.json", roster())
    print(len(stations))
