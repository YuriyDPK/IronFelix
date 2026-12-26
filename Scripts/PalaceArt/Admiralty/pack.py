"""Package only manifest-selected assets, source and original renders for local handoff."""

import json
import zipfile
from handoff import audit, src, root, out, require, sha


def main():
    data, summary = audit()
    files = [src / f.name for f in (*src.glob("*.py"), *src.glob("*.json"))]
    files.extend((root / "Docs/Historical").glob("Admiralty*.md"))
    files.extend(
        out / name
        for name in (
            "layout.json",
            "lods.json",
            "validation.json",
            "scene.sha256",
            "Admiralty1917.blend",
            "Tower.blend",
            "tower.json",
            "Renders/views.json",
        )
    )
    tower = json.loads((out / "tower.json").read_text())
    require(
        tower["source"] == data["blend_sha256"]
        and tower["sha256"] == sha(out / "Tower.blend"),
        "Stale study",
    )
    for key in ("Gate", "Tower", "Portico", "Neva", "Court"):
        files.append(out / "Renders" / (key + ".png"))
    for name in ("dial", "rear", "vane", "view"):
        detail = out / "Lantern" / (name + ".png")
        if detail.is_file():
            files.append(detail)
    for m in data["models"].values():
        for level in [m, *m.get("detail", [])]:
            f = out / level["file"]
            files.extend([f, f.with_suffix(".sha256")])
    paths = sorted(set(files))
    require(len(paths) == len(files), "Duplicate path")
    target = out / "AD17-1917.zip"
    tmp = target.with_suffix(".partial")
    with zipfile.ZipFile(
        tmp, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=2
    ) as z:
        for f in paths:
            name = f.relative_to(root).as_posix()
            require(
                f.is_file()
                and f.resolve() == f
                and name.startswith(
                    (
                        "Docs/Historical/Admiralty",
                        "Scripts/PalaceArt/Admiralty/",
                        "Saved/Admiralty/",
                    )
                ),
                name,
            )
            z.write(f, name)
        z.writestr(
            "SHA256SUMS",
            "".join(f"{sha(f)}  {f.relative_to(root).as_posix()}\n" for f in paths),
        )
    with zipfile.ZipFile(tmp) as z:
        require(z.testzip() is None, "Archive CRC")
        require(
            sum(p.endswith(".fbx") for p in z.namelist())
            == summary["models"] + summary["custom_lods"],
            "Missing model",
        )
    tmp.replace(target)
    target.with_suffix(".sha256").write_text(sha(target) + "  " + target.name + "\n")
    print("AD17_PACKAGE", len(paths), target.stat().st_size, sha(target))


if __name__ == "__main__":
    main()
