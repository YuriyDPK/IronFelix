"""Crossing, sixteen drum bays, sheet cladding, ribs, lucarnes and gilt finial."""

from math import cos, sin, pi, tau
from cathedral import part, frame, window, trim
from kit import place, module, turned, tube, O, S, P, Z


def make():
    w = part("ShellDome", z=24.88)
    # Keep the underside accessible for a future interior fit-out.
    turned(
        w,
        0,
        0,
        [
            (0, 12.37),
            (0.53, 12.37),
            (0.53, 11.74),
            (1.2, 11.74),
            (1.2, 11.18),
            (1.83, 11.18),
            (1.83, 10.48),
            (2.8, 10.48),
            (3.25, 10.19),
            (3.34, 10.48),
            (3.71, 10.47),
            (3.76, 9.78),
            (4.5, 9.77),
        ],
        O,
        96,
    )
    window("LanternGlass", 1.94, 7.53, 10)
    for j in range(16):
        a = j * tau / 16
        u = frame(w.b, -sin(a) * 9.16, cos(a) * 9.16, a)
        for s in (-1, 1):
            u.block(
                min(s * 0.97, s * 1.87),
                max(s * 0.97, s * 1.87),
                -0.68,
                0,
                4.49,
                13.43,
                P,
            )
        u.block(-1.86, 1.86, -0.68, 0, 4.49, 5.08, O)
        u.block(-1.86, 1.86, -0.68, 0, 12.61, 14.61, O)
        place("LanternGlass", u, 0, -0.32, 24.88 + 5.08)
        trim(u, 0, 1.94, 5.08, 12.61)
        place("DrumOrder", u, 1.87, 0.35, 24.88 + 4.49)
        for k in range(-3, 4):
            u.block(0.49 * k - 0.12, 0.49 * k + 0.12, 0.14, 0.83, 14.03, 14.54, S)
    v = module("DrumOrder")
    turned(
        v,
        0,
        0,
        [
            (0, 0.66),
            (0.24, 0.66),
            (0.27, 0.58),
            (0.38, 0.62),
            (0.53, 0.54),
            (0.61, 0.49),
            (2, 0.48),
            (7.94, 0.39),
            (8.05, 0.48),
            (8.21, 0.43),
            (8.83, 0.56),
            (9.12, 0.62),
        ],
        S,
        36,
    )
    for i in range(12):
        u = frame(v.b, 0, 0, i * tau / 12)
        tube(
            u,
            [(0, 0.43, 8.17), (0.07, 0.55, 8.49), (0.06, 0.68, 8.72), (0, 0.7, 8.61)],
            [0.08, 0.13, 0.09, 0.024],
            O,
        )
    v.block(-0.68, 0.68, -0.68, 0.68, 9.10, 9.34, O)
    for z, r, h, m in [
        (13.82, 10.41, 0.4, O),
        (14.22, 10.63, 0.18, S),
        (14.4, 10.52, 1.19, P),
        (15.59, 10.72, 0.28, S),
        (15.87, 10.98, 0.49, O),
        (16.36, 11.16, 0.22, "Frost"),
        (16.58, 10.36, 0.41, Z),
        (16.99, 10.15, 1.69, "Rib"),
    ]:
        w.ring(0, 0, z, z + h, r, r, m, 96)
    profile = [(18.64, 10.35), (19.14, 10.46), (19.38, 10.16)]
    for i in range(24):
        t = i / 23 * pi * 0.465
        profile.append((19.4 + 13.8 * sin(t), 10.18 * cos(t)))
    turned(w, 0, 0, profile, Z, 128)
    for i in range(32):
        a = i * tau / 32
        u = frame(w.b, 0, 0, a)
        tube(
            u,
            [(0, r + 0.04, z) for z, r in profile[2:]],
            0.149 if i % 2 else 0.057,
            "Rib",
            9,
        )
        if i % 2:
            continue
        # Gabled dormer surrounds with a flanged bronze oculus
        u.block(-1.37, 1.37, 9.3, 10.47, 18.3, 20.68, "Rib")
        u.plane([(-1.53, 10.48, 20.66), (0, 10.48, 21.98), (1.53, 10.48, 20.66)], Z)
        for s in (-1, 1):
            tube(u, [(0, 10.57, 22.0), (1.71 * s, 10.57, 20.54)], 0.114, "Rib")
            u.block(1.25 * s - 0.09, 1.25 * s + 0.09, 10.38, 10.61, 18.12, 20.8, Z)
        u.plane(
            [
                (sin(k * tau / 32) * 0.75, 10.5, 19.69 + cos(k * tau / 32) * 0.75)
                for k in range(32)
            ],
            "Glazing",
        )
        for r in (0.72, 0.86):
            tube(
                u,
                [
                    (sin(k * tau / 32) * r, 10.56, 19.69 + cos(k * tau / 32) * r)
                    for k in range(33)
                ],
                0.079,
                "Rib",
                8,
            )
    turned(
        w,
        0,
        0,
        [
            (32.73, 2.4),
            (32.94, 2.33),
            (33.46, 2.12),
            (34.12, 1.7),
            (34.98, 1.32),
            (35.36, 1.34),
            (35.41, 1.51),
            (35.94, 1.43),
            (36.13, 1.09),
            (36.62, 0.68),
            (36.98, 0.54),
        ],
        "Rib",
        64,
    )
    for i in range(24):
        u = frame(w.b, 0, 0, i * tau / 24)
        tube(
            u,
            [(0, 2.4, 32.75), (0, 2.23, 33.47), (0, 1.64, 34.34), (0, 1.38, 35.35)],
            0.081,
            Z,
        )
    v = part("ShellCross", z=61.73)
    turned(
        v,
        0,
        0,
        [(0, 0.47), (0.31, 0.52)]
        + [
            (1.88 + 1.6 * sin(i * pi / 40), 1.52 * cos(i * pi / 40))
            for i in range(-17, 18)
        ]
        + [(3.5, 0.36), (3.88, 0.27)],
        "Gold",
        64,
    )
    for a in range(2):
        r = 0.144 if not a else 0.071
        m = "Bronze" if not a else "Gold"
        v.block(-r, r, -0.12 - 0.03 * a, 0.12 + 0.03 * a, 3.54, 9.77, m)
        v.block(-1.87, 1.87, -0.13 - 0.03 * a, 0.13 + 0.03 * a, 8.02 - r, 8.02 + r, m)
    for s in (-1, 1):
        v.block(1.8 * s - 0.105, 1.8 * s + 0.105, -0.161, 0.161, 7.79, 8.25, "Gold")
