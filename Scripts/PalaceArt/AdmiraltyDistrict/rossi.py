"""Galernaya. Axes derived from the inset survey piers and the Felisch photograph."""

from math import cos, sin, pi
from kit import Wall, Batch, place, models, tube, S, O, P, G
from streets import moulding, run
from district_data import arcade, point, xyz
from casting import figure, Cast, relief, relief_box


def sculpt():
    for i in range(4):
        b = Cast()
        a = figure(
            (-0.63, 0.44, [2, 3.54, 2.52, 3.03][i]),
            (0.64, 0.36, [3.19, 2.36, 2.12, 2.54][i]),
            beard=i == 2,
            yaw=(-0.46 + i * 0.29),
            detail=True,
        )
        relief(b, a, 0, 2.93, 0, depth=0.68)
        b.slots = ["Relief"] * len(b.slots)
        models["Allegory" + str(i)] = b
    for side in (-1, 1):
        b = Cast()
        f = figure(
            (-0.75, 0.31, 3.55),
            (0.78, 0.28, 2.77),
            angel=True,
            beard=False,
            detail=True,
            yaw=0.4 * side,
        )
        relief(b, f, 0, 2.39, 0, lean=side * 0.51, depth=0.36)
        b.slots = [O] * len(b.slots)
        models["Fame" + str(side + 1)] = b
        b = Cast()
        a = figure(
            (-0.57, 0.5, 2.18),
            (0.74, 0.58, 2.76),
            beard=False,
            detail=True,
            angel=True,
            yaw=0.55 * side,
        )
        relief(b, a, 0, 2.35, 0, turn=-0.51 * side, width=0.84, depth=0.69)
        relief_box(b, 0.15, 0.599, 1.56, 0.69, 0.18, 0.55)
        models["Genius" + str(side + 1)] = b
    b = Cast()
    for side in (-1, 1):
        a = figure(
            (-0.84, 0.42, 2.89),
            (0.7, 0.44, 2.13),
            kneel=True,
            beard=False,
            detail=True,
            yaw=0.67 * side,
        )
        b.stamp(a, (side * 1.814, 0, 0), (side, 1, 1), tilt=-side * 0.304)
        for n in range(8):
            z = 0.15 + n * 0.334
            b.loft(
                [
                    (side * (2.88 - n * 0.209), 0.082, z, 0.021),
                    (side * (2.61 - n * 0.202), 0.293, z + 0.168, 0.123),
                    (side * (2.29 - n * 0.187), 0.415, z + 0.216, 0.015),
                ]
            )
    # Central shield and laurel surround, emblem relief kept approximate.
    b.loft(
        [
            (0, 0.17, 0.28, 0.145, 0.093),
            (0, 0.17, 0.84, 0.881, 0.166),
            (0, 0.17, 2.51, 0.95, 0.168),
            (0, 0.17, 2.71, 0.89, 0.16),
        ],
        "Bronze",
        16,
    )
    for s in (-1, 1):
        for j in range(7):
            z = 1.38 + j * 0.132
            b.loft(
                [
                    (s * 0.086, 0.36, 1.42, 0.099),
                    (s * 0.342, 0.41, z + 0.014, 0.102),
                    (s * 0.723, 0.387, z - 0.236, 0.025),
                ]
            )
        b.loft(
            [
                (0, 0.32, 1.34, 0.14),
                (s * 0.152, 0.47, 1.86, 0.107),
                (s * 0.211, 0.47, 2.13, 0.098),
                (s * 0.365, 0.49, 2.084, 0.042),
            ]
        )
    b.boss(0, 0.554, 1.48, 0.209, 0.081, 0.303, "Bronze")
    b.boss(0, 0.142, 2.803, 0.388, 0.297, 0.175, "Bronze")
    models["JusticePiety"] = b
    for i in range(3):
        c = Cast()
        for j in range(7 if i != 1 else 11):
            f = figure(
                (-0.73, 0.231, 2.11 + 0.42 * (j % 3)),
                (0.68, 0.32, 3.27 - 0.631 * (j % 2)),
                kneel=(j + i) % 4 == 0,
                beard=(i + j) % 3 == 0,
                yaw=0.49 * cos(4.1 * j + i),
            )
            relief(
                c,
                f,
                (j - (5 if i == 1 else 3)) * 0.721,
                1.03 + 0.151 * sin(j * 2.7),
                0.015,
                depth=0.195,
            )
        c.slots = ["Relief"] * len(c.slots)
        models["Law" + str(i)] = c


def make(v):
    sculpt()
    b = Batch()
    a, c = arcade()[::-1]
    line = Wall(b, point(*a), point(*c))
    mid = line.length / 2 - 1.942
    w = Wall(b, line.at(mid, 0, 0)[:2], line.at(mid + 1, 0, 0)[:2])
    v["passages"] = [
        dict(
            en=[run(w, 0, 2), run(w, 1.1, -13)],
            ue_cm=[xyz(run(w, 0, 2), 0.055), xyz(run(w, 1.1, -13), 0.055)],
            width=8.91,
            origin="survey piers",
        )
    ]
    # Offset springing line on the rear elevation follows the angled side street.
    radius = 4.455
    spring = 12 - radius

    def arch(i, back=False, r=radius, extra=0):
        a = pi * i / 40
        return (
            (1.008 if back else 0) - r * cos(a),
            (-11.47 if back else 0.91) + extra,
            spring + r * sin(a),
        )

    for i in range(40):
        p, q = arch(i), arch(i + 1)
        d, e = arch(i, True), arch(i + 1, True)
        w.plane([p, q, e, d], S)
        for back in (False, True):
            p, q = arch(i, back), arch(i + 1, back)
            side = -1 if back else 1
            face = [p, (p[0], p[1], 14), (q[0], q[1], 14), q]
            w.plane(face[::side], P)
            for r, z in [(0.14, 0.125), (0.28, 0.071), (0.481, 0.134), (0.59, 0.172)]:
                w.plane(
                    [
                        arch(i, back, radius, 0),
                        arch(i, back, radius + r, z * side),
                        arch(i + 1, back, radius + r, z * side),
                        arch(i + 1, back, radius, 0),
                    ][::side],
                    S,
                )
        if i % 2 == 0:
            for j in range(8):
                y = -j * 1.546 + 0.485
                x = 0.079 * j

                def soffit(t, u):
                    return (
                        x - (radius - 0.076) * cos(t * pi / 40),
                        y - u,
                        spring + (radius - 0.076) * sin(t * pi / 40),
                    )

                pts = [
                    soffit(i + 0.13, 0.066),
                    soffit(i + 1.87, 0.066),
                    soffit(i + 1.87, 1.31),
                    soffit(i + 0.13, 1.31),
                ]
                tube(w, pts + pts[:1], 0.052, O, 5)
    # UCX follows the intrados in strips rather than filling the road.
    for i in range(14):
        l = -radius + i * radius / 7
        r = l + radius / 7
        bottom = spring + (radius**2 - max(l * l, r * r) + 1e-8) ** 0.5
        w.block(l, r, -11.43, 0.88, bottom, 14.01, S, True, False)
    w.block(-5.71, 6.14, -11.51, 0.91, 14, 20.07, P, True)
    for i in range(-2, 3):
        place("Sash", w, 2.103 * i, -11.795, 14.54, (0.89, 1, 0.919), 180)
    for s in (-1, 1):
        x = 4.455 * s
        w.block(min(x, 9.12 * s), max(x, 9.12 * s), -0.14, 1.057, -0.22, 14.1, P, True)
        w.block(min(x, 9.12 * s), max(x, 9.12 * s), -0.28, 1.152, -0.22, 2.04, G)
        p = w.at(x, 0.91, 0)
        q = w.at(x + 1.008, -11.47, 0)
        u = Wall(b, p[:2], q[:2])
        u.block(0, u.length, min(0, s * 1.46), max(0, s * 1.46), -0.23, 14.03, P, True)
        u.block(
            0,
            u.length,
            min(-s * 0.1, s * 1.54),
            max(-s * 0.1, s * 1.54),
            7.265,
            7.48,
            S,
        )
        place("Fame" + str(s + 1), w, s * 3.481, 1.096, 11.46, (0.88, 1, 1))
        w.block(11.62 * s - 2.61, 11.62 * s + 2.61, -1.7, -0.59, -0.18, 20.45, P)
        # Large arched transom and paired columns framing the centre line of each wing.
        xc = s * 11.71
        for x0 in (xc - 2.12, xc + 2.12):
            w.block(x0 - 0.317, x0 + 0.317, -1.48, 0.06, 0, 15.51, P)
        w.block(xc - 2.31, xc + 2.31, -1.67, 0.074, 0, 2.04, G)
        w.block(xc - 2.31, xc + 2.31, -1.21, 0.074, 4.07, 6.23, P)
        w.block(xc - 2.31, xc + 2.31, -1.23, 0.074, 10.43, 11.116, S)
        w.block(xc - 2.31, xc + 2.31, -1.21, 0.074, 13.71, 15.731, P)
        place("Palace", w, xc, 0.244, 6.12, (2.21, 1, 1.936))
        place("Thermal", w, xc, 0.189, 10.987, (2.369, 1, 1.236))
        place("Round", w, xc, 0.22, 2, (2.36, 1, 1.05))
        for z in (6.11, 10.93):
            place("Rail", w, xc, 0.328, z, (1.13, 1, 1.136))
        for n, t in enumerate((6.895, 16.58)):
            x = s * t
            w.block(x - 2.322, x + 2.322, -0.61, 1.095, 0, 6.14, P)
            w.block(x - 2.36, x + 2.36, -0.03, 1.24, 0, 2.05, G)
            for j in range(7):
                z = 2.06 + j * 0.54
                w.block(x - 2.321, x + 2.321, 1.08, 1.134, z, z + 0.499, P)
            for dx in (-1.677, 1.677):
                w.block(x + dx - 0.875, x + dx + 0.875, -0.62, 1.091, 6.13, 15, P)
                place("Corinthian", w, x + dx, 1.133, 6.19, (1.108, 1.108, 0.943))
                place("Genius" + str(s + 1), w, x + dx, 1.233, 18.336, (0.78, 1, 1.013))
            w.block(x - 1, x + 1, -0.28, 1.098, 6.11, 6.74, S)
            w.block(x - 1, x + 1, -0.28, 1.099, 10.19, 15.81, P)
            w.block(x - 0.946, x + 0.946, -0.332, 0.794, 6.64, 10.26, "Stone")
            place("Allegory" + str((1 - n) if s < 0 else n + 2), w, x, 0.852, 6.763)
            w.block(x - 2.49, x + 2.49, -0.56, 1.927, 15.14, 16.96, O)
            w.block(x - 2.49, x + 2.49, -0.24, 1.073, 17.13, 20.64, P)
            moulding(w, x - 2.49, x + 2.49, 17.49, 1.79)
            for z in (13.19, 19.1):
                tube(
                    w,
                    [
                        (
                            x + 0.612 * cos(i * pi / 16),
                            1.179,
                            z + 0.612 * sin(i * pi / 16),
                        )
                        for i in range(33)
                    ],
                    0.108,
                    O,
                )
                for i in range(12):
                    a = i * pi / 6
                    tube(
                        w,
                        [
                            (x + 0.46 * cos(a), 1.207, z + 0.46 * sin(a)),
                            (
                                x + 0.263 * cos(a + 0.37),
                                1.285,
                                z + 0.307 * sin(a + 0.37),
                            ),
                        ],
                        0.059,
                        S,
                        6,
                    )
        w.block(s * 11.74 - 7.49, s * 11.74 + 7.49, -1.711, 0.991, 15.313, 20.564, P)
        for z in (6.097, 17.346, 20.61):
            moulding(w, s * 11.743 - 7.51, s * 11.743 + 7.51, z, 1.051)
    for i, x in enumerate((-11.738, 0, 11.738)):
        W = 8.72 if i == 1 else 5.366
        w.block(x - W / 2, x + W / 2, 0.804, 1.087, 18.31, 19.817, "Stone")
        place("Law" + str(i), w, x, 1.132, 18.465)
        for z in (18.23, 19.84):
            w.block(x - W / 2, x + W / 2, 0.962, 1.298, z, z + 0.121, S)
    moulding(w, -5.7, 5.7, 17.35, 1.072)
    for j in range(5):
        w.block(
            -10 + 1.283 * j,
            10 - 1.283 * j,
            -5.81,
            1.459,
            20.02 + j * 0.568,
            20.59 + j * 0.568,
            O,
        )
    place("JusticePiety", w, 0, 0.49, 22.83, (1.106, 1, 1.073))
    return b
