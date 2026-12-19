"""Run once in a clean Unreal Editor session on Petrograd_Blockout."""
import json
from pathlib import Path
import unreal as u

ed = u.get_editor_subsystem(u.UnrealEditorSubsystem)
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
save = u.EditorLoadingAndSavingUtils
world = ed.get_editor_world()
assert world.get_path_name() == '/Game/Maps/Petrograd/Main/Petrograd_Blockout.Petrograd_Blockout'
assert not save.get_dirty_map_packages() and not save.get_dirty_content_packages()
base = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir()))
parts = json.loads((base/'Auto/Parts/parts.json').read_text())
meshes = {k:u.load_asset('/Game/Vehicles/RussoBalt/Meshes/SM_C24_'+k) for k in parts}
assert len(parts) == 10 and all(meshes.values())
cars = [a for a in actors.get_all_level_actors() if isinstance(a,u.DriveableCar)]
for a in actors.get_all_level_actors():
    if isinstance(a,(u.InteractionTestActor,u.PlayerStart)):
        print("C24_ORIGIN",a.get_actor_label(),a.get_actor_location(),a.get_actor_rotation())
if not cars:
    # Parallel to Nevsky, just off the starting line, facing the Admiralty.
    car = actors.spawn_actor_from_class(u.DriveableCar,u.Vector(410,405,100),u.Rotator(yaw=-76.7))
    car.set_actor_label('Russo-Balt C24')
    car.set_folder_path('Vehicles')
else:
    car,=cars
components = {c.get_name():c for c in car.get_components_by_class(u.StaticMeshComponent) if c.get_name() in parts}
assert set(parts)==set(components),str(components)
dirty=False
for k,(x,y,z) in parts.items():
    comp = components[k]
    print('C24_EXISTING',k,comp.static_mesh,comp.get_world_location())
    if not comp.static_mesh:
        car.modify()
        comp.modify()
        comp.set_static_mesh(meshes[k])
        comp.set_relative_location(u.Vector(x,y,z-100),False,True)
        dirty=True
    assert comp.static_mesh==meshes[k]
if dirty:
    assert save.save_dirty_packages(True,False)
for c in car.get_components_by_class(u.StaticMeshComponent):
    if c.get_name() not in parts: continue
    assert c.static_mesh==meshes[c.get_name()]
    print("C24_MOUNT",c.get_name(),c.get_world_location())
print("C24_READY",car.get_actor_location(),car.get_actor_rotation())
