"""Joinery, monumental Ionic orders and the Guard standards in local metres."""

from math import cos, sin, pi, tau
from kit import (
    module,
    solid,
    arc,
    oval,
    tube,
    leaf,
    curl,
    turned,
    rectangle,
    I,
    O,
    S,
    R,
    Z,
)

GL = "Glazing"
BR = "Bronze"
B = "Band"
D = "Oak"
F = "Frame"


def sash(name, a, h, style, stone):
    w = module(name)
    cap = 0.56 if style in ("arch", "bankdoor") else 0
    top = h - cap
    door = style in ("door", "bankdoor")
    show = style == "shop"
    mat = "OakTrim" if door else I if show else F
    w.block(-a - 0.009, a + 0.009, -0.446, -0.322, 0, top, D if door else GL, door)
    if cap:
        shape = [
            (a * cos(j * pi / 18), top + cap * sin(j * pi / 18)) for j in range(19)
        ]
        solid(w, shape, -0.44, -0.30, "Transom")
        for r, q, d, m in [
            (0, 0.074, -0.25, mat),
            (0.075, 0.12, 0.064, stone),
            (0.195, 0.047, 0.124, stone),
        ]:
            arc(w, 0, top, a + r, cap + r, q, -0.32, d, m)
        for i in range(-2, 3):
            phi = pi * i / 6
            tube(
                w,
                [(0, -0.262, top), (a * sin(phi), -0.262, top + cap * cos(phi))],
                0.022,
                mat,
                6,
            )
    if door:
        for sign in (-1, 1):
            c = a * sign * 0.5
            for b, t in ((0.17, 0.65), (0.78, 1.98), (2.12, top - 0.14)):
                if t <= b + 0.1:
                    continue
                w.block(c - a * 0.397, c + a * 0.397, -0.333, -0.288, b, t, "OakTrim")
                rectangle(w, c, (b + t) / 2, a * 0.386, (t - b) * 0.5, -0.294, 0.047, D)
                rectangle(
                    w,
                    c,
                    (b + t) / 2,
                    a * 0.34,
                    (t - b) * 0.5 - 0.066,
                    -0.287,
                    0.022,
                    BR,
                )
            u = sign * 0.131
            w.block(u - 0.042, u + 0.042, -0.327, -0.254, 1.012, 1.51, BR)
            tube(
                w,
                [
                    (u, -0.28, 1.13),
                    (u, -0.143, 1.15),
                    (u, -0.144, 1.38),
                    (u, -0.276, 1.4),
                ],
                0.025,
                BR,
            )
        w.block(-a, a, -0.53, 0.152, -0.065, 0.024, "Granite", True)
    else:
        trans = top * (0.665 if h > 2 else 0.72)
        w.block(-a + 0.035, a - 0.035, -0.326, -0.318, trans, top, "Transom")
        w.block(-a, a, -0.327, -0.227, trans - 0.037, trans + 0.037, mat)
        if h > 2.65 and not show:
            w.block(
                -a, a, -0.32, -0.28, trans * 0.48 - 0.019, trans * 0.48 + 0.019, mat
            )
    panes = 2 if door else max(2, round(2 * a / (1.03 if show else 0.77)))
    for i in range(panes + 1):
        x = -a + i * 2 * a / panes
        r = 0.054 if i in (0, panes) or door or show else 0.031
        w.block(x - r, x + r, -0.392, -0.242, 0, top, mat)
    for v in (0, top):
        w.block(-a, a, -0.376, -0.201, v - 0.036, v + 0.041, mat)
    for sign in (-1, 1):
        for r, s, d in ((0, 0.074, 0.053), (0.075, 0.142, 0.08), (0.141, 0.176, 0.129)):
            u, v = sorted([sign * (a + r), sign * (a + s)])
            w.block(u, v, -0.345, d, -0.03, top, stone)
    if cap == 0:
        for z, r, d, dh in [
            (top, 0.148, 0.053, 0.134),
            (top + 0.135, 0.192, 0.147, 0.05),
        ]:
            w.block(-a - r, a + r, -0.032, d, z, z + dh, stone)
    if not door:
        w.block(-a - 0.212, a + 0.212, -0.302, 0.186, -0.111, 0.007, stone)
        w.block(-a - 0.218, a + 0.218, -0.322, 0.208, 0.007, 0.024, Z)
    if style == "crown":
        w.block(-a - 0.17, a + 0.17, 0.002, 0.111, top + 0.144, top + 0.38, stone)
        for s in (-1, 1):
            x = s * (a + 0.28)
            solid(
                w,
                [(0, top + 0.65), (x, top + 0.217), (x, top + 0.375), (0, top + 0.85)],
                -0.036,
                0.304,
                stone,
            )
            w.block(
                s * a - 0.076,
                s * a + 0.076,
                0.022,
                0.265,
                top + 0.075,
                top + 0.29,
                stone,
            )
        w.block(-a - 0.24, a + 0.24, -0.05, 0.285, top + 0.174, top + 0.25, stone)


def ionic(key, height, r, m):
    w = module(key)
    w.block(-1.41 * r, 1.41 * r, -1.37 * r, 1.37 * r, 0, 0.199, m)
    turned(
        w,
        0,
        0,
        [
            (0.18, 1.29 * r),
            (0.251, 1.355 * r),
            (0.349, 1.319 * r),
            (0.38, 1.17 * r),
            (0.41, 1.22 * r),
            (0.5, 1.091 * r),
            (0.559, 1.192 * r),
            (0.623, r),
        ],
        m,
        36,
    )
    # Twenty-four concave flutes taper under the necking.
    n = 24 * 4
    profiles = [
        (0.604, 1),
        (0.677, 1.01),
        (height * 0.39, 0.985),
        (height - 1.08, 0.88),
        (height - 0.972, 0.88),
    ]
    pts = []
    faces = []
    for i, (z, ratio) in enumerate(profiles):
        for j in range(n):
            radius = (
                r
                * ratio
                * (
                    1
                    - (
                        (0, 0.042, 0.062, 0.042)[j % 4]
                        if 0 < i < len(profiles) - 1
                        else 0
                    )
                )
            )
            pts.append((radius * cos(j * tau / n), radius * sin(j * tau / n), z))
            if i:
                a = (i - 1) * n + j
                b = (i - 1) * n + (j + 1) % n
                faces.append((a, b, b + n, a + n))
    w.b.add(pts, faces, m)
    turned(
        w,
        0,
        0,
        [
            (height - d, r * s)
            for d, s in [
                (1.02, 0.9),
                (0.974, 1.03),
                (0.906, 0.98),
                (0.862, 0.9),
                (0.76, 0.922),
                (0.72, 1.095),
                (0.656, 1.182),
                (0.51, 1.25),
                (0.411, 1.183),
                (0.333, 1.27),
                (0.265, 1.28),
            ]
        ],
        m,
        36,
    )
    for j in range(21):
        a = tau * j / 21
        x, y = 1.17 * r * cos(a), 1.17 * r * sin(a)
        turned(
            w,
            x,
            y,
            [
                (height - d, r * s)
                for d, s in [
                    (0.721, 0.014),
                    (0.666, 0.086),
                    (0.556, 0.133),
                    (0.486, 0.08),
                    (0.466, 0.03),
                ]
            ],
            m,
            7,
        )
    for s in (-1, 1):
        x = s * r * 1.262
        w.block(
            x - r * 0.5,
            x + r * 0.5,
            -r * 0.95,
            r * 0.922,
            height - 0.723,
            height - 0.185,
            m,
        )
        curl(w, x, r * 0.98, height - 0.49, 0.327, s, 1.57, m, 0.056)
        curl(w, x, -r * 1.042, height - 0.49, 0.327, s, 1.57, m, 0.056)
        for j in range(3):
            leaf(
                w, x * 0.628, r * 1.04, height - 0.649, (j - 1) * 0.674, 0.32, 0.068, m
            )
    for dz, ext in ((0.25, 1.612), (0.158, 1.78), (0.074, 1.838)):
        w.block(
            -r * ext, r * ext, -r * 1.25, r * 1.25, height - dz, height - dz + 0.097, m
        )


def standard():
    w = module("GuardStandard")
    # Cast relief, including the historic crest rather than the later shield mask.
    tube(w, [(0, 0.069, 0.08), (0, 0.074, 5.25)], 0.065, R, 9)
    for z in (0.13, 0.36, 1.01, 2.382, 3.966, 4.632):
        turned(
            w,
            0,
            0.069,
            [(z - 0.07, 0.084), (z - 0.022, 0.106), (z + 0.079, 0.09)],
            R,
            10,
        )
    for sign in (-1, 1):
        tube(w, [(sign * 0.49, 0.105, 1.226), (-sign * 0.54, 0.117, 4.22)], 0.036, R, 6)
        for j in range(5):
            phi = sign * (0.09 + j * 0.12)
            leaf(w, sign * 0.15, 0.105, 1.196 + j * 0.325, phi, 0.61, 0.104, R)
        # Hanging folds of a fringed military banner.
        for j in range(7):
            x = sign * (0.124 + j * 0.069)
            y = 0.126 + 0.057 * cos(j * 2.7)
            z = 2.886 + 0.156 * sin(j * 0.81)
            solid(
                w,
                [
                    (x, 4.212),
                    (x + sign * 0.076, 4.212),
                    (x + sign * 0.089, z + 0.094),
                    (x, z),
                ],
                0.028,
                y + 0.102,
                R,
            )
            tube(w, [(x, 0.173, z + 0.092), (x, 0.181, z - 0.087)], 0.028, R, 5)
        for j in range(6):
            x = sign * (0.22 + 0.065 * j)
            solid(
                w,
                [
                    (0.024 * sign, 4.978),
                    (0.469 * sign, 5.536),
                    (x, 5.344),
                    (x + 0.081 * sign, 4.618 + 0.058 * j),
                    (0.095 * sign, 4.836),
                ],
                0.045,
                0.173 + j * 0.01,
                R,
            )
            tube(
                w,
                [(sign * 0.117, 0.252, 5.047), (x, 0.237, 4.693 + 0.058 * j)],
                0.034,
                R,
                5,
            )
        tube(
            w,
            [
                (0, 0.184, 5.09),
                (0.117 * sign, 0.182, 5.303),
                (0.138 * sign, 0.185, 5.455),
                (0.222 * sign, 0.184, 5.446),
                (0.267 * sign, 0.176, 5.408),
            ],
            [0.081, 0.065, 0.09, 0.056, 0.017],
            R,
        )
        leaf(w, 0.089 * sign, 0.181, 5.419, 0.387 * sign, 0.218, 0.088, R)
    w.block(-0.648, 0.648, 0.031, 0.237, 4.186, 4.279, R)
    oval(w, 0, 3.145, 0.305, 0.315, 0.057, 0.063, 0.272, R, 20)
    fan(w, 0, 0.229, 3.008, 0.324, 0.068, R)
    oval(w, 0, 4.937, 0.137, 0.199, 0.055, 0.107, 0.232, R, 16)


def fan(w, x, y, z, h, r, m):
    for i in range(-3, 4):
        leaf(w, x, y, z, i * 0.421, h * (1 - abs(i) * 0.07), r, m)


def ornament():
    ionic("GuardOrder", 9.62, 0.543, O)
    ionic("BankOrder", 7.83, 0.412, B)
    standard()
    w = module("Trophy")
    oval(w, 0, 0, 0.228, 0.234, 0.041, 0.046, 0.16, R, 18)
    for s in (-1, 1):
        tube(w, [(s * 0.74, 0.08, 0.23), (-s * 0.718, 0.071, -0.214)], 0.039, R, 7)
        for j in range(3):
            leaf(w, s * (0.173 + j * 0.104), 0.106, 0.02, 1.267 * s, 0.456, 0.081, R)
        curl(w, 0.629 * s, 0.089, -0.082, 0.141, s, 0.53, R)
    w = module("KeyStone")
    for s in (-1, 1):
        curl(w, 0.202 * s, 0.114, 0.091, 0.204, s, 1.377, B, 0.05)
        for i in range(3):
            leaf(w, s * 0.14, 0.143, 0.151, s * (0.2 + i * 0.614), 0.361, 0.074, B)
    solid(
        w,
        [(-0.137, -0.24), (-0.231, 0.341), (0.231, 0.341), (0.137, -0.24)],
        0.013,
        0.199,
        B,
    )
    w = module("Rail")
    w.block(-0.524, 0.524, -0.041, 0.037, 0, 0.046, I)
    w.block(-0.526, 0.526, -0.049, 0.057, 0.934, 0.99, I)
    for i in range(5):
        x = (i - 2) * 0.215
        w.ring(x, 0, 0, 0.964, 0.022, 0.022, I, 6)
        turned(
            w,
            x,
            0,
            [
                (0.152, 0.02),
                (0.266, 0.045),
                (0.313, 0.021),
                (0.664, 0.019),
                (0.746, 0.041),
                (0.782, 0.016),
            ],
            BR,
            7,
        )
    for i in (-1, 1):
        oval(w, i * 0.212, 0.513, 0.199, 0.321, 0.018, -0.015, 0.026, I, 14)
    w = module("Dormer")
    w.block(-0.821, 0.821, -1.366, -0.092, 0, 2.334, "Gneiss")
    w.block(-0.65, 0.65, -0.092, 0.056, 0.125, 1.806, "Glazing")
    rectangle(w, 0, 0.966, 0.66, 0.855, 0.025, 0.084, F)
    for x in (-0.64, 0, 0.64):
        w.block(x - 0.031, x + 0.031, 0.047, 0.11, 0.08, 1.816, F)
    w.block(-0.706, 0.706, 0.054, 0.134, 1.201, 1.261, F)
    for sign in (-1, 1):
        x = sign * 1.002
        solid(w, [(0, 2.561), (x, 2), (x, 2.156), (0, 2.742)], -1.398, 0.227, Z)
        w.block(sign * 0.736 - 0.073, sign * 0.736 + 0.073, -0.187, 0.084, 0, 2.086, B)
    solid(w, [(-0.834, 1.98), (0, 2.538), (0.834, 1.98)], -0.12, 0.109, B)
    w = module("Stack")
    for z0, z1, a, b, m in [
        (0, 1.718, 0.475, 0.39, "Weathered"),
        (1.717, 1.85, 0.539, 0.444, S),
        (1.85, 2.122, 0.461, 0.396, S),
        (2.122, 2.247, 0.58, 0.452, Z),
    ]:
        w.block(-a, a, -b, b, z0, z1, m)
    for u in (-0.205, 0.205):
        turned(
            w,
            u,
            0,
            [(2.214, 0.172), (2.506, 0.192), (2.56, 0.228), (2.69, 0.195)],
            Z,
            9,
        )
