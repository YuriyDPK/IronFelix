"""Trace pre-existing city responsibilities by asset, id and transform. Offline, read-only."""

from tp_common import *


def prior():
    path = PROJECT / "Saved/Continuous/T/Build/imported.json"
    if not path.exists():
        return read(DOC / "prior.json")
    data = read(path)
    shell = data["FExtTPalace"]
    assert shell["path"].endswith("/SM_Nev_FExtTPalace")
    # Match the survey's east corner of the entrance court with the prior root.
    pt = read(DOC / "survey.json")["palace"][0]
    assert math.dist(shell["location"], world(*pt)) < 2
    raw = read(DOC / "layout.json")["models"]
    trees = [v[:2] for key, row in raw.items() if key.startswith("LindenOak") for v in row["places"]]
    groups = {}
    for key, item in data.items():
        if not (key.startswith("FExtT") and key.endswith("Trees")):
            continue
        origin = item["location"]
        overlap = []
        for i, v in enumerate(item["instances"]):
            a, b = origin[0] + v[0], origin[1] + v[1]
            x, y = local(a, b)
            if not (-106 < x < 94 and -114 < y < 58):
                continue
            nearest = min(math.dist(t, (a, b)) for t in trees)
            # Review all possible legacy plants in the plot. Preserve the rest of the ISM.
            overlap.append(
                dict(
                    slot_hint=i,
                    relative=v,
                    xyz_cm=[a, b, 0],
                    drawing_m=[round(x, 3), round(y, 3)],
                    nearest_new_m=round(nearest / 100, 2),
                )
            )
        if overlap:
            groups[key] = dict(asset=item["path"], location=origin, review_only=overlap)
    return dict(
        source=str(path.relative_to(PROJECT)),
        hash=sha(path),
        replace_after_match={"FExtTPalace": shell},
        keep={"FExtTGarden": data["FExtTGarden"]},
        tree_conflicts=groups,
    )


def graph(tree, level):
    todo = [level]
    seen = set()
    while todo:
        path = todo.pop()
        if path not in seen:
            seen.add(path)
            todo.extend(tree[path])
    return sorted(seen)


def packages(tree, level):
    ours, shared = {}, {}
    for pkg in graph(tree, level):
        assert pkg.startswith("/Game/")
        private = pkg.startswith(BASE + "/")
        file = (
            "Content/" + pkg[6:] + (".umap" if pkg in [ENSEMBLE, INTERIORS, PREVIEW_LEVEL] else ".uasset")
        )
        (ours if private else shared)[file] = sha((ROOT if private else PROJECT) / file)
    return dict(packages=ours, shared=shared)


def check_integration(tag):
    assert tag in ("Exterior", "Interiors")
    m = read(DOC / (tag + ".json"))
    assert m["frame"] == validate_frame()
    assert m["ci_sha256"] == sha(PROJECT / "Docs/Historical/FullCity/CI17.json")
    for key, root in [("packages", ROOT), ("shared", PROJECT)]:
        for path, h in m[key].items():
            assert path.startswith("Content/") and ".." not in Path(path).parts
            assert sha(root / path) == h, path
    assert m["level"] == (ENSEMBLE if tag == "Exterior" else INTERIORS)
    assert m["sources"] == sha(DOC / "Sources.md")
    assert m["survey"] == sha(DOC / "survey.json")
    assert m["geometry"] == sha(DOC / "layout.json")
    assert m["blend"] == sha(DOC / "TP17.blend")
    for name, digest in m["generator"].items():
        assert Path(name).name == name and sha(SRC / name) == digest, name
    return m


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        m = check_integration(sys.argv[1])
        print("TP17_ONLY", m["level"], len(m["packages"]), len(m["shared"]))
    else:
        d = prior()
        write(DOC / "prior.json", d)
        print({k: len(v["review_only"]) for k, v in d["tree_conflicts"].items()})
