"""Named anchors for consumers and warm practical lights. No ticking gameplay actors."""

from layout import joins, lamps, point, DEMO
import unreal as u


def fittings(zones, path, refresh):
    actors = u.get_editor_subsystem(u.EditorActorSubsystem)
    assert (
        u.get_editor_subsystem(u.UnrealEditorSubsystem)
        .get_editor_world()
        .get_path_name()
        .split(".")[0]
        == path
    )
    old = {
        a.get_actor_label(): a
        for a in actors.get_all_level_actors()
        if "FS17Node" in map(str, a.tags)
    }
    seen = set()

    def place(name, cls, coords):
        label = "FS17_" + name.replace(".", "_")
        assert label not in seen
        seen.add(label)
        ob = old.get(label)
        if not ob:
            assert refresh
            ob = actors.spawn_actor_from_class(
                cls, u.Vector(*coords), u.Rotator(), False
            )
            ob.set_actor_label(label)
            ob.tags = [u.Name("FS17Node"), u.Name("FS17." + name)]
        assert isinstance(ob, cls) and "FS17." + name in map(str, ob.tags)
        if refresh:
            ob.set_actor_location(u.Vector(*coords), False, True)
        assert (ob.get_actor_location() - u.Vector(*coords)).length() < 0.1
        return ob

    for r in joins()["markers"]:
        if r["zone"] in zones:
            place(r["name"], u.TargetPoint, r["at"])
    for i, (x, y, z) in enumerate(lamps()):
        if ("Yard" if y > 17 else "Halls") not in zones:
            continue
        ob = place("Light.%02d" % i, u.PointLight, point(x, y, z - 0.43))
        lc = ob.get_component_by_class(u.PointLightComponent)
        if refresh:
            lc.set_mobility(u.ComponentMobility.MOVABLE)
            lc.set_editor_property("cast_shadows", False)
            lc.set_editor_property("attenuation_radius", 830.0)
            lc.set_editor_property("source_radius", 19.0)
            lc.set_light_color(u.LinearColor(1, 0.763, 0.483, 1))
            lc.set_intensity(1120.0)
        assert not lc.get_editor_property("cast_shadows")
    assert set(old) <= seen
    return len(seen)
