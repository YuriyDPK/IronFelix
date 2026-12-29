"""Run in the coordinator's UE context. Collect only the approved production layers."""

import hashlib

td = docs / "Trio"
K = read(td / "KC17.json")
M = read(docs / "Mikhailovsky/integration.json")
S = read(docs / "SaviorOnBlood/manifest.json")
levels = {
    "KC17": [K["level"]],
    "MP17": [M["level"]],
    "SB17": [v["level"] for v in S["source_levels"].values()],
}
old = {
    "NEV_" + k: (r["path"], r["location"])
    for k, r in (
        K["replace_by_id"] | read(docs / "Mikhailovsky/survey.json")["legacy"]
    ).items()
}
for k, r in S["legacy"].items():
    if "NEV_" + k not in old:
        old["NEV_" + k] = (r["mesh"], r["pivot"])


def inventory():
    rows = {}
    for name, a in actors.items():
        if name not in descs:
            continue
        row = snap(a, extra=name in old or "Tree" in name or "Grove" in name)
        if not row:
            continue
        row.update(guid=descs[name].guid.export_text(), tags=list(map(str, a.tags)))
        rows[name] = row
    dump(out / "before.json", rows)
    for k, (path, pivot) in old.items():
        row = rows[k]
        assert row["mesh"].split("/")[-1] == path.split("/")[-1], k
        assert math.dist(row["actor"][:3], pivot) < 1, k
    print("UNION_PRIOR", len(old))


if mode == "read":
    extract()
    load_city()
    inventory()
    print("UNION_DONE", mode)
else:
    layout = read(td / "Site.json")
    assert set(layout["legacy"]) == set(old)
    assert layout["levels"] == levels
    source_file = cache / layout["snapshot"] / "sources.json"
    if not source_file.is_file():
        extract()
        source_file = out / "sources.json"
    src_rows = read(source_file)
    assert (
        hashlib.sha256(json.dumps(src_rows, sort_keys=True).encode()).hexdigest()
        == layout["snapshot_sha256"]
    )
    from runpy import run_path

    cluster = run_path(str(here.parent / "Trio/clusters.py"))
    variants = cluster["prepare"](src_rows, mode == "apply")
    dump(out / "variants.json", variants)
    load_city()
    exec((here / "place.py").read_text(), globals())
