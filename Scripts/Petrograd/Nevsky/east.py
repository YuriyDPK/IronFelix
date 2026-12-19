"""East sector, reusing the west sector's Blender export, walls and UE pipeline."""

from east_data import load, survey
from east_landmarks import enrich, singer, cathedral, market, rows
from east_street import terrain
from math import radians


def generate(export, roof, slab, xyz):
    import bpy

    data = survey()
    manifest = {}

    def put(k, batch, origin):
        manifest[k] = export(k, batch, origin)

    def repeat(k, batch, locations):
        origin = locations[0][:2]
        put(k, batch, (0, 0))
        src = bpy.data.objects[manifest[k]["mesh"]]
        info = manifest[k]
        pivot = xyz(origin[0] - 200, origin[1] - 26, 0)
        info["location"] = [pivot[0] * 100, -pivot[1] * 100, 0]
        info["instances"] = []
        for x, y, z, yaw, scale in locations:
            offset = xyz(x - origin[0], y - origin[1], z)
            info["instances"].append([offset[0] * 100, -offset[1] * 100, z * 100, yaw, scale])
            ob = src.copy()
            bpy.context.collection.objects.link(ob)
            ob.location = xyz(x - 200, y - 26, z)
            ob.rotation_euler.z = -radians(yaw)
            ob.scale = (scale, scale, 1)
        bpy.data.objects.remove(src, do_unlink=True)

    for k, c in load("east.json").items():
        rings = data[k]
        if k == "EKazan":
            model, col, pts = cathedral(data, slab)
            repeat("EColonnade", col, pts)
        elif k == "E35":
            model, bay, pts = market(data, slab)
            repeat("EGallery", bay, pts)
        elif k == "E28":
            model = singer(c, rings, roof)
        elif k == "ERows":
            model = rows(data)
        else:
            model = enrich(k, c, rings, roof)
        put(k, model, rings[0][c.get("pivot", c["front"][0])])
    for k, batch, origin in zip(
        ["EWest", "EEast", "ECanal"], terrain(data, slab), [(644, 50), (1050, 50), (815, 42)]
    ):
        put(k, batch, origin)
    return manifest
