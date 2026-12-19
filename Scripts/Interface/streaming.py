"""Run first on sandbox, then explicitly opt in to the main level."""
import os
import unreal as u
lv=u.get_editor_subsystem(u.LevelEditorSubsystem)
ed=u.get_editor_subsystem(u.UnrealEditorSubsystem)
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
tests='/Game/Maps/Petrograd/Tests/'
main='/Game/Maps/Petrograd/Main/Petrograd_Blockout'
sandbox=tests+'Streaming_Sandbox'
assert u.EditorAssetLibrary.does_asset_exist(tests+'Petrograd_BeforeStreaming')
path=main if os.environ.get('CITY_GRID')=='main' else sandbox
assert path!=main or not u.EditorAssetLibrary.does_asset_exist('/Game/Environment/Streaming/HLOD_Blocks'), "Use Scripts/Streaming/layers.py on an HLOD world"
assert lv.load_level(path)
world=ed.get_editor_world()
run=u.SystemLibrary.execute_console_command
run(world,'IronFelix.CityGrid Inspect')
before=actors.get_all_level_actors()
print('IF_BEFORE',len(before))
assert len(before)>=245
skyline={'NEV_ID_'+k for k in ('C01','C02','I01','PAdmiralty','PWinter','EKazan','EColonnade')}
for a in before:
    if a.get_class().get_name()=='DriveableCar' or skyline.intersection(map(str,a.tags)):
        print('IF_KEEP',a.get_actor_label())
        if a.get_editor_property('is_spatially_loaded'):
            a.set_editor_property('is_spatially_loaded',False)
assert u.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
def check():
    kept=[a for a in actors.get_all_level_actors() if not a.get_editor_property('is_spatially_loaded') and ('DriveableCar' in a.get_class().get_name() or any(str(t).startswith('NEV_ID_') for t in a.tags))]
    print('IF_LANDMARKS',len(kept),[a.get_actor_label() for a in kept])
    assert len(kept)>=8
check()
run(world,'IronFelix.CityGrid Apply')
assert lv.save_current_level()
assert u.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
assert lv.load_level('/Game/Maps/IronFelix_Menu')
assert path!=main or not u.EditorAssetLibrary.does_asset_exist('/Game/Environment/Streaming/HLOD_Blocks'), "Use Scripts/Streaming/layers.py on an HLOD world"
assert lv.load_level(path)
run(ed.get_editor_world(),'IronFelix.CityGrid Inspect')
check()
print('IF_GRID_OK',path)
