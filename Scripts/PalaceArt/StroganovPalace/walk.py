"""Pedestrian routes in metres. Shared pavements are checked in isolation only."""

from math import sin, cos, dist


def routes():
    x = 36.78128897768368
    return {
        "axis": [
            (x, 4.6, 0),
            (x, 0.52, 0),
            (x, 0, 0.12),
            (x, -14.5, 0.12),
            (x, -20.4, 0.12),
        ],
        "west_lane": [
            (x + 0.95, 3, 0),
            (x + 0.95, 0.53, 0),
            (x + 0.95, 0, 0.12),
            (x + 0.95, -15, 0.12),
            (43.88, -16.2, 0.12),
        ],
        "east_lane": [
            (x - 0.95, 3, 0),
            (x - 0.95, 0.53, 0),
            (x - 0.95, 0, 0.12),
            (x - 0.95, -15, 0.12),
            (17.65, -18.7, 0.12),
        ],
        "court": [
            (x, -18, 0.12),
            (45, -18, 0.12),
            (49.18, -21.6, 0.12),
            (50.05, -33, 0.12),
            (46, -39.55, 0.12),
            (18.66, -39.55, 0.12),
            (14.107, -36.64, 0.12),
            (14.2, -19.35, 0.12),
            (x, -18, 0.12),
        ],
        "sphinx": [(48.9, -31.961, 0.12), (54.77, -31.961, 0.12)],
        "south": [(x, -39.57, 0.12), (x, -42.664, 0.12)],
        "lobbies": [(35.535, -6.69, 0.12), (37.993, -6.69, 0.12)],
        "east": [(14.2, -31.244, 0.12), (12.051, -31.237, 0.12)],
        "street": [
            (1.7, 3.54, 0),
            (76.43, 3.54, 0),
            (77.31, -8.501, 0),
            (78.684, -49.191, 0),
        ],
        "street_east": [(7.739, 3.54, 0), (7.739, 0.843, 0)],
        "gallery": [(16.29, -18.54, 0.12), (16.21, -14.88, 0.12)],
        "court_stair": [(44.87, -18, 0.12), (44.74, -14.13, 0.12)],
        "street_door": [(65.81, 3.54, 0), (65.81, 0.843, 0)],
    }


def probes():
    for k, row in routes().items():
        for a, b in zip(row, row[1:]):
            n = max(1, int(dist(a, b) / 0.32))
            prev = a
            for i in range(1, n + 1):
                q = tuple(x + (y - x) * i / n for x, y in zip(a, b))
                yield k, prev, q
                prev = q


def world(data, p):
    from math import radians

    x, y, z = p
    a = radians(data["yaw"])
    u, v, _ = data["center"]
    return (
        u + 100 * (x * cos(a) - y * sin(a)),
        v + 100 * (y * cos(a) + x * sin(a)),
        100 * z,
    )
