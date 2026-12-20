"""Load the castle and start-area actors for an editor-only visual review."""

import json
import os
from math import hypot
from pathlib import Path
import unreal as u

editor = u.get_editor_subsystem(u.UnrealEditorSubsystem)
world = editor.get_editor_world()
assert not editor.get_game_world() and world.get_path_name().split(".")[0] == (
    "/Game/Maps/Petrograd/Main/Petrograd_Blockout"
)
saved = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir()))
castle = json.loads((saved / "Castle/Build/imported.json").read_text())
start = (
    "Shore Bridge EWest EEast ECanal CWater CWest CEast C11 C12 C13 C14 CCourt CTrees "
    "C03 C04 C05 C06 01 02 03 04 05 06 07-09 08 10 11 12 13 15 16 18"
).split()
focus = os.getenv("NEV_FOCUS", "castle")
cx, cy = {
    "castle": (35000, 125000),
    "field": (77130, 90500),
    "summer": (98130, 109100),
    "million": (83000, 53000),
    "salt": (78000, 131000),
}[focus]


def in_view(record):
    x, y, _ = record["location"]
    width, height, _ = record["bounds"]
    return hypot(x - cx, y - cy) < 26500 + hypot(width, height)


nearby = [key for key, record in castle.items() if in_view(record)]
names = {"NEV_" + key for key in nearby + start}
wp = u.WorldPartitionBlueprintLibrary
descs = [d for d in wp.get_actor_descs() if str(d.label) in names]
assert {str(d.label) for d in descs} == names, names - {str(d.label) for d in descs}
wp.load_actors([d.guid for d in descs])
print("CASTLE_EDITOR_READY", len(descs))
