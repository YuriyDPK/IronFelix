"""Freeze only survey inputs needed by AV17. Never copy other agents' meshes or textures."""

from pathlib import Path
import json
import os

src = Path(__file__).resolve().parent
repo = Path(os.environ.get("AV_ROOT", src.parents[2]))
nw = json.loads((repo / "Saved/NevskyWest/NW17.json").read_text())["lots"]
calibration = json.loads((repo / "Saved/Art/means.json").read_text())
data = {
    "survey": sorted(nw["survey"]),
    "entries": {key: {"ue_cm": d["ue_cm"]} for key, d in nw["entries"].items()},
    "fronts": [f for f in nw["fronts"] if not f["index"]],
    "means": {key: calibration[key] for key in ("Cast", "grey_plaster_02", "Grain")},
}
text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
dest = src / "survey.json"
if dest.exists():
    assert (
        dest.read_text() == text
    ), "NW17 or PA inputs changed. Review the survey before rebasing AV17."
else:
    dest.write_text(text)
