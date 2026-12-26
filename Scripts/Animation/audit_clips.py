"""Read-only UE 5.9 Python commandlet. Export component-space poses for contact analysis."""
import hashlib
import json
from pathlib import Path
import unreal as u

base = '/Game/Characters/Dzerzhinsky'
out = Path(__file__).resolve().parents[2] / 'Saved/Animation'
out.mkdir(parents=True, exist_ok=True)
library = u.EditorAssetLibrary
pose_api = u.AnimPoseExtensions
options = u.AnimPoseEvaluationOptions()
world = u.AnimPoseSpaces.WORLD
mesh = u.load_asset(base + '/Meshes/SK_Dzerzhinsky')
skeleton = mesh.get_editor_property('skeleton')
clips = {}
paths = sorted(library.list_assets(base + '/Animations'))
assert len(paths) == 17
paths += [base + '/Animation/A_Felix' + key for key in ('Run', 'Sprint', 'Jump')]


def vector(v):
    return [round(c, 4) for c in (v.x, v.y, v.z)]


for path in paths:
    seq = u.load_asset(path)
    assert seq and seq.get_editor_property('skeleton') == skeleton
    name = seq.get_name().split('All_animation')[-1]
    duration = seq.get_play_length()
    times = [duration * i / round(duration * 60) for i in range(round(duration * 60) + 1)]
    poses = [pose_api.get_anim_pose_at_time(seq, t, options) for t in times]
    names = list(map(str, pose_api.get_bone_names(poses[0])))
    if not clips:
        bones = names
        ref = {b: vector(pose_api.get_ref_bone_pose(poses[0], b, world).translation) for b in bones}
    assert names == bones and len(times) == len(poses)
    samples = []
    for pose in poses:
        assert pose_api.is_valid(pose)
        samples.append([vector(pose_api.get_bone_pose(pose, b, world).translation) for b in bones])
    package = Path(u.Paths.project_content_dir()) / (path.split('.')[0][6:] + '.uasset')
    clips[name] = dict(duration=duration, scale=vector(pose_api.get_bone_pose(poses[0], 'Hips', world).scale3d),
                       sha256=hashlib.sha256(package.read_bytes()).hexdigest(), samples=samples)
    u.log('FELIX_CLIP %s %.4fs %d bones' % (name, duration, len(bones)))
(out / 'poses.json').write_text(json.dumps(dict(bones=bones, ref=ref, clips=clips), allow_nan=False))
u.log('FELIX_CLIPS_DONE')
