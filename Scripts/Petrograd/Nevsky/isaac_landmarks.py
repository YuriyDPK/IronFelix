"""Unique silhouettes, common plan coordinates in metres. See Isaac_1917.md for approximations."""

from math import cos, sin, pi, atan2
from modules import Batch, Wall, STONE, PLASTER, GLASS, SLATE
from palace_forms import solid, rod, figure
from east_landmarks import turned


def oriented(batch, center, angle):
    x, y = center
    return Wall(batch, center, (x + cos(angle), y + sin(angle)))


def cross(w, x, y, z, h):
    w.block(x - h * 0.033, x + h * 0.033, y - h * 0.033, y + h * 0.033, z, z + h, STONE)
    w.block(x - h * 0.24, x + h * 0.24, y - h * 0.033, y + h * 0.033, z + h * 0.63, z + h * 0.70, STONE)


def order(w, x, y, b, h, r):
    turned(
        w,
        x,
        y,
        [
            (b, r * 1.35),
            (b + 0.045 * h, r * 1.35),
            (b + 0.061 * h, r),
            (b + 0.87 * h, r * 0.87),
            (b + 0.90 * h, r),
            (b + 0.97 * h, r * 1.32),
            (b + h, r * 1.32),
        ],
        PLASTER,
        16,
    )
    for z in [b, b + h - 0.034 * h]:
        w.block(x - 1.42 * r, x + 1.42 * r, y - 1.42 * r, y + 1.42 * r, z, z + 0.034 * h)
    w.block(x - 0.84 * r, x + 0.84 * r, y - 0.84 * r, y + 0.84 * r, b, b + h, STONE, True, False)


def dome(w, x, y, z, r, h, count):
    # Ellipsoidal roof, radial standing seams and a solid lantern seat.
    def at(a, t):
        return x + r * cos(a) * cos(t), y + r * sin(a) * cos(t), z + h * sin(t)

    for j in range(12):
        t, u = 1.38 * j / 12, 1.38 * (j + 1) / 12
        for i in range(count * 2):
            a, c = i * pi / count, (i + 1) * pi / count
            w.plane([at(a, t), at(c, t), at(c, u), at(a, u)], PLASTER)
            if i % 2 == 0:
                rod(w, at(a, t), at(a, u), r * 0.009, STONE)
    w.ring(x, y, z + 0.98 * h, z + h, r * 0.20, r * 0.18, STONE, 32)


def cathedral(ring):
    batch = Batch()
    center = tuple((min(q) + max(q)) / 2 for q in zip(*ring))
    a = atan2(ring[10][1] - ring[7][1], ring[10][0] - ring[7][0])
    core = oriented(batch, center, a)
    core.block(-33, 31, -32.8, 32.8, -0.25, 34.8, PLASTER, True)
    core.block(-33.7, 31.7, -33.5, 33.5, 34.4, 35.6, STONE)
    core.block(-32.8, 30.8, -32.6, 32.6, 35.6, 38, SLATE)
    # The long sides face the two squares. Eight columns across the front, four pairs behind.
    for j in range(4):
        w = oriented(batch, center, a + j * pi / 2)
        long = j % 2 == 0
        count = 8
        offset = [32.8, 33, 32.8, 31][j]
        end = [41.9, 48, 42, 47.5][j]
        half = 19.55 if long else 24.9
        base = 2.6
        w.block(-half, half, offset - 0.3, end, -0.24, base, SLATE, True)
        for i in range(16):
            w.block(
                -half, half, end + i * 0.39, end + (i + 1) * 0.39, -0.07, base * (16 - i) / 16, PLASTER, True
            )
        for i in range(count):
            x = (i - 3.5) * 4.84
            order(w, x, end - 2.2, base, 17.1, 1.01)
            if long and i in (0, 1, 6, 7):
                for d in (end - 5.3, end - 8.3):
                    order(w, x, d, base, 17.1, 1.01)
        for z, h, edge, mat in [(19.65, 0.6, 0.1, STONE), (20.25, 2.4, 0, PLASTER), (22.65, 0.7, 0.5, STONE)]:
            w.block(-19.1 - edge, 19.1 + edge, offset - 1, end + edge, z, z + h, mat)
        w.pediment(0, 23.3, 38.2, 7.3, end)
        # Fill roof gables, including the side returns to the central attic.
        for x in [-19.1, 19.1]:
            w.plane(
                [(x, offset, 23.3), (0, offset, 30.6), (0, end, 30.6), (x, end, 23.3)][:: 1 if x > 0 else -1],
                SLATE,
            )
        for x in [-17.8, 0, 17.8]:
            figure(w, x, end - 0.2, 23.6 if x else 30.6, 3.8, "angel")
        for x in (-9.8, 0, 9.8):
            w.block(x - 3.4, x + 3.4, offset - 0.2, offset + 0.38, base, 14.4, STONE)
            w.block(x - 3, x + 3, offset + 0.35, offset + 0.43, base, 13.8, GLASS)
            w.block(x - 0.09, x + 0.09, offset + 0.43, offset + 0.5, base, 13.8, PLASTER)
        for x in (-25.5, 25.5):
            w.block(x - 6, x + 6, offset - 0.3, offset + 0.42, 0.02, 3.2, SLATE)
            w.block(x - 2.96, x + 2.96, offset + 0.1, offset + 0.45, 5.1, 16.9, STONE)
            w.block(x - 2.5, x + 2.5, offset + 0.43, offset + 0.48, 5.6, 16.3, GLASS)
            w.pediment(x, 17, 6.6, 1.9, 0.65)
        for z, h in [(21, 0.85), (23, 1), (32.4, 1.4)]:
            w.block(-32, 32, offset - 1, offset + 1.2, z, z + h)
        # Rotating this corner four times places one belfry per corner.
        x = -27.2
        y = 26.4
        w.block(x - 4.1, x + 4.1, y - 4.1, y + 4.1, 33, 39.4, PLASTER)
        w.block(x - 4.4, x + 4.4, y - 4.4, y + 4.4, 39.1, 39.8)
        w.ring(x, y, 39.6, 45.9, 2.1, 2.1, GLASS, 16)
        for i in range(8):
            t = i * pi / 4
            w.ring(x + 3.36 * cos(t), y + 3.36 * sin(t), 39.7, 46, 0.42, 0.36, STONE, 10)
        turned(w, x, y, [(45.9, 4.35), (46.7, 4.35), (48.2, 3.8), (48.5, 4.18)], STONE)
        dome(w, x, y, 48.5, 3.84, 3.5, 12)
        w.ring(x, y, 51.9, 53, 0.73, 0.65)
        cross(w, x, y, 53, 2.5)
    turned(
        core,
        0,
        0,
        [
            (35, 19.7),
            (39, 19.7),
            (39.5, 20.4),
            (41.2, 20.4),
            (42, 19.8),
            (43, 19.8),
            (43.2, 16.6),
            (59.2, 16.6),
            (60, 20.5),
            (62, 20.5),
            (62.5, 21),
            (63, 21),
            (63.1, 17.7),
            (70, 17.7),
            (70.6, 18.3),
        ],
        PLASTER,
        64,
    )
    for i in range(24):
        t = i * pi / 12
        order(core, 18.85 * cos(t), 18.85 * sin(t), 43, 16.5, 0.87)
        q = oriented(batch, center, a + t - pi / 2)
        q.block(-1.32, 1.32, 16.3, 16.67, 45.1, 57.1, GLASS)
        q.block(-1.08, 1.08, 17.3, 17.8, 64.1, 68.9, GLASS)
        q.block(-0.10, 0.10, 17.7, 18, 64, 69)
        q.block(-0.6, 0.6, 19.1, 20.3, 62.9, 64.3, STONE)
        if i % 2 == 0:
            figure(q, 0, 19.6, 64.2, 2.9, "angel")
    dome(core, 0, 0, 70.6, 17.75, 18.8, 24)
    turned(
        core,
        0,
        0,
        [
            (89, 3.82),
            (89.7, 3.9),
            (90.2, 3.2),
            (94.8, 3.2),
            (95.1, 3.8),
            (95.5, 3.8),
            (96.8, 3),
            (97.9, 1.5),
            (98.2, 0.56),
        ],
        STONE,
    )
    for i in range(12):
        q = oriented(batch, center, a + i * pi / 6)
        q.block(-0.53, 0.53, 3.05, 3.27, 90.4, 94.5, GLASS)
    cross(core, 0, 0, 98.2, 3.3)
    return batch


def nicholas(pos):
    batch = Batch()
    w = oriented(batch, pos, atan2(-186, -175))
    turned(
        w,
        0,
        0,
        [
            (-0.1, 5.4),
            (0.32, 5.4),
            (0.48, 4.7),
            (0.72, 4.7),
            (0.9, 4),
            (1.8, 3.5),
            (2, 3.7),
            (2.55, 3.15),
            (4.9, 2.9),
            (5.15, 3.45),
            (5.65, 3.45),
            (5.82, 2.54),
            (8.7, 2.15),
            (9.05, 2.63),
            (9.6, 2.63),
            (9.76, 2.28),
        ],
        PLASTER,
        32,
    )
    for i in range(4):
        q = oriented(batch, pos, i * pi / 2 + 0.1)
        figure(q, 0, 2.65, 5.6, 2.78, "angel", SLATE)
        q.block(-1.85, 1.85, 2.6, 3.06, 2.7, 4.8, SLATE)
    w.block(-2.7, 2.7, -2.7, 2.7, -0.12, 9.6, STONE, True, False)
    # Rearing horse, two hind legs in contact, lifted forelegs and a seated rider.
    solid(w, -0.2, 0, 12.25, 2.28, 0.72, 0.95, SLATE, 16)
    solid(w, -1.55, 0, 12.05, 0.96, 0.78, 1.1)
    rod(w, (1.14, 0, 12.33), (1.95, 0, 14.4), 0.84)
    solid(w, 2.36, 0, 14.28, 0.91, 0.44, 0.51)
    rod(w, (2.43, 0, 14.23), (2.99, 0, 13.6), 0.4)
    rod(w, (-2, 0, 12.4), (-3.15, 0, 11), 0.3)
    rod(w, (-3.15, 0, 11), (-3, 0, 10.2), 0.23)
    for side in (-1, 1):
        for chain in [
            [(-1.5, 12.1), (-1.08, 11.3), (-1.82, 10.6), (-1.62, 9.65)],
            [(1.26, 12.45), (2.35, 12.12 + 0.32 * side), (1.96, 11.33 + 0.36 * side)],
        ]:
            for i, ((x, z), (u, h)) in enumerate(zip(chain, chain[1:])):
                rod(w, (x, side * 0.44, z), (u, side * 0.48, h), 0.31 - 0.054 * i)
        rod(w, (2.06, side * 0.22, 14.45), (1.92, side * 0.29, 15.08), 0.13)
        rod(w, (0, side * 0.26, 13.61), (0.54, side * 0.86, 12.7), 0.26)
        rod(w, (0.54, side * 0.86, 12.7), (0.16, side * 0.88, 11.8), 0.2)
        rod(w, (0, side * 0.48, 14.78), (0.88, side * 0.49, 14.12), 0.21)
        rod(w, (0.88, side * 0.49, 14.12), (2.7, side * 0.41, 13.8), 0.04)
    solid(w, 0, 0, 14.12, 0.51, 0.61, 1.12)
    solid(w, 0.08, 0, 15.57, 0.36, 0.38, 0.48)
    w.ring(0, 0, 15.76, 16, 0.47, 0.41, SLATE)
    w.ring(0, 0, 16, 16.3, 0.13, 0.07, SLATE)
    for i in range(24):
        q = oriented(batch, pos, i * pi / 12)
        q.block(-1.08, 1.08, 7.65, 7.73, 0.17, 1.1, STONE, True, False)
        q.block(-1.08, 1.08, 7.65, 7.73, 1, 1.09, SLATE)
        q.ring(0, 7.68, 0, 1.29, 0.09, 0.08, SLATE)
    return batch
