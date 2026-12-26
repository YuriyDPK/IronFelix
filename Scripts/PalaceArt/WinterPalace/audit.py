"""Cross-check saved assets, the active geometry and a matching pair of Metal captures."""

import json, re, ast, hashlib
from pathlib import Path
import argparse

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "Saved/WinterPalace/Exterior"
UE = ROOT / "Content/Environment/PalaceArt/WinterPalace"


def verify():
    doc = json.loads((OUT / "layout.json").read_text())
    pkgs = json.loads((OUT / "placed.json").read_text())
    assert len(set(pkgs.values())) == len(pkgs)
    for name, value in pkgs.items():
        assert name == "NEV_PWinter" or name.startswith(("PA17_", "WP17_South_"))
        assert value.startswith(
            "/Game/__ExternalActors__/Maps/Petrograd/Main/Petrograd_Blockout/"
        )
        assert (ROOT / "Content" / (value[6:] + ".uasset")).is_file(), value
    text = (OUT / "exterior.log").read_text(errors="replace")
    for s in ("WP17_WALLS_OK", "WP17_PASSAGE_OK", "WP17_SAVED False", "OTHER_DIRTY 0"):
        assert s in text, s
    levels = {
        key: ast.literal_eval(nums)
        for key, nums in re.findall(r"WP17_LEVELS (\w+) (\[.*?\])", text)
    }
    assert set(levels) == {
        key
        for key, model in doc["models"].items()
        if model["triangles"] >= 850 and len(model["places"]) >= 6
    }, "Missing or unexpected LOD family"
    clustered = dict(re.findall(r"WP17_CLUSTERS (\w+) (\d+)", text))
    assert set(clustered) == {
        "Street",
        "Piano",
        "Composite",
        "Attic",
        "Rect",
        "Segmental",
        "Rail",
    }
    total = [0] * 4
    for key, m in doc["models"].items():
        src = (
            UE
            / "Meshes"
            / (m["hash"] + ("_UCX" if key == "Shell" else ""))
            / (m["name"] + ".uasset")
        )
        assert src.is_file(), src
        if key in levels:
            assert (UE / "Distance/v1" / m["hash"] / src.name).is_file()
            assert key != "Shell" and len(levels[key]) == 4
            assert levels[key][0] == m["triangles"] and levels[key][-1] > 0
            assert all(a > b for a, b in zip(levels[key], levels[key][1:]))
        if key in clustered:
            assert (UE / "Distance/Clusters1" / m["hash"] / src.name).is_file()
            assert int(clustered[key]) == levels[key][0]
        if key != "Shell":
            for i, n in enumerate(levels.get(key, [m["triangles"]] * 4)):
                total[i] += n * len(m["places"])
    assert sum(doc["legacy"].values()) == 3381 and "Crest" not in doc["models"]
    result = dict(
        actors_saved=len(pkgs),
        levels=levels,
        nanite_variants=sorted(clustered),
        triangle_limits_without_shell=total,
        layout_sha256=hashlib.sha256((OUT / "layout.json").read_bytes()).hexdigest(),
    )
    (OUT / "packages.json").write_text(json.dumps(result, indent=2))
    print("WP17_VERIFIED", len(pkgs), len(levels), total)


def pair(old, new):
    a, b = OUT / old, OUT / new
    assert a != b
    assert (a / "cameras.json").read_bytes() == (b / "cameras.json").read_bytes()

    def profile(p):
        return sorted(
            l
            for l in (p / "GameUserSettings.ini").read_text().splitlines()
            if l.startswith("sg.")
        )

    assert profile(a) == profile(b)
    rows = {}
    for folder in (a, b):
        log = (folder / "game.log").read_text(errors="replace")
        assert "-RenderOffScreen" in log and "Apple M4" in log
        record = json.loads((folder / "summary.json").read_text())
        assert set(record) == {"South", "North", "Court"}
        for view, item in record.items():
            assert item["frames"] == 360
            assert (folder / (view + ".png")).stat().st_size > 10000
            rows.setdefault(view, {})[folder.name] = item
    for view, values in rows.items():
        print(
            view,
            [
                (
                    n,
                    *(
                        v[k]
                        for k in (
                            "fps",
                            "FrameTime",
                            "GPUTime",
                            "p95_ms",
                            "PhysicalUsedMB",
                            "over_60fps_budget",
                        )
                    ),
                )
                for n, v in values.items()
            ],
        )
    (OUT / "performance.json").write_text(json.dumps(rows, indent=2))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--compare", nargs=2)
    args = cli.parse_args()
    verify()
    if args.compare:
        pair(*args.compare)
