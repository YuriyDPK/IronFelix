from modules import Wall, Batch, ROAD, STONE, PLASTER, RIVER, SLATE


def terrain(data, slab):
    west, east, bridge = Batch(), Batch(), Batch()
    left, right = data["left"], data["right"]
    # Preserve the old shore exactly. Join the existing eastern edge at survey u=470.
    slab(west, [[(470, left[0][1])] + left + [(470, left[-1][1])]], -0.48, 0, ROAD, True)
    slab(east, [right + [(1340, right[-1][1]), (1340, right[0][1])]], -0.48, 0, ROAD, True)
    slab(bridge, [left + right[::-1]], -3.55, -3.45, RIVER, False)
    for ground, line in [(west, left), (east, right)]:
        for a, d in zip(line, line[1:]):
            w = Wall(ground, a, d)
            w.block(-0.01, w.length + 0.01, -0.12, 0.12, -3.7, 0.06, STONE, True)
            if 5 < (a[1] + d[1]) / 2 < 103:
                continue
            w.block(0, w.length, -0.21, 0.21, 0.03, 0.38, SLATE, True)
            w.block(0, w.length, -0.13, 0.13, 0.98, 1.15, SLATE)
            w.block(0, w.length, -0.12, 0.12, 0.38, 1.04, SLATE, True, False)
            n = max(1, int(w.length / 0.8))
            for j in range(n):
                x = w.length * j / n
                w.block(x - 0.046, x + 0.046, -0.06, 0.06, 0.36, 1, SLATE)
    r = data["Bridge"][0]
    slab(bridge, [r], -0.5, 0.067, STONE, True)
    for pair in [[right[3], left[1]], [left[7], right[7]]]:
        w = Wall(bridge, *pair)
        w.block(0, w.length, -0.31, 0.23, 0.05, 1.09, PLASTER, True)
        w.block(0, w.length, -0.38, 0.29, 1.09, 1.23)
        for j in range(24):
            a, d = w.length * j / 24, w.length * (j + 1) / 24

            def z(v):
                return -1.02 - 2.45 * (v / w.length * 2 - 1) ** 2

            w.plane([(a, 0.12, z(a)), (a, 0.12, 0.065), (d, 0.12, 0.065), (d, 0.12, z(d))], STONE)
    # Kerbs stop at the crossing streets. Soil of the Kazan square remains walkable.
    for g, x1, x2, y1, y2 in [
        (west, 451, 558, 4, 10),
        (west, 592, 700, 7, 13),
        (west, 733, 793, 6, 13),
        (west, 456, 670, 38, 44.5),
        (east, 839, 1036, 8, 14),
        (east, 1070, 1310, 9, 15),
        (east, 840, 1004, 41, 49),
        (east, 1066, 1284, 58, 67),
    ]:
        w = Wall(g, (x1, 0), (x2, 0))
        w.block(0, w.length, y1, y2, -0.09, 0.115, PLASTER, True)
        y = y2 if y2 < 20 else y1
        w.block(0, w.length, y - 0.1, y + 0.1, 0.112, 0.14)
    slab(west, data["Park"], -0.12, 0.09, SLATE, True)
    # A light axial walk on the square.
    w = Wall(west, (752, 46), (750, 121))
    w.block(0, w.length, -4.2, 4.2, 0.05, 0.106, PLASTER)
    return west, east, bridge
