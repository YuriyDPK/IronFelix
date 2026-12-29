"""An 8 s looping, actor-bound level sequence. Only moving parts are movable."""

from place import *
from paths import cranes


def motion(target, rows):
    tag = target.rsplit("/", 1)[1]
    sub = BASE + "/Motion"
    name = "LS_" + tag[2:]
    assert target == LEVELS["Motion"]
    assert not lib.does_asset_exist(sub + "/" + name), "Existing sequence requires its original level"
    seq = u.AssetToolsHelpers.get_asset_tools().create_asset(
        name, sub, u.LevelSequence, u.LevelSequenceFactoryNew()
    )
    seq.set_display_rate(u.FrameRate(24, 1))
    seq.set_playback_start(0)
    seq.set_playback_end(192)
    count = 0
    for label, a in sorted(rows.items()):
        if not label.startswith("PF17_A_"):
            continue
        count += 1
        binding = seq.add_possessable(a)
        track = binding.add_track(u.MovieScene3DTransformTrack)
        section = track.add_section()
        section.set_range(0, 192)
        channels = section.get_channels_by_type(u.MovieSceneScriptingDoubleChannel)
        assert len(channels) >= 9
        pos = a.get_actor_location()
        for i, v in enumerate([pos.x, pos.y, pos.z, 0, 0, YAW, 1, 1, 1]):
            channels[i].set_default(float(v))

        def key(i, f, v):
            channels[i].add_key(u.FrameNumber(f), float(v), interpolation=u.MovieSceneKeyInterpolation.LINEAR)

        if "Bridge" in label:
            travel_cm = 100 * next(v[1] for k, v in cranes.items() if k in label)
            for f in range(0, 193, 6):
                d = (1 - math.cos(f * math.pi / 96)) * travel_cm / 2
                key(0, f, pos.x + U * d)
                key(1, f, pos.y + V * d)
        elif "Ram" in label:
            for f in range(0, 193, 2):
                key(2, f, pos.z + 21 * (1 - math.cos(f * math.pi / 16)))
        else:
            ch = 4 if "Flywheel" in label else 3
            cycles = 6 if "Crank" in label else 5 if "Flywheel" in label else 16
            for f in range(0, 193, 4):
                key(ch, f, 360 * cycles * f / 192)
    host = spawn(u.LevelSequenceActor, "PF17_Motion", world(134, 164))
    host.set_sequence(seq)
    settings = host.get_editor_property("playback_settings")
    settings.set_editor_property("auto_play", True)
    loops = settings.get_editor_property("loop_count")
    loops.set_editor_property("value", -1)
    settings.set_editor_property("loop_count", loops)
    host.set_editor_property("playback_settings", settings)
    assert len(seq.get_bindings()) == count
    print("PF17_MOTION", target, count)
    assert lib.save_loaded_asset(seq, False)


def inspect_motion(rows, tag):
    seq = [a for a in ed.get_all_level_actors() if isinstance(a, u.LevelSequenceActor)]
    moving = {label: a.get_name() for label, a in rows.items() if label.startswith("PF17_A_")}
    assert bool(moving) == bool(seq)
    if seq:
        assert len(seq) == 1 and len(seq[0].get_sequence().get_bindings()) == len(moving)
        opts = seq[0].get_editor_property("playback_settings")
        assert (
            opts.get_editor_property("auto_play")
            and opts.get_editor_property("loop_count").get_editor_property("value") == -1
        )
        write(DOC / ("motion_" + tag + ".json"), moving)
