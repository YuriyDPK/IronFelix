"""Private package closure, hashing and non-destructive preflight for the integration owner."""

import functools
from pf_common import *

inputs = (
    "Sources.md",
    "Existing.json",
    "PF17.blend",
    "layout.json",
    "Stations.json",
    "mesh_stats.json",
    "dependencies.json",
    "Plan.svg",
    "Suvorin.json",
    "Suvorin.svg",
)
requires = {
    "Works": [],
    "Settlement": ["Works"],
    "Sheds": ["Works"],
    "HLOD": ["Works"],
    "Admin": ["Works"],
    "Shops": ["Works"],
    "Motion": ["Works", "Shops"],
    "Effects": ["Works", "Shops", "Sheds"],
    "People": ["Works", "Settlement", "Shops"],
    "Winter": [],
}
source_files = (
    "pf_common",
    "model",
    "office",
    "load_test",
    "assembly",
    "crew",
    "axis",
    "paths",
    "effects",
    "finishes",
    "motion",
    "survey",
    "historical",
    "place",
    "editor",
    "study",
    "runner",
    "play",
    "check_source",
)


def graph(tree, level):
    todo = [level]
    seen = set()
    while todo:
        pkg = todo.pop()
        assert pkg.startswith("/Game/") and ".." not in Path(pkg).parts and not pkg.startswith(MAIN), pkg
        if pkg not in seen:
            seen.add(pkg)
            todo.extend(tree[pkg])
    return sorted(seen)


@functools.lru_cache(maxsize=None)
def digest(path):
    assert path.is_file(), path
    with path.open("rb") as f:
        assert not f.read(50).startswith(b"version https://git-lfs"), path
    return sha(path)


def packages(tree, level):
    ours, shared = {}, {}
    for pkg in graph(tree, level):
        private = pkg.startswith(BASE + "/")
        file = "Content/" + pkg[6:] + (".umap" if pkg in LEVELS.values() else ".uasset")
        (ours if private else shared)[file] = digest((ROOT if private else PROJECT) / file)
    return dict(packages=ours, shared=shared)


def validate(tag):
    assert tag in LEVELS
    m = read(DOC / (tag + ".json"))
    assert m["frame"] == validate_frame() and m["level"] == LEVELS[tag] and m["requires"] == requires[tag]
    assert m["transform"] == [0, 0, 0, 0, 0, 0, 1, 1, 1]
    assert m["preview_only"] == (tag == "Winter")
    for k in inputs:
        assert digest(DOC / k) == m["evidence"][k], k
    for k in source_files:
        assert digest(SRC / (k + ".py")) == m["generator"][k], k
    closure = packages(read(DOC / "dependencies.json"), m["level"])
    for k in ("packages", "shared"):
        assert m[k] == closure[k], k
    assert m["actors"] == read(DOC / ("actors_" + tag + ".json"))
    return m


def prepare(tags):
    # Rebuild no assets here. Only the coordinator may resolve overlaps with sheet B.
    tags = list(dict.fromkeys(tags))
    assert tags and "Winter" not in tags and all(s in LEVELS for s in tags)
    existing = read(DOC / "Existing.json")
    assert existing["ci"] == digest(PROJECT / "Docs/Historical/FullCity/CI17.json")
    assert existing["source"] == digest(PROJECT / "Scripts/Petrograd/Nevsky/industrial_b.json")
    import_file = PROJECT / "Saved/Continuous/X/Build/imported.json"
    if import_file.exists():
        assert existing["industrial_import_sha256"] == digest(import_file), "Reconcile new city registry"
    accept = {}
    order = []
    for tag in requires:
        if tag in tags:
            assert set(requires[tag]) <= set(order)
            m = validate(tag)
            accept.update(m["packages"])
            order.append(tag)
    actions = []
    for k, v in sorted(accept.items()):
        dest = PROJECT / k
        if dest.exists():
            assert digest(dest) == v, ("different destination", k)
        actions.append(
            dict(file=k, sha256=v, operation="reuse" if dest.exists() else "transfer_after_review")
        )
    plan = dict(
        mode="review_only",
        levels=[LEVELS[s] for s in order],
        transform="identity",
        initial_visible=[LEVELS[s] for s in order if s != "HLOD"],
        distant_only=[LEVELS["HLOD"]] if "HLOD" in order else [],
        mutually_exclusive=(
            [[LEVELS["Sheds"], LEVELS["HLOD"]]] if "HLOD" in order and "Sheds" in order else []
        ),
        requires_before_visit={
            area: [LEVELS[s] for s in layers]
            for area, layers in {
                "yard": ["Works", "Sheds"],
                "office": ["Works", "Admin"],
                "workshops": ["Works", "Shops"],
                "housing": ["Works", "Settlement"],
            }.items()
        },
        files=actions,
        replace_automatically=[],
        review=existing["blocks"],
        connections=existing["seams_cm"],
        tracks=existing["tracks"],
        notes=[
            "resolve road, snow, canal, tree and rail conflicts before placement",
            "keep LS bound in Motion",
            "HLOD replaces Sheds at long range, never display both",
            "Admin needed before opening office to pawn",
            "load Works before spawning",
            "preserve FactoryChurch and unrelated lots",
        ],
    )
    write(OUT / "handoff.json", plan)
    print("PF17 preflight", order, len(actions), "private packages. Shared city unchanged.")
    return plan


if __name__ == "__main__":
    import sys

    prepare(sys.argv[1:] or [k for k in LEVELS if k != "Winter"])
