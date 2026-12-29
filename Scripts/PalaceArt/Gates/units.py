"""Validate centimetres and root scale after Blender's special Armature handling in UE FBX."""


def rig_size(mesh, seq):
    api = u.AnimPoseExtensions
    world_space = u.AnimPoseSpaces.WORLD
    opt = u.AnimPoseEvaluationOptions()

    def read(sec):
        pose = api.get_anim_pose_at_time(seq, sec, opt)
        return (
            api.get_bone_pose(pose, "Head", world_space).translation.z,
            api.get_bone_pose(pose, "Hips", u.AnimPoseSpaces.LOCAL),
            api.get_ref_bone_pose(pose, "Head", world_space).translation.z,
            api.get_ref_bone_pose(pose, "Hips", u.AnimPoseSpaces.LOCAL),
        )

    bounds = mesh.get_imported_bounds().box_extent.z * 2
    z, h, ref, bind = read(0)
    print(
        "GATES_UNITS",
        mesh.get_name(),
        bounds,
        z,
        h.translation.z,
        h.scale3d.x,
        ref,
        bind.translation.z,
        bind.scale3d.x,
    )
    if 120 < ref < 220 and 1.1 < z < 2.2:
        # Legacy FBX can strip the Armature transform from baked animation only.
        # Fix the root track once, never change the bind pose, children or skeleton.
        n = round(seq.get_play_length() * 30)
        assert n == 133
        frames = [read(i / 30)[1] for i in range(n + 1)]
        ctrl = seq.controller
        ctrl.open_bracket("Restore centimetres for the Street rig", False)
        try:
            assert ctrl.set_bone_track_keys(
                "Hips",
                [v.translation * 100.0 for v in frames],
                [v.rotation for v in frames],
                [v.scale3d * 100.0 for v in frames],
                False,
            )
        finally:
            ctrl.close_bracket(False)
        z, h, ref, bind = read(0)
        assert abs(z - ref) < 18 and abs(h.scale3d.x - bind.scale3d.x) < 0.05, (
            z,
            ref,
            h.scale3d.x,
            bind.scale3d.x,
        )
        assert u.EditorAssetLibrary.save_loaded_asset(seq, False)
    assert 0.64 < z / bounds < 1.10 and 0.64 < ref / bounds < 1.10, (z, ref, bounds)
    assert 1.45 < bounds < 2.15 or 145 < bounds < 215, bounds
    return dict(extent_cm=bounds, animated=z, ref=ref, factor=100 if bounds < 3 else 1)
