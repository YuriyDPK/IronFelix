"""Install practical lights omitted from the construction-only Story package."""


def practical_lights():
    sources = read(repo / "Docs/Historical/SmolnyDistrict/Manifest.json")[
        "point_lights_cm_cd"
    ]["Interior"]
    rows = {f"IF_SMI17_Practical_{i:03d}": row for i, row in enumerate(sources)}
    prior = {
        str(a.label): a
        for a in wp.get_actor_descs()
        if str(a.label).startswith("IF_SMI17_Practical_")
    }
    assert len(rows) == 105 and (not prior or rows.keys() == prior.keys())
    if prior:
        wp.load_actors([a.guid for a in prior.values()])
    present = [a for a in ed.get_all_level_actors() if a.get_actor_label() in rows]
    assert len(present) == len(prior)
    by_name = {a.get_actor_label(): a for a in present}
    assert len(by_name) == len(present)
    for label, (x, y, z, reach, cd) in rows.items():
        p = V(x, y, z)
        if not prior:
            assert mode in ("audit", "apply")
            a = ed.spawn_actor_from_class(u.PointLight, p, u.Rotator(), False)
            a.set_actor_label(label)
            a.tags = ["DS17", "SMI17_Practical", label]
            a.set_editor_property("is_spatially_loaded", True)
            a.set_editor_property("enable_auto_lod_generation", False)
            bulb = a.get_component_by_class(u.PointLightComponent)
            bulb.set_mobility(u.ComponentMobility.MOVABLE)
            bulb.set_cast_shadows(False)
            bulb.set_editor_property("intensity_units", u.LightUnits.CANDELAS)
            bulb.set_intensity(cd)
            bulb.set_attenuation_radius(reach)
            bulb.set_light_color(u.LinearColor(1, 0.79, 0.55, 1))
            bulb.set_editor_property("max_draw_distance", 7000.0)
            bulb.set_editor_property("max_distance_fade_range", 1500.0)
            by_name[label] = a
            changed.add(label)
        a = by_name[label]
        bulb = a.get_component_by_class(u.PointLightComponent)
        assert (
            bulb
            and (a.get_actor_location() - p).length() < 0.1
            and label in map(str, a.tags)
        )
        assert abs(bulb.get_editor_property("intensity") - cd) < 0.1
        assert abs(bulb.get_editor_property("attenuation_radius") - reach) < 0.1
    dump("practicals", {label: guid(a) for label, a in by_name.items()})
    print("DS17_LIGHTS", len(rows), len(rows) - len(prior))


practical_lights()
