"""Temporary offscreen views of the serialized asset level. No packages saved."""

import json, time
from pathlib import Path
import unreal as u

out = Path(__file__).resolve().parents[3] / "Saved/AdmiraltyDistrict"
host = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
assert host == out / "Stage"
data = json.loads((out / "integration.json").read_text())
assert data["level"].startswith(
    "/Game/Environment/PalaceArt/AdmiraltyDistrict/Levels/L_SD17_"
)
ed = u.get_editor_subsystem(u.EditorActorSubsystem)
lv = u.get_editor_subsystem(u.LevelEditorSubsystem)
assert lv.load_level(data["level"])
world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()


def position(p):
    e, n, z = p
    x, y = data["frame"]["offset"]
    return u.Vector(100 * (n + x), 100 * (e + y), 100 * z)


def orient(p, q):
    return u.MathLibrary.find_look_at_rotation(position(p), position(q))


def spawn(cls, p, q):
    return ed.spawn_actor_from_class(cls, position(p), orient(p, q), True)


# No level lighting is distributed. Illuminate only in the transient review scene.
for a, light, color in [
    ((-170, 42, 270), 6.5, (255, 229, 199)),
    ((-711, -388, 310), 1.96, (198, 223, 255)),
    ((-603, 5, 45), 1.74, (215, 233, 255)),
]:
    actor = spawn(u.DirectionalLight, a, (-530, -145, 0))
    c = actor.get_component_by_class(u.DirectionalLightComponent)
    c.set_mobility(u.ComponentMobility.MOVABLE)
    c.set_intensity(light)
    c.set_light_color(u.LinearColor(*[v / 255 for v in color], 1.0))
    c.set_cast_shadows(light > 5)
ground = ed.spawn_actor_from_class(
    u.StaticMeshActor, position((-460, -130, 0)), u.Rotator(), True
)
ground.static_mesh_component.set_static_mesh(
    u.EditorAssetLibrary.load_asset("/Engine/BasicShapes/Plane")
)
ground.set_actor_scale3d(u.Vector(3300, 3300, 1))
fog = ed.spawn_actor_from_class(
    u.ExponentialHeightFog, position((-500, -150, -1)), u.Rotator(), True
)
fc = fog.get_component_by_class(u.ExponentialHeightFogComponent)
fc.set_fog_density(0.0025)
fc.set_fog_inscattering_color(u.LinearColor(0.49, 0.62, 0.75, 1.0))
u.SystemLibrary.execute_console_command(world, "Editor.AsyncAssetCompilationFinishAll")
print("SD17_CAMERAS")
for name, p, q, fov in [
    ("Eye", (-540, -168, 1.77), (-589, -193, 11.3), 60),
    ("Portico", (-464, -281, 1.77), (-510, -337, 8), 60),
    ("Above", (-345, -148, 320), (-590, -285, 0), 62),
]:
    if name == "Above":
        fc.set_fog_density(0.0004)
        top = spawn(u.DirectionalLight, (-490, -200, 540), q)
        fill = top.get_component_by_class(u.DirectionalLightComponent)
        fill.set_mobility(u.ComponentMobility.MOVABLE)
        fill.set_intensity(12.0)
        fill.set_cast_shadows(False)
    camera = spawn(u.SceneCapture2D, p, q)
    c = camera.get_component_by_class(u.SceneCaptureComponent2D)
    c.set_editor_property("capture_every_frame", False)
    c.set_editor_property("capture_on_movement", False)
    c.set_editor_property("capture_source", u.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    c.set_editor_property("fov_angle", fov)
    pp = c.get_editor_property("post_process_settings")
    for prop, val in [
        ("auto_exposure_min_brightness", 1.0),
        ("auto_exposure_max_brightness", 1.0),
        ("auto_exposure_bias", 0.6),
    ]:
        pp.set_editor_property("override_" + prop, True)
        pp.set_editor_property(prop, val)
    c.set_editor_property("post_process_settings", pp)
    render = u.RenderingLibrary
    rt = render.create_render_target2d(
        world, 1500, 1000, u.TextureRenderTargetFormat.RTF_RGBA8
    )
    c.set_editor_property("texture_target", rt)
    start = time.monotonic()
    c.capture_scene()
    c.capture_scene()
    render.export_render_target(world, rt, str(out), "UE_" + name + ".png")
    print("SD17_CAPTURE", name, time.monotonic() - start)
print("SD17_CAPTURE_END")
