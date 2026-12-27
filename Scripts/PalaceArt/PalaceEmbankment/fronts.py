"""Recessed masonry and cast iron details, dimensions referenced in the register."""

from math import ceil, cos, pi, sin

L = "Limestone"
M = "Marble"


def repeat(w, kind, a, b, y, z, maxstep, *scale):
    n = max(1, ceil((b - a) / maxstep))
    for j in range(n):
        w.instance(kind, a + (j + 0.5) * (b - a) / n, y, z, *scale)


def rails(w, l, r, d, z, stone=False):
    m = L if stone else "Iron"
    w.box(l, r, d - 0.08, d + 0.08, z, z + 0.09, m)
    w.box(l, r, d - 0.085, d + 0.085, z + 0.9, z + 0.99, m)
    if stone:
        repeat(w, "Spindle", l, r, d, z + 0.08, 0.34)
    else:
        n = max(1, round((r - l) / 0.38))
        repeat(
            w, "Scroll", l, r, d, z + 0.04, (r - l) / n + 0.00001, (r - l) / n / 0.37
        )


def balcony(w, x, z, half, d=1.38, stone=False):
    w.box(x - half, x + half, -d, 0.05, z - 0.21, z, L)
    w.box(x - half - 0.08, x + half + 0.08, -d - 0.1, 0.04, z - 0.12, z + 0.03, M)
    rails(w, x - half, x + half, -d, z, stone)
    for s in [-1, 1]:
        for h in [0, 0.9]:
            w.box(
                x + s * half - 0.06,
                x + s * half + 0.06,
                -d,
                0.01,
                z + h,
                z + h + 0.08,
                "Iron",
            )
        for k in range(1, round(d / 0.28)):
            w.box(
                x + s * half - 0.02,
                x + s * half + 0.02,
                -d + k * 0.28,
                -d + k * 0.28 + 0.04,
                z,
                z + 0.94,
                "Iron",
            )
    for j in range(5):
        u = x - half * 0.87 + j * half * 0.435
        for t in range(4):
            w.box(
                u - 0.139,
                u + 0.139,
                -d * (0.29 + 0.17 * t),
                0.05,
                z - 0.85 + t * 0.165,
                z - 0.68 + t * 0.165,
                L,
            )


def gable(w, x, z, h, r, d, m):
    w.prism([(x - r, z), (x + r, z), (x, z + h)], -d, 0.065, m)
    for s in [-1, 1]:
        w.rod(x, z + h, x + s * r, z, -d - 0.21, 0.105, L, 0.34)
        w.rod(x, z + h - 0.24, x + s * (r - 0.46), z - 0.05, -d - 0.09, 0.055, M, 0.18)
    w.box(x - r - 0.17, x + r + 0.17, -d - 0.19, 0.06, z - 0.15, z + 0.02, L)
    if r > 2:
        w.arc(x, z + h * 0.38, 0.44, 0.49, 0.11, -d - 0.17, -d + 0.03, M, 16, 0, 2 * pi)
        for s in [-1, 1]:
            w.instance("Swag", x + s * 1.35, -d, z + h * 0.49, 1.22, 1, 1.2)


def column(w, x, y, z, t, r, mat=L, square=False):
    h = t - z
    for a, b, f in [
        (0, 0.18, 1.44),
        (0.18, 0.31, 1.28),
        (h - 0.33, h - 0.16, 1.26),
        (h - 0.16, h, 1.56),
    ]:
        w.box(x - f * r, x + f * r, y - f * r, y + f * r, z + a, z + b, M)
    if square:
        w.box(x - r, x + r, y - r, y + r, z + 0.31, t - 0.32, mat)
    else:
        w.lathe(
            x,
            y,
            [
                (z + 0.29, 1.28 * r),
                (z + 0.42, 1.26 * r),
                (z + 0.51, r),
                (z + h * 0.34, 0.97 * r),
                (t - 1, 0.836 * r),
                (t - 0.93, r),
                (t - 0.87, 0.91 * r),
                (t - 0.41, r * 1.34),
                (t - 0.32, r * 1.35),
            ],
            mat,
            16,
        )
    for s in [-1, 1]:
        w.arc(
            x + s * r,
            t - 0.51,
            0.14,
            0.146,
            0.069,
            y - r - 0.16,
            y - r + 0.1,
            M,
            10,
            0,
            2 * pi,
        )
        w.rod(
            x + s * r * 0.21,
            t - 0.88,
            x + s * r * 0.64,
            t - 0.45,
            y - r - 0.116,
            0.061,
            M,
            0.15,
        )
    w.instance("Swag", x, y - r - 0.05, t - 0.41, r * 1.18, 1, 0.75)


def crown(w, h, rich):
    for a, b, d, m in [
        (-0.62, -0.48, 0.24, L),
        (-0.49, -0.13, 0.185, "OldLime"),
        (-0.14, 0.055, 0.44, L),
        (0.05, 0.17, 0.57, M),
        (0.16, 0.22, 0.59, "Roof"),
    ]:
        w.box(0, w.w, -d, 0.32, h + a, h + b, m)
    if rich:
        repeat(w, "Dentil", 0.09, w.w - 0.09, -0.176, h - 0.18, 0.41)


def canopy(w, x, z, r, d):
    for i in [-1, 1]:
        a = x + i * (r - 0.17)
        w.lathe(
            a,
            -d + 0.16,
            [
                (0.01, 0.128),
                (0.34, 0.134),
                (0.48, 0.069),
                (z - 0.42, 0.055),
                (z - 0.23, 0.128),
                (z, 0.125),
            ],
            "Iron",
            10,
        )
        w.box(a - 0.11, a + 0.11, -d + 0.02, -d + 0.31, 0, z, None, True)
        for s in [-1, 1]:
            w.rod(a, z - 1, a + s * 0.77, z, -d + 0.08, 0.038, "Iron")
        w.instance("Lamp", a, -d + 0.16, z + 0.14, 0.71, 0.71, 0.71)
    w.box(x - r, x + r, -d, 0.02, z - 0.14, z + 0.03, "Iron")
    for i in range(-1, 2):
        a = x + i * r * 0.666
        w.prism(
            [(a - r / 3, z), (a + r / 3, z), (a, z + 0.5)], -d - 0.06, 0.04, "Painted"
        )
        for s in [-1, 1]:
            w.rod(a, z + 0.5, a + s * r / 3, z, -d - 0.14, 0.052, "Iron", 0.18)
    repeat(w, "Scroll", x - r, x + r, -d - 0.07, z - 0.07, 0.38, 1, 1, 0.41)


def portico(w, x, z):
    # Three arched bays cut through a projecting stone loggia.
    d = 3.24
    pitch = 3.4
    r = 1.39
    for j in range(4):
        u = x + (j - 1.5) * pitch
        w.box(u - 0.31, u + 0.31, -d, -d + 0.61, -0.08, z, L, True)
        for b, t in [(0, 0.6), (z - 1.86, z - 1.67), (z - 0.46, z - 0.1)]:
            w.box(u - 0.41, u + 0.41, -d - 0.12, -d + 0.66, b, t, M)
        w.instance("Lamp", u, -d - 0.19, 2.1, 0.7, 0.7, 0.7)
        w.instance("Swag", u, -d, z - 0.68, 0.71, 1, 0.8)
    for j in [-1, 0, 1]:
        u = x + pitch * j
        arch_fill(w, u, z - 1.8, z, r, 1.37, L, -d, -d + 0.61)
        w.arc(u, z - 1.8, r, 1.37, 0.196, -d - 0.125, -d + 0.02, M)
    w.box(x - 5.67, x + 5.67, -d - 0.23, 0.01, z - 0.22, z + 0.03, M, True)
    rails(w, x - 5.54, x + 5.54, -d, z)


def arch_fill(w, x, z, t, r, b, m, d=0, e=0.42):
    for i in range(12):

        def p(j):
            return (x + r * cos(j * pi / 12), z + b * sin(j * pi / 12))

        a, c = p(i), p(i + 1)
        w.prism([a, c, (c[0], t), (a[0], t)], d, e, m)


def pane(
    w,
    l,
    r,
    z,
    t,
    m,
    arch=False,
    door=False,
    front=False,
    theme="",
    floor=0,
    statue=False,
):
    x = (l + r) / 2
    radius = min((r - l) * (0.34 if door else 0.247), 1.27 if door else 1.07)
    b = 0.035 if door else z + min(1.09, (t - z) * 0.23)
    top = t - (0.95 if front else 0.73)
    if door:
        top = min(top, 3.8)
    lift = (top - b) * 0.23 if arch else 0
    q = top - lift
    w.box(l, x - radius, 0, 0.43, z, t, m)
    w.box(x + radius, r, 0, 0.43, z, t, m)
    w.box(x - radius, x + radius, 0, 0.43, z, b, m)
    w.box(x - radius, x + radius, 0, 0.43, top if not arch else top + 0.04, t, m)
    if arch:
        arch_fill(w, x, q, top + 0.04, radius, lift, m)
    if door:
        w.box(x - radius, x + radius, 0.104, 0.23, b, top, "Wood")
        for i in [-1, 1]:
            for a, h in [(0.21, 0.98), (1.19, 2.37)]:
                u = x + i * radius * 0.48
                w.box(
                    u - radius * 0.395, u + radius * 0.395, 0.045, 0.112, a, h, "Bronze"
                )
                w.box(
                    u - radius * 0.34,
                    u + radius * 0.34,
                    0.024,
                    0.054,
                    a + 0.058,
                    h - 0.058,
                    "Wood" if a < 1 else "Glass",
                )
            w.box(
                x + i * 0.078 - 0.019,
                x + i * 0.078 + 0.019,
                -0.053,
                0.06,
                0.96,
                1.44,
                "Bronze",
            )
        w.box(x - radius - 0.1, x + radius + 0.1, -0.28, 0.17, 0, 0.072, "Granite")
    elif statue:
        w.box(x - radius, x + radius, 0.304, 0.44, b, top, "Quay")
        w.instance("Muse", x, 0.014, b, 1.25, 1.05, min(1.44, (top - b) / 2.69))
    else:
        w.instance("Fan" if arch else "Sash", x, 0, b, 2 * radius, 1, top - b)
    trim = "Quay" if theme == "26" else M if theme in ["06A", "18", "10"] else L
    w.box(
        x - radius - 0.194,
        x + radius + 0.194,
        -0.193,
        0.035,
        b - 0.133,
        b + 0.013,
        trim,
    )
    if not front:
        return
    wide = 0.218 if theme == "26" else 0.143
    for s in [-1, 1]:
        u = x + s * (radius + wide / 2)
        w.box(u - wide / 2, u + wide / 2, -0.134, 0.03, b, q, trim)
        w.box(
            u - wide / 2 - 0.038,
            u + wide / 2 + 0.038,
            -0.18,
            0.01,
            q - 0.12,
            q + 0.032,
            trim,
        )
    if arch:
        w.arc(
            x,
            q,
            radius,
            lift,
            wide,
            -0.152,
            0.018,
            trim,
            13,
            0,
            pi,
            0.05 if theme == "26" else 0,
        )
        if theme == "26":
            w.arc(
                x,
                q,
                radius + wide,
                lift + wide,
                0.226,
                -0.127,
                0.018,
                "Ashlar",
                17,
                0,
                pi,
                0.039,
            )
        w.prism(
            [
                (x - 0.096, top - 0.084),
                (x + 0.096, top - 0.084),
                (x + 0.163, top + 0.296),
                (x - 0.163, top + 0.296),
            ],
            -0.234,
            0.026,
            M if theme != "26" else "Quay",
        )
    else:
        w.box(
            x - radius - 0.2,
            x + radius + 0.2,
            -0.147,
            0.048,
            top - 0.033,
            top + 0.123,
            trim,
        )
        if floor == 1:
            w.box(
                x - radius - 0.28,
                x + radius + 0.28,
                -0.291,
                0.05,
                top + 0.21,
                top + 0.35,
                trim,
            )
            for s in [-1, 1]:
                w.instance("Console", x + s * radius, -0.119, top + 0.22)
            if theme in ["10", "18", "14", "28"]:
                w.arc(x, top + 0.202, radius + 0.18, 0.48, 0.12, -0.32, -0.01, trim, 16)
                w.instance("Swag", x, -0.15, top + 0.49)
            elif theme in ["30", "32", "20", "22"]:
                gable(w, x, top + 0.32, 0.53, radius + 0.2, 0.19, trim)
        elif floor == 2 and theme in ["10", "18", "06A"]:
            w.instance("Swag", x, -0.05, b - 0.27)
