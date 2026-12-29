"""Bake artistic preview on the same linked parts as the UE library. No embedded scripts."""

from math import dist, radians
import bpy
from dispatch import approach, service


def bake(scene):
    objects = sorted(
        bpy.data.collections["Stock"].objects,
        key=lambda ob: int(ob.name.rsplit("_", 1)[1]),
    )
    moving = list(service("Passenger"))
    objects = objects[: len(moving)]
    for ob, pose in zip(objects, moving, strict=True):
        assert ob.data.name == "SM_FS17_" + pose["mesh"]
        ob["rig_id"] = pose["key"]
    scene.render.fps = 24
    scene.frame_start = 1
    scene.frame_end = 961
    for f in range(1, scene.frame_end + 1):
        d = approach((f - 1) / scene.render.fps)
        for ob, p in zip(objects, service("Passenger", d), strict=True):
            ob.location = p["origin"]
            ob.rotation_euler.y = -radians(p["pitch"])
            for channel in ["location", "rotation_euler"]:
                if channel == "rotation_euler" and p["key"].endswith(".Body"):
                    continue
                for axis in ([0, 2] if channel == "location" else [1]):
                    if axis == 2 and p["mesh"] not in ["Link", "Rod"]:
                        continue
                    ob.keyframe_insert(data_path=channel, index=axis, frame=f)
    for name, f in [("Brake", 46), ("Arrival", 916)]:
        scene.timeline_markers.new(name, frame=f)
    for f in [1, 46, 527, 916, 961]:
        scene.frame_set(f)
        for ob, p in zip(
            objects, service("Passenger", approach((f - 1) / 24)), strict=True
        ):
            assert (
                dist(ob.location, p["origin"]) < 0.00005
                and abs(ob.rotation_euler.y + radians(p["pitch"])) < 0.00005
            )
    print("FS17 animation", len(objects), scene.frame_end)
