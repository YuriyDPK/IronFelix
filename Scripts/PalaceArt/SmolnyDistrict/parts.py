"""Freestanding modules. Origin at sill, local -Y outside."""

from base import *


def fixtures(site):
    for name in ["Fan", "Vault", "Sash", "Portal", "Blind", "Barred", "Abbey"]:
        g = Body()
        w = g.wall()
        tall = name == "Abbey"
        arch = name in ("Vault", "Fan", "Abbey", "Portal", "Blind")
        r, h = (0.8, 4.9 if tall else 2.45)
        if name == "Vault":
            r, h = 0.75, 1.66
        m = "Black" if name in ("Blind", "Vault", "Barred") else "Glass"
        trim = "RoseGrey" if name == "Vault" else "Chalk"
        frame = "Wood" if name in ("Portal", "Vault") else "Lime"
        w.box(-r, r, -0.057, 0.05, 0, h, m if name != "Portal" else "Wood")
        for j in [-r, r]:
            if name != "Vault":
                w.box(j - 0.105, j + 0.105, -0.2, 0.015, -0.09, h + 0.04, trim)
            w.box(j - 0.049, j + 0.049, -0.123, 0.04, 0, h, frame)
        if arch:
            w.prism(
                [(r * cos(i * pi / 12), h + r * sin(i * pi / 12)) for i in range(13)],
                -0.067,
                0.013,
                m,
            )
            w.arc(0, h, r, r, 0.16, -0.19, 0.015, trim, 11, grout=0.018)
            if name != "Vault":
                w.box(-0.135, 0.135, -0.25, -0.11, h + r - 0.055, h + r + 0.27, trim)
            for i in range(1, 6):
                w.rod(
                    0,
                    h,
                    r * cos(i * pi / 6),
                    h + r * sin(i * pi / 6),
                    -0.111,
                    0.021,
                    frame,
                )
        else:
            w.box(-1.03, 1.03, -0.245, 0.04, h, h + 0.21, trim)
            w.box(-1.1, 1.1, -0.289, 0.055, h + 0.21, h + 0.29, trim)
        w.box(-1.04, 1.04, -0.31, 0.04, -0.17, 0.003, trim)
        if name == "Portal":
            for i in [-1, 1]:
                x = i * 0.4
                for z, b in [(0.5, 0.31), (1.56, 0.6)]:
                    w.box(x - 0.28, x + 0.28, -0.109, 0, z - b, z + b, "Bell")
                    w.box(
                        x - 0.222,
                        x + 0.222,
                        -0.124,
                        -0.082,
                        z - b + 0.055,
                        z + b - 0.055,
                        "Wood",
                    )
                oval(w, i * 0.11, -0.19, 1.13, 0.052, 0.09, 0.062, "Gold", 7, 5)
        elif name != "Blind":
            for i in range(1, 8 if name == "Barred" else 4):
                x = r * (2 * i / (8 if name == "Barred" else 4) - 1)
                w.box(x - 0.019, x + 0.019, -0.108, -0.045, 0, h, frame)
            n = 9 if tall else 5
            for i in range(1, n):
                w.box(
                    -r, r, -0.104, -0.041, h * i / n - 0.018, h * i / n + 0.018, frame
                )
        w.box(-r, r, -0.146, -0.06, h - 0.06, h + 0.02, frame)
        w.box(-0.043, 0.043, -0.149, -0.04, 0, h, frame)
        if tall:
            for s in (-1, 1):
                w.box(
                    s * 1.14 - 0.09,
                    s * 1.14 + 0.09,
                    -0.203,
                    0.05,
                    h - 0.23,
                    h + 0.15,
                    trim,
                )
                w.rod(s * 1.33, h + 1.01, 0, h + 1.71, -0.25, 0.115, trim, 0.29)
            w.box(-1.25, 1.25, -0.29, 0, h + 0.89, h + 1.02, trim)
        site.module(name, g)
    g = Body()
    w = g.wall()
    for i in [-1, 1]:
        w.box(i * 1.16 - 0.07, i * 1.16 + 0.07, -0.04, 0.04, 0, 1.1, "Black")
    for z in [0.17, 0.98]:
        w.box(-1.25, 1.25, -0.045, 0.045, z, z + 0.08, "Black")
    for i in range(-5, 6):
        w.box(0.19 * i - 0.017, 0.19 * i + 0.017, -0.015, 0.015, 0.22, 1, "Iron")
    site.module("Fence", g)
    g = Body()
    w = g.wall()
    for i in range(7):
        y = i * 0.84
        for j in range(3):
            l = -2 + (j - 0.5 * (i % 2)) * 2
            w.box(
                max(-2, l) + 0.012,
                min(2, l + 2) - 0.012,
                -0.11,
                0.02,
                y + 0.012,
                y + 0.828,
                (
                    ("RoseGrey", "RoseDark", "Quay")[(j * 5 + i * i + i) % 3]
                    if j == 1
                    else "RoseGrey"
                ),
            )
    site.module("Ashlar", g)


def figure(w, x, y, z, h, m="Bell", wing=False):
    t = h / 3

    def p(a, b, c):
        return (x + t * a, y + t * b, z + t * c)

    def limb(pts, r):
        pipe(w, [p(*a) for a in pts], [t * a for a in r], m, 8)

    limb(
        [
            (0, 0, 0.03),
            (-0.1, 0, 0.52),
            (0.06, 0.05, 1.4),
            (0, 0.1, 1.75),
            (0, 0, 2.25),
            (0.07, 0, 2.47),
            (0.1, 0, 2.6),
        ],
        [0.55, 0.46, 0.32, 0.27, 0.39, 0.27, 0.16],
    )
    oval(w, *p(0.08, -0.06, 2.74), 0.205 * t, 0.24 * t, 0.26 * t, m)
    for i in (-1, 1):
        limb(
            [
                (i * 0.27, 0, 2.29),
                (i * 0.57, -0.16, 1.88 if i < 0 else 2.38),
                (i * 0.36, -0.49, 1.81 if i < 0 else 2.88),
            ],
            [0.19, 0.13, 0.087],
        )
        for j in range(4):
            a = i * (0.2 + j * 0.25)
            limb(
                [
                    (a * 0.44, -0.21, 1.74),
                    (a * 0.36 - 0.04, -0.37, 0.93),
                    (a * 0.55, -0.4 + 0.22 * abs(a), 0.16),
                ],
                [0.038, 0.073, 0.085],
            )
        if wing:
            for j in range(8):
                a = 1.84 - 0.094 * j
                limb(
                    [
                        (0, 0.17, 2.1),
                        (i * 0.8, 0.32, 2.73 - j * 0.1),
                        (i * a, 0.69, 3.8 - 0.24 * j),
                    ],
                    [0.18, 0.15, 0.011],
                )
