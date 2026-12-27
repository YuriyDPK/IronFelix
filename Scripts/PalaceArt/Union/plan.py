"""Use published test axes and the exact exterior outlines rather than retessellating the city."""

from pathlib import Path
import json, sys, math

here = Path(__file__).resolve().parent
root = here.parents[2]
cache = root / "Saved/CityUnion"
docs = root / "Docs/Historical"
read = lambda f: json.loads(f.read_text())


def footprint(x, y, ring):
    result = False
    for a, b in zip(ring, ring[1:] + ring[:1]):
        if (a[1] > y) != (b[1] > y) and x < (b[0] - a[0]) * (y - a[1]) / (
            b[1] - a[1]
        ) + a[0]:
            result = not result
    return result


def build(tag):
    ap = read(docs / "AnichkovPalace/manifest.json")
    pf = read(docs / "PeterPaulFortress/Manifest.json")
    sg = read(docs / "SingerHouse/Manifest.json")
    data = read(cache / tag / "before.json")
    before = read(cache / tag / "matches.json")
    assert len(before) == 29 and all(v[0] and v[1] < 0.35 for v in before.values())
    assert (
        math.dist(sg["joints"]["placement"]["pivot_cm"], data["NEV_E28"]["actor"][:3])
        < 0.35
    )
    assert len(read(cache / tag / "sources.json")) == 476
    trim = {}
    for key, entry in data.items():
        if not entry["ism"]:
            continue
        outline = (
            ap["policy"]["garden_outline_cm"]
            if key == "NEV_FExtBTrees"
            else pf["joints"]["shoreline_cm"]
        )
        idx = [
            i for i, p in enumerate(entry["instances"]) if footprint(*p[:2], outline)
        ]
        if idx:
            trim[key] = idx
    print(
        "TREE_EXCLUSIONS",
        [(k, len(l), len(data[k]["instances"])) for k, l in trim.items()],
    )
    routes = {}
    for k, vs in ap["joins"]["routes"].items():
        routes["AP17_" + k] = vs
    for k, val in read(docs / "Union/STG17.json")["seams"]["routes"].items():
        routes["STG17_" + k] = val["ue_cm"]
    sys.path.insert(0, str(here.parent / "Tauride"))
    from paths import routes as tp, ground
    from tp_common import world

    for k, x, y, a, b in tp:
        n = math.ceil(math.hypot(a - x, b - y) * 3)
        points = [(x + (a - x) * i / n, y + (b - y) * i / n) for i in range(n + 1)]
        routes["TP17_" + k] = [world(q, r, ground(q, r)) for q, r in points]
    sys.path.insert(0, str(here.parent / "SingerHouse"))
    from site28 import transform

    def singer(x, y):
        return transform(sg["joints"]["placement"], (x, y, 0.12))

    for k, line in {
        "Nevsky": [(0.3, 1.39), (31.11, 1.39)],
        "Canal": [(31.11, 1.39), (29, -53.7)],
        "Court": [(12, -42.08), (12, -51.35)],
        "Passage": [(30.23, -48.302), (16.65, -47.722)],
    }.items():
        routes["SG17_" + k] = [singer(*p) for p in line]
    sys.path.insert(0, str(here.parent / "PeterPaulFortress"))
    from routes import checks, stairpoints

    paths, _ = checks()
    for k, (open_, a, b) in paths.items():
        if open_:
            routes["PF17_" + k] = [p[:2] + [13.5] for p in (a, b)]
    bridge = pf["joints"]["bridge"]
    routes["PF17_Shore"] = [bridge["approach_cm"], bridge["road_to_cm"]]
    assert all(
        len(line) >= 2 and all(len(q) == 3 for q in line) for line in routes.values()
    )
    print("ROUTES", len(routes))
    (cache / "plan.json").write_text(
        json.dumps(
            dict(
                snapshot=tag,
                trim=trim,
                routes=routes,
                stairs=stairpoints(),
                blocks={k: [a, b] for k, (ok, a, b) in paths.items() if not ok},
            ),
            indent=1,
        )
    )


if __name__ == "__main__":
    build(sys.argv[1])
