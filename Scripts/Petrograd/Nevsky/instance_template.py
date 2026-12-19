"""One editor-created Blueprint to serialize repeated meshes as ISM components."""

import unreal as u

path = "/Game/Environment/Nevsky"
name = "BP_NevskyInstances"
lib = u.EditorAssetLibrary
if not lib.does_asset_exist(path + "/" + name):
    factory = u.BlueprintFactory()
    factory.set_editor_property("parent_class", u.Actor)
    bp = u.AssetToolsHelpers.get_asset_tools().create_asset(name, path, u.Blueprint, factory)
    sub = u.get_engine_subsystem(u.SubobjectDataSubsystem)
    handles = sub.k2_gather_subobject_data_for_blueprint(bp)
    params = u.AddNewSubobjectParams(
        parent_handle=handles[0], new_class=u.InstancedStaticMeshComponent, blueprint_context=bp
    )
    handle, err = sub.add_new_subobject(params)
    if str(err):
        raise RuntimeError(str(err))
    u.BlueprintEditorLibrary.compile_blueprint(bp)
    if not lib.save_loaded_asset(bp, False):
        raise RuntimeError("BP save")
print("EAST_TEMPLATE", lib.load_blueprint_class(path + "/" + name))
