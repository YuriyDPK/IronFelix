"""Quarenghi. Coordinates follow the city footprint, x south and y east from the backing wall."""

from base import *

F1, F2, F3, TOP = 1.49, 6.28, 11.65, 16.23


def steps(w, x, y, width, z, h, n, d, m="Granite"):
    for i in range(n):
        b = z + i * h / n
        w.box(
            x - width / 2,
            x + width / 2,
            y + i * d,
            y + (i + 1) * d,
            b - 0.17,
            b + h / n,
            m,
            True,
        )
        w.box(
            x - width / 2,
            x + width / 2,
            y + i * d - 0.023,
            y + i * d + 0.06,
            b + h / n - 0.039,
            b + h / n,
            "Lime",
        )


def capital(w, x, y, z, r, m="Chalk"):
    for k in range(8):
        a = k * pi / 4
        v = facing(w, x, y, a)
        pipe(
            v,
            [
                (0, -r * 0.95, z - r * 0.94),
                (0, -r * 1.09, z - r * 0.61),
                (0, -r * 1.32, z - r * 0.47),
                (0, -r * 1.49, z - r * 0.59),
            ],
            [r * 0.13, r * 0.26, r * 0.23, r * 0.065],
            m,
            6,
        )
        v.arc(
            0,
            z - 0.16 * r,
            0.17 * r,
            0.17 * r,
            0.115 * r,
            -1.47 * r,
            -1.22 * r,
            m,
            9,
            0,
            2 * pi,
        )


def pediment(w, x, r, b, h, col="Pale", d=0.67):
    w.prism([(x - r, b), (x + r, b), (x, b + h)], -d, 0.56, col)
    w.box(x - r - 0.37, x + r + 0.37, -d - 0.31, 0.58, b - 0.35, b + 0.035, "Ivory")
    for i in [-1, 1]:
        for j, mat in enumerate(["Chalk", "Ivory", "Snow"]):
            w.rod(
                x + i * (r + 0.33),
                b + j * 0.14,
                x,
                b + h + j * 0.14,
                -d - 0.24 - 0.1 * j,
                0.09,
                mat,
                d + 1.6,
            )
        for t in range(int(r / 0.49)):
            a = (t + 0.5) * 0.49
            w.box(
                x + i * a - 0.12,
                x + i * a + 0.12,
                -d - 0.177,
                -d + 0.03,
                b + h * (1 - a / r) - 0.24,
                b + h * (1 - a / r) - 0.013,
                "Chalk",
            )


def portico(site):
    g = Body()
    w = institute(g).sub(0, 1, -8.77)
    s = 4.23
    steps(w, 0, -3.69, 33, 0.165, F1 - 0.165, 9, 0.41)
    w.box(-16.1, 16.1, 0, 8.8, 0.02, F1, "Granite", True)
    for j in range(8):
        x = (j - 3.5) * s
        w.box(x - 0.64, x + 0.64, 0, 8.22, F1, F2 - 0.28, "Pale", True)
        for i in range(7):
            z = F1 + i * 0.36
            w.box(x - 0.68, x + 0.68, -0.08, 8.33, z, z + 0.328, "Lime")
        for z, d, t in [
            (F1, 0.84, 0.27),
            (F1 + 0.25, 0.74, 0.1),
            (3.86, 0.8, 0.15),
            (4.01, 0.71, 0.12),
        ]:
            w.box(
                x - d,
                x + d,
                0.64 - d,
                8.41,
                z,
                z + t,
                "Granite" if z == F1 else "Chalk",
            )
        for y in [1.32, 7.95]:
            column(w, x, y, F2, 9.21, 0.72, "Ivory", 24)
            capital(w, x, y, 15.08, 0.72, "Chalk")
            w.box(x - 0.74, x + 0.74, y - 0.74, y + 0.74, F2, 15.44, None, True)
        if j == 7:
            continue
        t = x + s / 2
        r = s / 2 - 0.64
        for i in range(18):
            p = [
                (t + r * cos(u * pi / 18), 4.09 + r * sin(u * pi / 18))
                for u in [i, i + 1]
            ]
            w.prism([*p, (p[1][0], 6.03), (p[0][0], 6.03)], 0, 8.29, "Pale")
        w.arc(t, 4.09, r, r, 0.41, -0.09, 0.06, "Lime", 17, grout=0.032)
        w.prism(
            [(t - 0.18, 5.51), (t + 0.18, 5.51), (t + 0.24, 6), (t - 0.24, 6)],
            -0.19,
            0.06,
            "Ivory",
        )
        w.box(t - 1.6, t + 1.6, 1.08, 1.56, F2, F2 + 1.03, None, True)
        for z in [F2, F2 + 0.92]:
            w.box(t - 1.6, t + 1.6, 1.1, 1.54, z, z + 0.145, "Chalk")
        for a in range(-4, 5):
            w.lathe(
                t + 0.282 * a,
                1.32,
                [
                    (F2 + v, r)
                    for v, r in [
                        (0.1, 0.12),
                        (0.25, 0.08),
                        (0.39, 0.112),
                        (0.7, 0.058),
                        (0.95, 0.11),
                    ]
                ],
                "Ivory",
                8,
            )
        for u in range(3):
            for v in range(5):
                q = t - 1.85 + 1.34 * u
                k = 1.7 + v * 1.31
                w.box(q, q + 1.13, k, k + 1.08, 15.49, 15.62, "Lime")
    for b, t, d, m in [
        (5.96, F2, 0.33, "Chalk"),
        (15.47, 15.83, 0.12, "Chalk"),
        (15.81, 16.61, 0.3, "Pale"),
        (16.6, 16.88, 0.51, "Ivory"),
    ]:
        w.box(-16 - d, 16 + d, -d, 9.14, b, t, m, True)
    for i in range(-35, 36):
        w.box(0.46 * i - 0.106, 0.46 * i + 0.106, -0.48, -0.17, 16.4, 16.63, "Chalk")
    pediment(w, 0, 16.35, 17, 3.54, "Pale", 0.46)
    hip(w, -16.43, 16.43, 0.36, 9.23, 16.89, 3.27, "Snow", False)
    site.put("Arcade", g, "Institute", "FExtTInstitute")


def facade(w, n, front=False, wing=False, door=False):
    # A real clear opening in the central bay.
    L = w.w
    cuts = [(0, L)] if not door else [(0, L / 2 - 1.55), (L / 2 + 1.55, L)]
    for l, r in cuts:
        w.box(l, r, 0, 0.51, 0, TOP, "Pale", True)
        w.box(l, r, -0.15, 0.12, 0, F1, "Granite")
        for i in range(11):
            z = F1 + i * 0.393
            w.box(l, r, -0.076, 0.12, z, z + 0.365, "Pale")
    if door:
        w.box(L / 2 - 1.55, L / 2 + 1.55, 0, 0.51, F1 + 3.46, TOP, "Pale", True)
        for t in [-1, 1]:
            w.box(
                L / 2 + 1.63 * t - 0.12,
                L / 2 + 1.63 * t + 0.12,
                -0.21,
                0.61,
                F1,
                F1 + 3.49,
                "Walnut",
            )
            w.box(
                L / 2 + 1.47 * t - 0.07,
                L / 2 + 1.47 * t + 0.07,
                0.04,
                1.56,
                F1,
                F1 + 3.27,
                "Wood",
                True,
            )
        w.box(L / 2 - 1.76, L / 2 + 1.76, -0.22, 0.56, F1 + 3.21, F1 + 3.5, "Chalk")
    for i in range(n):
        x = (i + 0.5) * L / n
        if not (door and i == n // 2):
            w.instance("Sash", x, -0.08, F1 + 0.85, 0.95, 1, 0.84)
        w.instance("Sash", x, -0.017, F2 + 0.86, 1.01, 1, 1.24)
        w.instance("Sash", x, -0.015, F3 + 0.62, 0.96, 1, 0.83)
        w.box(x - 1.14, x + 1.14, -0.27, 0.1, F2 + 4.03, F2 + 4.22, "Chalk")
        for t in [-1, 1]:
            w.box(
                x + t * 0.81 - 0.11,
                x + t * 0.81 + 0.11,
                -0.22,
                0.07,
                F2 + 3.76,
                F2 + 4.09,
                "Ivory",
            )
    for z, b, t in [
        (5.96, 0.14, 0.12),
        (6.09, 0.27, 0.25),
        (11.31, 0.15, 0.13),
        (15.37, 0.18, 0.16),
        (15.93, 0.32, 0.14),
        (16.06, 0.53, 0.27),
        (16.33, 0.58, 0.07),
    ]:
        w.box(-0.07, L + 0.07, -b, 0.27, z, z + t, "Chalk" if z < 16.33 else "Snow")
    if wing:
        # Six engaged columns at the end of each pavilion.
        for i in range(6):
            x = L / 2 + (i - 2.5) * 3.94
            column(w, x, 0.07, F2, 9.13, 0.63, "Ivory", 18)
            capital(w, x, 0.07, 15.08, 0.61)
        pediment(w, L / 2, 10.76, 16.52, 2.52)
    if not front:
        for i in range(max(1, round(L / 22))):
            x = (i + 0.14) * L / max(1, round(L / 22))
            pipe(
                w,
                [(x, -0.24, 0.51), (x, -0.26, 14.88), (x, -0.54, 16.15)],
                0.088,
                "Slate",
                8,
            )


def building(site):
    portico(site)
    for name, l, r, d, e in [
        ("Centre", -86, 85, 0, 25.9),
        ("North", -110.6, -86, -39.55, 26.5),
        ("South", 85, 112.6, -40.2, 25),
    ]:
        g = Body()
        w = institute(g)
        mid = name == "Centre"
        if mid:
            for a, b, n, door in [
                (-86, -16, 17, False),
                (-16, 16, 7, True),
                (16, 85, 17, False),
            ]:
                facade(w.sub(a, b), n, True, door=door)
        else:
            facade(w.sub(l, r, d), 7, wing=True, door=name == "North")
            if name == "North":
                steps(w, -98.3, -44.45, 6.6, 0.165, F1 - 0.165, 9, 0.36)
                w.box(-101.6, -95, -41.21, -39.55, 0.03, F1, "Granite", True)
            if name == "North":
                facade(facing(w, l, e, -pi / 2).sub(0, e - d), 16)
                facade(facing(w, r, d, pi / 2).sub(0, -d), 10)
            else:
                facade(facing(w, l, 0, -pi / 2).sub(0, -d), 10)
                facade(facing(w, r, d, pi / 2).sub(0, e - d), 16)
        facade(w.sub(r, l, e), round((r - l) / 4))
        w.box(l, r, d, e, -0.13, F1, "Granite", True)
        w.box(l, r, d, e, TOP, TOP + 0.09, "Slate")
        v = w if mid else facing(w, r, 0, pi / 2)
        a, b, u, t = (l, r, d, e) if mid else (d, e, 0, r - l)
        hip(v, a - 0.35, b + 0.35, u - 0.38, t + 0.38, 16.36, 3.38, "Snow")
        for j in range(round((b - a) / 10)):
            x = a + (j + 0.53) * (b - a) / round((b - a) / 10)
            y = u + (t - u) * (0.28 if j % 2 else 0.72)
            v.box(x - 0.68, x + 0.68, y - 0.42, y + 0.42, 17.42, 19.86, "Pale")
            v.box(x - 0.77, x + 0.77, y - 0.52, y + 0.52, 19.73, 19.99, "Lime")
            for k in [-0.3, 0.3]:
                v.lathe(
                    x + k,
                    y,
                    [(19.93, 0.181), (20.41, 0.181), (20.47, 0.226)],
                    "Terra",
                    8,
                )
        site.put(
            name + "Wing" if not mid else "Quarenghi", g, "Institute", "FExtTInstitute"
        )
    for s in [-1, 1]:
        g = Body()
        w = institute(g)
        x = 56 * s
        w.box(x - 1.6, x + 1.6, 25.6, 30, 0, 12.42, "Pale", True)
        w.box(x - 3.81, x + 3.81, 29.8, 36.73, 0, 12.46, "Pale", True)
        hip(w, x - 4, x + 4, 29.55, 36.92, 12.44, 2, "Snow")
        for j in range(3):
            w.sub(x + 3, x - 3, 36.76).instance("Sash", 3, 0, 1 + j * 4)
        site.put("Service" + ("N" if s < 0 else "S"), g, "Institute", "FExtTInstitute")
