"""Temporary offscreen views of the serialized asset level. No packages saved."""

import json, time, os, hashlib
from pathlib import Path
import unreal as u

out = Path(__file__).resolve().parents[3] / "Saved/NevskyWest"
host = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
assert host == out / "Stage"
data = json.loads((out / "integration.json").read_text())
assert data["level"].startswith("/Game/Environment/PalaceArt/NevskyWest/Levels/L_NW17_")
ed = u.get_editor_subsystem(u.EditorActorSubsystem)
lv = u.get_editor_subsystem(u.LevelEditorSubsystem)
probe = os.getenv("NW17_CREATE_TRIAL") == "1"
if probe:
    # Preserve the production level, load it as an always-loaded sublevel in an optional local play fixture.
    stamp = hashlib.sha256(
        (
            data["level"] + hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        ).encode()
    ).hexdigest()[:12]
    fixture = "/Game/NW17Review/Trial_" + stamp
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
        ((112, 82, 73), 8.8, (255, 223, 186)),
        ((-96, 63, 117), 3.32, (201, 219, 255)),
        ((-32, -97, 75), 2.75, (203, 223, 255)),
        ((70, -71, 110), 1.81, (205, 217, 240)),
    ]:
        actor = spawn(u.DirectionalLight, a, (0, 0, 0))
        c = actor.get_component_by_class(u.DirectionalLightComponent)
        c.set_mobility(u.ComponentMobility.MOVABLE)
        c.set_intensity(light)
        c.set_light_color(u.LinearColor(*[v / 255 for v in color], 1.0))
        c.set_cast_shadows(light > 3.5)
    # A captured daylight environment gives the recessed glazing a reflected sky.
    ambient_sky = ed.spawn_actor_from_class(
        u.SkyLight, position((0, 0, 43)), u.Rotator(), not probe
    )
    skylight = ambient_sky.get_component_by_class(u.SkyLightComponent)
    skylight.set_mobility(u.ComponentMobility.MOVABLE)
    skylight.set_editor_property(
        "source_type", u.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP
    )
    skylight.set_cubemap(
        u.load_object(
            None,
            "/Engine/MapTemplates/Sky/DaylightAmbientCubemap.DaylightAmbientCubemap",
        )
    )
    skylight.set_intensity(1.34)
    skylight.set_cast_shadows(False)
    ground = ed.spawn_actor_from_class(
        u.StaticMeshActor,
        position((0, 0, data["frame"]["walk_cm"] * 0.01)),
        u.Rotator(),
        not probe,
    )
    ground.static_mesh_component.set_static_mesh(
        u.EditorAssetLibrary.load_asset("/Engine/BasicShapes/Plane")
    )
    # Plane defaults to WorldGridMaterial. Do not mix the stock editor grid into the game shots.
    neutral = u.EditorAssetLibrary.load_asset("/Engine/BasicShapes/BasicShapeMaterial")
    assert neutral
    ground.static_mesh_component.set_material(0, neutral)
    ground.set_actor_scale3d(u.Vector(3300, 3300, 1))
    fog = ed.spawn_actor_from_class(
        u.ExponentialHeightFog, position((0, 0, -1)), u.Rotator(), not probe
    )
    fc = fog.get_component_by_class(u.ExponentialHeightFogComponent)
    fc.set_fog_density(0.0012)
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
        print("NW17_SKY fog only")
    fc.set_fog_inscattering_color(u.LinearColor(0.49, 0.62, 0.75, 1.0))

if probe:
    if not existing:
        spawn(u.PlayerStart, (-36.5, 42, 2.36), (-72, 151, 10.4))
        assert u.EditorLevelUtils.add_level_to_world(
            world, data["level"], u.LevelStreamingAlwaysLoaded
        )
        # AddLevelToWorld selects the sublevel. Save the original parent UWorld explicitly.
        assert u.EditorLoadingAndSavingUtils.save_map(world, fixture)
    assert lv.load_level(fixture)
    restored = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    u.GameplayStatics.flush_level_streaming(restored)
    count = sum(
        a.get_actor_label().startswith("NW17_") for a in ed.get_all_level_actors()
    )
    assert count == len(data["actors"]), count
    (out / "trial.json").write_text(
        json.dumps(dict(level=data["level"], fixture=fixture))
    )
    print("NW17_TRIAL", fixture)
else:
    u.SystemLibrary.execute_console_command(
        world, "Editor.AsyncAssetCompilationFinishAll"
    )
    ambient = u.load_object(
        None, "/Engine/MapTemplates/Sky/DaylightAmbientCubemap.DaylightAmbientCubemap"
    )
    print("NW17_CAMERAS")
    from cameras import VIEWS

    views = VIEWS
    stats = {}
    for name, p, q, fov in views:
        if name == "GogolLOD3":
            assert name == views[-1][0]
            tested = 0
            for item in ed.get_all_level_actors():
                if item.get_actor_label().startswith("NW17_"):
                    comp = item.get_component_by_class(u.StaticMeshComponent)
                    comp.set_forced_lod_model(comp.static_mesh.get_num_lods())
                    tested += 1
            assert tested == len(data["actors"])
            print("NW17_LAST_LOD", tested)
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
            pp.set_editor_property("ambient_cubemap_intensity", 0.8)
        for prop, val in [
            ("auto_exposure_min_brightness", 1.0),
            ("auto_exposure_max_brightness", 1.0),
            ("auto_exposure_bias", 0.91),
        ]:
            pp.set_editor_property("override_" + prop, True)
            pp.set_editor_property(prop, val)
        c.set_editor_property("post_process_settings", pp)
        render = u.RenderingLibrary
        rt = render.create_render_target2d(
            world,
            1500,
            900,
            u.TextureRenderTargetFormat.RTF_RGBA8,
        )
        c.set_editor_property("texture_target", rt)
        start = time.monotonic()
        c.capture_scene()
        c.capture_scene()
        render.export_render_target(world, rt, str(out), "UE_" + name + ".png")
        # Some UE builds write the entire buffer capacity including padding beyond PNG IEND.
        # Keep the byte-identical image stream only.
        path = out / ("UE_" + name + ".png")
        stream = path.read_bytes()
        stop = stream.index(bytes.fromhex("0000000049454e44ae426082")) + 12
        if stop < len(stream):
            with path.open("r+b") as image_file:
                image_file.truncate(stop)
        print("NW17_CAPTURE", name, time.monotonic() - start)
        # Flush on pixel readback. This is intentionally a synchronous render benchmark.
        if name in ("Prospect", "Gogol"):
            frames = []
            for i in range(-4, 28):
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
            print("NW17_SYNC", name, stats[name]["median_ms"], stats[name]["p95_ms"])
        c.set_editor_property("texture_target", None)
        render.release_render_target2d(rt)
    (out / "metal.json").write_text(
        json.dumps(
            dict(
                level=data["level"],
                layout=data["layout_sha256"],
                views=views,
                renderer=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                pngs={
                    k: hashlib.sha256(
                        (out / ("UE_" + k + ".png")).read_bytes()
                    ).hexdigest()
                    for k, *_ in views
                },
                last_lod_components=tested,
                stats=stats,
            ),
            indent=2,
        )
    )
    print("NW17_CAPTURE_END")
