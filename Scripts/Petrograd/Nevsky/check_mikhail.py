"""Plan tests for the existing/extension boundary, before any write to UE."""

from mikhail_data import survey, load, drawing
from plan_geometry import inside, cross, edges
from math import dist


def check():
    d = survey()
    cfg = load("mikhail.json")
    rings = {k: d[k][0] for k in [*cfg, "C01", "C02", "C05", "C06"]}
    for file in ("modern", "palace", "east"):
        for f in load(file + ".geojson")["features"]:
            if f["geometry"]["type"] == "Polygon" and f["id"].startswith(
                ("NEV-0", "NEV-1", "PAdmiralty", "E")
            ):
                rings["Z" + f["id"]] = list(map(drawing, f["geometry"]["coordinates"][0][:-1]))
    bounds = {k: [(min(a), max(a)) for a in zip(*r)] for k, r in rings.items()}
    problems = set()
    for k, r in rings.items():
        for other, s in rings.items():
            if (
                k >= other
                or k[0] == "Z"
                or any(a >= v or b <= u for (a, b), (u, v) in zip(bounds[k], bounds[other]))
            ):
                continue
            if (
                any(
                    cross(a, b, c) * cross(a, b, e) < -1e-6 and cross(c, e, a) * cross(c, e, b) < -1e-6
                    for a, b in edges(r)
                    for c, e in edges(s)
                )
                or all(inside(p, s) for p in r)
                or all(inside(p, r) for p in s)
            ):
                problems.add((k, other))
    print("MIKHAIL_OVERLAPS", sorted(problems))
    survey_a = load("expansion/survey.geojson")["features"]
    pts = {
        n: drawing(p)
        for f in survey_a
        if f["properties"]["layer"] == "road"
        for n, p in zip(f["properties"]["nodes"], f["geometry"]["coordinates"])
    }
    for path in load("../../../Docs/Historical/Expansion_register.json")["corridors"]:
        if not path["id"].startswith("C"):
            continue
        route = [pts[n] for n in path["nodes"]]
        errors = set()
        for a, b in zip(route, route[1:]):
            n = max(1, int(dist(a, b)))
            for i in range(n):
                x, y = [u + (v - u) * i / n for u, v in zip(a, b)]
                for k, ((l, r), (bottom, top)) in bounds.items():
                    if l < x < r and bottom < y < top and inside((x, y), rings[k]):
                        errors.add(k)
        print(path["id"], sorted(errors))
        assert not errors
    assert not problems
    assert abs(d["left"][5][1] - d["deck"][0][1] + 117) < 1
    assert abs(d["right"][19][1] - d["deck"][1][1] + 117) < 1
    for x, y in d["footbridge"]:
        assert all(not inside((x, y + dy), d["CPond"][0]) for dy in (-2, 0, 2))
    assert inside((1180, -495), d["CPond"][0])
    assert d["left"][-1] == d["mouth"][0] == d["west"][0]
    assert d["right"][-1] == d["mouth"][-1] == d["east"][0]


if __name__ == "__main__":
    check()
