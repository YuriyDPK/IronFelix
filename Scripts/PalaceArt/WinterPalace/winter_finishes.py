"""WP17 material recipes shared by Blender and UE. No engine imports or writes."""

import json
from pathlib import Path
import re

# These names apply only to legacy NEV PWinter geometry. In particular,
# the generic NEV slate slot differs from an explicitly marked WP17 zinc part.
SHELL_MAP = {"Lime": "Plaster", "Trim": "Stucco", "Reveal": "Glazing", "Zinc": "Roof"}
_PILOT = {
    "Plaster",
    "Stucco",
    "Relief",
    "Plinth",
    "Ironwork",
    "Glazing",
    "Frame",
    "Patina",
}
_EXTERIOR = {"Roof", "Gilt", "Zinc", "CopperRoof", "Soot", "StoneTrim", "Lead"}


def validate_finishes(cfg, palette=None, means=None):
    """Check merged WP17 recipes before export/import, including optional PA tile means."""
    missing = (_PILOT | _EXTERIOR) - cfg.keys()
    if missing:
        raise ValueError(f"Missing WP17 finishes: {sorted(missing)}")
    if means is not None and palette is None:
        raise ValueError("PA palette required to check tile means")
    for slot, recipe in cfg.items():
        if not isinstance(recipe, (list, tuple)) or len(recipe) != 5:
            raise ValueError(f"Invalid WP17 finish recipe for {slot}")
        parent, rgb, rough, metal, strength = recipe
        if not isinstance(rgb, str) or not re.fullmatch(r"[a-fA-F0-9]{6}", rgb):
            raise ValueError(f"Invalid WP17 sRGB for {slot}")
        if (
            not isinstance(parent, str)
            or not parent
            or (palette is not None and parent not in palette)
        ):
            raise ValueError(f"Unknown PA parent for {slot}: {parent}")
        for value in (rough, metal, strength):
            if type(value) not in (int, float) or not 0 <= value <= 1:
                raise ValueError(f"Invalid WP17 PBR scalar for {slot}: {value}")
        if means is not None:
            tile = palette[parent][0]
            levels = means.get(tile, ())
            if len(levels) != 3 or any(
                type(v) not in (int, float) or not 0 < v <= 255 for v in levels
            ):
                raise ValueError(f"Missing or invalid PA means for {slot}: {tile}")
    return cfg


def load_finishes(palette=None, means=None):
    """Keep accepted pilot lists unchanged for the content-addressed MI cache."""
    src = Path(__file__).parent
    pilot = json.loads((src / "finishes.json").read_text(encoding="utf-8"))
    extension = json.loads((src / "finishes_ext.json").read_text(encoding="utf-8"))
    if extension.keys() != _EXTERIOR or pilot.keys() & extension.keys():
        raise ValueError("WP17 exterior keys are incomplete or overlap the pilot")
    return validate_finishes({**pilot, **extension}, palette, means)


if __name__ == "__main__":
    print(f"WP17_FINISHES_OK {len(load_finishes())}")
