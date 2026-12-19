"""Update only the four speed samples of the accepted one-dimensional blend space."""
import unreal as u
root='/Game/Characters/Dzerzhinsky'
space=u.load_asset(root+'/Animation/BS_Dzerzhinsky_Locomotion')
axis=u.BlendParameter()
axis.set_editor_property('display_name','Speed')
axis.set_editor_property('min',0.0)
axis.set_editor_property('max',531.25)
axis.set_editor_property('grid_num',5)
axis.set_editor_property('snap_to_grid',False)
prefix=root+'/Animations/Meshy_AI_The_Iron_Commissar_20261218_animated_mixamo_All_animation'
samples=[]
for name,speed in [('Idle_4',0),('Walking',175),('run_fast_3_inplace',312.5),('Running',531.25)]:
    seq=u.load_asset(prefix+name)
    assert seq and seq.get_editor_property('skeleton')==space.get_editor_property('skeleton')
    sample=u.BlendSample()
    sample.set_editor_property('animation',seq)
    sample.set_editor_property('sample_value',u.Vector(speed,0,0))
    sample.set_editor_property('rate_scale',1.25 if speed else 1.0)
    samples.append(sample)
assert u.BlendSpaceScriptingLibrary.setup(space,[axis],samples)==4
assert u.EditorAssetLibrary.save_loaded_asset(space,False)
print("C24_RETIMED")
