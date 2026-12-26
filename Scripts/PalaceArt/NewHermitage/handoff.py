"""Audit the offline kit and group ISMs. No editor imports and no map writes."""

import hashlib
import json
import math
from pathlib import Path
import re

src = Path(__file__).resolve().parent
root = src.parents[2]
out = root / "Saved/NewHermitage"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def stamp(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()[:16]


def require(test, info):
    if not test:
        raise ValueError(f"NH17: {info}")


def groups(data):
    batches = {}
    for key, m in data["models"].items():
        if key == "Shell":
            continue
        for p in m["places"]:
            cell = f"Cell_{math.floor(p[0] / 19200)}_{math.floor(p[1] / 19200)}"
            label = f"NH17_{cell}_{key}"
            batches.setdefault(label, dict(key=key, points=[]))["points"].append(p)
    return batches


def audit(project=None):
    path = out / "layout.json"
    data = json.loads(path.read_text())
    spec = json.loads((src / "survey.json").read_text())
    require(all(data[k] == v for k, v in spec.items()), "stale survey")
    require(
        data["replacements"] == ["NEV_PNew"]
        and sum(len(q) for q in data["shared_PA17_instances"].values()) == 566,
        "ownership",
    )
    validation = json.loads((out / "validation.json").read_text())
    require(
        validation["sha256"] == sha(path)
        and validation["clear_rays"] == 54
        and validation["positive_rays"] == 11
        and validation["stair_samples"] == 48
        and validation["models"] == len(data["models"])
        and validation["worst_extent_m"] < 0.001,
        "verify.py must pass for this export",
    )
    for rel, value in data["dependencies"].items():
        common = rel.startswith("Scripts/Petrograd/Nevsky/")
        require(common or rel.startswith("Scripts/PalaceArt/NewHermitage/"), rel)
        base = project if (project and common) else root
        require(sha(base / rel) == value, rel)
    for filename, digest in data["shared_tiles"].items():
        if filename.startswith("T_NH17_"):
            require(
                re.fullmatch(r"T_NH17_Polished_(C|N|ORM)\.png", filename)
                and sha(out / "Tiles" / filename) == digest,
                filename,
            )
    if project:
        from collections import Counter

        live = json.loads((project / "Saved/Art/Fbx/layout.json").read_text())
        baseline = json.loads(
            (project / "Saved/Palace/Build/imported.json").read_text()
        )["PNew"]
        for key, field in [
            ("hash", "sha256"),
            ("location", "xyz_cm"),
            ("hulls", "ucx"),
            ("path", "path"),
        ]:
            require(baseline[key] == spec["original"][field], key)

        def signature(pt):
            return tuple(round(x, 5) for x in pt)

        for key, pts in data["shared_PA17_instances"].items():
            known = Counter(signature(q) for q in live[key]["placements"])
            selected = Counter(signature(q) for q in pts)
            require(all(n == 1 and known[q] == 1 for q, n in selected.items()), key)
        for name, value in data["shared_tiles"].items():
            if name.startswith("T_NH17_"):
                continue
            f = project / "Saved/Art/Tiles" / name
            if name == "means.json":
                f = project / "Saved/Art" / name
            if name == "palette.py":
                f = project / "Scripts/PalaceArt" / name
            require(sha(f) == value, name)
    require(
        sha(out / "NewHermitage1917.blend") == data["blend_sha256"], "scene integrity"
    )
    require(
        data["models"]["Shell"]["places"]
        == [[*spec["original"]["xyz_cm"], 0, 1, 1, 1]],
        "old origin",
    )
    models = data["models"]
    atlases = [models[f"Atlas{i:02}"] for i in range(1, 11)]
    require(len(set(m["geometry"] for m in atlases)) == 10, "duplicate atlantes")
    require(
        all(len(m["places"]) == 1 and m["slots"] == ["GraniteDark"] for m in atlases),
        "granite",
    )
    require(
        len(data["checks"]["gallery_contacts"]) == 4
        and all(c["offset_m"] < 0.003 for c in data["checks"]["gallery_contacts"]),
        "PSmall",
    )
    width = 0
    for k, m in data["models"].items():
        f = out / m["file"]
        require(re.fullmatch(r"[A-Za-z0-9]+", k) and m["name"] == "SM_NH17_" + k, k)
        require(
            f.resolve().is_relative_to((out / "Fbx").resolve()) and f.stem == m["name"],
            k,
        )
        require(sha(f) == m["sha256"] and re.fullmatch("[a-f0-9]{16}", m["hash"]), k)
        require(
            m["places"]
            and m["triangles"] > 0
            and m["slots"]
            and set(m["slots"]) <= data["materials"].keys(),
            k,
        )
        require((k == "Shell") == (m["collision"] > 0) == m["nanite"], k)
        require(
            m["nanite"]
            or all(0 < ratio <= 1 and 0 < screen <= 1 for ratio, screen in m["lod"]),
            k,
        )
        for p in m["places"]:
            require(
                len(p) == 7 and all(math.isfinite(x) for x in p) and min(p[4:]) > 0, k
            )
        width += f.stat().st_size
    lods = json.loads((out / "lods.json").read_text())
    require(lods["layout"] == sha(path), "Stale LOD manifest")
    require(
        set(lods["parts"])
        == {
            k
            for k in data["models"]
            if data["models"][k]["lod"] and data["models"][k]["triangles"] >= 1600
        },
        "Missing sculpture LODs",
    )
    for k, levels in lods["parts"].items():
        m = data["models"][k]
        require(
            len(levels) == 2
            and 0 < levels[1]["triangles"] < levels[0]["triangles"] < m["triangles"],
            k,
        )
        for level in levels:
            f = out / level["file"]
            require(
                f.resolve().is_relative_to((out / "LOD").resolve())
                and f.suffix == ".fbx"
                and sha(f) == level["sha256"]
                and level["extent_error_m"] < 0.12,
                k,
            )
            width += f.stat().st_size
        m["detail"] = levels
    return data, dict(
        custom_lods=len(lods["parts"]) * 2,
        fbx_bytes=width,
        models=len(data["models"]),
        groups=len(groups(data)),
        **data["counts"],
    )


if __name__ == "__main__":
    print("NH17_HANDOFF", audit()[1])
