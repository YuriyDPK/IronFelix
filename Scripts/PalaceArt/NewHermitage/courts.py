"""Courtyards, vaulted drives and gallery links. All dimensions in metres."""

from math import sin, cos, pi
from atelier import (
    skin,
    frame,
    slab,
    archivolt,
    prof,
    panels,
    along,
    tube,
    sash,
    obstacle,
)
from orders import row, upper, mould, band, lip, PLINTH, BELT, EAVE
from portico import doorway

R = 2.066
SPRING = 2.895
PAD = 2.71


def fan(w, r, z, d, brass=False):
    m = "Brass" if brass else "Frame"
    for j in range(13):
        a = j * pi / 12
        tube(w, [(k * cos(a), d, z + k * sin(a)) for k in (0.299, r)], 0.027, m)
    for k in (0.301, r * 0.544, r):
        archivolt(w, k - 0.041, k + 0.041, z, d - 0.064, d + 0.044, m, 24)
    w.block(-r, r, d - 0.05, d + 0.034, z - 0.05, z + 0.042, m)


def gate(w, drive=0):
    # Complete intrados at one end only. Keeper stones, haunches and partly open leaves.
    for s in (-1, 1):
        a, b = sorted((R * s, PAD * s))
        w.block(a, b, -0.31, 0, -0.268, SPRING, "Lime", True)
        w.block(a, b, -0.337, 0.211, -0.19, PLINTH, "Rapakivi")
        w.block(
            a - 0.036, b + 0.039, -0.314, 0.243, SPRING - 0.17, SPRING + 0.031, "Lime"
        )
        w.block(a, b, -0.314, 0.011, SPRING, BELT, "Ochre", True)
        if drive:
            q = R * s
            w.block(q - 0.073, q + 0.073, -drive, -0.085, -0.165, SPRING, "Lime", True)
            w.block(q - 0.119, q + 0.119, -drive, -0.15, -0.186, 1.027, "Rapakivi")
            w.block(q - 0.162, q + 0.162, -2.241, -0.454, 0.03, 3.535, "Door", True)
            for d in (-2.151, -1.376, -0.522):
                w.block(
                    q - 0.204, q + 0.204, d - 0.042, d + 0.041, 0.055, 3.552, "Iron"
                )
            for z in (0.264, 1.35, 3.29):
                w.block(q - 0.211, q + 0.211, -2.256, -0.455, z, z + 0.066, "Iron")
    for j in range(24):
        l, r = pi * j / 24, pi * (j + 1) / 24
        x1, x2 = R * cos(l), R * cos(r)
        z1, z2 = SPRING + R * sin(l), SPRING + R * sin(r)
        w.plane([(x1, 0, z1), (x2, 0, z2), (x2, 0, BELT), (x1, 0, BELT)], "Ochre")
        if drive:
            w.plane(
                [(x1, 0, z1), (x1, -drive, z1), (x2, -drive, z2), (x2, 0, z2)], "Lime"
            )
    archivolt(w, R - 0.025, R + 0.134, SPRING, -0.113, 0.124, "Lime")
    archivolt(w, R + 0.114, R + 0.431, SPRING, -0.084, 0.185, "Lime", 19, 0.003)
    slab(
        w,
        [(-0.108, 4.914), (0.108, 4.914), (0.213, 5.575), (-0.213, 5.575)],
        -0.13,
        0.31,
        "Lime",
    )
    # Copper transom grille fitted to the circular head. Clear height 3.59 m.
    w.block(-1.955, 1.955, -0.317, -0.206, 3.59, 3.687, "Copper")
    for j in range(-9, 10):
        x = j * 0.195
        cap = SPRING + (R**2 - x**2) ** 0.5
        w.block(x - 0.018, x + 0.018, -0.302, -0.223, 3.661, cap, "Copper")
    for radius in (1.135, 1.587, 1.899):
        tube(
            w,
            [
                (
                    radius * cos(j * pi / 36),
                    -0.217,
                    3.67 + 0.645 * radius * sin(j * pi / 36),
                )
                for j in range(37)
            ],
            0.023,
            "Copper",
        )
    if drive:
        obstacle(w, -R, R, -0.318, -0.208, 3.59, 4.945)
        obstacle(w, -R, R, -drive + 0.208, -drive + 0.318, 3.59, 4.945)
        obstacle(w, -R, R, -drive, 0, 4.205, EAVE)
        for i in range(1, round(drive / 4)):
            d = -i * drive / round(drive / 4)
            archivolt(
                w, R - 0.109, R + 0.032, SPRING, d - 0.151, d + 0.151, "Carving", 20
            )
        w.block(-R, R, -drive, 0, -0.125, 0.024, "Setts")
    band(w, -PAD, PAD, False, False, False)


def half_light(w, x, z, h):
    f = frame(w, x, 0)
    # A fanlight in its own deep arched frame.
    for s in (-1, 1):
        f.block(
            *sorted((s * h, s * (h + 0.189))), -0.292, 0.167, z - 0.14, z + 0.1, "Lime"
        )
    for j in range(24):
        l, r = pi * j / 24, pi * (j + 1) / 24
        x1, x2 = h * cos(l), h * cos(r)
        z1, z2 = z + h * sin(l), z + h * sin(r)
        f.plane(
            [(x1, 0, z1), (x2, 0, z2), (x2, 0, z + h + 0.023), (x1, 0, z + h + 0.023)],
            "Ochre",
        )
    archivolt(f, h - 0.033, h + 0.184, z, -0.276, 0.098, "Lime")
    fan(f, h, z, -0.128)


def course(w, a, b, holes=()):
    for j in range(11):
        z = 2.122 + 0.617 * j
        left = a
        for x, h in holes:
            w.panel(left, x - h, z, z + 0.014, 0.002, "Recess")
            left = x + h
        w.panel(left, b, z, z + 0.014, 0.002, "Recess")


def wall(w, a, b, rich=True, gate_x=None, drive=0, base=True):
    segments = [(a, b)] if gate_x is None else [(a, gate_x - PAD), (gate_x + PAD, b)]
    for l, r in segments:
        band(w, l, r, False, basement=base)
        if not rich:
            for z in (9.284, 9.631):
                w.block(l, r, 0.111, 0.154, z, z + 0.034, "Terra")
            for x in row(l, r, round((r - l) / 1.307)):
                along("Scroll", w, x, 0.127, 9.307, 0, 0.877, 0.691, 0.751)
        obstacle(w, l, r, -0.594, 0.065, -0.261, EAVE)
    if gate_x is not None:
        gate(frame(w, gate_x, 0), drive)
    # uninterrupted frieze over drives
    band(w, a, b, True, rich, False, crown_only=True)
    for x in (a + 0.417, b - 0.417):
        along("Spout", w, x, 0.182)
    return segments


def inside(w, a, b, n, m, kind="plain", gate_x=None, drive=0, style="simple", doors=()):
    segments = wall(w, a, b, False, gate_x, drive, False)
    at = 0
    for l, r in segments:
        if r - l < 2.77:
            band(w, l, r, foot_only=True)
            w.panel(l, r, PLINTH, BELT, 0, "Ochre")
            continue
        xs = row(l, r, n)
        holes = []
        for x in xs:
            if at in doors:
                holes.append((x, 0.128, 4.011, 1.804, "Door"))
                doorway(w, x, 0.128, 4.011, 1.804)
                w.block(
                    x - 1.228, x + 1.228, -0.15, 0.608, -0.041, 0.131, "Granite", True
                )
            elif style == "lunette":
                h = 2.361
                holes.append((x, 4.083, 4.106 + h, 2 * h, "Glass"))
                half_light(w, x, 4.083, h)
                w.block(
                    x - h - 0.181, x + h + 0.181, -0.25, 0.211, 3.859, 4.073, "Lime"
                )
            else:
                h = 1.677 if style == "pair" else 0.819
                holes.append(
                    (
                        x,
                        2.822,
                        5.725 + (h + 0.023 if style == "fan" else 0),
                        2 * h,
                        "Glass",
                    )
                )
                if style == "pair":
                    for s in (-1, 1):
                        sash(w, x + s * 0.84, 2.822, 5.725, h, 3)
                else:
                    sash(w, x, 2.822, 5.725, h * 2, 3)
                mould(w, x, 2.822, 5.725, 2 * h)
                if style == "fan":
                    half_light(w, x, 5.725, h)
                else:
                    lip(w, x, h + 0.328, 5.932, False)
            at += 1
        foot = l
        for u, base, top, wid, finish in holes:
            if finish == "Door":
                band(w, foot, u - wid / 2, foot_only=True)
                foot = u + wid / 2
        band(w, foot, r, foot_only=True)
        panels(w, l, r, 0, BELT, holes)
        course(w, l, r, [(x, wid / 2 + 0.24) for x, z, t, wid, finish in holes])
    upper(w, a, b, row(a, b, m), kind, kind != "plain")


def yards(w):
    # Electric and Dog yards. Interior faces are independent of street-facing rhythms.
    for a, b, y, z, electric in [
        (-31.67, -10.54, -52.77, -16.10, True),
        (10.40, 31.58, -52.52, -16.29, False),
    ]:
        w.block(a, b, y, z, -0.142, 0.022, "Setts")
        inside(
            frame(w, 0, z, 180),
            -b,
            -a,
            3,
            3,
            "blind",
            style="pair" if electric else "fan",
        )
        inside(
            frame(w, 0, y),
            a,
            b,
            2 if electric else 3,
            3,
            "court",
            -28 if electric else None,
            doors=(1,),
        )
        if electric:
            inside(frame(w, a, 0, -90), -z, -y, 4, 5, "court", style="lunette")
            inside(frame(w, b, 0, 90), y, z, 5, 9, "plain", -49, 20.94, doors=(1,))
        else:
            inside(frame(w, a, 0, -90), -z, -y, 5, 9, "plain", 49, doors=(3,))
            inside(frame(w, b, 0, 90), y, z, 7, 7, "plain", doors=(3,))
        for x in (a, b):
            for d in (y, z):
                w.block(
                    *sorted((x, x + (0.614 if x == a else -0.614))),
                    *sorted((d, d + (0.614 if d == y else -0.614))),
                    1.84,
                    18.181,
                    "Lime",
                )
    inside(
        frame(w, 0, -85.75, 180),
        -30.242,
        33.242,
        8,
        9,
        "court",
        28,
        32.98,
        doors=(1, 6),
    )
    inside(frame(w, -33.242, 0, -90), 85.75, 119.779, 9, 5, "court", doors=(2, 7))
    inside(
        frame(w, 30.242, 0, 90),
        -113.628,
        -85.75,
        6,
        5,
        "court",
        -110,
        23.211,
        doors=(2,),
    )


def galleries(w):
    # Shuvalov passage. No attachments or modifications on the Small Hermitage actor.
    for x, r, a, b, z, t in [
        (-64.313, -54.78, -9.944, -5.151, 9.045, 17.872),
        (-63.518, -55.04, -61.29, -54.039, 4.291, 11.563),
    ]:
        xe = -64.3886 if z > 8 else -63.6323
        # Taper the joining sill to the face of PSmall, including the 8–12 cm skew.
        skin(
            w,
            [
                [
                    (x, d, h)
                    for x, d in ((x, a), (x + 0.062, a), (x + 0.062, b), (xe, b))
                ]
                for h in (z, t)
            ],
            "Lime",
            caps=True,
        )
        c = (x + r) / 2
        w.block(x, r, a, b, z, z + 0.261, "Lime", True)
        w.block(x, r, a, b, t - 0.209, t, "Slate", True)
        w.block(x, x + 0.22, a, b, z, t, "Ochre", True)
        w.block(r - 0.18, r, a, b, z, t, "Ochre", True)
        for d, phi in ((b, 0), (a, 180)):
            f = frame(w, c, d, phi)
            h = (r - x) / 2
            obstacle(f, -h, h, -0.324, 0, z, t)
            holes = []
            if z > 8:
                for u in row(-h + 0.367, h - 0.367, 3):
                    holes.append((u, z + 1.211, t - 0.981, 1.879, "Glass"))
                    sash(f, u, z + 1.211, t - 0.981, 1.879, 5)
                    mould(f, u, z + 1.211, t - 0.981, 1.879)
                for u in row(-h - 0.914, h + 0.914, 4):
                    along("Pilaster", f, u, 0.05, z + 0.352, 0, 0.752, 1, 0.965)
            else:
                holes.append((0, 5.173, 8.376, 6.36, "Glass"))
                half_light(f, 0, 5.173, 3.18)
                for i in range(-4, 5):
                    u = i * 0.622
                    f.block(
                        u - 0.034,
                        u + 0.034,
                        -0.191,
                        -0.087,
                        5.181,
                        5.173 + (3.17**2 - u**2) ** 0.5,
                        "Frame",
                    )
                for s in (-1, 1):
                    l, q = sorted((h * s, 3.351 * s))
                    f.block(l, q, -0.51, 0, -0.213, z, "Ochre", True)
                    f.block(l, q, -0.632, 0.063, -0.174, 0.421, "Granite")
                for i in range(24):
                    x1, x2 = [3.351 * cos(pi * j / 24) for j in (i, i + 1)]
                    z1, z2 = [2.474 + 1.817 * sin(pi * j / 24) for j in (i, i + 1)]
                    f.plane(
                        [
                            (x1, 0, z1),
                            (x2, 0, z2),
                            (x2, 0, z + 0.045),
                            (x1, 0, z + 0.045),
                        ],
                        "Lime",
                    )
                    if not phi:
                        f.plane(
                            [
                                (x1, 0, z1),
                                (x1, a - b, z1),
                                (x2, a - b, z2),
                                (x2, 0, z2),
                            ],
                            "Lime",
                        )
            panels(f, -h, h, z, t, holes)
            for u in (z + 0.206, t - 0.473):
                prof(
                    f,
                    -h,
                    h,
                    0,
                    [
                        (-0.12, u),
                        (0.136, u),
                        (0.185, u + 0.126),
                        (0.283, u + 0.209),
                        (0.291, u + 0.332),
                        (-0.12, u + 0.332),
                    ],
                )
