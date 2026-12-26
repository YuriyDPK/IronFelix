"""Entry point for a dedicated UE editor using -ExecutePythonScript."""

from pathlib import Path
import sys
import unreal as u

folder = (
    Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
    / "Scripts/PalaceArt"
)
sys.path.insert(0, str(folder))
import materials
import meshes
import place

assert __debug__
assert (
    not place.save.get_dirty_map_packages()
    and not place.save.get_dirty_content_packages()
)
materials.materials()
meshes.import_modules()
place.persist(place.install())
