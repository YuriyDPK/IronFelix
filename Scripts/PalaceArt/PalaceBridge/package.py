"""Validate and fingerprint the deliverable. No Unreal Editor or city saves."""

import sys, itertools
from bridge import *


def sector(geo):
    validate_survey()
    info = read(geo)
    assert info["schema"] == "CI17.1" and info["frame"]["scale"] == 1
    s = info["bridges"]["Palace"]
    residual = [math.dist(our, their) for our, their in zip([world(-L / 2), world(L / 2)], s["xyz"])]
    assert len(residual) == 2 and max(residual) < 0.01 and s["width"] == 27.6
    return dict(
        schema=info["schema"],
        source="Docs/CityInfrastructure/Geography.json",
        sha256=sha(geo),
        design=s,
        delta_cm=residual,
        overlap_per_bank_cm=round((END - L / 2) * 100, 4),
    )


def bounds(items):
    def corners():
        for m in items.values():
            for a, b, h, yaw, pitch, scale in m["places"]:
                x, y = local(a, b)
                alpha, beta = map(math.radians, (yaw - YAW, pitch))
                co, si = math.cos(alpha), math.sin(alpha)
                for i, j, k in itertools.product(*zip(*m["bounds_cm"])):
                    along = i * scale * math.cos(beta) - k * math.sin(beta)
                    yield (
                        x + (along * co - j * si) / 100,
                        y + (along * si + j * co) / 100,
                        (h + i * scale * math.sin(beta) + k * math.cos(beta)) / 100,
                    )

    box = list(zip(*corners()))
    return [[round(fn(axis), 4) for axis in box] for fn in (min, max)]


def physical(pkg):
    return "Content/" + pkg[6:] + (".umap" if pkg == MAP else ".uasset")


def make(geo):
    coordinates = sector(geo)
    data = read(DOC / "layout.json")
    models = data["models"]
    stats = read(DOC / "mesh_stats.json")
    assert set(stats) == set(models)
    assert all(
        v["collision"] == stats[k]["hulls"]
        and abs(stats[k]["lods"][0] - v["triangles"]) < max(2, v["triangles"] * 0.005)
        for k, v in models.items()
    )
    assert data["map"] == MAP and data["pivots_cm"] == [world(a, 0, PIN) for a in (-29.3, 29.3)]
    assert abs(sum(data["bearing_span_m"]) - 248.5) < 0.001
    assert abs(z(END) - 0.054) < 0.001
    paths = read(DOC / "dependencies.json")
    assert set(r["path"] for r in models.values()) <= set(paths[MAP])
    packages = {
        str(p.relative_to(ROOT)): sha(p)
        for p in sorted((ROOT / "Content" / BASE[6:]).rglob("*"))
        if p.suffix in (".uasset", ".umap")
    }
    assert set(packages) == {physical(p) for p in paths if p.startswith(BASE + "/")}, set(packages) ^ {
        physical(p) for p in paths if p.startswith(BASE + "/")
    }

    def visit(todo):
        result = set()
        while todo:
            pkg = todo.pop()
            if pkg in result:
                continue
            result.add(pkg)
            todo.extend(paths[pkg])
        return {
            physical(p): sha(PROJECT / physical(p)) for p in sorted(result) if not p.startswith(BASE + "/")
        }

    city = visit(
        [p for p in paths if p.startswith(BASE + "/") and p != MAP]
        + ["/Game/Environment/Nevsky/BP_NevskyInstances"]
    )
    preview = {k: v for k, v in visit([MAP]).items() if k not in city}
    files = (
        [DOC / (key + ".json") for key in ("layout", "dependencies", "context", "legacy", "mesh_stats")]
        + sorted(SRC.glob("*.py"))
        + [DOC / "PB17.blend"]
    )
    count = {k: len(m["places"]) for k, m in models.items()}
    text = dict(
        schema="PB17.1",
        level=MAP,
        stage_target=MAIN,
        stage_script=str((SRC / "integrate.py").relative_to(ROOT)),
        infrastructure=coordinates,
        joins_cm=data["joins_cm"],
        pivots_cm=data["pivots_cm"],
        azimuth_ue_deg=YAW,
        closed_local_bounds_m=bounds(models),
        deck_length_m=END * 2,
        road_m=22,
        sidewalk_slab_m=2.86,
        placements="Docs/PalaceBridge1917/layout.json",
        legacy="Docs/PalaceBridge1917/legacy.json",
        models=len(models),
        pieces=sum(count.values()),
        actors=sum(1 if v > 4 else v for v in count.values()),
        instances=sum(v for v in count.values() if v > 4),
        hulls=sum(count[k] * s["hulls"] for k, s in stats.items()),
        triangles=[
            sum(count[k] * s["lods"][min(i, len(s["lods"]) - 1)] for k, s in stats.items())
            for i in range(3)
        ],
        packages=packages,
        dependencies=city,
        preview_only=preview,
        sources={str(p.relative_to(ROOT)): sha(p) for p in files},
    )
    return text


if __name__ == "__main__":
    manifest = DOC / "integration.json"
    if len(sys.argv) > 1:
        result = make(Path(sys.argv[1]))
        write(manifest, result)
        print({k: v for k, v in result.items() if not isinstance(v, dict)})
    else:
        result = read(manifest)
        for group in ("packages", "sources", "dependencies", "preview_only"):
            for file, digest in result[group].items():
                assert sha((ROOT if group in ("packages", "sources") else PROJECT) / file) == digest, file
        print(
            "PB17_PACKAGE_OK",
            len(result["packages"]),
            len(result["dependencies"]),
            len(result["preview_only"]),
        )
