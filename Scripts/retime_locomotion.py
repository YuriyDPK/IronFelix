"""One definition of the current speed samples for both baking and retiming."""
import unreal as u

ROOT = '/Game/Characters/Dzerzhinsky'
FOLDER = ROOT + '/Animation'
PREFIX = ROOT + '/Animations/Meshy_AI_The_Iron_Commissar_20261218_animated_mixamo_All_animation'


def set_samples(space, run, sprint, street=False):
    axis = u.BlendParameter()
    for field, value in [('display_name', 'Speed'), ('min', 0.), ('max', 531.25),
                         ('grid_num', 5), ('snap_to_grid', False)]:
        axis.set_editor_property(field, value)
    samples = []
    if street:
        clips = [(u.load_asset(FOLDER+'/Street/A_Street_'+key), speed, 1.)
                 for key, speed in zip(('Idle','Walk','Run','Sprint'), (0,175,312.5,531.25))]
    else:
        clips = [(u.load_asset(PREFIX+'Idle_4'), 0, 1.0),
                 (u.load_asset(PREFIX+'Walking'), 175, 1.25),
                 (run, 312.5, 1.04), (sprint, 531.25, 1.25)]
    for seq, speed, rate in clips:
        assert seq and seq.get_editor_property('skeleton') == space.get_editor_property('skeleton')
        sample = u.BlendSample()
        sample.set_editor_property('animation', seq)
        sample.set_editor_property('sample_value', u.Vector(speed, 0, 0))
        sample.set_editor_property('rate_scale', rate)
        samples.append(sample)
    count = u.BlendSpaceScriptingLibrary.setup(space, [axis], samples)
    if count != len(samples):
        raise RuntimeError('Unexpected Blend Space sample count: '+str(count))


if __name__ == '__main__':
    space = u.load_asset(FOLDER+'/BS_Dzerzhinsky_Locomotion')
    set_samples(space, None, None, True)
    assert u.EditorAssetLibrary.save_loaded_asset(space, False)
    print("C24_RETIMED")
