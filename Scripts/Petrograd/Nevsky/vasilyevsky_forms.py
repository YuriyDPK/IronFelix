"""Individual silhouettes of the Spit, University Embankment and the lines."""

from math import cos, sin, pi
from modules import Batch, PLASTER, STONE, SLATE, GLASS
from east_landmarks import turned
from north import portico
from isaac_landmarks import order, dome, cross
from palace_forms import solid, rod, figure
from liteiny import aligned
from peterside_landmarks import ray
from taurida_landmarks import drum
import vasilyevsky_plan as v


def exchange():
    # The survey includes the stepped stylobate. The cella stands well inside it.
    b = Batch()
    w = aligned(b, *v.centre("Exchange"), 0.598)
    w.block(-45, 45, -34.7, 34.7, -0.26, 3.8, PLASTER, True)
    for i in range(4):
        a = ray(w, 0, 0, i)
        width, depth, count = (42.6, 32.2, 14) if not i % 2 else (32.2, 42.6, 10)
        # Ten on the ends, fourteen along the sides, shared corner columns.
        for j in range(count):
            if i % 2 and j in (0, count - 1):
                continue
            x = width * (2 * j / (count - 1) - 1)
            order(a, x, depth, 3.8, 12.85, 1.02)
            a.block(x - 1.42, x + 1.42, depth - 1.42, depth + 1.42, 16.33, 16.82)
        for j in range(19):
            d = depth + 3.1 + (18 - j) * 0.388
            a.block(
                -width + 1.8, width - 1.8, depth + 2, d, -0.05, 0.2 * (j + 1), STONE
            )
        a.block(
            -width + 1.8,
            width - 1.8,
            depth + 2,
            depth + 10,
            -0.1,
            3.2,
            STONE,
            True,
            False,
        )
        for z, h, d, m in (
            (16.65, 1.5, 1.46, PLASTER),
            (18.15, 0.42, 1.78, STONE),
            (18.57, 0.51, 1.99, PLASTER),
        ):
            a.block(-width - d, width + d, depth - 4, depth + d, z, z + h, m)
        for j in range(count * 3):
            x = width * (2 * j / (count * 3 - 1) - 1)
            a.block(x - 0.32, x + 0.32, depth + 1.4, depth + 1.56, 16.91, 17.92, STONE)
        if i % 2:
            a.pediment(0, 19.08, 68.5, 7.23, depth + 1.89)
            for j in range(-2, 3):
                figure(
                    a,
                    j * 2.7,
                    26.8,
                    25.9 - abs(j) * 0.41,
                    4.2 - abs(j) * 0.52,
                    "raised",
                )
            for s in (-1, 1):
                for j in range(4):
                    x = s * (3.3 + j * 2)
                    solid(
                        a,
                        x,
                        depth + 1.88,
                        21.9 - j * 0.42,
                        1.41,
                        0.63,
                        1.38 - j * 0.2,
                        STONE,
                    )
    # Double-pitch roof and raised trading hall.
    for s in (-1, 1):
        w.plane(
            [
                (-44.6, 0, 26.3),
                (-44.6, 34 * s, 19.08),
                (44.6, 34 * s, 19.08),
                (44.6, 0, 26.3),
            ][::s]
        )
    w.block(-32, 32, -21.6, 21.6, 3.6, 20.2, PLASTER, True)
    for i in range(4):
        a = ray(w, 0, 0, i)
        d = 32 if i % 2 else 21.6
        for x in range(-16 if i % 2 else -28, 17 if i % 2 else 29, 8):
            a.panel(x - 1.88, x + 1.88, 4, 13.1, d + 0.08, GLASS)
            a.block(x - 2.37, x + 2.37, d, d + 0.59, 13.1, 13.5)
            a.pediment(x, 13.5, 5, 1.11, d + 0.25)
    return b


def rostrum(w, x, y, direction, base):
    # A projecting ship's prow with a ram, gunwale and shield.
    a = ray(w, x, y, direction)
    for j in range(6):
        z = 0.25 * j
        depth = 4.18 + 0.21 * j
        a.block(
            -0.49 - 0.097 * j,
            0.49 + 0.097 * j,
            1.28,
            depth,
            base + z,
            base + z + 0.25,
            STONE if j in (1, 5) else SLATE,
        )
    a.block(-0.16, 0.16, 3.7, 5.75, base + 0.05, base + 0.33, SLATE)
    rod(a, (0, 5.15, base + 1.4), (0, 5.6, base + 2.33), 0.16)
    solid(a, 0, 5.66, base + 2.34, 0.31, 0.31, 0.32, STONE)
    for s in (-1, 1):
        solid(a, 1.1 * s, 3.42, base + 1.21, 0.17, 0.77, 0.77, STONE)
        for j in range(4):
            rod(
                a,
                (0.6 * s, 2.1 + j * 0.53, base + 1.38),
                (1.6 * s, 2.84 + j * 0.55, base + 2.31),
                0.064,
            )


def spit():
    b = Batch()
    for key in v.SOURCE["rostral"]:
        w = aligned(b, *v.centre(key), 0.598)
        for j in range(5):
            r = 6.9 - 0.48 * j
            w.block(-r, r, -r, r, -0.09, 0.22 * (j + 1), STONE, j == 0)
        w.block(-4, 4, -4, 4, 0.86, 5.25, SLATE, True)
        w.block(-4.42, 4.42, -4.42, 4.42, 5.25, 5.86)
        turned(
            w,
            0,
            0,
            [
                (5.86, 3.45),
                (6.34, 3.45),
                (6.62, 2.64),
                (7.35, 2.36),
                (26.92, 1.72),
                (27.31, 2.04),
                (27.99, 2.87),
                (28.42, 2.96),
            ],
            PLASTER,
            36,
        )
        for i in range(4):
            for j in (0, 2):
                rostrum(w, 0, 0, j + i % 2, 8.35 + i * 4.86)
        for i in (0, 2):
            a = ray(w, 0, 0, i)
            solid(a, 0, 4.52, 2.18, 2.14, 0.91, 0.94, PLASTER)
            solid(a, -0.52, 4.38, 3.25, 1.08, 0.94, 1.57, PLASTER)
            solid(a, -0.63, 4.52, 4.91, 0.56, 0.58, 0.67, STONE)
            for s in (-1, 1):
                rod(a, (-0.61, 4.6, 3.74), (s * 1.94, 5.15, 2.07), 0.36, PLASTER)
                rod(a, (s * 0.75, 4.95, 2.2), (s * 2.22, 5.85, 1.27), 0.51, PLASTER)
        for j in range(24):
            a, c = 2 * pi * j / 24, 2 * pi * (j + 1) / 24
            w.ring(2.78 * cos(a), 2.78 * sin(a), 28.4, 29.52, 0.066, 0.066, SLATE, 6)
            rod(
                w,
                (2.78 * cos(a), 2.78 * sin(a), 29.5),
                (2.78 * cos(c), 2.78 * sin(c), 29.5),
                0.075,
            )
        turned(
            w, 0, 0, [(28.42, 0.84), (30.64, 0.77), (31.45, 1.52), (32, 1.61)], SLATE
        )
    return b


def church(b):
    w = aligned(b, -1617.8, 282.7, 0.58)
    for x, y, z, r, h in [(0, 0, 12.3, 6.83, 6.9)] + [
        (s * 6.92, t * 6.1, 12.1, 2.12, 3.66) for s in (-1, 1) for t in (-1, 1)
    ]:
        drum(w, x, y, z, r, h, 8, False)
        z += h
        dome(w, x, y, z, r * 1.05, r * 1.13, 16)
        z += r * 1.14
        w.ring(x, y, z - 0.39, z + 2.22, r * 0.25, r * 0.21, PLASTER)
        turned(
            w,
            x,
            y,
            [(z + 2.22, r * 0.26), (z + 3, r * 0.225), (z + 3.73, 0.135)],
            SLATE,
        )
        cross(w, x, y, z + 3.7, 2.4 if not x else 1.24)
    x = -22.8
    for z, r, h in ((11, 3.56, 7), (18, 2.94, 6.9)):
        for j in range(4):
            a = ray(w, x, 0, j)
            a.block(-r, r, r - 0.69, r + 0.35, z, z + 0.43)
            for sign in (-1, 1):
                order(a, sign * r * 0.71, r, z + 0.4, h - 0.82, 0.34)
            a.block(-r, r, r - 0.62, r + 0.44, z + h - 0.45, z + h)
        w.ring(x, 0, z + h - 0.51, z + h, r + 0.48, r + 0.48, STONE, 8)
    turned(
        w,
        x,
        0,
        [(24.9, 3.5), (26.4, 2.5), (27.78, 1.35), (28.9, 1.27), (34.18, 0.076)],
        SLATE,
        12,
    )
    cross(w, x, 0, 34.1, 2.18)


def colleges(b):
    # Survey axis is south-east to north-west. Repeat along the 389 m facade.
    w = aligned(b, -729.2, 487.6, -1.771)
    for i in range(12):
        x = -197.1 + (i + 0.5) * 32.38
        for side in (-1, 1):
            a = ray(w, x, 0, 1 + side)
            a.block(-5.3, 5.3, 10.8, 13.24, 0.2, 14.4, PLASTER)
            for dx in (-4.74, -2.16, 2.16, 4.74):
                a.block(dx - 0.31, dx + 0.31, 13.2, 13.72, 0.35, 14.22)
            for dx in (-3.48, 0, 3.48):
                for z in (1.3, 5.9, 10.22):
                    a.panel(dx - 0.73, dx + 0.73, z, z + 2.34, 13.28, GLASS)
                    a.block(dx - 0.98, dx + 0.98, 13.22, 13.57, z - 0.17, z)
                    a.block(dx - 0.047, dx + 0.047, 13.25, 13.38, z, z + 2.34, STONE)
            a.block(-5.92, 5.92, 11.8, 13.96, 14.22, 14.72)
            a.pediment(0, 14.72, 11.62, 3.38, 13.43)
            a.ring(0, 13.46, 17.72, 18.55, 0.29, 0.26)
            for sign in (-1, 1):
                for j in range(5):
                    u = sign * (6.61 + j * 1.9)
                    a.block(u - 0.22, u + 0.22, 10.04, 12.97, 4.56, 13.84)
        for sign in (-1, 1):
            w.plane(
                [
                    (x - 16.05, sign * 12.23, 14.03),
                    (x + 16.05, sign * 12.23, 14.03),
                    (x + 12.1, 0, 20.3),
                    (x - 12.1, 0, 20.3),
                ][::sign]
            )
            w.plane(
                [
                    (x + 16.05 * sign, 12.23, 14.03),
                    (x + 16.05 * sign, -12.23, 14.03),
                    (x + 12.1 * sign, 0, 20.3),
                ][::sign]
            )


def finish(b, key):
    if key == "Collegia":
        colleges(b)
    elif key == "Cathedral":
        church(b)
    elif key == "Kunstkamera":
        # The 1747 fire left the upper observatory absent until the 1940s.
        w = aligned(b, -443.5, 477.5, 1.125)
        for z, r, h in [(14.7, 9.3, 5.87), (20.57, 7.74, 5.56)]:
            drum(w, 0, 0, z, r, h, 12, False)
        turned(
            w,
            0,
            0,
            [(26.13, 8.45), (27.45, 6.04), (28.67, 1.35), (29, 0.12)],
            SLATE,
            24,
        )
        for s in (-1, 1):
            w.block(s * 36 - 9, s * 36 + 9, -2.2, 18.41, 15, 17.55, PLASTER)
            w.block(s * 36 - 9.3, s * 36 + 9.3, -2.31, 18.62, 17.55, 18.22)
            for side in (-1, 1):
                w.plane(
                    [
                        (s * 36 - 9.3, 8.2 + side * 10.4, 18.22),
                        (s * 36 + 9.3, 8.2 + side * 10.4, 18.22),
                        (s * 36 + 4.4, 8.2, 22.07),
                        (s * 36 - 4.4, 8.2, 22.07),
                    ][::side]
                )
    elif key == "Art":
        w = aligned(b, -1222.4, 6.5, 0.575)
        w.ring(0, 0, 15, 20, 11.78, 11.49, PLASTER, 32)
        drum(w, 0, 0, 19.87, 10.94, 4.05, 20, False)
        dome(w, 0, 0, 23.92, 11.78, 8.74, 28)
        turned(w, 0, 0, [(32.2, 2.6), (32.94, 2.25), (33.53, 0.39)], STONE)
        for side in (-1, 1):
            x = side * 59.7
            w.block(x - 8.51, x + 8.51, -11.2, 4.86, 17.55, 19.5, PLASTER)
            w.block(x - 8.86, x + 8.86, -11.62, 5.17, 19.5, 20.22, STONE)
    elif key == "Customs":
        w = aligned(b, -614.3, 836, -0.34)
        drum(w, 0, 0, 15.2, 6.6, 6.34, 12, False)
        dome(w, 0, 0, 21.54, 7.03, 4.18, 24)
        w.ring(0, 0, 25.45, 31, 0.103, 0.08, SLATE)
        for s in (-1, 1):
            figure(w, s * 5.87, -7, 16.3, 2.6, "raised")
    elif key == "Menshikov":
        w = aligned(b, -919.5, 176.8, 0.58)
        for s in (-1, 1):
            x = s * 22.2
            w.block(x - 5.3, x + 5.3, -3.84, 8.07, 12.9, 14.75)
            for y in (-3.7, 7.9):
                w.block(x - 5.4, x + 5.4, y - 0.21, y + 0.23, 14.75, 15.18, SLATE)
    elif key == "Three":
        w = aligned(b, -1644.8, 307.1, 0.58)
        drum(w, 0, 0, 10.8, 3.48, 3.83, 8, False)
        dome(w, 0, 0, 14.63, 3.65, 3.4, 16)
        cross(w, 0, 0, 18, 1.7)
    elif key == "Academy":
        w = aligned(b, -524.8, 398.1, 0.68)
        for x in (-37, 37):
            w.block(x - 8.2, x + 8.2, -6.84, 8.31, 15.23, 16.28)
            for j in range(6):
                w.block(x - 7.75 + j * 3, x - 7.26 + j * 3, 8.18, 8.84, 3.92, 15.25)


def detail(k, w, i, cfg):
    key = k[5:]
    L = w.length
    if key == "Academy" and i == 4:
        portico(w, L / 2, 8, 3.04, 3.77, 10.91, 4.25, True)
    elif key == "Customs" and i == 1:
        portico(w, L / 2, 6, 3.04, 4.42, 9.74, 2.78, True)
    elif key == "Art" and 3 <= i <= 21:
        for j in range(round(L / 4.5)):
            w.column((j + 0.5) * L / round(L / 4.5), 5.41, 17.8, 0.53, 0.27)
    elif key == "Menshikov" and L > 12:
        n = round(L / 4)
        for j in range(n + 1):
            w.block(j * L / n - 0.25, j * L / n + 0.25, -0.11, 0.41, 0.42, 12.81)
        w.block(0, L, -0.13, 0.53, 12.81, 13.47)
    elif key in ("WarehouseSouth", "WarehouseNorth", "Market", "w28566717") and L > 10:
        n = round(L / 5)
        for j in range(n):
            x = (j + 0.5) * L / n
            w.arcade_band(x, 3.62, 0.37, 4.54, 1.67)
            w.block(x - 2.02, x + 2.02, 0, 0.4, 4.79, 5.03)
    elif key == "Kunstkamera" and i in (15, 22):
        for j in range(10):
            x = L * j / 9
            w.block(x - 0.31, x + 0.31, -0.1, 0.5, 0.5, 15.5)
            w.block(x - 0.45, x + 0.45, -0.1, 0.65, 14.53, 15.35)
    elif key in ("Cathedral", "Three") and L > 8:
        for j in range(round(L / 4)):
            w.arcade_band((j + 0.5) * L / round(L / 4), 2.95, 0.5, 10.5, 1.4)
