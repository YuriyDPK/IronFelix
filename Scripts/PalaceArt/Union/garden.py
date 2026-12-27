"""Rebuild only the shared historical square, omitting the AP17 parterre."""

from pathlib import Path
import sys, json, math, ast

root = Path(__file__).resolve().parents[3]
source = root / "Scripts/Petrograd/Nevsky/build.py"
out = root / "Saved/CityUnion"
# The old Blender entry executes the whole city at top level. Use its definitions only.
tree = ast.parse(source.read_text())
end = next(
    i
    for i, n in enumerate(tree.body)
    if isinstance(n, ast.FunctionDef) and n.name == "export"
)
tree.body = tree.body[: end + 1]
scope = dict(__file__=str(source), __name__="subset")
sys.argv += ["castle"]
exec(compile(tree, str(source), "exec"), scope)
scope["OUT"] = out
from continuous_plan import PATHS, MONUMENT
from continuous_landmarks import gardens, point

assert set(PATHS) == {"r8280619", "r1770781"}
original, _ = gardens(scope["slab"])
PATHS.pop("r1770781")
batch, trees = gardens(scope["slab"])
assert original.hulls == batch.hulls and len(original.faces) > len(batch.faces)
data = scope["export"]("CI17_Catherine", batch, point(*MONUMENT))
data["kept_trees"] = len(trees)
assert math.dist(data["location"], [-36968.740187, 119034.551861, 0]) < 0.01
(out / "garden.json").write_text(json.dumps(data, indent=1))
