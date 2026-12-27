"""Check CI17 registration and candidate seams in read-only EN coordinates."""

import sys, json, hashlib, math
from pathlib import Path

src = Path(__file__).resolve().parent
sys.path.insert(0, str(src.parents[1] / "Petrograd/Nevsky"))
from plan_geometry import inside, edges
from district_data import GEO_SHA, OFFSET, xyz

out = src.parents[2] / "Saved/AdmiraltyDistrict"


def distance(p, a, b):
    t = max(
        0,
        min(
            1, sum((u - v) * (w - v) for u, v, w in zip(p, a, b)) / math.dist(a, b) ** 2
        ),
    )
    return math.dist(p, [u + (v - u) * t for u, v in zip(a, b)])


def check(path, parcels):
    intervals = []
    clearance = 10000
    for a, b in zip(path, path[1:]):
        cuts = [0, 1]

        def at(t):
            return [u + (v - u) * t for u, v in zip(a, b)]

        def det(p, q, r):
            return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

        for k, r in parcels.items():
            for p, q in edges(r):
                if p == q:
                    continue
                for v, l, h in ((p, a, b), (q, a, b), (a, p, q), (b, p, q)):
                    clearance = min(clearance, distance(v, l, h))
                f, g = det(p, q, a), det(p, q, b)
                if f * g < 0 and det(a, b, p) * det(a, b, q) <= 0:
                    cuts.append(f / (f - g))
        cuts.sort()
        for t, u in zip(cuts, cuts[1:]):
            for k, r in parcels.items():
                if inside(at((t + u) * 0.5), r):
                    intervals.append(
                        dict(
                            lot=k,
                            start=at(t),
                            end=at(u),
                            length=math.dist(at(t), at(u)),
                        )
                    )
    return dict(
        axis=path,
        crossings=intervals,
        minimum_distance_m=clearance if not intervals else 0,
    )


def audit(geo):
    assert hashlib.sha256(geo.read_bytes()).hexdigest() == GEO_SHA
    ci = json.loads(geo.read_text())
    assert tuple(ci["frame"]["offset"]) == OFFSET
    lots = json.loads((out / "layout.json").read_text())["lots"]
    assert not set(ci["reserved"]).intersection(lots)
    parcels = {k: v["rings_en"][0] for k, v in lots.items() if "rings_en" in v}
    controls = {}
    for k in set(parcels) & set(ci["parcels"]):
        delta = max(
            min(math.dist(p, q) for q in ci["parcels"][k][0]) for p in parcels[k]
        )
        assert delta < 0.001
        controls[k] = delta
    # Route a closed polyline around each protected landmark and do the reverse
    # to catch both crossing edges and contained outlines.
    clearance = {}
    for landmark in ("PAdmiralty", "I01"):
        r = ci["parcels"][landmark][0]
        proximity = check(r + r[:1], parcels)
        assert not proximity["crossings"], (landmark, proximity)
        assert not any(inside(p[0], r) for p in parcels.values())
        clearance[landmark] = proximity["minimum_distance_m"]
    parcels["I01"] = ci["parcels"]["I01"][0]
    roads = {
        r["id"]: check(r["axis"], parcels)
        for r in ci["roads"]
        if r["id"] in ("Guards", "Senate", "IsaacW", "Gallery", "AdmiraltyQuay")
    }
    bypass = check([[-446, -345], [-488, -305], [-510, -302], [-667, -403]], parcels)
    assert bypass["minimum_distance_m"] > 10.5, bypass
    return dict(
        sha256=GEO_SHA,
        controls=controls,
        protected_clearance=clearance,
        roads=roads,
        suggestion_only=bypass,
        ports=[p for p in ci["ports"] if p["road"] in roads],
        access=[
            dict(lot=k, xyz=xyz(p, 0.165))
            for k, v in lots.items()
            for q in v.get("passages", [])
            for p in q["en"]
        ],
    )


if __name__ == "__main__":
    result = audit(Path(sys.argv[1]))
    (out / "seams.json").write_text(json.dumps(result, indent=2))
    for k, v in result["roads"].items():
        print(k, v["minimum_distance_m"], v["crossings"])
    print("Guards option", result["suggestion_only"])
