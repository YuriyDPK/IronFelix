"""Street walls, factories, timber approaches and silhouettes. Estimated elevations."""

from math import ceil, cos, pi, sin, dist
from collections import defaultdict
from modules import Batch, Wall, STONE, SLATE, GLASS, PLASTER
from continuous import drawn, vault_between, mouth, arch, edges
from north import portico
from liteiny import aligned, belfry
from palace_forms import arch_span, rod, solid
from southwest_forms import lantern
from isaac_landmarks import dome
from north_plan import point
from north_surfaces import PAVING, EARTH
import industrial_plan as s


def bay(w, x, pitch, z, dy, kind, door, trim):
    # Recessed glazing and a real reveal. No hidden backs or boxes for glazing bars.
    mill = kind in ("mill", "shed")
    r = pitch * (0.335 if mill else 0.223)
    b = 0.035 if door else z + min(1.16, 0.22 * dy)
    t = z + dy - min(0.82, 0.19 * dy)
    if door:
        r = min(pitch * 0.38, 1.8 if mill else 1.03)
    w.panel(x - pitch * 0.5, x - r, z, z + dy)
    w.panel(x + r, x + pitch * 0.5, z, z + dy)
    w.panel(x - r, x + r, z, b)
    rise = min(r * 0.57, 0.63) if (door or mill or kind == "arched" and not z) else 0
    if rise:
        w.opening(x, 2 * r, b, t, z + dy, rise, door, False, False, 1)
    else:
        w.panel(x - r, x + r, t, z + dy)
        w.panel(x - r, x + r, b, t, -0.2, GLASS)
        for side in (-1, 1):
            u = x + side * r
            points = [(u, 0, b), (u, -0.2, b), (u, -0.2, t), (u, 0, t)]
            w.plane(points if side > 0 else points[::-1], STONE)
        for h in (b, t):
            pts = [(x - r, 0, h), (x + r, 0, h), (x + r, -0.2, h), (x - r, -0.2, h)]
            w.plane(pts if h == t else pts[::-1], STONE)
        w.b.apertures += 1
    w.panel(x - 0.045, x + 0.045, b, t - rise, -0.115, STONE if not door else SLATE)
    w.panel(x - r, x + r, t - rise - 0.64, t - rise - 0.55, -0.11, STONE)
    if trim and not door:
        w.block(x - r - 0.1, x + r + 0.1, -0.04, 0.21, b - 0.128, b + 0.024, STONE)
        if kind in ("palace", "hotel", "order") and 3.8 < z < 6:
            w.block(x - r - 0.22, x + r + 0.22, 0, 0.24, t + 0.09, t + 0.31, STONE)
            if kind == "palace":
                w.pediment(x, t + 0.31, 2 * r + 0.4, 0.38, 0.16)


def wall(w, cfg, front, street):
    L = w.length
    dz = cfg["levels"]
    h = sum(dz)
    kind = cfg["style"]
    mill = kind in ("shed", "mill")
    w.block(0, L, -0.26, 0, -0.17, h, PLASTER, True, False)
    if L < 2.82 or not front:
        w.panel(0, L, -0.13, h)
        return
    n = max(1, round(L / cfg["spacing"]))
    pitch = L / n
    w.block(0, L, -0.17, 0.115, -0.15, 0.42, STONE)
    w.block(0, L, -0.11, 0.34, h - 0.34, h + 0.045, STONE)
    if len(dz) > 1:
        w.block(0, L, -0.04, 0.18, dz[0] - 0.23, dz[0] + 0.02, STONE)
    if street and not mill and L > 12:
        w.block(0, L, -0.01, 0.22, h - 0.69, h - 0.53, STONE)
    for i in range(n):
        x = (i + 0.5) * pitch
        z = 0
        for j, f in enumerate(dz):
            bay(
                w,
                x,
                pitch,
                z,
                f,
                kind,
                j == 0 and n >= 3 and (i == n // 2 or mill and i % 7 == 3),
                street and not mill,
            )
            z += f
        if mill or (kind == "order" and street and i % 3 == 0):
            w.block(
                i * pitch - 0.16, i * pitch + 0.16, -0.05, 0.21, 0.33, h - 0.22, STONE
            )
    if street and n >= 4 and not mill:
        x = (int(n / 2) + 0.5) * pitch
        if kind in ("angle", "hotel") and len(dz) > 1:
            w.balcony(x, dz[0] + 0.56, min(3, pitch - 0.1), 0.87)
        if kind == "gables":
            w.pediment(L / 2, h, min(11, L * 0.6), 2.02, 0.16)
        if kind in ("palace", "arched"):
            for q in (0.24, L - 0.24):
                w.column(q, 0.47, h - 0.38, 0.22, 0.33, True)


def shed_roof(b, r, h):
    # Trussed factory bays, true twin pitches with raised glazed ridge ventilators.
    a, c = max(edges(r), key=lambda ab: dist(*ab))
    w = Wall(b, a, c)
    W = dist(a, r[r.index(a) - 1])
    L = w.length
    if W > L:
        W = dist(c, r[(r.index(c) + 1) % 4])
    count = max(1, round(W / 23))
    span = W / count
    for j in range(count):
        d = -(j + 0.5) * span
        rise = min(4.5, span * 0.182)
        for side in (-1, 1):
            y = d + span * 0.5 * side
            pts = [(0, d, h + rise), (L, d, h + rise), (L, y, h), (0, y, h)]
            w.plane(pts if side > 0 else pts[::-1], SLATE)
        for x in (0, L):
            pts = [(x, d - span * 0.5, h), (x, d + span * 0.5, h), (x, d, h + rise)]
            w.plane(pts if x == L else pts[::-1])
        if L > 45:
            w.block(3, L - 3, d - 1.6, d + 1.6, h + rise - 0.68, h + rise + 1.03, GLASS)
            w.block(
                2.8, L - 2.8, d - 1.86, d + 1.86, h + rise + 1, h + rise + 1.29, SLATE
            )


def lot(k, roof, slab, party):
    b = Batch()
    cfg = s.LOTS[k]
    height = sum(cfg["levels"])
    loops = list(map(drawn, s.rings(k)))
    openings = defaultdict(list)
    for a, c in s.gates(k):
        vault_between(b, (a, c))
        for p, q in ((a, c), (c, a)):
            j, i, x = mouth(p, q, s.rings(k))
            openings[j, i].append(x)
    for j, r in enumerate(loops):
        if j:
            slab(b, [r[::-1]], -0.08, 0.012, EARTH, False)
        for i, (a, c) in enumerate(edges(r)):
            w = Wall(b, a, c)
            lo = 0
            for x in sorted(openings[j, i]):
                if x - lo > 1.78:
                    wall(
                        Wall(b, w.at(lo, 0, 0)[:2], w.at(x - 1.77, 0, 0)[:2]),
                        cfg,
                        True,
                        not j,
                    )
                arch(w, x, cfg["levels"])
                lo = x + 1.77
            if w.length - lo > 0.005:
                wall(
                    Wall(b, w.at(lo, 0, 0)[:2], c) if lo else w,
                    cfg,
                    j or i not in party,
                    not j,
                )
    if cfg["style"] == "shed" and cfg["ref"].startswith("estimate_"):
        shed_roof(b, loops[0], height)
    else:
        roof(b, loops, height, cfg["rise"], False)
    if k in s.TITLES or k[5:] in ("Roll", "Foundry", "Press", "Smithy", "Machine"):
        finish(b, k, height)
    return b


def chimney(w, x, d, h, r=1.65):
    w.block(x - r - 1, x + r + 1, d - r - 1, d + r + 1, h - 1, h + 2.3, STONE)
    w.ring(x, d, h + 2, h + 30, r, r * 0.58, PLASTER, 14)
    for z in (6, 15, 23, 29.7):
        a = r * (1.15 - z * 0.014)
        w.ring(x, d, h + z, h + z + 0.42, a, a, STONE, 14)
    w.ring(x, d, h + 30, h + 30.22, r * 0.55, r * 0.55, GLASS, 14)


def finish(b, k, h):
    name = k[5:]
    x, y = s.centre(s.rings(k)[0])
    w = aligned(b, x, y)
    if name in ("Sampson", "Epiphany", "FactoryChurch"):
        w = aligned(b, x + (8 if name == "Sampson" else 0), y)
        r = {"Sampson": 5.3, "Epiphany": 6.75, "FactoryChurch": 4.45}[name]
        lantern(w, 0, 0, h - 0.3, r, 1.84 * r)
        for a in (-1, 1):
            for d in (-1, 1):
                lantern(w, a * r * 1.35, d * r * 1.32, h - 0.29, r * 0.46, r * 1.16)
        if name == "Epiphany":
            belfry(aligned(b, x - 12, y), h - 0.23, 3.8, 9.3)
    elif name == "Bell":
        belfry(w, h - 0.14, 4.52, 13.2)
    elif name == "Finland":
        w = aligned(b, x, y, -0.24)
        for q in (-48, 48):
            w.block(q - 9, q + 9, -11, 16.4, h - 0.44, h + 4.25, PLASTER)
            w.pediment(q, h + 4.25, 19, 3.9, 16.65)
            for i in range(-2, 3):
                w.arcade_band(q + 3.26 * i, 2.1, h + 0.43, h + 3.36, 0.98)
            for sign in (-1, 1):
                u = q + sign * 9.5
                pts = [
                    (q, -11, h + 8.15),
                    (q, 16.6, h + 8.15),
                    (u, 16.6, h + 4.26),
                    (u, -11, h + 4.26),
                ]
                w.plane(pts if sign < 0 else pts[::-1], SLATE)
        w.block(-30, 30, 15.92, 21, 4.34, 4.66, SLATE)
        for i in range(-6, 7):
            w.column(i * 4.86, 0.02, 4.45, 0.142, 20.44)
    elif name == "Academy":
        w = aligned(b, 1946, 2376, -0.327)
        dome(w, 0, 0, h + 0.5, 9.5, 5.25, 24)
        w.ring(0, 0, h - 2, h + 0.85, 9.52, 9.68, STONE, 24)
        a, c = max(edges(drawn(s.rings(k)[0])), key=lambda uv: dist(*uv))
        f = Wall(b, a, c)
        portico(f, f.length / 2, 6, 3.73, 0.54, 13.1, 3.95, True)
    elif name == "Towers":
        for q, z in ((22, 3183), (32, 3169)):
            w = aligned(b, q, z)
            w.ring(0, 0, 0.04, h + 4.72, 4.84, 4.84, PLASTER, 6)
            for j in range(7):
                w.ring(0, 0, j * 4.1 + 0.36, j * 4.1 + 0.61, 5, 5, STONE, 6)
                for i in range(6):
                    a = i * pi / 3
                    u = Wall(
                        b,
                        w.at(4.84 * cos(a), 4.84 * sin(a), 0)[:2],
                        w.at(4.84 * cos(a + pi / 3), 4.84 * sin(a + pi / 3), 0)[:2],
                    )
                    u.panel(1.7, 3.1, 1.32 + 4.1 * j, 3.48 + 4.1 * j, 0.045, GLASS)
            w.ring(0, 0, h + 4.69, h + 8.57, 5.14, 1.44, SLATE, 6)
            w.ring(0, 0, h + 8.57, h + 10.14, 1.61, 0.12, STONE, 6)
    elif name == "ParkPalace":
        w = aligned(b, x, y, 0.03)
        portico(w, 0, 6, 3.62, 0.45, h - 0.98, 11.23, True)
        for a in (-19, 19):
            w.block(a - 4, a + 4, -8, 8, h - 0.1, h + 2.9, PLASTER)
    elif name in ("Customs", "Works", "Tea", "Wharf"):
        a, c = max(edges(drawn(s.rings(k)[0])), key=lambda p: dist(*p))
        f = Wall(b, a, c)
        if name == "Tea":
            f.block(1, 5, 0, 1.66, 3.05, 3.24, SLATE)
            f.stairs(3, 3.6, 3, 0.14, 0.32)
        else:
            for u in (3.4, f.length - 3.4):
                f.block(u - 3.15, u + 3.15, -7, 0.41, h - 0.16, h + 2.88, PLASTER)
                f.block(u - 3.36, u + 3.36, -7.3, 0.62, h + 2.86, h + 3.2, STONE)
                for i in (-1, 0, 1):
                    f.panel(
                        u + 1.6 * i - 0.45,
                        u + 1.6 * i + 0.45,
                        h + 0.56,
                        h + 2.14,
                        0.44,
                        GLASS,
                    )
            f.pediment(f.length / 2, h + 0.05, 15.8, 2.79, 0.65)
    else:
        chimney(w, 0, 0, h, 1.83)
        if name in ("Roll", "Foundry", "Ericsson"):
            chimney(w, 17, -6, h, 1.47)
        if name == "Lessner":
            w = aligned(b, x, y, 0.67)
            w.block(-4, 4, 3, 11.3, h - 0.78, h + 5.73, PLASTER)
            w.block(-4.2, 4.2, 2.87, 11.6, h + 5.7, h + 6.04, SLATE)
            for i in (-2, 0, 2):
                w.arcade_band(i, 1.45, h + 1, h + 4.6, 0.6)


def narva():
    b = Batch()
    x, y, angle = s.GATE
    local = aligned(b, x, y, -0.434)
    w = Wall(b, local.at(-12.2, 5.5, 0)[:2], local.at(12.2, 5.5, 0)[:2])
    arch_span(w, 11, 18.43, 9.63, 4.11)
    w.block(4.1, 20.3, -10.9, 0.1, 18.34, 22.58, PLASTER)
    w.block(3.88, 20.52, -11.15, 0.35, 22.46, 22.97, STONE)
    for direction in (1, -1):
        for u in (-10.95, -8.34, -5.7, 5.7, 8.34, 10.95):
            d = direction * 6.37
            local.block(u - 0.95, u + 0.95, d - 0.9, d + 0.9, -0.12, 1.84, STONE, True)
            local.column(u, 1.8, 16.9, 0.82, d)
            local.block(u - 0.98, u + 0.98, d - 0.96, d + 0.96, 16.9, 18.49, STONE)
    # Six horses and the triumphal chariot, massing only.
    for i in (-5, -3, -1, 1, 3, 5):
        solid(local, i * 0.86, 1.66, 24.76, 0.59, 1.63, 0.67, SLATE)
        rod(local, (i * 0.86, 2.62, 24.84), (i * 0.86, 3.21, 26.29), 0.36)
        solid(local, i * 0.86, 3.52, 26.26, 0.38, 0.62, 0.34)
        for a in (-0.37, 0.37):
            for e in (0.61, 2.45):
                rod(
                    local,
                    (i * 0.86 + a, e, 24.54),
                    (i * 0.86 + a, e + 0.48, 22.95),
                    0.12,
                )
    local.block(-1.61, 1.61, -2.16, -0.5, 23, 24.8, SLATE)
    solid(local, 0, -1.34, 26.1, 0.71, 0.64, 2.4)
    for i in (-1, 1):
        rod(local, (0, -1.34, 26), (i * 1.91, -2, 28.7), 0.38)
    return b


def cranes(positions):
    b = Batch()
    for x, y in positions:
        w = aligned(b, x, y, -0.62)
        w.block(-1.2, 1.2, -1.19, 1.19, -0.08, 1.03, STONE, True)
        w.ring(0, 0, 0.9, 8, 0.93, 0.47, SLATE)
        w.block(-2.51, 0.67, -1.43, 1.43, 7.67, 10.7, PLASTER)
        w.panel(-2.31, 0.51, 8.56, 10.21, 1.44, GLASS)
        for i in (-0.58, 0.58):
            rod(w, (0, i, 8.1), (12, i, 17), 0.162)
            rod(w, (0, i, 14.4), (12, i, 17), 0.062)
            rod(w, (0, i, 14.4), (-2.31, i, 10.7), 0.12)
            rod(w, (0, i, 8.1), (0, i, 14.4), 0.15)
        rod(w, (12, 0, 17), (12, 0, 8.4), 0.045)
    return b
