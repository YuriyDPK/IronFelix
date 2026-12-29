"""Production source levels without test floor, daylight, spawn or cameras, in city world space."""

from collections import defaultdict
from pathlib import Path
import json, os
from layout import OUT, DEST

layers = {k: [k] for k in ("Terminal", "Halls", "Yard", "District", "Stock")}


def packages():
    return {name: DEST + "/Levels/LI_FS17_" + name for name in layers}


def groups(rows):
    result = defaultdict(list)
    for row in rows:
        k = row["id"]
        assert row["zone"] in layers and k != "Court"
        cell = (
            tuple(int(a // 9600) for a in row["at"][:2])
            if row["zone"] in ("Yard", "District")
            else (0, 0)
        )
        label = "FS17_{}_{}_{}_{}".format(k, row["zone"], *cell)
        result[label].append(row)
    return dict(result)


def assemble_layers(assets, bp):
    import unreal as ue
    from fs17_demo import tm, DEMO
    from sockets_fs import fittings

    editor = ue.get_editor_subsystem(ue.UnrealEditorSubsystem)
    level = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
    actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    library = ue.EditorAssetLibrary

    def guard(path):
        assert editor.get_editor_world().get_path_name().split(".")[0] == path, path

    guard(DEMO)
    rows = json.loads((OUT / "placement.json").read_text())
    summary = {}
    for name, path in packages().items():
        batch = groups(row for row in rows if row["zone"] in layers[name])
        ok = (
            level.load_level(path)
            if library.does_asset_exist(path)
            else level.new_level(path)
        )
        assert ok
        guard(path)

        def owned():
            guard(path)
            seen = {}
            for a in actors.get_all_level_actors():
                if "FS17Layer" in map(str, a.tags):
                    label = a.get_actor_label()
                    assert (
                        label in batch
                        and label not in seen
                        and label in map(str, a.tags)
                    ), label
                    seen[label] = a
                elif "FS17Node" not in map(str, a.tags):
                    assert not isinstance(
                        a,
                        (ue.StaticMeshActor, ue.CameraActor, ue.PlayerStart, ue.Light),
                    ), a
                    assert not a.get_component_by_class(ue.InstancedStaticMeshComponent)
            return seen

        existing = owned()
        if (
            not existing
            or os.getenv("FS17_REFRESH_DEMO") == "1"
            or os.getenv("FS17_REFRESH_LAYER") == name
        ):
            for label, items in batch.items():
                ref = assets[items[0]["id"]]
                loc = ue.Vector(*items[0]["at"])
                a = existing.get(label)
                if not a:
                    a = actors.spawn_actor_from_class(bp, loc, ue.Rotator(), False)
                    a.set_actor_label(label)
                    a.tags = [ue.Name("FS17Layer"), ue.Name(label)]
                a.modify()
                c = a.get_component_by_class(ue.InstancedStaticMeshComponent)
                c.modify()
                a.root_component.set_mobility(ue.ComponentMobility.STATIC)
                c.set_mobility(ue.ComponentMobility.STATIC)
                c.clear_instances()
                c.set_static_mesh(library.load_asset(ref["path"]))
                c.set_collision_profile_name(
                    "BlockAll" if ref["ucx"] else "NoCollision"
                )
                c.add_instances([tm(r) for r in items], False, True, False)
            fittings(layers[name], path, True)
            assert set(owned()) == set(batch)
            assert level.save_current_level()
            assert level.load_level(path)
        seen = owned()
        assert set(seen) == set(batch)
        for label, items in batch.items():
            c = seen[label].get_component_by_class(ue.InstancedStaticMeshComponent)
            assert c.get_instance_count() == len(items)
            ref = assets[items[0]["id"]]
            assert c.static_mesh == library.load_asset(ref["path"])
            assert str(c.get_collision_profile_name()) == (
                "BlockAll" if ref["ucx"] else "NoCollision"
            )
            for i, row in enumerate(items):
                t = c.get_instance_transform(i, True)
                e = tm(row)
                assert (t.translation - e.translation).length() < 0.1 and (
                    t.scale3d - e.scale3d
                ).length() < 0.0001, (label, i)
                assert (
                    abs(t.rotation.rotator().pitch - row["pitch"]) < 0.01
                    and abs((t.rotation.rotator().yaw - row["yaw"] + 180) % 360 - 180)
                    < 0.01
                ), (label, i)
        summary[name] = dict(
            nodes=fittings(layers[name], path, False),
            level=path,
            zones=layers[name],
            groups=len(batch),
            instances=sum(map(len, batch.values())),
            at=[0, 0, 0],
            yaw=0,
            scale=[1, 1, 1],
        )
        print("FS17 layer", name, summary[name])
    assert sum(a["instances"] for a in summary.values()) == len(rows) - 1
    (OUT / "layers.json").write_text(json.dumps(summary, indent=2))
