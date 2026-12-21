"""X integration checks. Keep dimensions in UE centimetres except the EN trace data."""

from math import ceil, dist
from expansion.coverage_grid import DX, DY
import industrial_plan as s

# Coalesce 2x2 old tiles (52 -> 104 cells) without changing the voxel grid.
TILE_CM = 1976
VOLUMES = {
    "Central": (-107000, 267000, -248000, 482000),
    "Southwest": (-224000, -105000, -244000, 56000),
    "North": (240000, 489000, -198000, 265000),
    "Narva": (-435000, -221000, -536000, -76000),
    "Works": (-747000, -431000, -535000, -140000),
}


def estimate(width, layers=3):
    return ceil(
        layers
        * sum(
            ((x1 - x0) // width + 1) * ((y1 - y0) // width + 1)
            for x0, x1, y0, y1 in VOLUMES.values()
        )
    )


def bounds_tag(name):
    return "IronFelix_Nav_" + name


def fit(primary, others, actors, world):
    import unreal as u

    (recast,) = [
        a for a in actors.get_all_level_actors() if isinstance(a, u.RecastNavMesh)
    ]
    before = recast.get_editor_property("TileSizeUU")
    limit = recast.get_editor_property("TileNumberHardLimit")
    layers = recast.get_editor_property("AverageLayersPerTile")
    assert estimate(TILE_CM, layers) < limit
    changed = False
    if before != TILE_CM:
        assert before in (988, 1000), before
        recast.modify()
        recast.set_editor_property("TileSizeUU", float(TILE_CM))
        assert recast.get_editor_property("TileSizeUU") == TILE_CM
        changed = True
    print("X_RECAST", before, TILE_CM, estimate(TILE_CM, layers), limit)
    p = primary.get_actor_location()
    scale = primary.get_actor_scale3d()
    assert abs(p.x - scale.x * 100 + 107000) < 1
    result = []
    for name, (x0, x1, y0, y1) in VOLUMES.items():
        tag = bounds_tag(name)
        existing = [a for a in others if tag in map(str, a.tags)]
        if name == "Central":
            v = primary
        elif existing:
            (v,) = existing
        else:
            v = actors.duplicate_actor(primary, world, u.Vector(0, 0, 0))
            assert v and v != primary
            v.set_actor_label("Petrograd_Nav_" + name)
            v.tags = [*v.tags, u.Name(tag)]
            changed = True
        pos = u.Vector((x0 + x1) / 2, (y0 + y1) / 2, p.z)
        size = u.Vector((x1 - x0) / 200, (y1 - y0) / 200, scale.z)
        if (v.get_actor_location() - pos).length() > 0.1 or (
            v.get_actor_scale3d() - size
        ).length() > 0.0001:
            v.modify()
            v.set_actor_scale3d(size)
            v.set_actor_location(pos, False, False)
            changed = True
        centre, radius = v.get_actor_bounds(False)
        assert (
            (centre - pos).length() < 1
            and abs(radius.x - size.x * 100) < 1
            and abs(radius.y - size.y * 100) < 1
        ), name
        result.append(v)
    assert all(v in result for v in others)
    print("X_NAV_BOUNDS", len(result), changed)
    return changed, result


def traces(step=3):
    for name, r, w in (
        s.ROADS
        + [("Аллея", r, 2.4) for r in s.PATHS]
        + [(name, [a, b], -w) for name, a, b, w, f in s.BRIDGES.values()]
    ):
        offset = w / 2 + 1 if w > 4 else 0 if w > 0 else abs(w) / 2 - 0.58
        for a, b in zip(r, r[1:]):
            L = dist(a, b)
            n = ceil(L / step)
            x, y = (b[0] - a[0]) / L, (b[1] - a[1]) / L
            for i in range(n + 1):
                for d in ((-offset, 0, offset) if offset else (0,)):
                    yield name, a[0] + x * i * L / n - y * d, a[
                        1
                    ] + y * i * L / n + x * d


def verify_support(world, rows):
    import unreal as u

    for k in s.expected():
        if not k.startswith("FPad"):
            continue
        actor = rows[k]
        assert not actor.get_editor_property("is_spatially_loaded"), k
        component = actor.static_mesh_component
        assert (
            component.get_collision_enabled() == u.CollisionEnabled.QUERY_AND_PHYSICS
        ), k
        for channel in (u.CollisionChannel.ECC_PAWN, u.CollisionChannel.ECC_VEHICLE):
            assert (
                component.get_collision_response_to_channel(channel)
                == u.CollisionResponseType.ECR_BLOCK
            ), k
    missing = []
    for count, (name, e, n) in enumerate(traces(), 1):
        p = u.Vector((n + DY) * 100, (e - DX) * 100, 0)
        hit = u.SystemLibrary.line_trace_single(
            world,
            p + u.Vector(0, 0, 55),
            p - u.Vector(0, 0, 40),
            u.TraceTypeQuery.TRACE_TYPE_QUERY1,
            False,
            [],
            u.DrawDebugTrace.NONE,
            False,
        )
        if not hit:
            missing.append((name, round(e, 2), round(n, 2)))
    print("X_SUPPORT", count, len(missing), missing[:10])
    if missing:
        from continuous_install import SAVED
        import json

        (SAVED / "Continuous/X/misses.json").write_text(
            json.dumps(missing, ensure_ascii=False)
        )
        raise RuntimeError("Missing support at street or bridge. Stopping before save.")


def verify_paths(world):
    import unreal as u

    def pos(p):
        return u.Vector((p[1] + DY) * 100, (p[0] - DX) * 100, 45)

    routes = [(k, data[1], data[2]) for k, data in s.BRIDGES.items()]
    routes.extend(
        [
            ("Southwest", (-1757, -2132), (-1936, -2658)),
            ("North", (352, 2373), (199, 2689)),
            ("Works", (-2117, -4218), (-2180, -4960)),
            ("Port", (-2760, -2726), (-3391, -3140)),
        ]
    )
    for label, a, b in routes:
        path = u.NavigationSystemV1.find_path_to_location_synchronously(
            world, pos(a), pos(b)
        )
        valid = bool(path and path.is_valid() and not path.is_partial())
        print("X_PATH", label, valid)
        if not valid:
            raise RuntimeError("No complete Recast path: " + label)
