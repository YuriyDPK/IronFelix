"""Read-only Unreal commandlet. Inventory complete world, including unloaded cells."""

import unreal as u, json
from pathlib import Path

out = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir())) / "Streaming"
lv = u.get_editor_subsystem(u.LevelEditorSubsystem)
assert lv.load_level("/Game/Maps/Petrograd/Main/Petrograd_Blockout")
wp = u.WorldPartitionBlueprintLibrary
desc = wp.get_actor_descs()
wp.load_actors([a.guid for a in desc])
registry = u.AssetRegistryHelpers.get_asset_registry()
packages = {str(a.actor_package) for a in desc}
options = u.AssetRegistryDependencyOptions(
    include_hard_package_references=True, include_soft_package_references=False
)
refs = {
    p: sorted(set(map(str, registry.get_dependencies(p, options) or [])) & packages - {p})
    for p in packages
}
(out / "refs.json").write_text(json.dumps({k: v for k, v in refs.items() if v}, indent=1))
print("IF_HARD", len(packages), sum(map(len, refs.values())))


def prop(a, name):
    try:
        return a.get_editor_property(name)
    except Exception:
        return None


db = {}


def convex_count(mesh):
    # Some editor APIs return -1 in commandlets. Preserve unknown as null.
    agg = prop(prop(mesh, "body_setup"), "agg_geom")
    shapes = prop(agg, "convex_elems")
    return len(shapes) if shapes is not None else None


for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors():
    key = next((str(t)[7:] for t in a.tags if str(t).startswith("NEV_ID_")), a.get_actor_label())
    o, extent = a.get_actor_bounds(False)
    layer = prop(a, "hlod_layer")
    row = dict(
        cls=a.get_class().get_name(),
        spatial=prop(a, "is_spatially_loaded"),
        grid=str(prop(a, "runtime_grid")),
        auto=prop(a, "enable_auto_lod_generation"),
        layer=layer.get_path_name() if layer else None,
        position=[round(k / 100, 2) for k in (o.x, o.y, o.z)],
        bounds=[round(k * 0.02, 2) for k in (extent.x, extent.y, extent.z)],
        parts=[],
    )
    for sm in a.get_components_by_class(u.StaticMeshComponent):
        m = sm.static_mesh
        if not m:
            continue
        row["parts"].append(
            dict(
                name=m.get_name(),
                path=m.get_path_name(),
                nanite=prop(m, "nanite_settings").enabled,
                instances=(
                    sm.get_instance_count() if isinstance(sm, u.InstancedStaticMeshComponent) else 1
                ),
                materials=sm.get_num_materials(),
                shadow=prop(sm, "cast_shadow"),
                lods=[m.get_num_triangles(i) for i in range(m.get_num_lods())],
                collision=str(sm.get_collision_enabled()),
                hulls=convex_count(m),
            )
        )
    db[key] = row
(out / "audit.json").write_text(json.dumps(db, indent=1))
print("IF_AUDIT", len(db))
print("IF_LAYERS", [p for p in u.EditorAssetLibrary.list_assets("/Game/Maps") if "HLOD" in p][:6])
