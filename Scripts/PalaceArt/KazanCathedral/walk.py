"""Centres of the 86 x 182 cm clearance probes. Heights in metres, relative to city grade."""

from math import sin, cos, dist


def routes(tread=0.79):
    paths = {}

    def stairs(start, unit, width, n=7):
        # Descending tread contacts near the nosing. An 86 cm capsule resting
        # on the midpoint would overlap the back riser. CMC tests both directions.
        x, y = start
        a, b = unit
        return [
            (
                x + width * (j + tread) * a,
                y + width * (j + tread) * b,
                round((1.2 if n == 8 else 1.05) - j * 0.15, 3),
            )
            for j in range(n)
        ]

    for key, q, v in [
        ("north", 40.4, (0, 1)),
        ("west", 52.8, (1, 0)),
        ("south", 36.35, (0, -1)),
    ]:
        p, r = v
        limit = {"north": 29.4, "south": 29.4, "west": 42.3}[key]
        stair = stairs((q * p, q * r), v, 0.4, 8)
        paths[key] = (
            [(limit * p, limit * r, 1.2), ((q - 0.3) * p, (q - 0.3) * r, 1.2)]
            + stair
            + [((q + 3.46) * p, (q + 3.46) * r, 0.09 if key == "north" else 0)]
        )
    for s, token in [(-1, "east"), (1, "west")]:
        row = [(0, 34.34, 1.2), (13.2 * s, 34.34, 1.2), (13.2 * s, 30.23, 1.2)]
        for i in range(19):
            t = 0.232 + i * 0.044
            row.append((s * (4.2 + 43.5 * sin(t)), 72 - 43.5 * cos(t), 1.2))
        row += [(s * 43.2, 53.6, 1.2), (s * 43.56, 56.9, 1.2), (s * 44.38, 56.9, 1.2)]
        row += stairs((44.58 * s, 56.9), (s, 0), 0.38)
        row += [(47.56 * s, 56.9, 0), (48.9 * s, 56.9, 0), (48.9 * s, 85, 0)]
        paths["gallery_" + token] = row
        t = 0.769
        x, y = sin(t), -cos(t)
        paths["curve_" + token] = [
            (s * (4.2 + x * 43.3), 72 + y * 43.3, 1.2),
            (s * (4.2 + x * 35.35), 72 + y * 35.35, 1.2),
        ] + stairs((s * (4.2 + x * 35.04), 72 + y * 35.04), (-x * s, -y), 0.364)
    paths["perimeter"] = [
        (-35, 17, 0),
        (-35, -19, 0),
        (-21, -32, 0),
        (-18, -41, 0),
        (19, -41, 0),
        (24, -24, 0),
        (53, -24, 0),
        (59, -15, 0),
        (59, 12, 0),
        (58, 39, 0),
    ]
    return paths


def probes(tread=0.79):
    for k, row in routes(tread).items():
        for a, b in zip(row, row[1:]):
            n = max(1, int(dist(a, b) / 0.43))
            p = a
            for i in range(n):
                q = tuple(x + (y - x) * (i + 1) / n for x, y in zip(a, b))
                yield k, p, q
                p = q


def world(data, p):
    from math import radians, cos, sin

    x, y, z = p
    a = radians(data["yaw"])
    u, v, _ = data["center"]
    return (
        u + 100 * (x * cos(a) - y * sin(a)),
        v + 100 * (y * cos(a) + x * sin(a)),
        100 * z,
    )
