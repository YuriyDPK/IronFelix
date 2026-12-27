"""Spatial interior fill on TP17 room axes. No changes to the outdoor rig."""

import math
import unreal as u
from tp_common import world


def rooms():
    # Coordinates and relative intensities from the author's TP17 study, c9bb6770.
    lights = [
        (0, -6, 5.25, 3400, 8),
        (0, -16, 5.7, 5800, 9),
        (0, -27, 7.44, 12400, 15),
        (0, -38.5, 6.37, 7000, 10),
        (0, -61, 6.5, 6300, 9),
        (0, -72, 9.45, 21500, 19),
        (0, -81, 10.1, 12300, 16),
    ]
    for x in range(-30, 31, 10):
        lights.append((x, -48.42, 8.37, 12900, 13.1))
    for sign in (-1, 1):
        for x, y, z, power, r in [
            (16, -8, 5.5, 4400, 9),
            (16.8, -17.5, 6.6, 3400, 7),
            (16, -26, 5.5, 4400, 9),
            (16, -35, 5.6, 4100, 9),
            (25, -22, 5.7, 5300, 11),
            (25, -34, 5.61, 4200, 8),
            (10, -76.8, 8.51, 12800, 16.4),
        ]:
            lights.append((sign * x, y, z, power, r))
    return lights


def interior_lighting(ed, actors, marker, mode):
    points = rooms()
    existing = {k for k in actors if k.startswith("TP17_Fill_")}
    labels = {"TP17_Fill_%02d" % i for i in range(len(points))}
    assert existing == labels or (not existing and mode != "verify"), existing ^ labels
    for i, (x, y, z, power, r) in enumerate(points):
        key = "TP17_Fill_%02d" % i
        p = world(x, y, z)
        # The main map exposes these rooms more brightly than the isolated rig.
        # In particular, seven overlapping volumes light the Catherine colonnade.
        preview = float(power) * (0.068 if y > -21 else 0.122)
        scale = 0.30 if y > -21 else (0.12 if y == -48.42 else 0.18)
        intensity = preview * scale
        if key not in actors:
            a = ed.spawn_actor_from_class(
                u.PointLight, u.Vector(*p), u.Rotator(), False
            )
            a.set_actor_label(key)
            a.set_folder_path("Petrograd/TP17")
            a.tags = [marker, key]
            a.set_editor_property("is_spatially_loaded", True)
            a.set_editor_property("enable_auto_lod_generation", False)
            c = a.get_component_by_class(u.PointLightComponent)
            c.set_mobility(u.ComponentMobility.MOVABLE)
            c.set_cast_shadows(False)
            c.set_editor_property("attenuation_radius", float(r * 100))
            c.set_light_color(u.LinearColor(1, 0.857, 0.703, 1))
            c.set_intensity(intensity)
            actors[key] = a
        a = actors[key]
        loc = a.get_actor_location()
        assert (
            marker in map(str, a.tags) and math.dist(p, [loc.x, loc.y, loc.z]) < 0.2
        ), key
        assert a.get_editor_property(
            "is_spatially_loaded"
        ) and not a.get_editor_property("enable_auto_lod_generation"), key
        c = a.get_component_by_class(u.PointLightComponent)
        assert not c.get_editor_property("cast_shadows"), key
        assert abs(c.get_editor_property("attenuation_radius") - 100 * r) < 0.1, key
        if mode == "apply" and abs(c.get_editor_property("intensity") - preview) < 0.05:
            a.modify()
            c.modify()
            c.set_intensity(intensity)
        assert abs(c.get_editor_property("intensity") - intensity) < 0.05, key
    print("UNION_LIGHTS", len(points), len(existing))
