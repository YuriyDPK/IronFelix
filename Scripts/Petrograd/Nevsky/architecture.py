"""Generate one address per mesh. Dimensions not measured in 1917 are blockout estimates."""

from math import ceil, dist, cos, sin, pi
from itertools import accumulate
from modules import Wall, Batch, STONE, GLASS, SLATE

# Mouth of an accessible passage on the courtyard loop, paired with the street opening.
PASSAGES = {"03": (4, 6), "05": (4, 7)}


def elevation(w, cfg, count, principal, portal=False):
    style = cfg["type"]
    runs = [0.12] + list(accumulate(cfg["storeys"], initial=0.12))[1:]
    total = runs[-1]
    pitch = w.length / count
    bank = style == "wawelberg"
    return_face = bank and not principal and count == 5
    gate = cfg["gate"] if principal else (3 if return_face else (count + 1) // 2)
    mouth = None
    for level, (z, top) in enumerate(zip(runs, runs[1:])):
        arcades = bank and level == 1 and principal
        bays = count * 2 if arcades else count
        span = w.length / bays
        if level > 0:
            w.block(0, w.length, -0.04, 0.21 if level in (1, 2) else 0.115, z - 0.09, z + 0.08)
        for j in range(bays):
            x = (j + 0.5) * span
            a, c = j * span, (j + 1) * span
            entry = level == 0 and j + 1 == gate
            shop = not level and style not in ("staff", "chaplin")
            arched = (
                bank
                or entry
                and style not in ("junker", "staff", "treiberg", "perkin")
                or (
                    style == "treiberg"
                    and level == 2
                    or style == "insurance"
                    and level == 0
                    or style == "tedeschi"
                    and level == 4
                    and (j in (0, bays - 1) or not principal)
                )
            )
            width = min(span * 0.69, cfg["width"])
            if shop:
                width = span * 0.81
            if entry:
                width = min(span * 0.88, 3.8)
            if bank:
                width = span * (0.87 if level < 2 else 0.54)
            if return_face and level == 1 and j == 2:
                width = span * 0.94
            if style == "junker":
                width = span * 0.76
            if style == "kotomin":
                if level == 0:
                    width = span * 0.75
                if level == 1:
                    width = span * 0.60
                if level == 3:
                    width = 1.18
            if return_face and level == 0 and j != 2:
                width = span * 0.60
            if level == 0 and entry and portal:
                width = min(3.0, span * 0.92)
            if style == "insurance" and principal and level == 0 and j != gate - 1:
                width = span * 0.79
            if style=="mertens" and not level:
                width=span*.87
                arched=True
            if style in ("rental","silver","hotel","passage") and (not level or style=="silver" and level==2):
                arched=True
                width=span*.76
            if style=="palace" and level==1:
                width=span*.60
                arched=True
            if style=="singer":
                width=span*(.77 if level<4 else .61)
                arched=level in (3,5) or entry
            height = top - z
            bottom = z + (0.02 if entry else (0.35 if shop else 0.84))
            upper = top - (0.56 if level < len(runs) - 2 else 0.89)
            if style == "kotomin" and level == 3:
                bottom = z + 0.43
                upper = top - 0.82
            if bank and level < 2:
                bottom = z + (0.40 if level == 1 else 0.055)
                upper = top - 0.30
            arch = min(width * 0.5, (upper - bottom) * 0.51) if arched else 0
            left, right = x - width * 0.5, x + width * 0.5
            w.panel(a, left, z, top)
            w.panel(right, c, z, top)
            w.panel(left, right, z, bottom)
            through = entry and portal
            w.opening(
                x,
                width,
                bottom,
                upper,
                top,
                arch,
                shop or entry,
                through,
                divs=3 if style == "junker" or width > 3.1 else 2,
            )
            if through:
                mouth = (left, right, upper - arch)
            if not level:
                for l, r in [(a, left), (right, c)] if through else [(a, c)]:
                    w.block(l, r, -0.12, 0.13, -0.25, 0.25, SLATE)
            if return_face and j == 2 and level == 0:
                # The bank entrance has deeply banded jambs and a rectangular lintel.
                for side in (-1, 1):
                    edge = x + side * (width * 0.5 - 0.045)
                    w.column(edge, z, upper - arch, 0.4, 0.42, True)
                    for k in range(7):
                        height = z + 0.1 + k * (upper - arch - z) / 7
                        w.block(edge - 0.57, edge + 0.57, 0.16, 0.9, height, height + 0.18)
                w.block(left - 0.72, right + 0.72, 0, 0.98, upper - arch - 0.09, upper - arch + 0.29)
            if style=="mertens" and level==0:
                for q in (4.1,8.3,11.0):
                    w.block(left,right,-.32,.08,q,q+.3,SLATE)
                for q in range(1,6):
                    m=left+width*q/6
                    w.block(m-.04,m+.04,-.30,-.10,.5,10.95,SLATE)
                w.column(a,.2,upper-arch,.63,.14,True)
            if style=="singer" and level==1:
                w.column(a,z,total-1,.28,.18,True)
                w.block(left,right,0,.24,z-.55,z-.12,SLATE)
            if style=="palace" and level==1:
                if j%2:w.pediment(x,upper+.10,width+.46,.43)
                w.block(left-.24,right+.24,-.05,.34,bottom-.42,bottom-.21)
            if bank:
                if level == 4 or level == 3 and j % 2 == 0:
                    w.column(x, bottom, upper - arch, 0.085, 0.02)
                if level == 0 or (return_face and level == 1):
                    # Separate wedge stones following the arch spring line.
                    for k in range(13):

                        def wedge(a, r):
                            return (x - width * 0.5 * cos(a) * r, 0.175, upper - arch + arch * sin(a) * r)

                        t0, t1 = (k + 0.05) * pi / 13, (k + 0.95) * pi / 13
                        w.plane(
                            [wedge(t0, 1.01), wedge(t0, 1.15), wedge(t1, 1.15), wedge(t1, 1.01)], STONE
                        )
                if return_face and level in (1, 2) and j in (1, 3):
                    w.column(x + (0.28 if j == 1 else -0.28) * span, z + 0.28, top - 0.24, 0.19, 0.32)
                if return_face and level in (1, 2, 3) and j in (0, 4):
                    # Blind niches on the short front.
                    w.panel(left + 0.02, right - 0.02, bottom, upper - arch, -0.185, STONE)
                if arcades or not level:
                    if j:
                        w.column(a, z + 0.1, upper - arch, 0.145 if arcades else 0.305, 0.23)
                    if not level:
                        for k in range(1, 9):
                            h = z + k * 0.52
                            w.block(a, left, -0.02, 0.16, h, h + 0.055)
                            w.block(right, c, -0.02, 0.16, h, h + 0.055)

                if level == 2 and j + 1 == gate:
                    w.balcony(x, bottom, min(span * 1.35, 5))
                if return_face and j == 2 and level == 1:
                    w.balcony(x, bottom, span * 0.91)
            if style in ("chaplin", "insurance", "staff", "tedeschi", "chicherin") and level < 2:
                for k in range(1, 8):
                    h = z + k * height / 8
                    w.block(a, left, 0, 0.052, h, h + 0.032)
                    w.block(right, c, 0, 0.052, h, h + 0.032)
            if style == "kotomin" and level == 2:
                if j % 2 == 0:
                    w.pediment(x, upper + 0.18, width + 0.52, 0.51, 0.42)
                else:
                    w.block(left - 0.24, right + 0.24, 0, 0.42, upper + 0.1, upper + 0.31)
                for edge in (left, right):
                    w.block(edge - 0.14, edge + 0.14, 0, 0.19, bottom - 0.13, upper + 0.1)
            if level == 2 and style in (
                "chaplin",
                "insurance",
                "tal",
                "perkin",
                "tedeschi",
                "double",
                "bay",
            ):
                if (j % 3 == 1 or style == "insurance") and pitch > 1.9:
                    w.pediment(x, upper + 0.13, width + 0.32, 0.42, 0.24)
                else:
                    w.block(left - 0.19, right + 0.19, 0, 0.28, upper + 0.10, upper + 0.25)
            if level == 2 and principal and j + 1 in cfg.get("balconies", []):
                w.balcony(x, bottom, min(pitch * 0.95, 3.35))
            if style == "kotomin" and level == 1 and (j < 4 or j >= bays - 4):
                w.block(left - 0.22, right + 0.22, 0.01, 0.16, bottom - 0.4, bottom - 0.18)
            if style == "kotomin" and level == 1:
                w.block(left - 0.07, right + 0.07, 0.01, 0.095, top - 0.38, top - 0.25)
            if level == 0 and entry and not through and style in ("staff", "bank", "junker"):
                w.stairs(x, width + 0.3, 2, 0.07, 0.29)
    if mouth:
        l, r, z = mouth
        for a, b in [(0, l), (r, w.length)]:
            w.block(a, b, -0.36, 0, -0.3, total, collision=True, visible=False)
        w.block(l, r, -0.36, 0, z, total, collision=True, visible=False)
    else:
        w.block(0, w.length, -0.32, 0, -0.3, total, collision=True, visible=False)
    w.cornice(total)
    if principal:
        for i in cfg.get("piers", []):
            w.column(
                i * pitch,
                runs[1] if style == "junker" else runs[2],
                total - 0.5,
                0.38 if style in ("junker", "bank", "chicherin") else 0.23,
                0.26,
                style in ("treiberg", "tedeschi"),
            )
        if style == "bay":
            x = pitch * 1.4
            w.block(x - 1.6, x + 1.6, 0, 1.05, runs[1], runs[3])
            for z, t in zip(runs[1:3], runs[2:4]):
                w.panel(x - 1.2, x + 1.2, z + 0.8, t - 0.65, 1.06, GLASS)
                w.block(x - 0.06, x + 0.06, 1, 1.14, z + 0.8, t - 0.65)
            w.block(x - 1.82, x + 1.82, 0, 1.32, runs[3], runs[3] + 0.25)
        if style == "double":
            w.block(w.length / 2 - 0.17, w.length / 2 + 0.17, -0.03, 0.22, 0, total)
        if style in ("insurance", "tedeschi", "junker"):
            w.block(w.length * 0.39, w.length * 0.61, -0.3, 0.22, total, total + 1.08)
            w.block(w.length * 0.38, w.length * 0.62, -0.3, 0.35, total + 1.08, total + 1.26)
        if style == "perkin":
            for j in range(24):
                x = (j + 0.5) * w.length / 24
                w.block(x - 0.13, x + 0.13, 0, 0.21, total - 0.65, total - 0.30)
        if style == "bank":
            for j in range(5):
                x = w.length * (j + 1) / 6
                w.block(x - 0.98, x + 0.98, -1.45, 0.14, total, total + 1.95)
                w.panel(x - 0.71, x + 0.71, total + 0.20, total + 1.63, 0.15, GLASS)
                w.pediment(x, total + 1.83, 2.1, 0.5)
    if style == "chaplin" and count > 5:
        w.pediment(w.length / 2, total, w.length * 0.44, 3.35, 0.61)
    if style == "kotomin":
        for z, d, t in [
            (runs[2] - 0.5, 0.2, 0.17),
            (runs[2] - 0.26, 0.43, 0.22),
            (total - 0.82, 0.28, 0.10),
        ]:
            w.block(0, w.length, -0.1, d, z, z + t)
    if style == "chicherin" and count in (1, 2, 3):
        for j in range(count + 1):
            w.column(j * pitch, runs[1], total - 0.45, 0.43, 0.48)
        w.balcony(w.length * 0.5, runs[1], w.length, 1.3)
    if style == "bank" and count == 1:
        w.column(0, runs[2], total - 0.57, 0.33, 0.32)
        w.balcony(w.length * 0.5, runs[2], w.length, 1.08)
    if bank:
        for j in range(ceil(w.length / 0.8)):
            w.block(j * 0.8, j * 0.8 + 0.1, -0.04, 0.12, total, total + 0.8)
        w.block(0, w.length, -0.06, 0.14, total + 0.78, total + 0.91)
    return mouth


def plain(w, h, court=False):
    w.panel(0, w.length, -0.28, h)
    w.block(0, w.length, -0.32, 0, -0.3, h, collision=True, visible=False)
    if w.length > 2.6 and court:
        w.cornice(h)
        n = max(1, int(w.length / 3.2))
        for i in range(n):
            x = (i + 0.5) * w.length / n
            for j in range(int(h / 4)):
                w.panel(x - 0.69, x + 0.69, 1 + j * 4, 3.16 + j * 4, 0.03, GLASS)
                w.block(x - 0.78, x + 0.78, 0, 0.13, 0.9 + j * 4, 1 + j * 4)


def tunnel(front, mouth, back, h):
    left, right, ceiling = mouth
    pts = [front.at(i, 0, 0)[:2] for i in (left, right)]
    cuts = sorted((x - back.x) * back.c + (y - back.y) * back.s for x, y in pts)
    assert 0 < cuts[0] < cuts[1] < back.length
    for a, b in [(0, cuts[0]), (cuts[1], back.length)]:
        back.panel(a, b, 0, h)
        back.block(a, b, -0.32, 0, 0, h, collision=True, visible=False)
    back.panel(*cuts, ceiling, h)
    sides = []
    for i, d in enumerate(reversed(cuts)):
        q = back.at(d, 0, 0)[:2]
        sides.append(q)
        side = Wall(front.b, pts[i], q)
        side.block(0, side.length, -0.15 if not i else 0, 0 if not i else 0.15, 0, ceiling, STONE, True)
    front.b.face([(x, y, ceiling) for x, y in [*pts, *sides[::-1]]], STONE)


def structure(key, cfg, loops, roof):
    if key == "04":
        # Align the two shared party walls to 06. Survey lines diverge by 11 cm.
        loops = [[v for i, v in enumerate(loops[0]) if i not in (8, 22, 23, 24)], *loops[1:]]
    if key == "15":
        # Explicit placeholder void. The remodelled hotel courtyard is not a period source.
        loops = [loops[0]] + [[(341, 61), (375, 61), (372, 104), (333, 97)]]
    passage=cfg.get("passage",PASSAGES.get(key))
    batch = Batch()
    h = sum(cfg["storeys"]) + 0.12
    spans = [cfg["front"] + [cfg["axes"]]] + cfg.get("side", [])
    outline = loops[0]
    if key == "01":
        # The map has a sharp point here. K01 shows a rounded colonnade.
        corner = outline[1]

        def offset(other):
            return tuple(c + (q - c) * 7.5 / dist(corner, other) for c, q in zip(corner, other))

        a, b = offset(outline[0]), offset(outline[2])
        arc = [
            tuple((1 - t) ** 2 * u + 2 * (1 - t) * t * v + t * t * w for u, v, w in zip(a, corner, b))
            for t in (0, 0.25, 0.5, 0.75, 1)
        ]
        outline = outline[:1] + arc + outline[2:]
        loops = [outline, *loops[1:]]
        spans = [(0, 1, 9), (5, 6, 8)] + [(j, j + 1, 1) for j in range(1, 5)]
    covered = set()
    for j, (i, k, n) in enumerate(spans):
        span = Wall(batch, outline[i], outline[k])
        aperture = elevation(span, cfg, n, j == 0, bool(passage) and j == 0)
        if aperture:
            front, mouth = span, aperture
        for ix in range(i, k if i < k else k + len(outline)):
            assert ix % len(outline) not in covered
            covered.add(ix % len(outline))
    roof_rings = []
    for l, ring in enumerate(loops):
        reduced = []
        for i, p in enumerate(ring):
            if l == 0 and i in covered:
                if any(i == s[0] for s in spans):
                    reduced.append(p)
                continue
            if l == 1 and passage:
                a, b = passage
                if a <= i < b:
                    if i == a:
                        tunnel(front, mouth, Wall(batch, p, ring[b]), h)
                        reduced.append(p)
                    continue
            reduced.append(p)
            other = ring[(i + 1) % len(ring)]
            if dist(p, other) > 0.003:
                plain(Wall(batch, p, other), h, l > 0 or dist(p, other) > 6)
        roof_rings.append(reduced)
    roof(batch, roof_rings, h, cfg["roof"], key == "01")
    return batch
