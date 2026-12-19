"""Generate only the Saint Isaac group. Keep accepted terrain and buildings intact."""

from math import cos, sin, pi
from modules import Wall, Batch, PLASTER, STONE, SLATE, ROAD, RIVER
from plan_geometry import inside, edges
from isaac_data import survey, load
from isaac_landmarks import cathedral, nicholas, order
from palace_forms import solid, rod
from east_landmarks import axis
from instances import repeat_mesh


def along(w, x, d=0):
    return w.at(x, d, 0)[:2]


def terrain(d, slab):
    ground, river = Batch(), Batch()
    a, b = d["west"], d["east"]
    # Reuse the EXACT edges of PQuay, Shore and EWest. The east side starts below the existing sheet.
    west = [(-5, a[0][1])] + a + [(-410, 777), (-600, 582), (-600, 430), (-12, 430)]
    east = [(470, b[0][1]), (470, 387.6), (460, 732), (118, 874), (-157, 854)] + b[::-1]
    slab(ground, [west], -0.48, 0, ROAD, True)
    slab(ground, [east], -0.48, 0, ROAD, True)
    slab(river, [a + b[::-1]], -3.85, -3.7, RIVER, False)
    for bank, gaps in ((a, (11, 30)), (b, (16, 33))):
        for i, (p, q) in enumerate(zip(bank, bank[1:])):
            if i in gaps:
                continue
            w = Wall(ground, p, q)
            L = w.length
            w.block(-0.018, L + 0.018, -0.14, 0.14, -4, 0.17, PLASTER, True)
            w.block(-0.03, L + 0.03, -0.21, 0.21, 0.17, 0.99, PLASTER, True)
            w.block(-0.04, L + 0.04, -0.26, 0.26, 0.99, 1.12)
            w.block(0, L, -0.18, 0.18, -1.25, -1.12, SLATE)
    return ground, river


def bridge(d, slab, blue):
    batch = Batch()
    a, b = d["west"], d["east"]
    i, j = (30, 33) if blue else (11, 16)
    # Share deck endpoints with BOTH embankments. Extend under the approach by 12 cm.
    ends = [Wall(batch, a[i + k], b[j + k]) for k in (0, 1)]
    ring = [along(w, x) for w in ends for x in (-0.12, w.length + 0.12)]
    slab(batch, [[ring[0], ring[1], ring[3], ring[2]]], -0.61, 0.024, PLASTER if blue else ROAD, True)
    for w in ends:
        w.block(0, w.length, -0.13, 0.13, 0.01, 1.11, STONE, True, False)
        w.block(0, w.length, -0.11, 0.11, 0.015, 0.19, SLATE)
        w.block(0, w.length, -0.08, 0.08, 1.04, 1.14, SLATE)
        n = round(w.length / 0.32)
        for k in range(n + 1):
            t = k / n * w.length
            w.ring(t, 0, 0.14, 1.06, 0.04, 0.034, SLATE, 8)
        for k in range(32):
            l, r = k / 32, (k + 1) / 32
            w.block(l * w.length, r * w.length, -0.31, 0.31, -0.62 - 2.94 * (l + r - 1) ** 2, 0.01, SLATE)
        for t in (0, w.length):
            w.block(t - 0.39, t + 0.39, -0.4, 0.4, -3.9, 1.33, STONE, True)
            w.ring(t, 0, 1.3, 1.62, 0.45, 0.28, SLATE)
    return batch


def front(w, c, rich, entry, mode):
    L = w.length
    levels = c["levels"]
    h = sum(levels)
    # Party walls need a solid infill, not rows of hidden windows.
    if not rich or L < 2.8:
        w.block(0, L, -0.25, 0, -0.15, h, PLASTER, L > 0.18)
        return
    w.block(0, L, -0.39, 0.015, -0.15, h, STONE, True, False)
    w.block(0, L, -0.32, 0.1, -0.16, 0.5, SLATE)
    style = c["style"]
    n = max(1, round(L / c["spacing"]))
    if mode == "central":
        n = 5
    elif mode == "pavilion":
        n = 3
    elif style == "manege":
        n = max(1, round(L / 7.6))
    step = L / n
    z = 0.48
    for level, height in enumerate(levels):
        top = height if level == 0 else z + height
        for i in range(n):
            x = (i + 0.5) * step
            door = level == 0 and (entry and i == n // 2 or mode == "central" and abs(i - 2) <= 1)
            arc = style in ("arched", "hotel", "police", "palace") and level == 0 or style == "manege"
            width = min(step * (0.74 if door else 0.54), 3.1 if door else 2.25)
            bot = 0.04 if door else z + (0.65 if level == 0 else 0.84)
            head = top - (0.48 if level == 0 else 0.72)
            if style == "manege":
                bot, head = 4.2, 10.7
            w.panel(i * step, x - width / 2, z, top)
            w.panel(x + width / 2, (i + 1) * step, z, top)
            w.panel(x - width / 2, x + width / 2, z, bot)
            w.opening(
                x,
                width,
                bot,
                head,
                top,
                arch=width * 0.32 if arc or door else 0,
                door=door,
                trim=False,
                divs=1,
            )
            if level == 1 and style in ("gables", "palace", "hotel", "police"):
                if style == "gables" or style == "palace" and not mode:
                    w.pediment(x, head + 0.1, width * 1.24, 0.47, 0.21)
                else:
                    w.block(x - width * 0.65, x + width * 0.65, 0.01, 0.27, head, head + 0.2)
                if style in ("hotel", "police") and n >= 5 and i == n // 2:
                    w.balcony(x, bot - 0.6, step * 1.34, 0.76)
        if level == 0 or level == len(levels) - 2:
            w.block(0, L, -0.07, 0.2, top - 0.12, top + 0.08)
        z = top
    w.cornice(h)
    if style in ("order", "lions", "angle") or mode:
        for i in range(n + 1):
            w.column(i * step, levels[0] + 0.12, h - 0.45, min(0.45, step * 0.095), 0.28, not mode)
    if mode:
        w.block(0, L, -0.6, 0.4, h, h + 2.35)
        w.block(-0.18, L + 0.18, -0.74, 0.65, h + 2.3, h + 2.55)
        for i in range(n + 1):
            w.block(i * step - 0.21, i * step + 0.21, 0.35, 0.55, h, h + 2.46, PLASTER)
    if mode == "central":
        w.block(-0.4, L + 0.4, -0.01, 2.38, levels[0] - 0.27, levels[0] + 0.05)
        w.block(0, L, 2.13, 2.34, levels[0], levels[0] + 0.95, SLATE)
        for i in range(n + 1):
            order(w, i * step, 1.87, 0.2, levels[0] - 0.4, 0.46)
        w.stairs(L / 2, L + 0.6, 3, 0.145, 1.03)


def building(key, c, rings, footprints, roof):
    batch = Batch()
    h = sum(c["levels"])
    style = c["style"]
    for hidx, ring in enumerate(rings):
        i = 0
        while i < len(ring):
            j = i + 1
            if key == "I02" and not hidx:
                j = {20: 24, 25: 30, 30: 34, 34: 39}.get(i, j)
            w = Wall(batch, ring[i], ring[j % len(ring)])
            rich = not hidx and w.length >= 2.8
            if rich:
                p = along(w, w.length * 0.5, 1.2)
                rich = not any(
                    lo < p[0] < hi and bot < p[1] < top and inside(p, r)
                    for lo, hi, bot, top, r in footprints
                    if r is not ring
                )
            mode = ""
            if key == "I02" and not hidx:
                mode = {20: "pavilion", 30: "central", 41: "pavilion"}.get(i, "")
            front(w, c, rich, w.length > 16 and not mode, mode)
            if not hidx and (key == "I10" and i == 12 or key == "I11" and i == 7):
                n = 14 if key == "I10" else 8
                for m in range(n):
                    order(
                        w,
                        (m + 0.5) * w.length / n,
                        1.6,
                        0.6 if key == "I11" else 1.8,
                        h - (1.4 if key == "I11" else 2.6),
                        0.74,
                    )
                w.block(0, w.length, 0, 2.9, h - 0.9, h + 0.5)
                if key == "I11":
                    w.stairs(w.length / 2, w.length, 5, 0.14, 0.8)
                    w.pediment(w.length / 2, h + 0.5, w.length, 4, 2.8)
            i = j
    roof(batch, rings, h, c["roof"], style in ("hotel", "angle"))
    if key == "I08":
        x, y = rings[0][12]
        w = axis(batch, x + 3, y - 4)
        w.ring(0, 0, h - 1, h + 1.6, 4.7, 4.7, PLASTER, 16)
        w.ring(0, 0, h + 1.6, h + 4.4, 5.1, 2.9, SLATE, 16)
    return batch


def square(d, slab):
    batch = Batch()
    ring = d["I06"][0]
    slab(batch, [ring], -0.04, 0.055, SLATE, False)
    trees = []
    # Keep a corridor through the grove for the equestrian monument and south portico.
    for j in range(14):
        for i in range(13):
            x = -210 + i * 8.15 + sin(j * 3.1 + i) * 1.23
            y = 448 + j * 9.41 + cos(j + i * 0.75) * 1.28
            if abs(y - 612 - (x + 76) * 1.06) < 6:
                continue
            if all(inside((x + dx, y + dy), ring) for dx in (-4, 4) for dy in (-4, 4)):
                trees.append((x, y, 0.03, (i * 71 + j * 131) % 360, 0.82 + 0.16 * sin(j * 4 + i)))
    for a, b in edges(ring):
        w = Wall(batch, a, b)
        w.block(0, w.length, -0.11, 0.11, 0, 0.14, STONE, True)
        w.block(0, w.length, 0, 1.45, -0.04, 0.04, PLASTER)
    tree = Batch()
    w = axis(tree, 0, 0)
    w.block(-0.22, 0.22, -0.22, 0.22, 0, 4.6, STONE, True, False)
    w.ring(0, 0, 0, 5, 0.23, 0.14, SLATE, 10)
    for i in range(5):
        a = i * 2 * pi / 5
        p = (cos(a) * 2.1, sin(a) * 2.1, 5.3 + 0.67 * i)
        rod(w, (0, 0, 2.6 + i * 0.3), p, 0.115)
        solid(w, *p, 2.1, 2.1, 2.4, PLASTER, 7)
    solid(w, 0, 0, 8.5, 2.75, 2.75, 3.8, PLASTER, 9)
    return batch, tree, trees


def generate(export, roof, slab, xyz):
    d = survey()
    cfg = load("isaac.json")
    result = {}

    def put(k, b, p):
        result[k] = export(k, b, p)

    road, water = terrain(d, slab)
    put("IRoad", road, (0, 450))
    put("IMoika", water, (160, 460))
    for k in ["I04", "I12"]:
        put(k, bridge(d, slab, k == "I04"), d[k][0][0])
    put("I01", cathedral(d["I01"][0]), (-251, 426.85))
    put("I03", nicholas(d["I03"]), d["I03"])
    garden, tree, points = square(d, slab)
    put("I06", garden, d["I06"][0][0])
    result["ITrees"] = repeat_mesh(export, xyz, "ITrees", tree, points)
    boxes = []
    for k in [*cfg, "I01"]:
        ring = d[k][0]
        x, y = zip(*ring)
        boxes.append((min(x), max(x), min(y), max(y), ring))
    for k, c in cfg.items():
        put(k, building(k, c, d[k], boxes, roof), d[k][0][0])
    return result
