"""Run with plain CPython. Only the decorative font tessellation needs Blender."""

import json, math, hashlib
from pathlib import Path
import blocks, front
from site28 import transform

src = Path(__file__).resolve().parent
repo = src.parents[2]
cache = repo / "Saved/SingerHouse"
docs = repo / "Docs/Historical/SingerHouse"
for m in (blocks, front):
    m.lettering = lambda *args: None
rows, models = blocks.generate()
shell = models["Shell"]
r = rows["E28"]
expected = (
    json.loads((cache / "layout.json").read_text())
    if (cache / "layout.json").exists()
    else json.loads((docs / "Manifest.json").read_text())
)
assert set(expected["models"]) == set(models)
for k, mesh in models.items():
    record = expected["models"][k]
    if "file" in record:
        assert (
            hashlib.sha256((cache / record["file"]).read_bytes()).hexdigest()
            == record["hash"]
        )
    assert len(mesh.f) == len(mesh.slots)
    assert all(len(f) >= 3 and min(f) >= 0 and max(f) < len(mesh.v) for f in mesh.f)
    assert all(math.isfinite(x) for v in mesh.v for x in v)
    assert record["collision"] == len(mesh.hulls)
    for h in mesh.hulls:
        assert len(h) == 8
        assert h[4][2] > h[0][2]
        assert blocks.area([p[:2] for p in h[:4]]) > 0
assert expected.get("rows", expected.get("addresses"))["E28"]["axes"] == r["axes"]
assert len(r["axes"]) == 16
assert [x["axis"] for x in r["axes"] if x["kind"] == "Passage"] == [10]
assert len(shell.groups["Lantern"]) == 8
assert len(shell.groups["Industry"]) == len(shell.groups["Navigation"]) == 3
assert len(shell.groups["Pane"]) == len(shell.groups["Shop"]) == 14
assert len(shell.groups["Balcony"]) == 3
assert len(shell.groups["Skylight"]) == 3
assert len([x for x in rows.values() if "hinge_local_m" in x]) == 5

# Check plan joints, and deviations between circular reveal and survey vertices.
joints = [blocks.bend(x, 0, 0)[:2] for x in blocks.row(-blocks.END, blocks.END, 2001)]
errors = [min(math.dist(p, q) for q in joints) for p in blocks.ring[5:10]]
assert max(errors) < 0.14, errors
for p, q in zip(
    blocks.ring, json.loads((docs / "Alignment.json").read_text())["perimeter_cm"]
):
    assert math.dist(transform(r, (*p, 0)), q) < 0.01


# Check the clear path between the exterior and the courtyard with both gate leaves folded.
def volumes(opened):
    for k, obj in rows.items():
        if k != "E28" and opened and k.startswith(("Bank", "Corner")):
            continue
        origin = obj.get("hinge_local_m", (0, 0, 0))
        yaw = math.radians(obj["yaw"] - r["yaw"])
        for pts in models[obj["model"]].hulls:
            # Match the UE sweep z=119.5 cm, half-height 90 cm. Check rise separately.
            if pts[4][2] < 1.195 - 0.90:
                assert pts[4][2] - 0.165 < 0.12, pts
                continue
            if pts[0][2] > 1.195 + 0.90:
                continue
            yield [
                (
                    origin[0] + x * math.cos(yaw) - y * math.sin(yaw),
                    origin[1] + x * math.sin(yaw) + y * math.cos(yaw),
                )
                for x, y, z in pts[:4]
            ]


def gap(p, box):
    center = [sum(k) / 4 for k in zip(*box)]
    vals = []
    for q in (box[1], box[3]):
        dx = q[0] - box[0][0]
        dy = q[1] - box[0][1]
        l = math.hypot(dx, dy)
        a = abs((p[0] - center[0]) * dx + (p[1] - center[1]) * dy) / l
        vals.append(max(0, a - l / 2))
    return math.hypot(*vals)


def clearance(p, q, opened=False):
    boxes = list(volumes(opened))
    return min(
        gap((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])), box)
        for t in blocks.row(0, 1, 160)
        for box in boxes
    )


traces = {
    "canal": clearance((31.11, 1.39), (29, -53.7)),
    "nevsky": clearance((0.3, 1.39), (31.11, 1.39)),
}
for j in [-1, 0, 1]:
    traces["gate" + str(j)] = clearance(
        (30.23, -48.302 + j * 0.8), (16.65, -47.722 + j * 0.8)
    )
for k, p, q in [
    ("Bank", (13.264, 1.21), (13.264, -2.46)),
    ("Corner", (30.3, 0.764), (27.28, -2.301)),
]:
    assert clearance(p, q) < 0.05
    traces[k + "WithoutLeaves"] = clearance(p, q, True)
assert min(traces.values()) > 0.42, traces
print(
    json.dumps(
        dict(
            deviation_cm=[round(x * 100, 3) for x in errors],
            nearest_wall_m=traces,
            ucx=sum(len(x.hulls) for x in models.values()),
            instances=sum(map(len, shell.groups.values())),
        ),
        indent=2,
    )
)
