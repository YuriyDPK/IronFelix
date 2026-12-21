"""Architectural accents, December 1917. Local style and heights are estimates."""

from modules import Wall, PLASTER, STONE, SLATE, GLASS
from liteiny import aligned
from north import portico
from isaac_landmarks import dome, cross
from taurida_landmarks import drum, onion
from peterside_landmarks import ray


def detail(k, w, i, cfg):
    name = k[5:]
    L = w.length
    h = sum(cfg["levels"])
    base = cfg["levels"][0]
    if name in ("Greek", "Guards", "Sands", "Lourdes"):
        if L > 7:
            n = max(1, round(L / 4.7))
            for j in range(n):
                x = (j + 0.5) * L / n
                w.arcade_band(x, min(3.21, L / n - 0.3), 0.52, h - 1.6, 1.31)
            w.block(0, L, -0.06, 0.43, h - 1.37, h - 0.98)
        if name == "Sands" and i == 2:
            # Portico between the twin belfries.
            portico(w, L / 2, 4, 2.24, 0.39, h - 1.51, 1.76, True)
        if name == "Greek" and i == 19:
            w.pediment(L / 2, h, L + 0.4, 3.8, 0.53)
        return
    if L < 9:
        return
    count = round(L / cfg["spacing"])
    pitch = L / count
    if name == "Palace":
        for j in range(count + 1):
            x = min(L - 0.24, max(0.24, j * pitch))
            w.column(x, base + 0.14, h - 0.37, 0.295, 0.12)
        for z in (base, base + 5.91):
            w.block(0, L, -0.2, 0.39, z - 0.14, z + 0.18)
        if L > 32:
            w.balcony(L / 2, base + 0.08, 3.23 * pitch, 1.19)
            w.block(L * 0.32, L * 0.68, -0.46, 0.21, h, h + 1.09, PLASTER)
            w.block(L * 0.32 - 0.2, L * 0.68 + 0.2, -0.63, 0.37, h + 1.07, h + 1.24)
        return
    if name == "Basin":
        for j in range(1, count, 3):
            x = j * pitch
            w.block(x - 0.32, x + 0.32, -0.1, 0.81, base, h - 0.18, PLASTER)
            w.block(x - 0.39, x + 0.39, -0.11, 0.94, h - 0.46, h + 0.12)
        for j in range(2, count - 1, 3):
            for floor in (2, 4):
                w.balcony(
                    j * pitch, sum(cfg["levels"][:floor]) + 0.05, pitch * 1.52, 0.83
                )
        w.block(0, L, -0.14, 0.42, h - 4.05, h - 3.77)
        return
    if name.startswith("Quarter"):
        if L > 30:
            for x in (4.8, L / 2, L - 4.8):
                w.pediment(x, h, 9.12, 1.77, 0.68)
                for side in (-1, 1):
                    u = x + side * 4.06
                    w.block(u - 0.32, u + 0.32, -0.16, 0.41, 0.42, h, PLASTER)
        return
    if count < 4 or len(cfg["levels"]) < 2:
        return
    # Keep projections off the carriageway, at least one full storey above grade.
    variant = cfg["variant"]
    if variant in (0, 3, 5) and count >= 6:
        for j in (1, count - 2):
            x = (j + 0.5) * pitch
            w.balcony(x, base + 0.09, pitch * 1.2, 0.83)
            if variant == 5:
                w.pediment(x, base + cfg["levels"][1] - 0.54, pitch, 1.08, 0.46)
    if variant in (1, 4):
        for i in range(1, count, 2):
            x = i * pitch
            w.block(x - 0.21, x + 0.21, -0.08, 0.26, base - 0.17, h - 0.19, PLASTER)
            w.block(x - 0.32, x + 0.32, -0.09, 0.34, h - 0.67, h - 0.33)
    if variant in (2, 3, 6):
        w.block(0, L, -0.06, 0.32, base - 0.24, base + 0.06)
        if L > 20:
            x = L * 0.5
            w.block(x - pitch, x + pitch, -0.48, 0.21, h - 0.1, h + 0.65, PLASTER)
            w.pediment(x, h + 0.62, 2.24 * pitch, 1.51, 0.49)
    if count >= 6 and variant in (0, 1, 6):
        for x in (pitch * 1.5, L - pitch * 1.5):
            w.block(
                x - 0.44,
                x + 0.44,
                -3.48,
                -2.55,
                h - 0.03,
                h + cfg["rise"] + 1.18,
                STONE,
            )
            w.block(
                x - 0.54,
                x + 0.54,
                -3.58,
                -2.45,
                h + cfg["rise"] + 1.16,
                h + cfg["rise"] + 1.43,
                SLATE,
            )


def crown(w, x, y, z, r, h, cap, open_bays=False):
    drum(w, x, y, z, r, h, 12 if r > 4 else 8, open_bays)
    dome(w, x, y, z + h, r * 1.14, cap, 16)
    cross(w, x, y, z + h + cap - 0.05, max(1.38, 0.54 * r))


def finish(b, name):
    if name == "Greek":
        w = aligned(b, 2973, -191, 0.07)
        crown(w, 0, 0, 12.41, 7.41, 8.3, 6.81)
        w.block(-21, -14, -3.48, 3.48, 12.31, 18.42, PLASTER)
        crown(w, -17.5, 0, 18.22, 3.24, 5.6, 3.33, True)
    elif name == "Guards":
        from math import tan

        w = aligned(b, -1122, -615, tan(0.23))
        # Tented roof group, with smaller drums on the four shoulders of the cross.
        for x, y, r, height, spire in [(0, 0, 5.75, 10.38, 11.58)] + [
            (x, y, 2.44, 7.36, 5.56) for x in (-7.38, 7.38) for y in (-7.28, 7.28)
        ]:
            drum(w, x, y, 13.43, r, height, 8, False)
            base = 13.43 + height
            w.ring(x, y, base - 0.12, base + spire, 1.15 * r, 0.19 * r, SLATE, 8)
            w.ring(
                x,
                y,
                base + spire - 0.06,
                base + spire + 0.78,
                0.215 * r,
                0.215 * r,
                STONE,
                12,
            )
            onion(w, x, y, base + spire + 0.68, 0.37 * r, 0.54 * r)
    elif name == "Sands":
        w = aligned(b, 3391, -289, -0.647)
        crown(w, 4, 0, 12.93, 6.18, 6.7, 6.11)
        for y in (-7.2, 7.2):
            x = -13.6
            w.block(x - 2.85, x + 2.85, y - 2.85, y + 2.85, 12.87, 18.69, PLASTER)
            w.block(x - 3.01, x + 3.01, y - 3.01, y + 3.01, 18.22, 18.97)
            crown(w, x, y, 18.91, 2.36, 5.47, 3.14, True)
            w.ring(x, y, 27.47, 31.42, 0.64, 0.082, SLATE, 12)
            cross(w, x, y, 31.4, 1.56)
    elif name == "Lourdes":
        w = aligned(b, 2483, -6)
        for z, r, h in ((12.1, 3.54, 8.2), (20.3, 2.75, 7.16)):
            w.block(-r, r, -r, r, z - 0.03, z + h, STONE)
            for i in range(4):
                f = ray(w, 0, 0, i)
                for x in (-r * 0.37, r * 0.37):
                    f.panel(x - 0.68, x + 0.68, z + 1, z + h - 1.3, r + 0.02, GLASS)
                    front = Wall(b, f.at(0, r + 0.04, 0)[:2], f.at(1, r + 0.04, 0)[:2])
                    front.arcade_band(x, 1.44, z + 0.85, z + h - 1.1, 0.69)
            w.block(-r - 0.25, r + 0.25, -r - 0.25, r + 0.25, z + h - 0.29, z + h + 0.1)
        w.ring(0, 0, 27.5, 31.85, 4.14, 0.18, SLATE, 4)
        cross(w, 0, 0, 31.8, 1.59)
