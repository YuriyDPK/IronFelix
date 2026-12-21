"""Run once in the full editor with -BakeFelixMotion. Originals remain untouched."""
from pathlib import Path
import runpy
import unreal as u

assert __debug__ and u.SystemLibrary.parse_param(u.SystemLibrary.get_command_line(), "BakeFelixMotion")
api = u.EditorAssetLibrary
motion = runpy.run_path(str(Path(u.Paths.project_dir()) / 'Scripts/retime_locomotion.py'))
folder, prefix = motion['FOLDER'], motion['PREFIX']
space = api.load_asset(folder+'/BS_Dzerzhinsky_Locomotion')
bp = api.load_asset(folder+'/ABP_Dzerzhinsky_Locomotion')
skeleton = space.get_editor_property('skeleton')
copies = {}
for key, take in [('Run','Run_03'),('Sprint','Running'),('Jump','Jump_Over_Obstacle_2')]:
    source = api.load_asset(prefix+take)
    assert source.get_editor_property('skeleton') == skeleton
    name = 'A_Felix'+key
    path = folder+'/'+name
    if api.does_asset_exist(path):
        result = api.load_asset(path)
        assert api.get_metadata_tag(result,'FelixTake') == take
    else:
        result = u.AssetToolsHelpers.get_asset_tools().duplicate_asset(name,folder,source)
    assert result and result != source
    api.set_metadata_tag(result,'FelixTake',take)
    copies[key] = result

u.SystemLibrary.execute_console_command(None, 'IronFelix.BakeLocomotion')
air = copies['Jump']
assert 0.99 <= air.get_play_length() <= 1.05, air.get_play_length()
assert bp.get_editor_property('status') != u.BlueprintStatus.BS_ERROR
for i in range(31):
    pose = u.AnimPoseExtensions.get_anim_pose_at_time(air,air.get_play_length()*i/30,u.AnimPoseEvaluationOptions())
    pos = u.AnimPoseExtensions.get_bone_pose(pose,'Hips',u.AnimPoseSpaces.WORLD).translation
    assert abs(pos.y)<.2 and 85<pos.z<90, pos

motion['set_samples'](space,copies['Run'],copies['Sprint'])
assert u.get_editor_subsystem(u.EditorAssetSubsystem).save_loaded_assets([*copies.values(),space,bp],False)
print('FELIX_MOVEMENT_SAVED',air.get_play_length())
