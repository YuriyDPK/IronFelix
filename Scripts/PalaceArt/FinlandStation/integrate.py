"""Coordinator adapter. No map loading, actor replacement, deletion or saving."""

from pathlib import Path

import hashlib, json, sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from layout import ROOT, DOC, DEST, DEMO, OUT
from layers import groups, packages

MAIN = "/Game/Maps/Petrograd/Main/Petrograd_Blockout"


def plan():
    doc = json.loads((DOC / "manifest.json").read_text())
    assert doc["demo"] == DEMO
    for p, sha in {**doc["packages"], **doc["inputs"]}.items():
        file = (ROOT / p).resolve()
        assert (
            ROOT in file.parents
            and hashlib.sha256(file.read_bytes()).hexdigest() == sha
        ), p

    assert len(doc["joins"]["tracks_cm"]) == 6
    assert len(doc["joins"]["routes_cm"]) == len(doc["checks"]["clear_corridors"])
    assert json.loads((DOC / "interfaces.json").read_text()) == doc["joins"]
    for row in doc["placements"]:
        assert doc["assets"][row["id"]]["path"].startswith(DEST + "/Meshes/")
    batches = groups(doc["placements"])
    assert sum(map(len, batches.values())) + 1 == doc["checks"]["instances"]
    assert packages() == {k: v["level"] for k, v in doc["source_levels"].items()}
    assert len(batches) == sum(v["groups"] for v in doc["source_levels"].values())
    return doc, batches


def write_transfer():
    doc, batches = plan()
    # Only the source levels and their dependencies. Exclude unused revisions and demo scaffolding.
    paths = {item["level"] for item in doc["source_levels"].values()}
    paths.add(doc["template"])
    for items in batches.values():
        row = doc["assets"][items[0]["id"]]
        paths.add(row["path"])
        paths.update(row["materials"])
    tile_names = {
        doc["materials"]["spec"][t][0]
        for k, r in doc["assets"].items()
        if k != "Court"
        for t in r["slots"]
    }
    paths.update(
        DEST + "/Materials/" + Path(key).stem
        for key in doc["materials"]["files"]
        if key.split("_")[2] in tile_names
    )
    paths = {
        "Content/" + p[6:] + (".umap" if "/Levels/" in p else ".uasset") for p in paths
    }
    assert paths.issubset(doc["packages"])
    assert not any("/Demo/" in p or p.endswith("/SM_FS17_Court.uasset") for p in paths)
    transfer = dict(
        levels=doc["source_levels"],
        keep=doc["legacy"],
        policy=doc["policy"],
        joins=doc["joins"],
        requires=doc["dependent_on"],
        practical_lights_cm=doc["practical_lights_cm"],
        trains=json.loads((DOC / "rail.json").read_text()),
        packages={p: doc["packages"][p] for p in sorted(paths)},
        meshes={k: asset["path"] for k, asset in doc["assets"].items() if k != "Court"},
        batches=batches,
    )
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT / "integration.json").write_text(json.dumps(transfer, indent=2))
    print(
        "FS17 dry run",
        len(batches),
        "batches",
        len(doc["placements"]),
        "placements",
        len(paths),
        "files",
    )
    return transfer


def check_loaded_sector():
    """Read-only preflight for the coordinator after WP loading. No navigation or saving."""
    import unreal as ue

    transfer = write_transfer()
    editor = ue.get_editor_subsystem(ue.UnrealEditorSubsystem)
    assert editor.get_editor_world().get_path_name().split(".")[0] == MAIN
    descriptors = list(ue.WorldPartitionBlueprintLibrary.get_actor_descs())
    actors = ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors()
    result = {}
    for k, item in transfer["keep"].items():
        label = "NEV_" + k
        (desc,) = [x for x in descriptors if str(x.label) == label]
        (actor,) = [a for a in actors if a.get_actor_label() == label]
        assert item["tag"] in map(str, actor.tags) and "Nevsky_Manual" not in map(
            str, actor.tags
        )
        mesh = actor.static_mesh_component.static_mesh
        assert mesh.get_name() == item["mesh"]
        assert mesh.get_path_name().split(".")[0] == item["path"]
        assert (actor.get_actor_location() - ue.Vector(*item["pivot"])).length() < 1
        result[k] = str(desc.guid)
    return result


if __name__ == "__main__":
    write_transfer()
