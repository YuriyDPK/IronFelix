"""Run via Python in a clean full editor on Petrograd_Blockout. Preserve existing tuning."""
import unreal as u

ed = u.get_editor_subsystem(u.UnrealEditorSubsystem)
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
save = u.EditorLoadingAndSavingUtils
lib = u.EditorAssetLibrary
assert ed.get_editor_world().get_path_name() == '/Game/Maps/Petrograd/Main/Petrograd_Blockout.Petrograd_Blockout'
assert not save.get_dirty_map_packages() and not save.get_dirty_content_packages()
car, = [a for a in actors.get_all_level_actors() if isinstance(a,u.DriveableCar) and a.get_actor_label()=='Russo-Balt C24']
folder='/Game/Vehicles/RussoBalt'
path=folder+'/DA_C24'
if not lib.does_asset_exist(path):
    factory=u.DataAssetFactory()
    factory.set_editor_property('data_asset_class',u.VehicleSetup)
    setup=u.AssetToolsHelpers.get_asset_tools().create_asset('DA_C24',folder,u.VehicleSetup,factory)
    assert lib.save_loaded_asset(setup,False)
config=lib.load_asset(path)
assert isinstance(config,u.VehicleSetup)
if not car.get_editor_property('vehicle_setup'):
    car.modify()
    car.set_editor_property('vehicle_setup',config)
    assert save.save_dirty_packages(True,False)
assert car.get_editor_property('vehicle_setup')==config
print('V8_CONFIG',config.get_path_name(),config.get_editor_property('mass_kg'))
