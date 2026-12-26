"""Read the local UE unarmed library and the character rest frame without changing assets."""

import json
from pathlib import Path
import unreal as u

folder = Path(__file__).resolve().parents[2] / "Saved/Architecture/Refresh"
folder.mkdir(parents=True, exist_ok=True)
api = u.AnimPoseExtensions
options = u.AnimPoseEvaluationOptions()
world = u.AnimPoseSpaces.WORLD
src = "/Game/Characters/Mannequins/Anims/Unarmed/"
dst = "/Game/Characters/Dzerzhinsky/Animation/"


def values(t):
    return [
        *map(
            float,
            (
                t.translation.x,
                t.translation.y,
                t.translation.z,
                t.rotation.x,
                t.rotation.y,
                t.rotation.z,
                t.rotation.w,
                t.scale3d.x,
                t.scale3d.y,
                t.scale3d.z,
            ),
        )
    ]


source = {
    "Idle": "MM_Idle",
    "Walk": "Walk/MF_Unarmed_Walk_Fwd",
    "Run": "Jog/MF_Unarmed_Jog_Fwd",
    "Jump": "Jump/MM_Jump",
    "Fall": "Jump/MM_Fall_Loop",
    "Land": "Jump/MM_Land",
}
paths = {k: src + v for k, v in source.items()}
paths.update(
    Target=dst + "A_FelixRun",
    Fast="/Game/Characters/Dzerzhinsky/Animations/Meshy_AI_The_Iron_Commissar_20261218_animated_mixamo_All_animationrun_fast_3_inplace",
)
for name, path in paths.items():
    seq = u.load_asset(path)
    assert seq, path
    length = seq.get_play_length()
    pose = api.get_anim_pose_at_time(seq, 0.0, options)
    names = list(map(str, api.get_bone_names(pose)))
    ref = {b: values(api.get_ref_bone_pose(pose, b, world)) for b in names}
    local = {b: values(api.get_ref_bone_pose(pose, b, u.AnimPoseSpaces.LOCAL)) for b in names}
    frames = []
    n = round(length * 30)
    for i in range(n + 1):
        p = api.get_anim_pose_at_time(seq, length * i / n, options)
        frames.append(
            {
                b: values(api.get_bone_pose(p, b, world))
                for b in names
                if not any(
                    k in b
                    for k in (
                        "twist",
                        "ik_",
                        "corrective",
                        "_drv",
                        "_in_",
                        "_out_",
                        "_helper",
                        "_bck_",
                        "_fwd_",
                    )
                )
            }
        )
    (folder / (name + ".json")).write_text(
        json.dumps(dict(path=path, ref=ref, local=local, frames=frames, length=length))
    )
    print("REFRESH_TAKE", name, n, len(names))
print("REFRESH_OK")
