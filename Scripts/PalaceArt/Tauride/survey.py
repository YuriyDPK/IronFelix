"""Only read existing CI17 / Taurida stage 2 data. Never recalculate city survey anchors."""

from tp_common import *
import sys

sys.path.insert(0, str(PROJECT / "Scripts/Petrograd/Nevsky"))
from geography import local as en

source = PROJECT / "Docs/Historical/Taurida_preparation.geojson"
features = {r["id"]: r["geometry"]["coordinates"] for r in read(source)["features"]}


def point(xy):
    e, n = en(xy)
    return [round(a, 4) for a in local((n + OFFSET[0]) * 100, (e + OFFSET[1]) * 100)]


outline, well = [[point(p) for p in ring] for ring in features["TPalace"]]
assert math.dist(outline[10], [0, 5.3]) < 0.1
walks = {k: [point(p) for p in v] for k, v in features.items() if k.startswith("TWalk")}
walks = {k: v for k, v in walks.items() if any(abs(x) < 130 and -170 < y < -55 for x, y in v)}
write(
    DOC / "survey.json",
    dict(
        source_sha256=sha(source),
        source="© OpenStreetMap contributors · ODbL 1.0 · https://www.openstreetmap.org/copyright",
        palace=outline,
        well=well,
        walks=walks,
        shpalernaya=[point(p) for p in features["TShpalernaya"] if abs(point(p)[0]) < 155],
    ),
)
print(validate_frame(), world(0), walks.keys(), [(k, len(v), v[:2], v[-2:]) for k, v in walks.items()])
for k, v in features.items():
    if k.startswith("TPond"):
        print(k, max(point(p)[1] for p in v[0] if abs(point(p)[0]) < 160))
