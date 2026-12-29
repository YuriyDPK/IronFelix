"""UE 5.9. Only write the generated Street clips. Rebind the graph separately."""

import unreal as u
import json
from pathlib import Path

assert __debug__
folder = Path(__file__).resolve().parents[2] / "Saved/Architecture/Refresh"
cmd = u.SystemLibrary.get_command_line()
pair_only = u.SystemLibrary.parse_param(cmd, "PacesOnly")
sprint_only = u.SystemLibrary.parse_param(cmd, "SprintOnly")
data = {} if pair_only or sprint_only else json.loads((folder / "Motion.json").read_text())
pair = json.loads((folder / "Paces.json").read_text())
assert set(pair) == {"Run", "Sprint"} and pair["Run"].keys() == pair["Sprint"].keys()
for label, count in (("Run", 43), ("Sprint", 37)):
    assert len(pair[label]) == 52 and all(len(track) == count for track in pair[label].values())
data.update({"Sprint": pair["Sprint"]} if sprint_only else pair)
api = u.EditorAssetLibrary
dest = "/Game/Characters/Dzerzhinsky/Animation"
if pair_only:
    space = u.load_asset(dest + "/BS_Dzerzhinsky_Locomotion")
    samples = space.get_editor_property("sample_data")
    for key, axis in (("Run", 312.5), ("Sprint", 531.25)):
        sample, = [s for s in samples if abs(s.get_editor_property("sample_value").x - axis) < 0.01]
        assert sample.get_editor_property("animation") == u.load_asset(dest + "/Street/A_Street_" + key)
        assert sample.get_editor_property("rate_scale") == 1
        print("REFRESH_AXIS", key, axis)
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
    hz = 60 if key in pair else 30
    c.open_bracket("Street retarget", False)
    try:
        c.remove_all_bone_tracks(False)
        c.set_frame_rate(u.FrameRate(hz, 1), False)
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
    assert abs(seq.get_play_length() - n / hz) < 0.001, seq.get_play_length()
    for i in [0, n // 2, n]:
        p = u.AnimPoseExtensions.get_anim_pose_at_time(seq, i / hz, u.AnimPoseEvaluationOptions())
        loc = u.AnimPoseExtensions.get_bone_pose(p, "Hips", u.AnimPoseSpaces.WORLD).translation
        assert (loc - u.Vector(*tracks["Hips"][i][:3])).length() < 0.15, (loc, key, i)
    print("REFRESH_CLIP", key, n)
    assets.append(seq)
assert u.get_editor_subsystem(u.EditorAssetSubsystem).save_loaded_assets(assets, False)
print("REFRESH_OK", len(assets))
