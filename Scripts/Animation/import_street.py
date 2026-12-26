"""UE 5.9. Only write the generated Street clips. Rebind the graph separately."""

import unreal as u
import json
from pathlib import Path

assert __debug__
folder = Path(__file__).resolve().parents[2] / "Saved/Architecture/Refresh"
data = json.loads((folder / "Motion.json").read_text())
api = u.EditorAssetLibrary
dest = "/Game/Characters/Dzerzhinsky/Animation"
template = u.load_asset(dest + "/A_FelixRun")
assets = []
for key, tracks in data.items():
    if u.SystemLibrary.parse_param(u.SystemLibrary.get_command_line(), "StrideOnly") and key not in (
        "Walk",
        "Sprint",
    ):
        continue
    label = "A_Street_" + key
    path = dest + "/Street/" + label
    if api.does_asset_exist(path):
        seq = u.load_asset(path)
        assert api.get_metadata_tag(seq, "FelixStreet") == key
    else:
        seq = u.AssetToolsHelpers.get_asset_tools().duplicate_asset(label, dest + "/Street", template)
    assert seq and seq != template
    c = seq.controller
    n = len(tracks["Hips"]) - 1
    c.open_bracket("Street retarget", False)
    try:
        c.remove_all_bone_tracks(False)
        c.set_frame_rate(u.FrameRate(30, 1), False)
        c.set_number_of_frames(u.FrameNumber(n), False)
        for bone, poses in tracks.items():
            assert c.add_bone_curve(bone, False), bone
            assert c.set_bone_track_keys(
                bone,
                [u.Vector(*p[:3]) for p in poses],
                [u.Quat(*p[3:7]) for p in poses],
                [u.Vector(*p[7:]) for p in poses],
                False,
            ), bone
    finally:
        c.close_bracket(False)
    api.set_metadata_tag(seq, "FelixStreet", key)
    assert abs(seq.get_play_length() - n / 30) < 0.001, seq.get_play_length()
    for i in [0, n // 2, n]:
        p = u.AnimPoseExtensions.get_anim_pose_at_time(seq, i / 30, u.AnimPoseEvaluationOptions())
        loc = u.AnimPoseExtensions.get_bone_pose(p, "Hips", u.AnimPoseSpaces.WORLD).translation
        assert (loc - u.Vector(*tracks["Hips"][i][:3])).length() < 0.15, (loc, key, i)
    print("REFRESH_CLIP", key, n)
    assets.append(seq)
assert u.get_editor_subsystem(u.EditorAssetSubsystem).save_loaded_assets(assets, False)
print("REFRESH_OK", len(assets))
