"""Temporary offscreen views of the serialized asset level. No packages saved."""

import json, time, os, hashlib
from pathlib import Path
import unreal as u

out = Path(__file__).resolve().parents[3] / "Saved/KazanCathedral"
host = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
assert host == out / "Stage"
data = json.loads((out / "integration.json").read_text())
assert data["level"].startswith(
    "/Game/Environment/PalaceArt/KazanCathedral/Levels/L_KC17_"
)
ed = u.get_editor_subsystem(u.EditorActorSubsystem)
lv = u.get_editor_subsystem(u.LevelEditorSubsystem)
probe = os.getenv("KC17_CREATE_TRIAL") == "1"
if probe:
    # Preserve the production level, load it as an always-loaded sublevel in an optional local play fixture.
    stamp = hashlib.sha256(
        (
            data["level"] + hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        ).encode()
    ).hexdigest()[:12]
    fixture = "/Game/KC17Review/Trial_" + stamp
    existing = u.EditorAssetLibrary.does_asset_exist(fixture)
    if existing:
        assert lv.load_level(fixture)
    else:
        assert lv.new_level(fixture, False)
else:
    assert lv.load_level(data["level"])
world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()


import sys

sys.path.insert(0, str(Path(__file__).parent))
from walk import world as transform

layout = json.loads((out / "layout.json").read_text())
assert (
    data["layout_sha256"]
    == __import__("hashlib").sha256((out / "layout.json").read_bytes()).hexdigest()
)


def position(p):
    return u.Vector(*transform(layout, p))


def orient(p, q):
    return u.MathLibrary.find_look_at_rotation(position(p), position(q))


def spawn(cls, p, q):
    return ed.spawn_actor_from_class(cls, position(p), orient(p, q), not probe)


if not probe or not existing:
    # Lighting belongs only to the fixture and transient captures.
    for a, light, color in [
        ((122, 161, 130), 5.2, (255, 229, 199)),
        ((-110, 125, 45), 1.9, (198, 223, 255)),
        ((-50, -145, 117), 2.85, (215, 233, 255)),
        ((188, -41, 103), 1.65, (201, 218, 243)),
        ((90, 144, 52), 1.1, (213, 227, 255)),
    ]:
        actor = spawn(u.DirectionalLight, a, (0, 0, 0))
        c = actor.get_component_by_class(u.DirectionalLightComponent)
        c.set_mobility(u.ComponentMobility.MOVABLE)
        c.set_intensity(light)
        c.set_light_color(u.LinearColor(*[v / 255 for v in color], 1.0))
        c.set_cast_shadows(light > 3.5)
    ground = ed.spawn_actor_from_class(
        u.StaticMeshActor, position((0, 0, 0)), u.Rotator(), not probe
    )
    ground.static_mesh_component.set_static_mesh(
        u.EditorAssetLibrary.load_asset("/Engine/BasicShapes/Plane")
    )
    ground.set_actor_scale3d(u.Vector(3300, 3300, 1))
    fog = ed.spawn_actor_from_class(
        u.ExponentialHeightFog, position((0, 0, -1)), u.Rotator(), not probe
    )
    fc = fog.get_component_by_class(u.ExponentialHeightFogComponent)
    fc.set_fog_density(0.003)
    sky = ed.spawn_actor_from_class(
        u.StaticMeshActor, position((0, 0, 0)), u.Rotator(), not probe
    )
    dome = sky.static_mesh_component
    sky_mesh = u.load_object(None, "/Engine/MapTemplates/Sky/SM_SkySphere.SM_SkySphere")
    sky_mat = u.load_object(
        None,
        "/Engine/MapTemplates/Sky/M_Procedural_Sky_Daytime.M_Procedural_Sky_Daytime",
    )
    if sky_mesh and sky_mat:
        dome.set_static_mesh(sky_mesh)
        dome.set_material(0, sky_mat)
        dome.set_cast_shadow(False)
        dome.set_collision_profile_name("NoCollision")
        r = sky_mesh.get_bounds().sphere_radius
        sky.set_actor_scale3d(u.Vector(*([165000 / r] * 3)))
    else:
        ed.destroy_actor(sky)
        print("KC17_SKY fog only")
    fc.set_fog_inscattering_color(u.LinearColor(0.49, 0.62, 0.75, 1.0))

if probe:
    if not existing:
        spawn(u.PlayerStart, (0, 164, 1.77), (0, 44, 18))
        assert u.EditorLevelUtils.add_level_to_world(
            world, data["level"], u.LevelStreamingAlwaysLoaded
        )
        # AddLevelToWorld selects the sublevel. Save the original parent UWorld explicitly.
        assert u.EditorLoadingAndSavingUtils.save_map(world, fixture)
    assert lv.load_level(fixture)
    restored = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    u.GameplayStatics.flush_level_streaming(restored)
    count = sum(
        a.get_actor_label().startswith("KC17_") for a in ed.get_all_level_actors()
    )
    assert count == len(data["actors"]), count
    (out / "trial.json").write_text(
        json.dumps(dict(level=data["level"], fixture=fixture))
    )
    print("KC17_TRIAL", fixture)
else:
    u.SystemLibrary.execute_console_command(
        world, "Editor.AsyncAssetCompilationFinishAll"
    )
    ambient = u.load_object(
        None, "/Engine/MapTemplates/Sky/DaylightAmbientCubemap.DaylightAmbientCubemap"
    )
    print("KC17_CAMERAS")
    views = [
        ("Nevsky", (0, 170, 1.77), (0, 44, 19), 70),
        ("Bulla", (46.1, 155.5, 1.86), (2, 54.8, 15.45), 61.65),
        ("Arcade", (35.5, 40.9, 2.97), (20, 29, 6.65), 79),
        ("North", (0, 57, 1.77), (0, 28, 8.65), 74),
        ("Doors", (0, 34.9, 2.97), (0, 28.35, 4.52), 82),
        ("Kutuzov", (-46, 118, 1.77), (-49, 104, 4), 55),
        ("Barclay", (45, 119, 1.77), (50, 104, 4), 56),
        ("Apse", (-74, -59, 1.77), (0, -5, 20), 70),
        ("Icon", (-42, 0, 1.77), (-31, 0, 6.65), 79),
        ("Above", (79, 150, 221), (25, 33, 1), 66),
    ]
    stats = {}
    for name, p, q, fov in views:
        if name == "Above":
            fc.set_fog_density(0.0004)
            top = spawn(u.DirectionalLight, (44, -33, 330), q)
            fill = top.get_component_by_class(u.DirectionalLightComponent)
            fill.set_mobility(u.ComponentMobility.MOVABLE)
            fill.set_intensity(4.0)
            fill.set_cast_shadows(False)
        camera = spawn(u.SceneCapture2D, p, q)
        c = camera.get_component_by_class(u.SceneCaptureComponent2D)
        c.set_editor_property("capture_every_frame", False)
        c.set_editor_property("capture_on_movement", False)
        c.set_editor_property(
            "capture_source", u.SceneCaptureSource.SCS_FINAL_COLOR_LDR
        )
        c.set_editor_property("fov_angle", fov)
        pp = c.get_editor_property("post_process_settings")
        if ambient:
            pp.set_editor_property("ambient_cubemap", ambient)
            pp.set_editor_property("override_ambient_cubemap_intensity", True)
            pp.set_editor_property("ambient_cubemap_intensity", 0.45)
        for prop, val in [
            ("auto_exposure_min_brightness", 1.0),
            ("auto_exposure_max_brightness", 1.0),
            ("auto_exposure_bias", 1.27 if name in ("Arcade", "Doors") else 0.55),
        ]:
            pp.set_editor_property("override_" + prop, True)
            pp.set_editor_property(prop, val)
        c.set_editor_property("post_process_settings", pp)
        render = u.RenderingLibrary
        rt = render.create_render_target2d(
            world,
            1500,
            924 if name == "Bulla" else 1000,
            u.TextureRenderTargetFormat.RTF_RGBA8,
        )
        c.set_editor_property("texture_target", rt)
        start = time.monotonic()
        c.capture_scene()
        c.capture_scene()
        render.export_render_target(world, rt, str(out), "UE_" + name + ".png")
        print("KC17_CAPTURE", name, time.monotonic() - start)
        # Flush on pixel readback. This is intentionally a synchronous render benchmark.
        if name in ("Nevsky", "Arcade"):
            frames = []
            for i in range(-4, 28):
                if name == "Arcade":
                    from math import sin, cos

                    t = 0.89 - max(i, 0) * 0.014
                    here = (4.2 + 43.5 * sin(t), 72 - 43.5 * cos(t), 2.97)
                    there = (
                        4.2 + 43.5 * sin(t - 0.31),
                        72 - 43.5 * cos(t - 0.31),
                        4.15,
                    )
                    camera.set_actor_location_and_rotation(
                        position(here), orient(here, there), False, True
                    )
                tic = time.perf_counter()
                c.capture_scene()
                render.read_render_target_pixel(world, rt, 750, 500)
                if i >= 0:
                    frames.append(1000 * (time.perf_counter() - tic))
            stats[name] = dict(
                samples_ms=frames,
                median_ms=__import__("statistics").median(frames),
                mean_ms=sum(frames) / len(frames),
                p95_ms=sorted(frames)[26],
                over_16_67=sum(t > 16.67 for t in frames),
            )
            print("KC17_SYNC", name, stats[name]["median_ms"], stats[name]["p95_ms"])
        c.set_editor_property("texture_target", None)
        render.release_render_target2d(rt)
    (out / "metal.json").write_text(
        json.dumps(
            dict(
                level=data["level"],
                layout=data["layout_sha256"],
                views=views,
                stats=stats,
            ),
            indent=2,
        )
    )
    print("KC17_CAPTURE_END")
