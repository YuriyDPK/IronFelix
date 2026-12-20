"""Import the already generated castle atlas with Unreal's asset tools."""

import runpy
from pathlib import Path
import unreal as u

root = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
runpy.run_path(str(root / "Scripts/Interface/prepare.py"))["import_plan"]()
print("CASTLE_ATLAS_DONE")
