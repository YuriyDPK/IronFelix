"""Plan tests for the existing/extension boundary, before any write to UE."""

from isaac_data import survey, load, drawing
from plan_geometry import inside, cross, edges
from math import dist


def check():
    d = survey()
    cfg = load("isaac.json")
    rings = {k: d[k][0] for k in [*cfg, "I01"]}
    for file in ("modern", "palace", "east"):
        for f in load(file + ".geojson")["features"]:
            if f["geometry"]["type"] == "Polygon" and f["id"].startswith(
                ("NEV-0", "NEV-1", "PAdmiralty", "E1", "E2")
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
    print("ISAAC_OVERLAPS", sorted(problems))
    survey_a = load("expansion/survey.geojson")["features"]
    pts = {
        n: drawing(p)
        for f in survey_a
        if f["properties"]["layer"] == "road"
        for n, p in zip(f["properties"]["nodes"], f["geometry"]["coordinates"])
    }
    for path in load("../../../Docs/Historical/Expansion_register.json")["corridors"]:
        if not path["id"].startswith("I"):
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


if __name__ == "__main__":
    check()
