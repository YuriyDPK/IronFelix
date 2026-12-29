"""Read the saved full-city Recast through the project's usual query path, then check new routes."""

from pathlib import Path
import os, runpy, json
import unreal as u

root = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
tag = os.environ["UNION_TAG"]
scope = os.environ.get("UNION_SCOPE", "CityUnion")
out = root / "Saved" / scope / tag
os.environ.update(CITY_MODE="query", CITY_TAG=tag)
(root / "Saved/FullCity" / tag).mkdir()
assert (
    json.loads((root / "Saved/Architecture/Integration.lock").read_text())["pid"]
    == os.getppid()
)
ns = runpy.run_path(str(root / "Scripts/PalaceArt/City/navigation.py"))
world = ns["world"]
plan = json.loads((root / "Docs/Historical/Union/Deployment.json").read_text())["plan"]
if scope == "Trio":
    site = json.loads((root / "Docs/Historical/Trio/Site.json").read_text())
    plan["routes"].update(site["plan"]["routes"])
result = {}


def point(p):
    return u.Vector(*p) + u.Vector(0, 0, 36)


for name, line in plan["routes"].items():
    # Closed courtyards have identical ends. A one-point path is invalid in UE.
    legs = zip(line, line[1:]) if line[0] == line[-1] else [(line[0], line[-1])]
    routes = []
    for a, b in legs:
        path = u.NavigationSystemV1.find_path_to_location_synchronously(
            world, point(a), point(b)
        )
        routes.append(
            dict(
                ok=bool(path and path.is_valid() and not path.is_partial()),
                points=[[v.x, v.y, v.z] for v in path.path_points] if path else [],
            )
        )
    result[name] = dict(ok=all(r["ok"] for r in routes), legs=routes)
bad = [k for k, r in result.items() if not r["ok"]]
(out / "new_paths.json").write_text(json.dumps(result, indent=1))
print("UNION_NAV", len(result), bad)
assert not bad, bad
print("UNION_DONE query")
