"""Blender-source envelope test before UE import. Also used for the integration plan."""

from layout import *

source = json.loads((OUT / "source.json").read_text())
items = json.loads((OUT / "placement.json").read_text())


def drawing(p):
    return local(*p)[:2]


def transform(p, x, y):
    # Local Blender axes, drawing coordinates on output.
    u, v = drawing(p["at"])
    a = radians(ANGLE - p["yaw"])
    x *= p["scale"][0]
    return (u + x * cos(a) - y * sin(a), v + x * sin(a) + y * cos(a))


def bodies():
    for item in items:
        for x, y, z, w, d, h, n, angle, rise in source[item["id"]]["ucx"]:
            z += item["at"][2] * 0.01
            if rise or z + h / 2 < 0.77 or z - h / 2 > 2.66:
                continue
            u, v = transform(item, x, y)
            a = radians(ANGLE - item["yaw"]) + angle
            yield item["id"], u, v, cos(a), sin(a), w * item["scale"][
                0
            ] / 2, d / 2, z - h / 2, z + h / 2


def clearance(body, point):
    key, x, y, c, s, w, d, bottom, top = body
    dx, dy = point[0] - x, point[1] - y
    return hypot(max(0, abs(dx * c + dy * s) - w), max(0, abs(-dx * s + dy * c) - d))


def supports():
    """Check the same centre samples as the UE trace, including inclined stair UCX."""
    shapes = []
    for item in items:
        if item["id"] not in {
            "Court",
            "Pavilion",
            "Spine",
            "Ramp",
            "Deck",
            "IslandDeck",
            "Square",
        }:
            continue
        for x, y, z, w, d, h, n, angle, rise in source[item["id"]]["ucx"]:
            if n != 4 or z + h * 0.5 > 1.1:
                continue
            u, v = transform(item, x, y)
            a = radians(ANGLE - item["yaw"]) + angle
            shapes.append(
                (
                    u,
                    v,
                    cos(a),
                    sin(a),
                    w * item["scale"][0] * 0.5,
                    d * 0.5,
                    z + h * 0.5 + item["at"][2] * 0.01,
                    rise,
                    item["id"],
                )
            )

    def under(x, y, z):
        for u, v, c, s, w, d, top, rise, key in shapes:
            dx, dy = x - u, y - v
            if abs(dx * c + dy * s) > w + 0.00001:
                continue
            local = -dx * s + dy * c
            if (
                abs(local) <= d + 0.00001
                and abs(top + rise * 0.5 * local / d - z) < 0.165
            ):
                yield key

    total = 0
    for name, line in routes().items():
        for p, q in zip(line, line[1:]):
            n = ceil(dist(p, q) / 0.39)
            for i in range(n + 1):
                pos = [a + (b - a) * i / n for a, b in zip(p, q)]
                found = set(under(*pos))
                if pos[2] > 0.16:
                    found.discard("Court")
                assert found, (name, pos)
                total += 1
    print("FS17 supported samples", total)


def run():
    assert len(items) == len(set((p["id"], tuple(p["at"]), p["yaw"]) for p in items))
    assert set(source) == set(p["id"] for p in items)
    for i, coords in enumerate(paths().values()):
        for p, q in zip(coords, rails[i][1::-1]):
            assert dist(p, point(*section(*q), 0.065)) < 0.001
    for p in items:
        assert not p["pitch"] or not source[p["id"]]["ucx"]
    supports()
    obs = list(bodies())
    print(
        len(source),
        len(items),
        len(obs),
        "triangles",
        sum(source[p["id"]]["triangles"] for p in items),
    )
    for k, line in routes().items():
        near = 10
        for p, q in zip(line, line[1:]):
            n = ceil(dist(p, q) / 0.14)
            nearb = [b for b in obs if clearance(b, p) < dist(p, q) + 2]
            for i in range(n + 1):
                pos = [a + (b - a) * i / n for a, b in zip(p, q)]
                for b in nearb:
                    if b[-1] < pos[2] + 0.08 or b[-2] > pos[2] + 2.11:
                        continue
                    d = clearance(b, pos)
                    if d < near:
                        near = d
                        where = (pos[:2], b[:3])
        print(k, round(near, 3))
        assert near > 0.54, (k, near, where)
    for k, p, q in probes():
        nearest = next(
            (
                b[0]
                for i in range(101)
                for b in obs
                if b[-2] <= p[2] <= b[-1]
                and clearance(b, [x + (y - x) * i / 100 for x, y in zip(p, q)]) == 0
            ),
            None,
        )
        assert nearest == k, (k, nearest)


if __name__ == "__main__":
    run()
