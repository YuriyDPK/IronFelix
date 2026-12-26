"""Package only manifest-selected assets, source and original renders for local handoff."""

import json
import zipfile
from handoff import audit, src, root, out, require, sha


def main():
    data, summary = audit()
    files = [src / f.name for f in (*src.glob("*.py"), *src.glob("*.json"))]
    files.extend((root / "Docs/Historical").glob("NewHermitage*.md"))
    files.append(root / "Docs/Historical/NewHermitagePhotos.json")
    files.extend(
        out / name
        for name in (
            "layout.json",
            "lods.json",
            "validation.json",
            "scene.sha256",
            "NewHermitage1917.blend",
            "Renders/views.json",
        )
    )
    files.extend(
        out / "Tiles" / name
        for name in data["shared_tiles"]
        if name.startswith("T_NH17_")
    )
    views = json.loads((out / "Renders/views.json").read_text())
    require(len(views) == 5, "Expected five registered views")
    for key in views:
        files.append(out / "Renders" / (key + ".png"))
    for m in data["models"].values():
        for level in [m, *m.get("detail", [])]:
            f = out / level["file"]
            files.extend([f, f.with_suffix(".sha256")])
    paths = sorted(set(files))
    require(len(paths) == len(files), "Duplicate path")
    target = out / "NH17-1917.zip"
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
                        "Docs/Historical/NewHermitage",
                        "Scripts/PalaceArt/NewHermitage/",
                        "Saved/NewHermitage/",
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
    print("NH17_PACKAGE", len(paths), target.stat().st_size, sha(target))


if __name__ == "__main__":
    main()
