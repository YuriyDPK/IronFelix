"""Joinery, cut stone archivolts, sash lights, deep-set gates and ironwork."""

from math import sin, cos, pi, tau
from kit import (
    module,
    solid,
    tube,
    leaf,
    curl,
    fan,
    oval,
    arc,
    rectangle,
    P,
    O,
    S,
    R,
    I,
)

# half width, sill, spring and rise of soffit. Coordinates measured from grade.
SPEC = {
    "Rustic": (0.753, 0.965, 2.994, 0.303),
    "Pediment": (0.753, 0.965, 2.994, 0.303),
    "Salon": (0.766, 6.037, 9.392, 0.238),
    "RiverSalon": (0.766, 6.037, 9.392, 0.238),
    "French": (0.766, 5.095, 9.392, 0.238),
    "Mezzanine": (0.695, 11.572, 12.974, 0.24),
    "Axial": (0.995, 5.087, 8.805, 0.965),
    "Eye": (0.908, 11.105, 12.013, 0.908),
    "Court": (0.649, 1.005, 2.644, 0.638),
    "Attic": (0.648, 11.538, 12.875, 0.184),
    "InnerSalon": (0.731, 5.852, 9.265, 0.214),
    "StreetDoor": (0.85, 0.165, 3.349, 0.312),
    "Lobby": (0.842, 0.12, 3.1, 0.541),
    "Arch": (2.1, 0.12, 3.01, 1.049),
}
T = "Frame"
F = "Frost"
D = "Oak"


def bow(w, x, y, z, width, height, rad, m, n=20):
    tube(
        w,
        [
            (x + width * cos(t * pi / n), y, z + height * sin(t * pi / n))
            for t in range(n + 1)
        ],
        rad,
        m,
        7,
    )


def glass(w, name, a, b, t, h):
    roundel = name == "Eye"
    if roundel:
        solid(
            w,
            [(a * cos(j * tau / 32), t + h * sin(j * tau / 32)) for j in range(32)],
            -0.343,
            -0.299,
            "Glazing",
        )
        for r, d, i in [
            (a - 0.075, 0.081, T),
            (a, 0.08, O),
            (a + 0.08, 0.093, S),
            (a + 0.161, 0.037, R),
            (0.18, 0.044, T),
        ]:
            oval(w, 0, t, r, r, d, -0.33, 0.16 if i != T else -0.201, i)
        for i in range(10):
            phi = tau * i / 10
            tube(
                w,
                [(r * cos(phi), -0.232, t + r * sin(phi)) for r in (0.19, a)],
                0.021,
                T,
            )
        for i in (-1, 1):
            curl(w, i * 0.925, 0.152, t + 0.63, 0.315, i, 2.45)
            for j in range(5):
                theta = 0.33 * j
                leaf(
                    w,
                    i * 0.38 + i * 0.677 * sin(theta),
                    0.18,
                    t - 1.228 + 0.81 * (1 - cos(theta)),
                    i * (1.12 - 0.43 * j),
                    0.445,
                    0.121,
                )
        bow(w, 0, 0.19, t + 0.34, 0.954, 0.985, 0.083, O)
        fan(w, 0, 0.2, t + 1.106, 0.379, 0.086)
        return
    w.block(
        -a,
        a,
        -0.36,
        -0.321,
        b,
        t,
        "Pane" if name in ("Court", "Rustic", "Attic") else "Glazing",
    )
    solid(
        w,
        [(a * cos(pi * j / 16), t + h * sin(pi * j / 16)) for j in range(17)],
        -0.36,
        -0.321,
        "Glazing",
    )
    cross = t - 0.765 if t - b > 2.7 else t - 0.431
    for i in (-1, 1):
        w.block(i * (a - 0.04) - 0.048, i * (a - 0.04) + 0.048, -0.325, -0.207, b, t, T)
    arc(w, 0, t, a - 0.09, h - 0.09, 0.09, -0.325, -0.2, T, n=16)
    for z, r in [(b + 0.048, 0.052), (cross, 0.06)] + (
        [(b + (cross - b) * 0.5, 0.024)] if t - b > 2.7 else []
    ):
        w.block(-a, a, -0.326, -0.19, z - r, z + r, T)
        w.block(-a, a, -0.195, -0.178, z - 0.012, z + 0.013, "OakEdge")
    w.block(-0.036, 0.036, -0.32, -0.198, b, t + h, T)
    if name not in ("Rustic", "Pediment", "Court", "Mezzanine", "Attic"):
        w.block(-0.013, 0.013, -0.199, -0.178, b, t + h, "OakEdge")
    if name == "Court":
        for i in [-1, 1]:
            tube(w, [(0, -0.238, cross), (i * 0.51, -0.238, t + 0.34)], 0.021, T)
    # sub-sill over exposed base, dripped edge
    for j, k, d, r, m in [
        (-0.164, -0.062, 0.172, 0.12, O),
        (-0.066, 0.018, 0.224, 0.19, S),
        (0.018, 0.029, 0.197, 0.16, F),
    ]:
        w.block(-a - r, a + r, -0.346, d, b + j, b + k, m)


def door(w, a, b, t, h):
    w.block(-a, a, -0.455, -0.337, b, t, D, True)
    solid(
        w,
        [(a * cos(pi * j / 18), t + h * sin(pi * j / 18)) for j in range(19)],
        -0.452,
        -0.34,
        "Glazing",
    )
    arc(w, 0, t, a - 0.09, h - 0.076, 0.088, -0.39, -0.271, "OakEdge")
    for j in range(7):
        tube(
            w,
            [(0, -0.258, t), (a * cos(j * pi / 6), -0.258, t + h * sin(j * pi / 6))],
            0.025,
            I,
            6,
        )
    for i in (-1, 1):
        w.block(
            i * (a - 0.04) - 0.05,
            i * (a - 0.04) + 0.05,
            -0.375,
            -0.231,
            b,
            t,
            "OakEdge",
        )
        for z, r in [(b + 0.413, 0.287), (b + 1.311, 0.502), (b + 2.408, 0.457)]:
            w.block(
                i * a * 0.5 - 0.274,
                i * a * 0.5 + 0.274,
                -0.338,
                -0.289,
                z - r,
                z + r,
                "OakEdge",
            )
            rectangle(w, i * a * 0.5, z, 0.29, r, -0.315, 0.06, D)
            rectangle(w, i * a * 0.5, z, 0.247, r - 0.064, -0.292, 0.028, "Bronze")
        w.block(
            i * 0.108 - 0.034,
            i * 0.108 + 0.034,
            -0.341,
            -0.277,
            b + 1.122,
            b + 1.496,
            "Bronze",
        )
        tube(
            w,
            [
                (i * 0.109, -0.278, b + 1.164),
                (i * 0.109, -0.183, b + 1.22),
                (i * 0.109, -0.192, b + 1.361),
                (i * 0.109, -0.278, b + 1.417),
            ],
            0.022,
            "Gold",
        )
    w.block(-0.035, 0.035, -0.345, -0.232, b, t, D)
    w.block(-a, a, -0.348, -0.192, t - 0.094, t + 0.015, "OakEdge")
    w.block(-a, a, -0.435, 0.065, -0.014, b, "Step", True)


def profiles(w, key, a, b, t, h):
    if key in ("Rustic", "Pediment", "Court", "Lobby", "StreetDoor"):
        if key != "Court":
            for j in range(7):
                angle = pi / 7
                solid(
                    w,
                    [
                        (r * cos(v), t + d * sin(v))
                        for r, d, v in [
                            (a, h, j * angle + 0.012),
                            (a, h, (j + 1) * angle - 0.012),
                            (a + 0.27, h + 0.39, (j + 1) * angle - 0.01),
                            (a + 0.27, h + 0.39, j * angle + 0.01),
                        ]
                    ],
                    -0.02,
                    0.088 if j != 3 else 0.166,
                    O if j == 3 else P,
                )
        if key in ("Rustic", "StreetDoor", "Pediment"):
            if key == "Pediment":
                for i in (-1, 1):
                    solid(
                        w,
                        [
                            (0, t + h + 0.51),
                            (i * 1.155, t + h + 0.04),
                            (i * 1.155, t + h + 0.142),
                            (0, t + h + 0.66),
                        ],
                        0,
                        0.194,
                        S,
                    )
            else:
                arc(w, 0, t + 0.075, a + 0.155, h + 0.258, 0.101, 0.01, 0.209, O)
        if key == "Court":
            arc(w, 0, t, a, h, 0.084, 0, 0.087, O)
        return
    small = key in ("Mezzanine", "Attic")
    axial = key == "Axial"
    for sign in (-1, 1):
        for j, k, d, m in [
            (0, 0.124, 0.099, O),
            (0.124, 0.171, 0.156, S),
            (0.014, 0.032, 0.136, R),
        ]:
            if key == "Attic" and j > 0.1:
                continue
            u, v = sorted([sign * (a + j), sign * (a + k)])
            w.block(u, v, -0.014, d, b - 0.063, t, m)
        if small:
            solid(
                w,
                [
                    (sign * (a + 0.06), t),
                    (sign * (a + 0.241), t - 0.14),
                    (sign * (a + 0.267), t + 0.063),
                    (sign * (a - 0.012), t + 0.16),
                ],
                0.006,
                0.139,
                S,
            )
        if axial:
            for j in range(5):
                z = b + 0.68 + j * 0.607
                leaf(w, sign * (a + 0.16), 0.14, z, 0.46 * sign, 0.625, 0.154)
                curl(w, sign * (a + 0.25), 0.138, z + 0.194, 0.159, sign, -1.7)
            curl(w, sign * 1.15, 0.152, t + 0.132, 0.332, sign, 2.44, r=0.06)
    for r, q, d, m in [(0, 0.114, 0.104, O), (0.115, 0.062, 0.157, S)]:
        arc(w, 0, t, a + r, h + r, q, -0.018, d, m, n=16)
    if small:
        if key != "Attic":
            for s in (-1, 1):
                curl(w, 0.311 * s, 0.099, b - 0.29, 0.191, s, 1.12, r=0.046)
                leaf(w, 0.14 * s, 0.078, b - 0.376, s * 1.96, 0.437, 0.102)
            leaf(w, 0, 0.117, b - 0.185, pi, 0.332, 0.103)
        return
    if not axial:
        for i in (-1, 1):
            for j in range(3):
                w.block(
                    i * (a + 0.049) - 0.169,
                    i * (a + 0.049) + 0.169,
                    -0.013,
                    0.168 + 0.053 * j,
                    t + 0.113 * j,
                    t + 0.115 * j + 0.123,
                    O if j != 2 else S,
                )
        for r, o, d, m in [
            (0.79, 0, 0.17, O),
            (0.874, 0.091, 0.229, R),
            (0.978, 0.136, 0.298, O),
        ]:
            arc(w, 0, t + 0.341, r, 0.726 + o, 0.091, -0.019, d, m, n=20)
        fan(w, 0, 0.172, t + 0.344, 0.725, 0.143, R, 9)
        for i in (-1, 1):
            curl(w, 0.516 * i, 0.173, t + 0.552, 0.211, i, -0.502, r=0.039)
        if key not in ("French",):
            bow(w, 0, 0.13, b - 0.213, 0.597, -0.363, 0.045, S)
            oval(w, 0, b - 0.369, 0.263, 0.22, 0.059, 0.03, 0.118, R, n=18)
            leaf(w, 0, 0.134, b - 0.579, 0, 0.356, 0.14)
    else:
        for i in (-1, 1):
            curl(w, i * 0.875, 0.162, t + 0.772, 0.385, i, 0.062, r=0.06)
            leaf(w, i * 1.02, 0.16, t + 0.605, i * 0.52, 0.641, 0.178)
        fan(w, 0, 0.126, t + 0.92, 0.454, 0.127, R)


def rail():
    w = module("Filigree")
    for z, r, m in [
        (0, 0.041, I),
        (0.088, 0.022, "Gold"),
        (0.756, 0.024, "Gold"),
        (0.837, 0.053, I),
    ]:
        w.block(-0.597, 0.597, -0.047, 0.048, z - r, z + r, m)
    for sign in (-1, 1):
        w.block(sign * 0.576 - 0.023, sign * 0.576 + 0.023, -0.026, 0.027, 0, 0.839, I)
    for j in range(12):
        t = j * tau / 12
        tube(
            w,
            [
                (0.087 * cos(t), 0.039, 0.421 + 0.087 * sin(t)),
                (0.281 * cos(t), 0.039, 0.421 + 0.281 * sin(t)),
            ],
            0.012,
            "Gold",
            5,
        )
    for r in (0.082, 0.29, 0.327):
        tube(
            w,
            [
                (r * cos(t * tau / 30), 0.034, 0.421 + r * sin(t * tau / 30))
                for t in range(31)
            ],
            0.016,
            I,
            6,
        )
    for s in (-1, 1):
        for sign in (-1, 1):
            curl(
                w,
                s * 0.439,
                0.012,
                0.421 + sign * 0.161,
                0.135,
                s,
                -0.5 * pi * sign,
                "Gold",
                0.018,
            )
            curl(
                w,
                s * 0.289,
                0.011,
                0.421 + sign * 0.263,
                0.108,
                s,
                0.48 * pi * sign,
                I,
                0.018,
            )


def make():
    for key, (a, b, t, h) in SPEC.items():
        if key == "Arch":
            continue
        w = module(key)
        if key in ("StreetDoor", "Lobby"):
            door(w, a, b, t, h)
        else:
            glass(w, key, a, b, t, h)
        if key != "Eye":
            profiles(w, key, a, b, t, h)
    rail()
