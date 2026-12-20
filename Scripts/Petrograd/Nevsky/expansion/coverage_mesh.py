"""Read the five existing Blender exports. Never save a scene or touch UE packages."""

import bpy, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from coverage_grid import ROOT, WORK, W, H, DX, DY, spans

GROUND = set(
    "Shore Bridge PQuay PGarden EWest EEast ECanal IMoika IRoad I04 I12 I06 C03 C04 C11 C12 C13 C14 CWest CEast CWater CCourt".split()
)
OTHER = set("PTrees ITrees CTrees".split())
audit = json.loads((WORK / "audit.json").read_text())
masks = {k: bytearray(W * H) for k in ("built", "ground", "water", "green")}
index = {}
for town in ("Nevsky", "Palace", "East", "Isaac", "Mikhail"):
    d = ROOT / "Saved" / town / "Build"
    items = json.loads((d / "manifest.json").read_text())["assets"]
    bpy.ops.wm.open_mainfile(filepath=str(d / "Nevsky.blend"), load_ui=False)
    for k, data in items.items():
        assert k not in index and len(index) < 255
        row = audit[k]
        (part,) = row["parts"]
        assert part["name"] == data["mesh"] and ("/" + data["hash"][:12] + "/") in part["path"], k
        if "pivot" in row:
            assert max(abs(x - y) for x, y in zip(row["pivot"], data["location"])) < 1, k
        copies = [
            o
            for o in bpy.context.scene.objects
            if o.type == "MESH" and o.data.name.split(".")[0] == data["mesh"]
        ]
        assert len(copies) == part["instances"] == len(data.get("instances", [1])), (
            k,
            len(copies),
            part["instances"],
        )
        idx = len(index) + 1
        index[k] = dict(
            index=idx,
            mesh=data["mesh"],
            hash=data["hash"][:12],
            copies=len(copies),
            bounds=row["bounds"],
            spatial=row["spatial"],
            nanite=part["nanite"],
            shadow=part["shadow"],
        )
        if k in OTHER:
            continue
        for o in copies:
            me = o.data
            coords = [o.matrix_world @ v.co for v in me.vertices]
            xy = [(DX - v.y, v.x - DY) for v in coords]
            if len(copies) == 1:
                for i in range(2):
                    a, b = min(v[i] for v in coords), max(v[i] for v in coords)
                    assert abs(o.location[i] * 100 * (-1 if i else 1) - data["location"][i]) < 1, k
                    index[k].setdefault("bounds_offset_m", []).append(
                        round((a + b) * 0.5 * (-1 if i else 1) - row["position"][i], 2)
                    )
            materials = data["materials"]
            for face in me.polygons:
                if abs(face.normal.z) < 0.001:
                    continue
                ids = face.vertices
                if k in GROUND:
                    if materials[face.material_index] == "Water":
                        layer = "water"
                    elif -0.16 <= face.center.z <= 0.62:
                        layer = "green" if k in {"C03", "C04", "I06", "PGarden"} else "ground"
                    else:
                        continue
                elif face.center.z > 3.5:
                    layer = "built"
                else:
                    continue
                for a, b in spans([[xy[i] for i in ids]]):
                    masks[layer][a:b] = bytes([idx]) * (b - a)
    print("IF_MASK", town, len(index), flush=True)

for name, mask in masks.items():
    (WORK / (name + ".bin")).write_bytes(mask)
(WORK / "inventory.json").write_text(json.dumps(index))
print("IF_TOTAL", len(index), sum(v["copies"] for v in index.values()))
