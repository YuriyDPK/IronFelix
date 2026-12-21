"""Combine complete, infill manifests with explicit bridge joints without modifying a delivered generation."""

import json
import sys
from continuous_plan import HERE, ADDITIONS, BATCHES, roads, shore

SAVED = HERE.parents[2] / "Saved"


def revisions(code):
    if code == "X":
        from industrial_plan import replacements
        return replacements()
    if code == 'S':
        from southwest_plan import replacements
        return replacements()
    return {"FPadExtPN2_4"} if code == "V" else set()


def expected_keys(code):
    if code == "X":
        from industrial_plan import expected
        return expected()
    if code == 'S':
        from southwest_plan import expected
        return expected()
    if code == 'W':
        from density_plan import expected
        return expected()
    if code == 'V':
        from vasilyevsky_plan import expected
        return expected()
    if code == 'P':
        from peterside_plan import expected
        return expected()
    if code == 'T':
        from taurida_plan import expected
        return expected()
    if code == 'L':
        from liteiny_plan import expected
        return expected()
    if code == 'Z':
        from znamenskaya import expected
        return expected()
    # Derive the exact paving cells through the same deterministic tiler as Blender.
    from infill import paving

    from north_plan import tiles, divide

    keys = {k for k in ADDITIONS if k[4] in code}
    if code == "A":
        keys.add("FExtAArch")
    for part in code:
        keys.update(paving(lambda *_: None, roads(part), "FStreetExt" + part))
        if part == "A":
            continue
        keys.add("FExt" + part + "Bridge")
        if part == "B":
            keys.update(("FExtBGardens", "FExtBTrees"))
        if part == "C":
            keys.add("DGround13_0")
        land, water, banks = shore(part)
        for prefix, polys in [("FPadExt" + part, land), ("FStreetExt" + part + "Water", water)]:
            cells = {xy for r in polys for xy, _ in tiles([r])}
            if polys is land:
                cells.update(xy for line in banks for xy, _, _ in divide(line))
            keys.update(f"{prefix}{x}_{y}".replace("-", "N") for x, y in cells)
    return keys


def combine(stage):
    assert stage in BATCHES
    base = SAVED / "Infill/Build"
    out = SAVED / "Continuous" / stage / "Full"
    out.mkdir(exist_ok=True)
    full = {}
    manifest = dict(assets={})
    for code in [""] + list(BATCHES[: BATCHES.index(stage) + 1]):
        folder = SAVED / "Continuous" / code / "Build" if code else base
        current = json.loads((folder / "manifest.json").read_text())
        rows = json.loads((folder / "imported.json").read_text())
        assert {k: {a: b for a, b in cfg.items() if a != "path"} for k, cfg in rows.items()} == current[
            "assets"
        ]
        assert rows and full.keys() & rows.keys() == revisions(code)
        assert all(
            r["path"] == "/Game/Environment/Nevsky/Meshes/" + r["hash"][:12] + "/" + r["mesh"]
            for r in rows.values()
        )
        if not code:
            assert len(rows) == 554 and sum(k.startswith("FBlock") for k in rows) == 281
            manifest["palette"] = current["palette"]
        else:
            assert current["palette"] == manifest["palette"]
            assert expected_keys(code) == rows.keys(), "Partial sector or unknown geometry"
        if code == stage:
            previous = sorted(full)
        if "DGround13_0" in rows:
            replacement = rows.pop("DGround13_0")
            del current["assets"]["DGround13_0"]
            original = json.loads((SAVED / "Castle/Build/imported.json").read_text())["DGround13_0"]
            assert (
                replacement["location"] == original["location"]
                and 0 < replacement["hulls"] < original["hulls"]
            )
            (out / "shore.json").write_text(json.dumps(replacement, indent=2))
        if code == "P":
            from peterside_plan import PATCHES
            original = json.loads((SAVED / "Castle/Build/imported.json").read_text())
            changes = {}
            for key in sorted(PATCHES):
                patch = changes[key] = rows.pop(key)
                del current["assets"][key]
                assert patch["location"] == original[key]["location"], key
                assert 0 < patch["hulls"] < original[key]["hulls"], key
            (out / "trinity.json").write_text(json.dumps(changes, indent=2))
        if code == "V":
            quay = rows.pop("PQuay")
            del current["assets"]["PQuay"]
            original = json.loads((SAVED / "Palace/Build/imported.json").read_text())["PQuay"]
            pad = "FPadExtPN2_4"
            assert quay["location"] == original["location"] and quay["hulls"] == original["hulls"] > 0
            assert rows[pad]["location"] == full[pad]["location"] and rows[pad]["hulls"] > 0
            (out / "island.json").write_text(json.dumps(dict(PQuay=quay, prior_pad=full[pad]), indent=2))
        if code in ("S","X"):
            prior = {k: full[k] for k in sorted(revisions(code))}
            for k,old in prior.items():
                assert rows[k]["location"] == old["location"] and rows[k]["hulls"] > 0
            joints = out / "southwest.json"
            if code == "X":
                prior.update(json.loads(joints.read_text()))
            joints.write_text(json.dumps(prior, indent=2))
        full.update(rows)
        manifest["assets"].update(current["assets"])
    for filename, payload in [("manifest", manifest), ("imported", full), ("previous", previous)]:
        path = out / (filename + ".json")
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(payload, indent=2))
        temp.replace(path)
    print("EXTENSION", stage, len(previous), len(full))


if __name__ == "__main__":
    combine(sys.argv[1])
