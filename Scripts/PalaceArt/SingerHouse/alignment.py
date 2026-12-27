"""Cross-check only documented connection points. Do not mount adjacent worktrees."""

import sys, json, hashlib, math, os
from pathlib import Path
from site28 import transform, ue

src = Path(__file__).resolve().parent
repo = src.parents[2]
sys.path.insert(0, str(repo / "Scripts/Petrograd/Nevsky"))
from east_data import survey
from geography import local, load

out = repo / "Docs/Historical/SingerHouse"
a = json.loads((out / "Alignment.json").read_text())
s = survey()
c = json.loads((src / "survey.json").read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


dest = out / "KazanJoin.json"
points = {
    "Nevsky": ue(s["Park"][0][38], 0.165),
    "CatherineCanal": ue(s["left"][8], 0.165),
    "KazanStreet": ue(s["145320643"][0], 0.055),
    "EKazan": a["neighbours_cm"]["EKazan"],
}
if len(sys.argv) > 1:
    path = Path(sys.argv[1])
    k = json.loads(path.read_text())
    kc = {key: v["ue_cm"] for key, v in k["lots"]["joins"].items() if key in points}
    kc["EKazan"] = k["legacy"]["EKazan"]["location"]
    assert points.keys() == kc.keys()
    seams = path.with_name("seams.json")
    marks = json.loads(seams.read_text())
    plan = Path(os.environ["PE_MAIN"]) / "Docs/Historical/FullCity/CI17.json"
    assert sha(plan) == marks["sha256"]
    city = json.loads(plan.read_text())
    assert city["schema"] == marks["schema"]
    assert not set(marks["replace_only"]) & {"E28"}
    for key in ["Nevsky", "KazanStreet", "CatherineCanal"]:
        assert math.dist(kc[key], marks["joins"][key]["ue_cm"]) < 0.01
    coords = next(
        f["geometry"]["coordinates"][0][:-1]
        for f in load("east.geojson")["features"]
        if f["id"] == "E28"
    )

    def cm(p):
        east, north = local(p)
        dx, dy = city["frame"]["offset"]
        return [100 * (north + dx), 100 * (east + dy), 0]

    assert len(coords) == len(a["perimeter_cm"])
    err = max(math.dist(cm(x), y) for x, y in zip(coords, a["perimeter_cm"]))
    assert err < 0.01, err
    info = dict(
        units="UE cm",
        branch="feat/kazan-cathedral",
        input="Saved/KazanCathedral/layout.json",
        layout_sha256=sha(path),
        source=k["base"],
        controls=kc,
        seams_sha256=sha(seams),
        city_sha256=sha(plan),
        schema=city["schema"],
        walk_m=city["elevation_m"]["walk"],
        road_m=city["elevation_m"]["road"],
        surveyed_nodes=len(coords),
        city_error_cm=err,
        nevsky_ports=[x for x in city["ports"] if x["road"] == "Nevsky"],
    )
else:
    info = json.loads(dest.read_text())
d = {key: math.dist(info["controls"][key], v) for key, v in points.items()}
assert max(d.values()) < 0.01
info.update(
    residuals_cm=d,
    source_east_sha256=sha(repo / "Scripts/Petrograd/Nevsky/east.geojson"),
)
assert math.dist(a["placement"]["pivot_cm"], a["neighbours_cm"]["E28"]) < 0.01
assert (
    max(
        math.dist(transform(c["row"], (*p, 0)), q)
        for p, q in zip(c["ring"], a["perimeter_cm"])
    )
    < 0.01
)
info["bank_axis_cm"] = transform(
    c["row"], ((c["row"]["width_m"] - (5.22 / 2 - math.pi / 4 * 2.05)) / 2, 0, 0)
)
info["distance_bank_to_nevsky_control_m"] = (
    math.dist(info["bank_axis_cm"], points["Nevsky"]) / 100
)
if len(sys.argv) > 1:
    dest.write_text(json.dumps(info, indent=2) + "\n")
else:
    assert info == json.loads(dest.read_text())
print(d)
