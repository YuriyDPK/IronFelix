"""Architectural profiles of the Petrograd side, in metres. No final materials."""

from math import cos, sin, pi, dist
from modules import Wall, Batch, PLASTER, STONE, GLASS, SLATE
from east_landmarks import turned
from isaac_landmarks import cross, dome, order
from palace_forms import rod, solid, figure
from liteiny import aligned
from north import portico
from north_plan import point, drawing_rings
from plan_geometry import edges
from taurida_landmarks import drum, onion
from znamenskaya import radial
from peterside_plan import GATES, FORT


def ray(w, x, y, direction):
    a = direction * pi / 2
    return Wall(w.b, w.at(x, y, 0)[:2], w.at(x + cos(a), y + sin(a), 0)[:2])


def clock(w, z):
    # Vertical face in the outer plane of each belfry bay.
    for j in range(32):
        a, b = [t * pi / 16 for t in (j, j + 1)]
        w.plane(
            [
                (0, 0.64, z),
                (2 * cos(a), 0.64, z + 2 * sin(a)),
                (2 * cos(b), 0.64, z + 2 * sin(b)),
            ],
            SLATE,
        )
        rod(
            w,
            (2 * cos(a), 0.66, z + 2 * sin(a)),
            (2 * cos(b), 0.66, z + 2 * sin(b)),
            0.105,
            STONE,
        )
    for j in range(12):
        a = j * pi / 6
        rod(
            w,
            (1.47 * cos(a), 0.72, z + 1.47 * sin(a)),
            (1.82 * cos(a), 0.72, z + 1.82 * sin(a)),
            0.067,
            STONE,
        )
    for x, y in [(-0.97, 0.56), (1.24, 1.03)]:
        rod(w, (0, 0.77, z), (x, 0.77, z + y), 0.095, STONE)


def cathedral(b):
    w = aligned(b, 211.6, 1424.7, 0.458)
    # The clock tower is at the western end, the sanctuary dome is to the east.
    for j, (z, t, r) in enumerate([(16, 31, 8.35), (31, 45, 6.35), (45, 60, 4.88)]):
        for i in range(4):
            a = ray(w, 0, 0, i)
            face = Wall(b, a.at(0, r, 0)[:2], a.at(1, r, 0)[:2])
            wid = r * 0.88
            for sign in (-1, 1):
                face.block(
                    *sorted((sign * wid * 0.5, sign * r)), -1.63, 0.02, z, t, PLASTER
                )
                for k in (0.62, 0.85):
                    order(face, sign * r * k, 0.47, z + 0.46, t - z - 1.6, 0.395)
            face.opening(
                0,
                wid,
                z + 0.74,
                t - (5.1 if j == 2 else 1.8),
                t,
                arch=wid * 0.49,
                through=True,
            )
            face.block(-r, r, -1.11, 0.58, z, z + 0.78)
            face.block(-r - 0.45, r + 0.45, -1, 0.91, t - 0.65, t + 0.06)
            if j == 2:
                clock(face, t - 2.7)
            if j != 2:
                for side in (-1, 1):
                    # Curved volutes at the changes of width.
                    for v in range(10):
                        u = side * (r - 2.23 + v * 0.262)
                        face.block(
                            u - 0.14,
                            u + 0.14,
                            -1.9,
                            -0.15,
                            t,
                            t + 0.24 + 3.1 * (1 - v / 10) ** 2,
                        )
        w.block(-r, r, -r, r, t - 0.45, t + 0.11, SLATE)
    turned(
        w,
        0,
        0,
        [(60, 6.95), (61, 6.72), (62, 5.25), (64, 3.54), (66, 3.26), (66.3, 3.7)],
        SLATE,
        8,
    )
    drum(w, 0, 0, 66.1, 2.96, 6.7, 8, True)
    turned(
        w,
        0,
        0,
        [
            (72.8, 3.64),
            (74, 3.21),
            (75.2, 2.34),
            (76, 1.34),
            (78, 1.18),
            (115.8, 0.155),
        ],
        STONE,
        16,
    )
    solid(w, 0, 0, 115.9, 0.76, 0.76, 0.74, STONE)
    cross(w, 0, 0, 116.3, 6.2)
    figure(w, 1.31, 0, 116.3, 3.1, "angel", STONE)
    for i in (0, 1):
        for j in range(5):
            rod(
                w,
                (1.5, 0.1, 118.3),
                (4.1 - 0.22 * j, i * 0.82, 120.52 - j * 0.35),
                0.145,
                STONE,
            )
    drum(w, 44, 0, 18.3, 7.23, 7.85, 12, False)
    dome(w, 44, 0, 26, 7.89, 6.54, 16)
    drum(w, 44, 0, 32.4, 1.66, 3.84, 8, False)
    onion(w, 44, 0, 36.16, 1.7, 2.49)


def mosque(b):
    w = aligned(b, 650.2, 1993.9, 0.29)
    drum(w, 0, -1, 19.65, 10.48, 5.5, 24, False)
    # Fluted cupola on a high drum, topped with a crescent.
    turned(
        w,
        0,
        -1,
        [
            (25, 11.4),
            (26.9, 11.93),
            (29.7, 11.47),
            (33, 9.42),
            (35.36, 6.34),
            (36.55, 3.1),
            (37.4, 0.34),
        ],
        SLATE,
        64,
    )
    for j in range(48):
        a = j * pi / 24
        p = [
            (r * cos(a), r * sin(a) - 1, z)
            for z, r in [
                (25, 11.45),
                (26.9, 12),
                (29.7, 11.54),
                (33, 9.49),
                (35.36, 6.42),
                (36.55, 3.18),
                (37.4, 0.39),
            ]
        ]
        for u, v in zip(p, p[1:]):
            rod(w, u, v, 0.138, STONE)

    def moon(x, y, h):
        w.ring(x, y, h - 2, h - 0.8, 0.072, 0.062, STONE)
        for j in range(12):
            a, c = [pi * (0.32 + l * 1.36 / 12) for l in (j, j + 1)]
            rod(
                w,
                (x + 0.51 * cos(a), y, h - 0.52 + 0.51 * sin(a)),
                (x + 0.51 * cos(c), y, h - 0.52 + 0.51 * sin(c)),
                0.076,
                STONE,
            )

    moon(0, -1, 39)
    for sign in (-1, 1):
        x = sign * 13
        y = -17.5
        turned(
            w,
            x,
            y,
            [
                (0, 2.54),
                (15, 2.54),
                (20, 2.02),
                (37.3, 1.76),
                (38.6, 2.63),
                (39.1, 2.69),
                (39.5, 1.62),
            ],
            PLASTER,
            16,
        )
        for z in (21.5, 31.8, 39.05, 40.23):
            w.ring(
                x,
                y,
                z,
                z + 0.23,
                2.64 if z >= 39 else 2.03,
                2.65 if z >= 39 else 2.05,
                STONE,
                24,
            )
        for i in range(20):
            d = radial(w, x, y, 2.58, i, 20)
            d.block(-0.07, 0.07, -0.09, 0.09, 39, 40.27)
        drum(w, x, y, 39.3, 1.62, 4.55, 8, True)
        dome(w, x, y, 43.8, 1.92, 2.58, 8)
        moon(x, y, 48)
    # Northern portal with recessed pointed arch.
    a = ray(w, 0, 0, 2)
    for sign in (-1, 1):
        a.block(*sorted((sign * 4, sign * 7.75)), 21, 25, -0.1, 22.72, STONE, True)
    a.block(-4, 4, 22, 25, 17, 22.7, STONE)
    a.panel(-4, 4, 0, 17, 22.72, GLASS)
    a.block(-4, 4, 22, 22.6, -0.1, 16, PLASTER, True)
    for j in range(4):
        for sign in (-1, 1):
            q = [
                (
                    sign * (4 + j * 0.48) * (1 - (k / 12) ** 1.85),
                    25.1 - j * 0.07,
                    10.6 + (6.4 + j * 0.55) * k / 12,
                )
                for k in range(13)
            ]
            for u, v in zip(q, q[1:]):
                rod(a, u, v, 0.17, PLASTER)
    a.block(-8.1, 8.1, 20.8, 25.4, 22.55, 23.1)


def landmark(b, key):
    if key == "Cathedral":
        cathedral(b)
    if key == "Mosque":
        mosque(b)
    if key == "Crypt":
        w = aligned(b, 282.7, 1487.6, 0.45)
        drum(w, 0, 0, 14.4, 9.86, 5.91, 12, False)
        turned(
            w,
            0,
            0,
            [
                (20.22, 10.88),
                (22, 9.2),
                (24, 7.93),
                (27.3, 6.87),
                (29, 4.8),
                (30, 2.22),
            ],
            SLATE,
            8,
        )
        drum(w, 0, 0, 29.91, 2.44, 4.9, 8, False)
        onion(w, 0, 0, 34.8, 2.8, 3.84)
    if key == "Kshesinskaya":
        w = aligned(b, 683.8, 1896.9, 0.52)
        w.ring(0, 0, 0, 10.7, 3.36, 3.36, PLASTER, 12)
        w.ring(0, 0, 10.45, 10.84, 3.76, 3.74, STONE, 12)
        for j in range(12):
            f = radial(w, 0, 0, 3.31, j, 12)
            for z in (1, 5.8):
                f.panel(-0.46, 0.46, z, z + 3.35, 0.04, GLASS)
        turned(
            w, 0, 0, [(10.8, 3.85), (12.41, 2.79), (14.6, 0.67), (15, 0.4)], SLATE, 12
        )
        w.ring(0, 0, 14.8, 17.1, 0.09, 0.04, SLATE)
        # Glazed winter garden towards the avenue.
        w.block(-2.2, 8.7, 2.5, 6.35, 0.04, 5.53, GLASS, True)
        for i in range(10):
            u = -2.2 + 1.21 * i
            w.block(u - 0.086, u + 0.086, 6.3, 6.56, 0.04, 5.7)
            rod(w, (u, 6.43, 5.6), (u, 2.04, 7.1), 0.093, SLATE)
        w.plane(
            [
                (-2.25, 6.41, 5.55),
                (8.74, 6.41, 5.55),
                (8.74, 2, 7.05),
                (-2.25, 2, 7.05),
            ],
            GLASS,
        )
    if key == "Cabin":
        w = aligned(b, 1038, 1783, 0.42)
        # The log cabin is enclosed in its 19th-century protective masonry case.
        w.block(-6, 6, -2.8, 2.8, 0, 2.7, SLATE)
        for z in (3.85, 4.14, 4.43):
            w.block(-6.3, 6.3, 10.7, 11.4, z, z + 0.16)
        for i in range(4):
            a = ray(w, 0, 0, i)
            for j in range(-18, 18):
                a.block(j - 0.043, j + 0.043, 17.94, 18.08, 0.04, 1.42, SLATE)
            for z in (0.19, 1.24):
                a.block(-18, 18, 17.94, 18.08, z, z + 0.14, SLATE)
    if key == "Trinity":
        # No intact tower and no restored cupola after the 1913 fire.
        w = aligned(b, 826, 1745)
        w.block(-6.3, 6.3, -8.6, 8.6, 6.15, 7.31, SLATE)
        for j in range(-5, 6):
            w.block(j - 0.067, j + 0.067, 8.55, 8.77, 3.6, 7.52, STONE)
    if key == "Chapel":
        w = aligned(b, 854, 1717)
        drum(w, 3, 0, 6.3, 2.43, 3.74, 8, False)
        onion(w, 3, 0, 10, 2.68, 4.25)
    if key == "Boat":
        w = aligned(b, 170.8, 1452.5, 0.43)
        figure(w, 0, 0, 7.86, 3.6, "statue", STONE)
    if key == "Mint":
        for x, y in [(162, 1316), (112, 1423)]:
            w = aligned(b, x, y)
            drum(w, 0, 0, 8.8, 4, 4.14, 12, False)
            dome(w, 0, 0, 12.88, 4.56, 2.76, 12)
    if key == "People":
        w = aligned(b, 10, 2041, 0.44)
        drum(w, 0, 0, 14.86, 12.36, 5.32, 16, False)
        dome(w, 0, 0, 20, 13.43, 7.47, 20)


def detail(k, w, i, cfg):
    key = k[5:]
    h = sum(cfg["levels"])
    x = w.length / 2
    if key == "Mint" and i == 10:
        portico(w, x, 6, 3.8, 0.45, h - 1, 2.8, True)
    elif (
        key in ("Commandant", "Engineers", "Brandt", "Boat", "Guard") and w.length > 15
    ):
        portico(w, x, 4, 2.98, 0.46, h - 0.74, 1.23, True)
    elif key == "Cathedral" and w.length > 19:
        for j in range(6):
            y = (j + 0.45) * w.length / 6
            for s in (-0.43, 0.43):
                w.column(y + s, 0.41, h - 0.21, 0.34, 0.47, True)
        w.block(0, w.length, -0.1, 0.38, 8.88, 9.19)
    elif key == "Arsenal" and w.length > 10:
        for j in range(round(w.length / 5)):
            q = (j + 0.5) * w.length / round(w.length / 5)
            w.arcade_band(q, 3.36, 0.52, 11.85, 1.65)
        for z in (5.8, 11.87, 16.83):
            w.block(0, w.length, -0.12, 0.54, z, z + 0.28)
        if w.length > 36:
            w.pediment(x, h, 19.8, 3.16, 0.85)
    elif key == "Mosque" and w.length > 11:
        for j in range(round(w.length / 4.5)):
            w.arcade_band(
                (j + 0.5) * w.length / round(w.length / 4.5), 3.22, 0.42, h - 1.2, 1.67
            )
    elif key in ("Hemp0", "Hemp1", "Hemp2", "Market") and w.length > 30:
        for j in range(round(w.length / 6)):
            w.arcade_band(
                (j + 0.5) * w.length / round(w.length / 6), 4.4, 0.3, 4.36, 1.74
            )


def gate_cut(a, c, p, q):
    # Clip the edge against a gate axis in its own longitudinal and lateral coordinates.
    vx, vy = [(v - u) / dist(p, q) for u, v in zip(p, q)]
    lo, hi = 0.0, 1.0
    for dx, dy, l, h in [(vx, vy, -1.7, dist(p, q) + 1.7), (-vy, vx, -3.35, 3.35)]:
        v = (a[0] - p[0]) * dx + (a[1] - p[1]) * dy
        delta = (c[0] - a[0]) * dx + (c[1] - a[1]) * dy
        if abs(delta) < 1e-8:
            if v < l or v > h:
                return None
        else:
            x, y = sorted(((l - v) / delta, (h - v) / delta))
            lo, hi = max(lo, x), min(hi, y)
    return (lo, hi) if hi > lo else None


def gate(b, p, q, name, h):
    dx, dy = [(v - u) / dist(p, q) for u, v in zip(p, q)]
    w = Wall(b, point(*q), point(q[0] - dy, q[1] + dx))
    depth = dist(p, q)
    for j in range(2):
        face = w if not j else Wall(b, point(*p), point(p[0] + dy, p[1] - dx))
        face.opening(0, 5.64, 0.08, 6.45, h, 2.82, True, True)
        for sign in (-1, 1):
            face.block(*sorted((sign * 2.82, sign * 4.85)), -1.74, 0.35, -0.06, h)
            face.column(sign * 3.48, 0.21, h - 0.45, 0.47, 0.77)
        face.block(-5.09, 5.09, -1.8, 0.89, h - 0.56, h + 0.06)
    for sign in (-1, 1):
        w.block(*sorted((sign * 2.82, sign * 3.56)), -depth, 0, -0.12, h, STONE, True)
    w.block(-3, 3, -depth, 0, 6.48, h, STONE, True)
    for j in range(18):
        u, v = [k * pi / 18 for k in (j, j + 1)]
        w.plane(
            [
                (2.82 * cos(t), y, 3.63 + 2.82 * sin(t))
                for t, y in ((u, 0), (v, 0), (v, -depth), (u, -depth))
            ],
            PLASTER,
        )
    if name.startswith("Петров"):
        w.block(-5.91, 5.91, -2, 0.82, h, h + 4.54, PLASTER)
        w.pediment(0, h + 4.54, 12.13, 2.92, 1.1)
        for s in (-1, 1):
            for j in range(15):
                a = 6 + j * 0.29
                w.block(
                    *sorted((s * a, s * (a + 0.3))),
                    -1.6,
                    0.34,
                    h - 0.36,
                    h + 4.5 * (1 - j / 15) ** 2,
                )
            w.column(s * 5.36, h, h + 4.42, 0.37, 0.87)
            solid(w, s * 5.5, 0.1, h + 5, 0.53, 0.53, 0.53, STONE)
        w.panel(-3.64, 3.64, h + 0.5, h + 4.1, 0.94, SLATE)
        for sign in (-1, 1):
            for j in range(6):
                rod(
                    w,
                    (0, 1.17, h + 1.25),
                    (sign * (2.85 - 0.15 * j), 1.2, h + 3.45 - j * 0.35),
                    0.148,
                    STONE,
                )
        solid(w, 0, 1.27, h + 2.02, 0.64, 0.19, 1, STONE)
    else:
        w.pediment(0, h, 10.6, 2.12, 1.15)


def fort(key, slab):
    b = Batch()
    h = 8.38 if key == "Fort" else 6.96
    slab(b, drawing_rings(FORT[key]), h - 0.3, h, SLATE, False)
    for loop in FORT[key]:
        for a, c in edges(loop):
            w = Wall(b, point(*a), point(*c))
            cuts = sorted(v for p, q, _ in GATES[key] if (v := gate_cut(a, c, p, q)))
            last = 0
            for left, right in cuts + [(1, 1)]:
                x, y = last * w.length, left * w.length
                if y > x + 0.026:
                    w.block(x - 0.09, y + 0.09, -0.61, 0.03, -0.21, h, PLASTER, True)
                    w.block(x - 0.11, y + 0.11, -0.26, 0.27, -0.23, 1.09, SLATE)
                    w.block(x - 0.1, y + 0.1, -0.38, 0.22, h - 0.36, h + 0.07)
                    w.block(x - 0.11, y + 0.11, -0.53, 0.1, h, h + 1.13, PLASTER)
                    w.block(x - 0.12, y + 0.12, -0.64, 0.23, h + 1.1, h + 1.31)
                    # Recessed casemate windows, not a medieval battlement.
                    if y - x > 7:
                        for i in range(int((y - x) / 6)):
                            m = x + (i + 0.5) * (y - x) / int((y - x) / 6)
                            w.panel(m - 0.54, m + 0.54, 3.61, 4.84, 0.077, GLASS)
                            w.arcade_band(m, 1.2, 3.51, 5.12, 0.52)
                last = max(last, right)
    for p, q, name in GATES[key]:
        gate(b, p, q, name, h)
    if key == "Fort":
        w = aligned(b, 299.6, 1240.6, 0.17)
        w.block(-4, 4, -4, 4, h, 13.43, PLASTER)
        for j in range(4):
            a = ray(w, 0, 0, j)
            a.panel(-1.03, 1.03, 9.23, 12.4, 4.07, GLASS)
            a.block(-4.42, 4.42, 3.33, 4.29, 13.3, 13.74)
        turned(
            w, 0, 0, [(13.5, 6.05), (14.6, 4.8), (16.4, 2.63), (17.3, 0.51)], SLATE, 4
        )
        w.ring(0, 0, 17, 26, 0.136, 0.07, SLATE)
    return b
