"""UE Editor Python. Load only the start and the northern approach for visual inspection."""
import unreal as u

editor = u.get_editor_subsystem(u.UnrealEditorSubsystem)
world = editor.get_editor_world()
if editor.get_game_world() or not world or world.get_path_name().split(".")[0] != (
    "/Game/Maps/Petrograd/Main/Petrograd_Blockout"
):
    raise RuntimeError("Остановите PIE и откройте основную карту Petrograd_Blockout.")

# Labels are assigned by apply_level.py. Skip HLOD and never modify packages or game sources.
names = {
    "NEV_" + key
    for key in (
        "Shore Bridge EWest EEast ECanal CWater CWest CEast C11 C12 C13 C14 CCourt CTrees "
        "C03 C04 C05 C06 01 02 03 04 05 06 07-09 08 10 11 12 13 15 16 18"
    ).split()
}
wp = u.WorldPartitionBlueprintLibrary
actors = [d for d in wp.get_actor_descs() if str(d.label) in names]
if len(actors) != len(names) or {str(d.label) for d in actors} != names:
    raise RuntimeError("Состав выбранных акторов изменился. Уточните ключи до подгрузки.")
wp.load_actors([d.guid for d in actors])
print("IF_PREVIEW_LOADED", len(actors))
