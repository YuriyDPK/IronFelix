"""Small spatial checks for S. No gameplay, frame captures or input simulation."""

from math import ceil, dist
from plan_geometry import inside
import southwest_plan as s


def seam_traces(step):
    # Check both edges of the 6 m overlap with the centre, also between streets.
    # Only sample dry cross-sections, away from the actual waterline.
    for cell in range(-1024, 640, step):
        east = cell + .5
        if any(
            all(inside((east + dx, n), ring) for dx in (-1, 1) for n in (-1025, -1021, -1018.1))
            for ring in (s.LAND[2], s.LAND[4])
        ):
            for north in (-1024.25, -1021, -1017.75):
                yield "Стык с центром", east, north


def traces(step=2):
    yield from seam_traces(step)
    routes = [(name, r, w / 2 + 1 if w > 4 else 0) for name, r, w in s.ROUTES]
    routes.extend((n, [a, b], w / 2 - 0.54) for n, a, b, w, _ in s.BRIDGES.values())
    for name, r, offset in routes:
        for a, b in zip(r, r[1:]):
            length = dist(a, b)
            count = ceil(length / step)
            x, y = [(t - p) / length for p, t in zip(a, b)]
            for j in range(count + 1):
                u = length * j / count
                for d in ((-offset, 0, offset) if offset else (0,)):
                    yield name, a[0] + x * u - y * d, a[1] + y * u + x * d


def verify_paths(world):
    import unreal as u
    from expansion.coverage_grid import DX, DY

    def pos(e, n):
        return u.Vector((n + DY) * 100, (e - DX) * 100, 45)

    # Cross the bounds overlap on Sadovaya and test both sides of two waterways.
    routes = [
        ("Садовая", (416, -1078), (288, -1185)),
        ("Старо-Никольский", (-726, -1848), (-758, -1863)),
        ("Поцелуев", (-974, -997), (-957, -1034)),
        ("Коломна", (-1453, -2173), (-1520, -2202)),
    ]
    for label, a, b in routes:
        path = u.NavigationSystemV1.find_path_to_location_synchronously(world, pos(*a), pos(*b))
        valid = bool(path and path.is_valid() and not path.is_partial())
        print("SOUTHWEST_PATH", label, valid)
        if not valid:
            raise RuntimeError("Recast failed to connect " + label)


def verify_support(world, rows):
    import unreal as u
    from expansion.coverage_grid import DX, DY

    for k in s.expected():
        if not k.startswith("FPad"):
            continue
        actor = rows[k]
        assert not actor.get_editor_property("is_spatially_loaded"), k
        comp = actor.static_mesh_component
        assert comp.get_collision_enabled() == u.CollisionEnabled.QUERY_AND_PHYSICS, k
        for chan in (u.CollisionChannel.ECC_PAWN, u.CollisionChannel.ECC_VEHICLE):
            assert (
                comp.get_collision_response_to_channel(chan) == u.CollisionResponseType.ECR_BLOCK
            ), k
    missed = []
    for count, (name, e, n) in enumerate(traces(), 1):
        p = u.Vector((n + DY) * 100, (e - DX) * 100, 0)
        if not u.SystemLibrary.line_trace_single(
            world,
            p + u.Vector(0, 0, 55),
            p - u.Vector(0, 0, 40),
            u.TraceTypeQuery.TRACE_TYPE_QUERY1,
            False,
            [],
            u.DrawDebugTrace.NONE,
            False,
        ):
            missed.append((name, round(e, 2), round(n, 2)))
    print("SOUTHWEST_SUPPORT", count, len(missed), missed[:8])
    if missed:
        import json
        from continuous_install import SAVED

        (SAVED / "Continuous/S/misses.json").write_text(json.dumps(missed, ensure_ascii=False))
        raise RuntimeError("Missing surface in S. Map not saved.")
