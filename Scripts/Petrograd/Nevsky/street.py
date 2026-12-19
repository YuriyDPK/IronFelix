"""Street surfaces and single-span Police Bridge, in drawing metres."""

from modules import Batch, Wall, ROAD, RIVER, SLATE, PLASTER, STONE


def landscape(water, bridge, slab):
    ground = Batch()
    # Split the two shores at the end caps of the OSM extract.
    near = water[19:] + water[:1]
    far = water[1:19]
    assert near[0][1] < 0 < near[-1][1] and far[-1][1] < 0 < far[0][1]
    west = [(-52, near[0][1])] + near + [(-52, near[-1][1])]
    east = [(470, far[0][1])] + far + [(470, far[-1][1])]
    # Only the river surface sits below pavement level.
    slab(ground, [west], -0.48, 0, ROAD, True)
    slab(ground, [east], -0.48, 0, ROAD, True)
    slab(ground, [water], -3.85, -3.7, RIVER, False)
    for chain in (near, far):
        for a, b in zip(chain, chain[1:]):
            w = Wall(ground, a, b)
            w.block(-0.018, w.length + 0.018, -0.22, 0.16, -4, 0.16, SLATE, True)
            if not 6.56 < (a[1] + b[1]) * 0.5 < 44.85:
                w.block(-0.05, w.length + 0.05, -0.27, 0.20, 0.14, 0.95, PLASTER, True)
                w.block(-0.06, w.length + 0.06, -0.34, 0.27, 0.95, 1.10)
    # Paving between the modern street fronts and the estimated kerb.
    for x0, x1, y0, y1 in [
        (27, 295, 12.5, 17.4),
        (323, 406, 13.2, 17.5),
        (-12, 157, 34.9, 40.5),
        (184, 298, 34.9, 40),
        (330, 390, 34.8, 39.6),
    ]:
        w = Wall(ground, (x0, 0), (x1, 0))
        w.block(0, w.length, y0, y1, -0.04, 0.115, PLASTER, True)
        y = y1 if y0 < 20 else y0
        w.block(0, w.length, y - 0.15, y + 0.15, 0.108, 0.13, STONE)
    crossing = Batch()
    slab(crossing, [bridge], -0.79, 0.04, PLASTER, True)
    for a, b in ((bridge[5], bridge[6]), (bridge[11], bridge[0])):
        w = Wall(crossing, a, b)
        w.block(0, w.length, -3.7, 0.02, 0.025, 0.17, STONE, True)
        w.block(0, w.length, -0.36, 0, 0.17, 0.42, SLATE)
        w.block(0, w.length, -0.26, -0.1, 1.14, 1.26, SLATE)
        w.block(0, w.length, -0.31, 0, 0.15, 1.28, SLATE, True, False)
        for i in range(81):
            x = w.length * i / 80
            radius = 0.13 if i % 10 == 0 else 0.035
            w.block(x - radius, x + radius, -0.18 - radius, -0.18 + radius, 0.39, 1.17, SLATE)
        for x in (0.47, w.length - 0.47):
            w.block(x - 0.45, x + 0.45, -0.66, 0.25, -3.8, 1.58, STONE, True)
            w.block(x - 0.51, x + 0.51, -0.72, 0.31, 1.58, 1.71, PLASTER)
        for i in range(32):
            a, b = w.length * i / 32, w.length * (i + 1) / 32

            def underside(s):
                return -3.58 + 2.53 * (1 - (2 * s / w.length - 1) ** 2)

            w.plane(
                [(a, 0.025, underside(a)), (a, 0.025, 0.02), (b, 0.025, 0.02), (b, 0.025, underside(b))],
                SLATE,
            )
            w.plane(
                [
                    (a, 0.04, underside(a)),
                    (a, 0.04, underside(a) + 0.21),
                    (b, 0.04, underside(b) + 0.21),
                    (b, 0.04, underside(b)),
                ],
                STONE,
            )
    return ground, crossing
