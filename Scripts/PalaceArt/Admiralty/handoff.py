"""Audit the offline kit and group ISMs. No editor imports and no map writes."""

import hashlib
import json
import math
from pathlib import Path
import re

src = Path(__file__).resolve().parent
root = src.parents[2]
out = root / "Saved/Admiralty"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def stamp(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()[:16]


def require(test, info):
    if not test:
        raise ValueError(f"AD17: {info}")


def groups(data):
    batches = {}
    for key, m in data["models"].items():
        if key == "Shell":
            continue
        for p in m["places"]:
            cell = (
                "Tower"
                if m["pinned"] and key.startswith("Lantern")
                else "Body"
                if m["pinned"]
                else f"Cell_{math.floor(p[0] / 19200)}_{math.floor(p[1] / 19200)}"
            )
            label = f"AD17_{cell}_{key}"
            batches.setdefault(label, dict(key=key, points=[]))["points"].append(p)
    return batches


def audit(project=None):
    path = out / "layout.json"
    data = json.loads(path.read_text())
    spec = json.loads((src / "survey.json").read_text())
    require(all(data[k] == v for k, v in spec.items()), "stale survey")
    require(
        data["replacements"] == ["NEV_PAdmiralty"]
        and data["shared_PA17_instances"] == [],
        "ownership",
    )
    validation = json.loads((out / "validation.json").read_text())
    require(
        validation["sha256"] == sha(path)
        and validation["clear_rays"] == 45
        and validation["positive_rays"] == 10
        and validation["models"] == len(data["models"])
        and validation["worst_extent_m"] < 0.001,
        "verify.py must pass for this export",
    )
    for rel, value in data["dependencies"].items():
        common = rel.startswith("Scripts/Petrograd/Nevsky/")
        require(common or rel.startswith("Scripts/PalaceArt/Admiralty/"), rel)
        base = project if (project and common) else root
        require(sha(base / rel) == value, rel)
    if project:
        for name, value in data["shared_tiles"].items():
            f = project / "Saved/Art/Tiles" / name
            if name == "means.json":
                f = project / "Saved/Art" / name
            if name == "palette.py":
                f = project / "Scripts/PalaceArt" / name
            require(sha(f) == value, name)
    require(sha(out / "Admiralty1917.blend") == data["blend_sha256"], "scene integrity")
    require(
        data["models"]["Shell"]["places"]
        == [[*spec["original"]["xyz_cm"], 0, 1, 1, 1]],
        "old origin",
    )
    width = 0
    for k, m in data["models"].items():
        f = out / m["file"]
        require(re.fullmatch(r"[A-Za-z0-9]+", k) and m["name"] == "SM_AD17_" + k, k)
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
            if k.startswith(("Element", "Fame", "Nymphs", "Mask"))
            or k
            in {
                "Warrior",
                "Frieze",
                "Navigation",
                "Industry",
                "Science",
                "Trophies",
                "LanternRearRelief",
            }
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
    print("AD17_HANDOFF", audit()[1])
