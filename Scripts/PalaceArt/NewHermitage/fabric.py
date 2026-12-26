"""New Hermitage. Street façades, pavilion returns, party lines, and courts."""

from atelier import kit, frame, panels, along, sash, obstacle, skin
from orders import (
    kits,
    row,
    PLINTH,
    BELT,
    EAVE,
    ATTIC,
    band,
    upper,
    lower,
    niches,
    console,
    mould,
)
import courts as c
import roofs
import portico

L = -31.6229
R = 31.6229


def vents(w, a, b, n):
    for x in row(a, b, n):
        w.block(x - 0.682, x + 0.682, 0.061, 0.118, 0.313, 1.076, "Granite")
        w.panel(x - 0.567, x + 0.567, 0.37, 0.998, 0.128, "Recess")
        for u in row(x - 0.567, x + 0.567, 6):
            w.block(u - 0.013, u + 0.013, 0.118, 0.153, 0.371, 0.999, "Iron")


def wing(w, a, b, n, first, slots, windows, eagles):
    x = (a + b) / 2
    c.wall(w, a, b)
    lower(w, a, b, [(x, n, 2.875, 1.603)])
    c.course(w, a, b, [(x, n * 1.438 + 0.406)])
    upper(w, a, b, [x + (i - (n - 1) / 2) * 3.145 for i in range(n)], "single")
    console(w, a + 2.704, 11.599, first)
    console(w, b - 2.704, 11.599, first + 1)
    roofs.attic(w, a, b, slots, windows, True, eagles)
    vents(w, a, b, n + 1)


def end(w, a, b, high=False):
    w.panel(a, b, PLINTH, EAVE, 0, "Ochre")
    obstacle(w, a, b, -0.293, 0.043, -0.208, EAVE)
    band(w, a, b)
    if high:
        w.panel(a, b, EAVE, ATTIC, 0, "Ochre")
        roofs.cornice(w, a, b, ATTIC)


def south(w):
    c.wall(w, L, R)
    xs = row(L, R, 9)
    for k, i, j, start in [(xs[:3], L, -10.51, 1), (xs[-3:], 10.51, R, 4)]:
        niches(w, i, j, k, start)
        c.course(w, i, j, [(x, 1.722) for x in k])
    portico.entrance(w)
    upper(w, L, R, xs)
    roofs.rails(w, L, R)
    wing(frame(w, 0, 3.094), -54.765, L, 3, 7, 11, [1, 3, 5, 7, 9], 7)
    wing(frame(w, 0, 2.968), R, 53.67, 3, 11, 11, [1, 3, 5, 7, 9], 7)
    end(frame(w, L, 0, -90), -3.094, 0, True)
    end(frame(w, R, 0, 90), 0, 2.968, True)
    # Concealed high end walls above the connecting roofs.
    for f, a, b, n, windows in [
        (frame(w, L, 0, -90), 0, 18.36, 13, [2, 6, 10]),
        (frame(w, R, 0, 90), -23.23, 0, 13, [3, 9]),
        (frame(w, 0, -18.36, 180), -L, 54.89, 11, [2, 8]),
        (frame(w, 0, -23.23, 180), -53.63, -R, 11, [2, 8]),
    ]:
        roofs.attic(f, a, b, n, windows)
    portico.street(w)


def canal(w):
    wing(frame(w, 53.647, 0, -90), -2.968, 23.23, 5, 13, 13, [2, 6, 10], 9)
    f = frame(w, 53.453, 0, -90)
    a, b = 23.23, 113.2518
    spans = c.wall(f, a, b, True, 110)
    xs = row(a, spans[0][1], 17)
    lower(f, *spans[0], [(x, 1, 2.49, 1.713) for x in xs])
    c.course(f, *spans[0], [(x, 1.676) for x in xs])
    vents(f, *spans[0], 17)
    f.panel(*spans[1], PLINTH, BELT, 0, "Ochre")
    upper(f, a, b, xs, "high")
    # Blind return above the later gateway. Keep the two rows on common axes.
    for u in (107.5, 110.024):
        along("Pilaster", f, u, 0.013, 9.961)
    f.panel(107.972, 112.375, 10.721, 16.908, 0.012, "Carving")
    f.panel(108.136, 112.214, 10.922, 16.738, 0.025, "Ochre")
    for x in (52.899, 83.31):
        along("Spout", f, x, 0.166)
    roofs.rails(f, a, 53.23)
    roofs.rails(f, 83.279, b)
    roofs.raised(f, 53.23, 83.279, True)
    end(frame(w, 0, -23.23, 180), -53.647, -53.453)
    w.block(53.362, 56.825, -113.24, 2.994, -0.156, 0.136, "Path", True)
    w.block(56.825, 57.073, -113.24, 2.994, -0.139, 0.155, "Granite", True)
    for y in row(-113.24, 2.961, 84):
        w.block(53.455, 57.076, y - 0.011, y + 0.011, 0.113, 0.139, "Basalt")


def west(w):
    for x, a, b, k in [(-53.156, -120.1622, -85.328, 19), (-53.31, -52.92, -18.36, 24)]:
        f = frame(w, x, 0, 90)
        c.wall(f, a, b)
        xs = row(a, b, 5)
        niches(f, a, b, xs, k)
        c.course(f, a, b, [(u, 1.718) for u in xs])
        upper(f, a, b, xs)
        roofs.rails(f, a, b)
        vents(f, a, b, 6)
    f = frame(w, -55.04, 0, 90)
    a, b = -85.328, -52.92
    x = (a + b) / 2
    c.wall(f, a, b)
    lower(
        f,
        a,
        b,
        [(x - 8.73, 2, 2.601, 1.61), (x, 3, 2.74, 1.61)],
    )
    upper(f, a, x - 5.01, [x - 9.171], "single")
    upper(f, x - 5.01, x + 5.01, [x - 3.041, x, x + 3.041], "single")
    upper(f, x + 5.01, b, [x + 9.171], "single")
    for d in (-4.642, 4.642):
        along("Pilaster", f, x + d, 0.08, 9.969)
    c.course(f, a, b, [(x - 8.73, 3.027), (x, 4.611)])
    for s, k in [(-1, 15), (1, 16)]:
        console(f, x + 11.656 * s, 11.618, k)
    roofs.raised(f, a, b)
    f = frame(w, -54.855, 0, 90)
    c.wall(f, -18.36, 3.094)
    lower(f, -18.36, 3.094, [(-13.573, 1, 2.73, 1.673), (-1.419, 1, 2.73, 1.673)])
    upper(f, -18.36, 3.094, [-11.871, -3.287], "single")
    for x, k in [(-15.817, 9), (0.538, 10)]:
        console(f, x, 11.618, k)
    roofs.attic(f, -18.36, 3.094, 13, [1, 3, 5, 7, 9, 11], True, 6)
    end(frame(w, 0, -18.36, 180), 53.31, 54.855)
    end(frame(w, 0, -52.92), -55.04, -53.31)
    end(frame(w, 0, -85.328, 180), 53.156, 55.04)
    w.block(-61.232, -55.036, -118.94, 3.091, -0.097, 0.064, "Setts", True)
    w.block(-55.04, -53.10, -119.74, 3.091, -0.132, 0.112, "Path", True)
    c.galleries(w)


def junctions(w):
    # Match the surveyed party walls exactly, including their skew.
    for a, b, y in [
        ((-53.1913, -120.1622), (-33.302, -119.7794), -119.771),
        ((30.2747, -113.628), (53.4019, -113.2518), -113.251),
    ]:
        l, r = a[0], b[0]
        skin(
            w,
            [
                [(x, d, z) for x, d in (a, b, (r, y + 0.25), (l, y + 0.25))]
                for z in (-0.171, EAVE)
            ],
            "Ochre",
            caps=True,
        )
        w.b.hulls.append(
            [
                w.at(x, d, z)
                for z in (-0.171, EAVE)
                for x, d in (a, b, (r, y + 0.25), (l, y + 0.25))
            ]
        )
    # Footways around the large yard terminate on the party lines.
    w.block(-33.243, -29.97, -119.77, -85.739, -0.153, 0.111, "Path", True)
    w.block(26.97, 30.246, -113.51, -85.739, -0.151, 0.112, "Path", True)
    w.block(-29.97, 26.97, -89.044, -85.731, -0.169, 0.108, "Path", True)
    w.block(-29.97, 26.97, -118.204, -89.044, -0.172, 0.028, "Setts")
    # Two short pieces make up the thickness of the south returns.
    w.block(-54.859, -54.764, 2.96, 3.094, -0.162, ATTIC, "Ochre")
    w.block(53.588, 53.671, 2.89, 2.967, -0.078, ATTIC, "Ochre")
    for x, a, b, phi in [
        (-33.242, -119.7794, -85.75, -90),
        (30.242, -113.628, -85.75, 90),
    ]:
        w.block(x - 0.061, x + 0.061, a, a + 0.562, -0.208, EAVE, "Ochre")


def clerestory(w):
    for d, phi in [(-85.75, 180), (-52.52, 0)]:
        a, b = (-30.242, 33.242) if phi else (-33.242, 30.242)
        f = frame(w, 0, d, phi)
        xs = row(a, b, 11)
        panels(f, a, b, EAVE, 24.237, [(x, 21.111, 22.944, 1.873, "Glass") for x in xs])
        for x in xs:
            sash(f, x, 21.111, 22.944, 1.873, 2)
            mould(f, x, 21.111, 22.944, 1.873)
        for i in range(12):
            q = a + (b - a) * i / 11
            for sign in (-1, 1):
                u = q + 0.415 * sign
                if a < u < b:
                    along("Pilaster", f, u, 0.004, 19.574, 0, 0.776, 0.863, 0.532)
        roofs.cornice(f, a, b, 24.237)
    for a, b, d, phi in [
        (-55.04, -33.242, -52.92, 0),
        (33.242, 55.04, -85.328, 180),
        (30.242, 53.512, -53.23, 0),
        (-53.511, -30.242, -83.279, 180),
    ]:
        f = frame(w, 0, d, phi)
        f.panel(a, b, EAVE, 24.237, 0, "Ochre")
        for u in row(a, b, 4):
            along("Pilaster", f, u, 0.015, 19.574, 0, 1.02, 1, 0.532)
        roofs.cornice(f, a, b, 24.237)
    # Close offsets between end pavilions and transept.
    for x, a, b in [
        (-33.242, -85.75, -85.328),
        (-33.242, -52.92, -52.52),
        (30.242, -85.75, -83.279),
        (30.242, -53.23, -52.52),
    ]:
        w.block(x - 0.071, x + 0.058, a, b, EAVE, 24.237, "Ochre")


def build():
    kits()
    w = kit("Shell")
    south(w)
    canal(w)
    west(w)
    junctions(w)
    c.yards(w)
    clerestory(w)
    roofs.build(w)
