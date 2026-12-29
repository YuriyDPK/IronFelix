"""Only supported adjacencies are connected. VRC is staged separately."""

from institute import *
from objects1917 import furniture


def divide(v, l, r, y, z, t, doors=(), m="Ivory", a=1.11, trim="Chalk"):
    x0 = l
    top = z + 3.16
    for x in (*sorted(doors), r + a):
        x1 = x - a
        v.box(x0, x1, y - 0.14, y + 0.14, z, t, m, True)
        for b, h, d, mat in [
            (0, 0.18, 0.182, "Walnut"),
            (0.21, 0.036, 0.16, trim),
            (t - z - 0.49, 0.11, 0.182, trim),
            (t - z - 0.27, 0.27, 0.249, trim),
        ]:
            v.box(x0, x1, y - d, y + d, z + b, z + b + h, mat)
        if x < r:
            v.box(x - a, x + a, y - 0.14, y + 0.14, top, t, m, True)
            for s in [-1, 1]:
                u = x + a * s
                v.box(u - 0.08, u + 0.08, y - 0.245, y + 0.245, z, top, trim)
                v.box(u - 0.12, u + 0.12, y - 0.285, y + 0.285, top - 0.24, top, trim)
            v.box(x - a - 0.22, x + a + 0.22, y - 0.3, y + 0.3, top, top + 0.17, trim)
            v.box(
                x - a - 0.335,
                x + a + 0.335,
                y - 0.36,
                y + 0.36,
                top + 0.17,
                top + 0.25,
                trim,
            )
        x0 = x + a


def across(w, x, l, r, z, t, doors=(), m="Ivory", a=1.11):
    divide(facing(w, x, 0, pi / 2), l, r, 0, z, t, doors, m, a)


def desk(w, x, y, z, turn=0, phone=True):
    v = facing(w, x, y, turn)
    v.instance("Bureau", 0, 0, z)
    v.box(-0.95, 0.95, -0.41, 0.41, z, z + 0.82, None, True)
    v.instance("Papers", 0, -0.045, z + 0.825)
    v.instance("Ink", 0.32, 0.217, z + 0.825)
    v.instance("DeskLamp", -0.65, 0.207, z + 0.817)
    if phone:
        v.instance("Telephone", 0.663, -0.03, z + 0.817)
    chair(v, 0, -0.882, z)


def chair(v, x, y, z, angle=180):
    v.instance("Chair", x, y, z, turn=angle)
    v.box(x - 0.236, x + 0.236, y - 0.226, y + 0.226, z, z + 0.843, None, True)


def library(v, x, y, z, a=0):
    v = facing(v, x, y, a)
    v.instance("Books", 0, 0, z)
    v.box(-0.82, 0.82, -0.06, 0.38, z, z + 2.42, None, True)


def table(v, x, y, z, a=0, paper=True):
    v = facing(v, x, y, a)
    v.instance("Table", 0, 0, z)
    v.box(-1.215, 1.215, -0.433, 0.433, z, z + 0.79, None, True)
    if paper:
        v.instance("Papers", -0.46, -0.08, z + 0.79)


def trimwindow(w, x, z, h, b=1):
    w.instance("Sash", x, -0.069, z, b, 1, h / 2.45)
    w.box(x - 0.76 * b, x + 0.76 * b, -0.132, -0.111, z + 0.07, z + h - 0.03, "Pearl")
    for a in range(-1, 2):
        w.box(
            x + a * 0.39 * b - 0.024,
            x + a * 0.39 * b + 0.024,
            -0.166,
            -0.123,
            z,
            z + h,
            "Lime",
        )
    for i in range(6):
        w.box(
            x - 0.8 * b,
            x + 0.8 * b,
            -0.17,
            -0.119,
            z + i * h / 6,
            z + i * h / 6 + 0.04,
            "Lime",
        )
    w.box(x - b, x + b, -0.41, 0.01, z - 0.13, z + 0.021, "Chalk")


def landing(site):
    for n, z, t in [(1, F1, F2), (2, F2, F3), (3, F3, TOP)]:
        g = Body()
        w = institute(g)
        if n > 1:
            w.box(-110.18, 112.1, 10, 14, z - 0.32, z, "Oak", True)
            for l, r in [(-110.18, -5.7), (5.7, 112.1)]:
                w.box(l, r, 14, 25.61, z - 0.32, z, "Oak", True)
            w.box(-5.71, 5.71, 22.64, 25.58, z - 0.32, z, "Oak", True)
            w.box(-110.18, -86.03, -31.08, 10, z - 0.32, z, "Oak", True)
            w.box(-102.01, -86.03, -39.09, -31.08, z - 0.32, z, "Oak", True)
            w.box(-110.18, -102, -39.09, -37.32, z - 0.32, z, "Oak", True)
            w.box(-86.03, 85.04, 0.42, 10, z - 0.32, z, "Oak", True)
            if n == 2:
                w.box(85.04, 112.12, -39.83, 10, z - 0.32, z, "Oak", True)
        if n == 1:
            # Entrance hall on the central axis with engaged supports.
            for i in [-1, 1]:
                across(w, i * 6.04, 0.49, 9.96, z, t)
                for k in range(5):
                    th = (k - 2) * 0.538
                    x = i * 5.79 * cos(th)
                    y = 5.1 + 4.42 * sin(th)
                    column(w, x, y, z, t - z - 0.24, 0.361, "Stucco")
                    w.box(x - 0.36, x + 0.36, y - 0.36, y + 0.36, z, t, None, True)
                w.instance("RollMap", i * 3.1, 0.63, z + 1.23, turn=180)
            w.lathe(0, 5.19, [(z, 0.65), (z + 0.026, 0.65)], "Marble", 24)
            for r in [1.41, 3.83]:
                for j in range(24):
                    a = j * pi / 12
                    v = facing(w, 0, 5.19, a)
                    v.box(-r * 0.132, r * 0.132, r, r + 0.071, z, z + 0.018, "RoseDark")
            w.instance("Chandelier", 0, 5.19, z + 2.72, 0.69, 0.69, 0.461)
            desk(w, -3.61, 6.17, z, pi, False)
        # Secondary north stair. 3rd-floor landing opens opposite the switchboard.
        if n < 3:
            across(w, -96.18, -39, 9.9, z, t)
            across(w, -100, -39, 9.9, z, t, [-34.38])
            divide(w, -110.1, -100, -31.08, z, t)
            u = facing(w, -102, -34.2, pi / 2)
            steps(u, -1.54, 0, 2.96, z, (t - z) / 2, 16, 0.341, "Granite")
            steps(
                u.sub(0, -1, 5.456),
                -1.54,
                0,
                2.96,
                (z + t) / 2,
                (t - z) / 2,
                16,
                0.341,
                "Granite",
            )
            u.box(
                -3.13, 3.13, 5.456, 8, (z + t) / 2 - 0.25, (z + t) / 2, "Granite", True
            )
            u.box(-0.07, 0.07, 0, 5.456, z, t + 0.04, "Walnut", True)
            for x1 in [-1, 1]:
                u.box(
                    3.045 * x1 - 0.055,
                    3.045 * x1 + 0.055,
                    0.02,
                    7.99,
                    z,
                    t + 0.1,
                    "Lime",
                    True,
                )
        else:
            w.box(-102.11, -101.99, -37.26, -34.18, z, z + 1.07, "Walnut", True)
            w.box(-110, -102, -37.36, -37.27, z, z + 1.07, "Walnut", True)
        hall = n == 2
        divide(
            w,
            -110.23,
            112.18,
            10,
            z,
            t,
            [-98.04] + ([0] if n == 1 else []) + ([98.7] if hall else []),
            a=1.55,
        )
        for l, r in [(-110.14, -5.68), (5.68, 112.11)]:
            divide(w, l, r, 14, z, t)
        for s in [-1, 1]:
            across(w, s * 5.78, 14, 25.42, z, t)
            for i in range(1, 11):
                x = s * 8.46 * i
                for v in [w.sub(x, x + 1, 14), w.sub(x, x - 1, 10)]:
                    v.instance("Portal", 0, -0.15, z, 0.91, 1, 0.91)
                    v.box(-1.02, 1.02, -0.38, -0.16, z + 3.03, z + 3.18, "Chalk")
                # Elliptical ribs repeat at structural bays, keep a free run down the middle.
                v = facing(w, x, 11.99, pi / 2)
                v.arc(0, t - 1.6, 1.85, 1.08, 0.121, -0.113, 0.113, "Chalk", 17)
                for y in [-1.76, 1.76]:
                    v.box(y - 0.092, y + 0.092, -0.141, 0.141, z, t - 1.58, "Chalk")
                    v.box(
                        y - 0.138, y + 0.138, -0.19, 0.19, t - 1.87, t - 1.58, "Chalk"
                    )
                if i % 2 == 1:
                    w.instance(
                        "Chandelier", x, 12, z + 2.67, 0.43, 0.43, (t - z - 2.67) / 3.88
                    )
            for y in [10.54, 13.43]:
                w.box(-110, 112, y, y + 0.056, z, z + 0.014, "Walnut")
        for i in range(3):
            trimwindow(w.sub(0, 1, 25.31), -4.02 + 4.02 * i, z + 0.91, 2.4)
        if n < 3:
            # Two successive flights, a landing at the east face, open stairwell above.
            h = (t - z) * 0.5
            steps(w, -2.86, 14, 5.62, z, h, 16, 0.39, "Marble")
            v = w.sub(0, -1, 20.24)
            steps(v, -2.86, 0, 5.62, z + h, h, 16, 0.39, "Marble")
            w.box(-5.7, 5.7, 20.24, 25.47, z + h - 0.215, z + h, "Marble", True)
            for turn in [False, True]:
                v = w if not turn else w.sub(0, -1, 20.24)
                start = 0 if turn else 14
                b = z + h if turn else z
                for i in range(16):
                    y = start + (i + 0.5) * 0.39
                    a = b + h * (i + 1) / 16
                    v.lathe(
                        -0.112,
                        y,
                        [
                            (a, 0.067),
                            (a + 0.18, 0.057),
                            (a + 0.28, 0.08),
                            (a + 0.62, 0.037),
                            (a + 0.94, 0.048),
                        ],
                        "Iron",
                        7,
                    )
                pipe(
                    v,
                    [(-0.112, start, b + 1.04), (-0.112, start + 6.24, b + h + 1.04)],
                    0.066,
                    "Walnut",
                )
                v.box(-0.16, 0, start, start + 6.24, b, b + h + 1, None, True)
        else:
            w.box(-5.67, 0, 13.86, 14.01, z, z + 1.08, "Walnut", True)
        for x in [-107.7, 109.64]:
            trimwindow(
                facing(
                    w, x + (-2.31 if x < 0 else 2), 12, pi / 2 if x < 0 else -pi / 2
                ),
                0,
                z + 0.9,
                2.43,
            )
        site.put("Gallery" + str(n), g, "Interior", "Quarenghi plan / PastVu 71")


def assembly(site):
    g = Body()
    w = institute(g)
    z = F2
    # Double-height south hall. Two ranks of Corinthian columns and check parquet.
    w.box(85.52, 112.12, -38.99, -37.32, z, TOP, "Ivory", True)
    for x in [85.63, 111.97]:
        across(w, x, -37.32, 9.86, z, TOP)
    for x in [91.18, 106.34]:
        for j in range(10):
            y = 6.01 - j * 4.44
            column(w, x, y, z, 9.01, 0.503, "Stucco", 18)
            capital(w, x, y, 14.91, 0.54, "Ivory")
            w.box(x - 0.498, x + 0.498, y - 0.5, y + 0.5, z, 15.46, None, True)
        for h, a, b in [(15.23, 0.86, 0.54), (15.77, 1.02, 0.16), (15.94, 1.19, 0.29)]:
            w.box(
                x - a, x + a, -37.27, 9.99, h, h + b, "Chalk" if b < 0.2 else "Stucco"
            )
    for s in [-1, 1]:
        v = facing(w, 98.8 + 13.01 * s, 0, -pi / 2 * s)
        for i in range(11):
            y = 7.21 - 4.29 * i
            trimwindow(v, -s * y, z + 1.04, 5.32, 1.35)
            v.box(
                -s * y - 1.53, -s * y + 1.53, -0.42, 0.09, z + 6.44, z + 6.61, "Ivory"
            )
            w.instance("Chandelier", 98.78 + s * 10.67, y, z + 5.23, 0.73, 0.73, 1.21)
    for y in [3, -7, -17, -27]:
        w.instance("Chandelier", 98.78, y, z + 5.9, 1.39, 1.39, 1.04)
    v = w.sub(98.72, 97.72, -37.12)
    for x in [-5.62, 5.62]:
        column(v, x, -0.13, z, 9.05, 0.51, "Stucco", 18)
        capital(v, x, -0.16, 14.89, 0.51)
    v.arc(0, 11.42, 4.27, 3.59, 0.396, -0.38, 0.26, "Stucco", 25)
    for k in range(37):
        x = k * 0.675 - 12.14
        oval(v, x, -0.18, 15.68, 0.22, 0.11, 0.176, "Chalk", 6, 4)
    # Speaker dais and mixed seating, based on the contemporary congress configuration.
    w.box(91.9, 105.55, -36.92, -30.8, z, z + 0.337, "Walnut", True)
    steps(w.sub(0, -1), -98.8, 29.8, 8, z, 0.337, 2, 0.5, "Oak")
    for x in [95, 98.74, 102.49]:
        table(w, x, -34.65, z + 0.337)
        for p in [-0.67, 0.15, 0.86]:
            chair(w, x + p, -35.58, z + 0.337)
    w.instance("Lectern", 98.7, -32.02, z + 0.337)
    w.box(98.28, 99.13, -32.3, -31.74, z, z + 1.54, None, True)
    for i in range(12):
        y = -26 + i * 2.59
        for s in [-1, 1]:
            x = 98.71 + s * 4.24
            for j in range(-2, 3):
                chair(w, x + j * 0.849, y, z, 0)
            if i % 3 == 0:
                table(w, x, y - 0.94, z, 0, i % 2 == 0)
    # Large square parquet inlays, with double border.
    for i in range(26):
        for j in range(47):
            if (i + j) % 2 == 0:
                w.box(85.86 + i, 86.86 + i, -37.2 + j, -36.2 + j, z, z + 0.014, "Wood")
    for x in [86.35, 87, 110.41, 111.06]:
        w.box(x, x + 0.124, -37.14, 9.8, z + 0.013, z + 0.022, "Walnut")
    site.put("WhiteHall", g, "Interior", "South wing, PastVu 43")


def secretariat(site):
    g = Body()
    w = institute(g)
    z = F3
    # Small corridor. Window end of the SNK offices faces the square.
    across(w, -96.18, -39, 9.9, z, TOP, [-34.34, -22.81, -14.77, 3.8])
    across(w, -100, -39, 9.9, z, TOP, [-34.44, -28.64, -22.3, -13.75, -4.4, 1.43, 7.11])
    across(w, -86.34, -39, 9.9, z, TOP, m="Celadon")
    for y in [-28.89, -19.35, -11.67]:
        divide(w, -96.18, -86.34, y, z, TOP, [-89.49], "Celadon", 0.9)
    for y in [-31.06, -25.72, -19.94, -8.16, -1.62, 4.22]:
        divide(w, -110.15, -100, y, z, TOP, m="Lime")
    for i in range(10):
        y = -37.57 + i * 3.955
        trimwindow(facing(w, -86.52, y, -pi / 2), 0, z + 0.62, 2.1)
        trimwindow(facing(w, -109.98, y, pi / 2), 0, z + 0.62, 2.1)
    for x in [-98.1, -93.47, -89.82]:
        trimwindow(w.sub(x, x - 1, -38.99), 0, z + 0.66, 2.05)
    # Board partition lower than the ceiling, with the on-duty operator behind.
    w.box(-96.11, -91.45, -31.97, -31.82, z, z + 2.49, "Wood", True)
    for j in range(11):
        x = -95.95 + j * 0.424
        w.box(x, x + 0.043, -32, -31.8, z, z + 2.49, "Oak")
    w.instance("Exchange", -94.12, -29.4, z)
    w.box(-94.74, -93.5, -29.85, -29.07, z, z + 1.94, None, True)
    chair(w, -94.12, -30.46, z)
    desk(w, -90.39, -35.12, z, -0.11)
    w.instance("RollMap", -93.53, -32.02, z + 1.21)
    library(w, -87.29, -29.58, z)
    chair(w, -89.5, -33.16, z, 12)
    chair(w, -91.04, -33.08, z, -13)
    # Secretariat, smaller waiting room, public reception with a low barrier.
    desk(w, -92.85, -26.09, z)
    desk(w, -89.04, -22.66, z, pi)
    library(w, -93.93, -19.95, z)
    library(w, -92.21, -19.95, z)
    for x in [-94.56, -93.51, -92.48, -91.43]:
        chair(w, x, -12.51, z, 0)
    desk(w, -88.41, -15.99, z, -pi / 2)
    w.box(-93.76, -86.49, -4.81, -4.69, z + 0.862, z + 1.003, "Walnut", True)
    w.box(-93.76, -86.49, -4.81, -4.69, z, z + 0.863, None, True)
    for i in range(26):
        x = -93.74 + i * 0.286
        w.lathe(x, -4.75, [(z, 0.042), (z + 0.74, 0.024), (z + 0.92, 0.051)], "Oak", 7)
    desk(w, -90.25, -7.21, z)
    for j in range(6):
        chair(w, -87.73, 1.66 + j, z, -90)
    w.instance("RollMap", -90.28, 9.71, z + 1.37)
    # Opposite side. The ordering is documentary, individual bay widths are uncertain.
    w.box(-107.55, -104.89, -38.89, -38.63, z, z + 3.45, "Walnut", True)
    for i in [-1, 1]:
        w.box(
            -106.18 + i * 0.62 - 0.58,
            -106.18 + i * 0.62 + 0.58,
            -38.61,
            -38.52,
            z,
            z + 3.28,
            "Black",
        )
        for j in range(7):
            x = -106.18 + i * (0.07 + j * 0.166)
            w.box(x, x + 0.033, -38.52, -38.47, z, z + 3.25, "Bell")
    for y in [-29.81, -27.09]:
        table(w, -106.71, y, z)
        w.instance("Telegraph", -106.28, y, z + 0.791)
        w.instance("Telephone", -107.57, y, z + 0.791)
        chair(w, -106.71, y - 0.94, z)
    for j in range(4):
        chair(w, -104.1 - j * 1.12, -21.03, z, 0)
    # Red Hall conference table and upholstered chairs.
    for i in range(3):
        y = -17.12 + 2.46 * i
        for s in [-1, 1]:
            table(w, -105.01 + s * 0.46, y, z, pi / 2)
            for d in [-0.63, 0.32]:
                chair(w, -105.01 + s * 1.54, y + d, z, -90 * s)
        w.instance("Ink", -104.91, y, z + 0.79)
    for y, t in [(-18.99, 180), (-10.22, 0)]:
        chair(w, -105.01, y, z, t)
    for y in [-19.68, -8.44]:
        w.box(-109.85, -100.19, y - 0.048, y + 0.048, z + 0.24, z + 2.94, "Red")
        w.box(-109.86, -100.14, y - 0.07, y + 0.07, z + 0.21, z + 0.94, "Walnut")
        w.box(-109.86, -100.14, y - 0.07, y + 0.07, z + 2.91, z + 3.05, "Chalk")
    w.instance("RollMap", -105.57, -8.55, z + 1.29)
    for x in [-107.87, -104.09]:
        table(w, x, -4.71, z, pi / 2, False)
        for s in [-1, 1]:
            chair(w, x + s * 0.89, -5.22, z, -s * 90)
            chair(w, x + s * 0.89, -4.09, z, -s * 90)
        w.lathe(x, -4.8, z_profile(z), "Bell")
    for y in [1.32, 7.03]:
        desk(w, -106.35, y, z, pi / 2)
        library(w, -103.4, y + 2.02, z)
        chair(w, -104.18, y, z, -90)
    # Low ceiling lamps in every bay.
    for x, ys in [
        (-105, [-34, -28.5, -22.92, -16.93, -11.94, -4.52, 1.24, 7.02]),
        (-98.1, [-34, -24, -14, -4, 6]),
        (-91.24, [-34.54, -23.69, -15.61, -7.55, 3.29]),
    ]:
        for y in ys:
            w.instance("Chandelier", x, y, z + 2.76, 0.49, 0.49, 0.47)
    site.put(
        "Sovnarkom81", g, "Interior", "SNK north return / November 1917 to March 1918"
    )


def z_profile(z):
    return [
        (z + h, r)
        for h, r in [
            (0.79, 0.12),
            (0.88, 0.16),
            (1.2, 0.19),
            (1.26, 0.14),
            (1.35, 0.17),
            (1.39, 0.04),
        ]
    ]


def annex(site, guard):
    # Exhibit positions inherit the city axis and storey height only. No link to a particular door.
    g = Body()
    w = institute(g)
    z = F1 if guard else F3
    t = z + 4.42
    w.box(-8.2, 8.2, 9, 24, z - 0.46, z, "Oak", True)
    w.box(-8.2, 8.2, 9, 24, t, t + 0.2, "Ivory", True)
    for x in [-8.04, 8.04]:
        across(w, x, 9, 24, z, t)
    for y in [9.18, 23.86]:
        divide(w, -8, 8, y, z, t)
    divide(w, -8, 8, 13.2, z, t, [-4.48, 4.33] if guard else [-3.35])
    across(w, 1.15, 13.18, 23.86, z, t, [] if guard else [18.5])
    for x in [-5.62, -1.6, 4.41]:
        trimwindow(w.sub(x, x + 1, 23.71), 0, z + 0.85, 2.49)
    for x, y in [(-3.21, 18.55), (4.55, 18.55), (0, 11.15)]:
        w.instance("Chandelier", x, y, z + 2.93, 0.62, 0.62, 0.385)
    if guard:
        desk(w, -4.03, 20.44, z, pi)
        w.instance("RollMap", -2.78, 13.41, z + 1.21, turn=180)
        library(w, -6.64, 23.06, z)
        for k in range(3):
            table(w, 5.1, 16 + k * 2.7, z)
            for x in [4.23, 5.76]:
                chair(w, x, 16.91 + k * 2.7, z, 0)
            w.box(1.47, 2.47, 14.4 + k * 3, 16.88 + k * 3, z, z + 0.451, "Wood", True)
            w.box(
                1.48, 2.46, 14.45 + k * 3, 16.83 + k * 3, z + 0.45, z + 0.542, "Celadon"
            )
        site.put(
            "Commandant31",
            g,
            "Guard",
            "Malkov. Exhibit only. No geographic door assignment.",
        )
    else:
        for y in [16.4, 17.41]:
            chair(w, -7.16, y, z, 90)
        w.instance("Papers", -7.16, 17.41, z + 0.505, 0.74, 0.74, 0.8)
        w.instance("Lectern", 5.51, 20, z)
        w.box(5.09, 5.95, 19.711, 20.29, z, z + 1.16, None, True)
        w.instance("Papers", 5.51, 20, z + 1.164)
        site.put(
            "Committee",
            g,
            "VRC",
            "Malkov. October witness. Staged independently of December floor plan.",
        )


def rooms(site):
    furniture(site)
    g = Body()
    w = institute(g)
    for x, y in [(0, 0), (-98.3, -39.55)]:
        w.instance("Portal", x, y - 0.25, F1, 1.88, 1.18, 1.08)
        w.box(x - 1.55, x + 1.55, y - 0.21, y + 0.09, F1, F1 + 3.4, "Walnut", True)
    site.put(
        "ClosedDoors", g, "Closure", "Exterior only. Remove before mounting Interior."
    )
    landing(site)
    assembly(site)
    secretariat(site)
    annex(site, True)
    annex(site, False)
