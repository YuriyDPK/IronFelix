"""Audit the source triangles before FBX conversion. Does not change the blend file."""

if not __debug__:
    raise RuntimeError("Run with Python assertions enabled for the generation checks.")

from pathlib import Path
import bpy, sys

scene = (
    Path(__file__).resolve().parents[3]
    / (
        "Saved/Infill" if "infill" in sys.argv else "Saved/Castle"
        if "castle" in sys.argv
        else "Saved/Mikhail"
        if "mikhail" in sys.argv
        else (
            "Saved/Isaac"
            if "isaac" in sys.argv
            else (
                "Saved/Palace"
                if "palace" in sys.argv
                else "Saved/East" if "east" in sys.argv else "Saved/Nevsky"
            )
        )
    )
    / ("Preview/Nevsky.blend" if "preview" in sys.argv else "Build/Nevsky.blend")
)
for opt in sys.argv:
    if opt.startswith("extend="):
        scene=Path(__file__).resolve().parents[3] / "Saved/Continuous" / opt.split("=")[1] / "Build/Nevsky.blend"
def check_object(ob):
    data = ob.data
    data.calc_loop_triangles()
    uv = data.uv_layers.active.data
    thin = bad = flat = 0
    worst = 1.0
    for tri in data.loop_triangles:
        a, b, c = [data.vertices[j].co for j in tri.vertices]
        x, y, z = [uv[j].uv for j in tri.loops]
        width = 2 * tri.area / max((a - b).length, (a - c).length, (b - c).length, 0.000001)
        worst = min(worst, width)
        thin += width < 0.001
        flat += tri.area < 1.0e-10
        bad += abs((y - x).cross(z - x)) < 1.0e-9
    print(
        "NEV_TRI",
        ob.name,
        len(data.loop_triangles),
        "zero",
        flat,
        "uv",
        bad,
        "thin",
        thin,
        "min_mm",
        round(worst * 1000, 4),
    )
    assert flat == 0 and bad == 0

if __name__=="__main__":
    bpy.ops.wm.open_mainfile(filepath=str(scene))
    for ob in bpy.context.scene.objects:
        if ob.type=="MESH":check_object(ob)
