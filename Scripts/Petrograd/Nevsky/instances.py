"""Export one static mesh and retain its relative UE instances and Blender linked copies."""

from math import radians


def repeat_mesh(export, xyz, k, batch, locations):
    import bpy

    origin = locations[0][:2]
    info = export(k, batch, (0, 0))
    src = bpy.data.objects[info["mesh"]]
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

    return info
