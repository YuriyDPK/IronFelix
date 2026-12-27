"""Generate individual Neva elevations, party walls, occupied polygons and court gates."""

import json, math
from pathlib import Path
from math import atan2, degrees, sin, cos, radians, pi, ceil
from fabric import Body, edges, area, span, mods
from fronts import (
    L,
    M,
    repeat,
    rails,
    balcony,
    gable,
    column,
    crown,
    canopy,
    portico,
    arch_fill,
    pane,
)

lots = json.loads(Path(__file__).with_name("survey.json").read_text())["lots"]
# Floor heights, roof rise, number of bays, entrance axes (zero based), finish.
book = {
    "32": ([5.35, 7.1, 5.25], 2.65, 15, [], "Theatre"),
    "30": ([4.7, 5.1, 4.35, 3.8], 2.53, 11, [5], "Blush"),
    "28": ([4.8, 5.05, 4.32, 3.95], 2.31, 9, [4], "Museum"),
    "26": ([5.44, 6.42, 5.43], 2.22, 13, [6], "Ashlar"),
    "24": ([4.79, 4.98, 4.47, 4.06, 4.02], 2.22, 9, [5], "OldLime"),
    "22": ([4.61, 5.53, 4.26], 2.49, 11, [5], "Blush"),
    "20": ([4.47, 5.62], 2.41, 5, [1], "Pavilion"),
    "18": ([5.3, 6.23, 4.7], 3.1, 25, [11, 12, 13], "Butter"),
    "16": ([4.75, 4.86, 4.35], 2.7, 9, [3], "Club"),
    "14": ([4.65, 5.32, 4.39], 2.52, 9, [4], "Blush"),
    "12": ([4.81, 5.48, 4.22], 3.2, 7, [2], "OldLime"),
    "10": ([4.81, 5.48, 4.22], 3.2, 15, [7], "Pearl"),
    "08": ([5.03, 5.39, 4.31], 2.86, 12, [2], "Club"),
    "06A": ([5.24, 6.6, 4.75], 3.3, 23, [], "Grey"),
    "06": ([4.6, 5.4, 4.15], 2.7, 21, [10], "Pavilion"),
}


def ue(p, z=0):
    x, y = p[0] - 200, p[1] - 26
    a = radians(13.3)
    return [100 * (-sin(a) * x - cos(a) * y), 100 * (cos(a) * x - sin(a) * y), 100 * z]


def site(a, b):
    angle = atan2(b[1] - a[1], b[0] - a[0])
    c, s = cos(angle), sin(angle)

    def local(p):
        x, y = p[0] - a[0], p[1] - a[1]
        return (x * c + y * s, -x * s + y * c)

    return (
        dict(
            pivot_cm=ue(a),
            yaw=degrees(angle) + 103.3,
            edge_cm=[ue(a), ue(b)],
            width_m=span(a, b),
        ),
        local,
    )


def transform(row, p):
    a = radians(row["yaw"])
    x, y, z = p
    return [
        b + 100 * v
        for b, v in zip(
            row["pivot_cm"], [x * cos(a) - y * sin(a), x * sin(a) + y * cos(a), z]
        )
    ]


def shell(k):
    r = lots[k]
    i, j = r["front"]
    line = r["rings"][0][:-1]
    row, local = site(line[i], line[j])
    W = row["width_m"]
    row.update(osm=r["osm"], NEV_ID=r["NEV_ID"], number=k, entrances_cm=[])
    if k in ("36", "34"):
        row.update(
            mode="existing",
            asset="/Game/Environment/Nevsky/Meshes/"
            + (
                "080769c0f13a/SM_Nev_PSmall"
                if k == "36"
                else "086576b74287/SM_Nev_POld"
            ),
            pivot_cm=(
                [58154.6368639248, -2489.6120320653354, 0]
                if k == "36"
                else [63930.77128004467, 7437.436756780615, 0]
            ),
            yaw=0,
        )
        return row, None
    v = 1 if area(line) > 0 else -1
    outer = [(0.0, 0.0), (W, 0.0)]
    while (j + v) % len(line) != i:
        j = (j + v) % len(line)
        outer.append(local(line[j]))
    assert min(y for x, y in outer) > -0.5, (k, outer)
    rings = [outer]
    for src in r["rings"][1:]:
        loop = [local(p) for p in src[:-1]]
        rings.append(loop if area(loop) < 0 else loop[::-1])
    gates = [local(p) for p in r.get("passage", [])]
    floors, rise, n, doors, paint = book[k]
    h = sum(floors)
    row.update(
        mode="candidate",
        height_eaves_m=h,
        courts=len(rings) - 1,
        axes=n,
        levels_m=floors,
        projected_area_m2=sum(map(area, rings)),
        passage_cm=[ue(p) for p in r.get("passage", [])],
    )
    b = Body()
    # Vertical decompositions can leave the axis almost on a vertex. Coalesce before cutting.
    for ri, loop in enumerate(rings):
        for p in list(loop):
            if ri == 0 and p in outer[:2]:
                continue
            i = loop.index(p)
            a = loop[i - 1]
            d = loop[(i + 1) % len(loop)]
            if len(loop) > 3 and span(a, p) + span(p, d) - span(a, d) < 0.00015:
                loop.remove(p)
        for i, (a, d) in enumerate(edges(loop)):
            w = b.wall(a, d)
            front = i == ri == 0
            mouth = None
            for g in gates:
                x, y = g[0] - a[0], g[1] - a[1]
                if abs(x * w.s - y * w.c) < 0.35 and 0 < x * w.c + y * w.s < w.w:
                    mouth = x * w.c + y * w.s
            if front:
                if k == "12":
                    for f, t in [("12", w.sub(0, 21.1)), ("10", w.sub(21.1, W))]:
                        facade(t, f, None, row)
                    row["split_cm"] = transform(row, (21.1, 0, 0))
                    row["axes"] = 22
                else:
                    facade(w, k, mouth, row)
            else:
                rich = not ri and (
                    k in ["06A", "06"]
                    or (k in ["32", "20"] and w.x < 2 and w.s < -0.5)
                    or (k in ["22", "08"] and w.x > W - 2 and w.s > 0.42)
                )
                side(w, k, h, mouth, rich, row)
    if gates:
        row["entrances_cm"].append(transform(row, (*gates[-1], 0)))
        w = b.wall(*gates)
        for a in [-2.15, 1.9]:
            w.box(-0.03, w.w + 0.03, a, a + 0.25, -0.08, 4.27, "OldLime", True)
        w.box(0.02, w.w - 0.02, -1.92, 1.92, 3.93, 4.52, "Granite", True)
    hip(b, rings, h, rise)
    if k == "32":
        w = b.wall()
        w.lathe(
            17.4,
            25.9,
            [(h - 1, 14.4), (h + 3.1, 14.4), (h + 3.16, 14.68), (h + 3.49, 14.68)],
            "Theatre",
            48,
        )
        w.lathe(
            17.4,
            25.9,
            [(h + 3.44, 14.91), (h + 3.64, 14.91), (h + 5.25, 3), (h + 5.49, 2.88)],
            "Roof",
            48,
        )
    return row, b


def base(w, h, gate, k):
    ranges = [(0, w.w)] if gate is None else [(0, gate - 1.9), (gate + 1.9, w.w)]
    for a, d in ranges:
        w.box(a, d, -0.096, 0.493, -0.16, h, None, True)
        w.box(a, d, -0.131, 0.49, -0.163, 0.58, "Granite")
        w.box(a, d, -0.188, 0.02, 0.56, 0.683, "Quay")
    if gate is not None:
        assert 1.91 < gate < w.w - 1.91, (k, w.w, gate)
        w.box(gate - 1.9, gate + 1.9, -0.08, 0.44, 3.93, h, None, True)
        arch_fill(w, gate, 2.55, book[k][0][0], 1.9, 1.38, book[k][-1])
        w.arc(gate, 2.55, 1.9, 1.38, 0.22, -0.23, 0.01, M)
        for i in [-1, 1]:
            w.box(
                gate + i * 1.98 - 0.097,
                gate + i * 1.98 + 0.097,
                -0.23,
                0.02,
                0,
                2.64,
                M,
            )
    return ranges


def side(w, k, h, gate, rich, row):
    levels = book[k][0]
    paint = book[k][-1] if rich else "OldLime"
    ranges = base(w, h, gate, k)
    z = 0
    for i, f in enumerate(levels):
        mat = "Granite" if i == 0 and k == "06A" and rich else paint
        for a, d in ranges if not i else [(0, w.w)]:
            if d - a < 2.1:
                w.box(a, d, 0, 0.43, z, z + f, mat)
                continue
            n = max(1, round((d - a) / (3.81 if rich else 4.27)))
            east_portal = rich and k == "06A" and 54 < w.x < 57 and w.s > 0.96
            for j in range(n):
                door = east_portal and not i and j == n // 2
                if door:
                    row["entrances_cm"].append(
                        transform(row, w.p(a + (j + 0.5) * (d - a) / n, 0, 0))
                    )
                pane(
                    w,
                    a + j * (d - a) / n,
                    a + (j + 1) * (d - a) / n,
                    z,
                    z + f,
                    mat,
                    rich and not i and k != "06A",
                    door,
                    rich,
                    k,
                    i,
                )
            if rich and i == 1 and k == "06A":
                for j in range(1, n):
                    column(
                        w,
                        a + j * (d - a) / n,
                        -0.17,
                        z,
                        h - 0.64,
                        0.351,
                        "Column",
                        True,
                    )
        z += f
        if z < h - 0.1:
            w.box(0, w.w, -0.163, 0.025, z - 0.18, z + 0.057, L)
    crown(w, h, rich)
    if rich and k == "06" and w.s > 0.95:
        # Suvorov Square has a raised attic behind the main cornice.
        w.box(0, w.w, -0.07, 1.34, h + 0.18, h + 2.32, "Pavilion")
        w.box(0, w.w, -0.28, 1.51, h + 2.31, h + 2.58, L)
        for j in range(13):
            x = w.w * (j + 0.5) / 13
            w.box(x - 0.49, x + 0.49, -0.13, -0.04, h + 0.49, h + 1.83, "Glass")
            w.box(x - 0.61, x + 0.61, -0.197, 0.02, h + 1.81, h + 1.94, L)
            w.box(x - 0.031, x + 0.031, -0.171, -0.08, h + 0.47, h + 1.83, "Painted")
        for j in range(14):
            w.instance("Urn", w.w * j / 13, 0.12, h + 2.58, 0.7, 0.7, 0.76)
    if rich and k == "06A" and 54 < w.x < 57 and w.s > 0.96:
        # Inner east front and curved clock attic, after PastVu 295754.
        mid = w.w / 2
        w.box(mid - 7.03, mid + 7.03, -0.39, 0.51, h + 0.24, h + 1.61, "Grey")
        w.box(mid - 7.13, mid + 7.13, -0.48, 0.53, h + 1.59, h + 1.84, M)
        for j in [-1, 1]:
            w.instance("Urn", mid + 6.84 * j, 0.03, h + 1.82)
            w.box(
                mid + j * 2.7 - 0.18,
                mid + j * 2.7 + 0.18,
                -0.59,
                0.48,
                h + 0.33,
                h + 4.66,
                "Column",
            )
        w.prism(
            [
                (mid - 2.67, h + 1.7),
                (mid + 2.67, h + 1.7),
                (mid + 2.67, h + 4.57),
                (mid, h + 5.88),
                (mid - 2.67, h + 4.57),
            ],
            -0.53,
            1.9,
            "Grey",
        )
        w.arc(mid, h + 6.07, 2.1, 1.21, 0.23, -0.637, 1.98, M, 16, pi, 2 * pi)
        cz = h + 3.46
        w.prism(
            [
                (mid + 1.022 * cos(j * pi / 16), cz + 1.022 * sin(j * pi / 16))
                for j in range(32)
            ],
            -0.664,
            -0.46,
            "Iron",
        )
        w.arc(mid, cz, 1, 1, 0.136, -0.752, -0.62, "Bronze", 28, 0, 2 * pi)
        for j in range(12):
            a = pi * j / 6
            w.rod(
                mid + 0.81 * cos(a),
                cz + 0.81 * sin(a),
                mid + 0.954 * cos(a),
                cz + 0.954 * sin(a),
                -0.73,
                0.029,
                M,
            )
        w.rod(mid, cz, mid - 0.45, cz + 0.32, -0.762, 0.041, M)
        w.rod(mid, cz, mid + 0.68, cz + 0.42, -0.762, 0.036, M)
        balcony(w, mid, levels[0] + 0.1, 5.08, 1.85)
    if rich and k == "06A" and w.w > 4:
        repeat(w, "Urn", 0.58, w.w - 0.58, -0.07, h + 0.58, 4.6)
        w.box(0, w.w, -0.27, 0.33, h + 0.2, h + 0.66, "Granite")


def facade(w, k, gate, row):
    fs, rise, n, doors, paint = book[k]
    h = sum(fs)
    half = w.w / 2
    pitch = w.w / n
    zones = {  # bay count, outward displacement
        "32": [(3, 0.43), (9, 0), (3, 0.43)],
        "24": [(3, 0), (3, 1.14), (3, 0)],
        "22": [(4, 2.77), (3, 1.77), (3, 2.81), (1, 1.65)],
        "18": [(3, 0.9), (7, 0), (5, 1.18), (7, 0), (3, 0.9)],
        "16": [(2, 0.243), (5, 0), (2, 0.243)],
        "08": [(3, 0), (2, -2.14), (2, -1.04), (2, -2.14), (3, 0)],
        "06A": [(3, 0.27), (6, 0), (5, 0.375), (6, 0), (3, 0.27)],
        "06": [(3, 0.3), (6, 0), (3, 0.45), (6, 0), (3, 0.3)],
        "10": [(5, 0), (5, 0.39), (5, 0)],
    }.get(k, [(n, 0)])
    if k == "32" and gate:  # put portal in the last intercolumniation
        zones = [(3, 0.43), (9, 0), (3, 0.43)]
    x = end = 0
    for zi, (count, depth) in enumerate(zones):
        u = (x + count) * pitch
        if k == "32" and zi == 1:
            u = gate + 2.31
        if zi == len(zones) - 1:
            u = w.w
        left = end
        t = w.sub(left, u, -depth)
        end = u
        gap = t.w / count
        G = gate - left if gate and left < gate < u else None
        ranges = base(t, h, G, k)
        if abs(depth) > 0.02:
            for a in [0, t.w - 0.15]:
                t.box(
                    a, a + 0.15, min(0, depth), max(0, depth) + 0.15, 0, h, paint, True
                )
            t.box(
                0,
                t.w,
                min(0.01, depth),
                max(0.01, depth) + 0.15,
                h - 0.098,
                h + 0.038,
                "Roof",
            )
        z = 0
        for i, f in enumerate(fs):
            mat = "Granite" if k == "06A" and i == 0 else paint
            arch = (
                k in ["16", "26"]
                or (k in ["06", "08", "22", "18", "28", "32"] and i == 0)
                or (k == "28" and i == 1)
                or (k == "32" and i == 1 and zi == 1)
            )
            for a, d in ranges if not i else [(0, t.w)]:
                cols = count if i or not G else max(0, round((d - a) / gap))
                if not cols:
                    t.box(a, d, 0, 0.425, z, z + f, mat)
                    continue
                for j in range(cols):
                    step = (d - a) / cols
                    idx = x + j
                    cx = a + (j + 0.5) * step
                    door = i == 0 and idx in doors
                    statue = k == "32" and zi == 1 and j % 2 == 0 and i == 1
                    if k == "32" and i == 2 and zi == 1 and j % 2 == 0:
                        t.box(a + j * step, a + (j + 1) * step, 0, 0.43, z, z + f, mat)
                    else:
                        pane(
                            t,
                            a + j * step,
                            a + (j + 1) * step,
                            z,
                            z + f,
                            mat,
                            arch,
                            door,
                            True,
                            k,
                            i,
                            statue,
                        )
                    if door:
                        row["entrances_cm"].append(transform(row, t.p(cx, 0, 0)))
                    if k == "32" and i == 2 and zi == 1 and j % 2 == 0:
                        t.arc(
                            cx,
                            z + f / 2,
                            0.654,
                            0.656,
                            0.134,
                            -0.204,
                            0.03,
                            M,
                            22,
                            0,
                            2 * pi,
                        )
                        t.lathe(
                            cx,
                            -0.052,
                            [
                                (z + f / 2 - 0.273, 0.13),
                                (z + f / 2, 0.216),
                                (z + f / 2 + 0.24, 0.16),
                            ],
                            L,
                        )
                    if (i == 0 and k not in ["20", "16"]) or k == "26":
                        # Split ashlar courses at both jambs, never cover the opening.
                        N = round(f / (0.42 if k == "26" else 0.51))
                        for m in range(1, N):
                            zz = z + m * f / N
                            for s in [-1, 1]:
                                l, r = sorted(
                                    (
                                        cx + s * step * 0.498,
                                        cx
                                        + s
                                        * min(step * 0.46, 1.19 if not door else 1.43),
                                    )
                                )
                                t.box(l, r, -0.057, 0.012, zz, zz + f / N - 0.025, mat)
            z += f
            if i < len(fs) - 1:
                t.box(
                    0,
                    t.w,
                    -0.263,
                    0.08,
                    z - 0.21,
                    z + 0.047,
                    L if k != "26" else "Quay",
                )
                t.box(
                    0,
                    t.w,
                    -0.326,
                    0.054,
                    z - 0.081,
                    z + 0.084,
                    M if k != "26" else "Ashlar",
                )
        crown(t, h, True)
        if k == "32" and zi == 1:
            for i in range(count + 1):
                column(t, i * gap, -0.46, fs[0] + 0.08, h - 0.66, 0.562)
        if k == "18" and zi % 2 == 0:
            for i in range(count + 1):
                for s in [-1, 1]:
                    column(
                        t, i * gap + s * 0.412, -0.283, fs[0] + 0.07, h - 0.66, 0.301
                    )
            gable(t, t.w / 2, h + 0.093, 2.58, t.w * 0.5 + 0.32, 0.53, "Butter")
            for i in [0, count]:
                t.instance("Muse", i * gap, -0.28, h + 0.19, 0.91, 0.91, 0.875)
            if zi == 2:
                canopy(t, t.w / 2, 4.46, 5.22, 3.52)
        if k == "06A":
            for j in range(count):
                column(
                    t,
                    (j + 0.006) * gap,
                    -0.19,
                    fs[0] + 0.062,
                    h - 0.59,
                    0.386,
                    "Column",
                    True,
                )
                t.instance("Urn", j * gap, -0.047, h + 0.96)
            if zi == len(zones) - 1:
                column(t, t.w - 0.33, -0.192, fs[0], h - 0.58, 0.37, "Column", True)
            t.box(0, t.w, -0.217, 0.357, h + 0.21, h + 0.99, "Grey")
            t.box(0, t.w, -0.326, 0.376, h + 0.88, h + 1.076, M)
            if zi == 2:
                balcony(t, t.w * 0.5, fs[0] + 0.126, t.w * 0.46, 1.9, True)
        if k == "26":
            portico(t, half, fs[0] + 0.1)
            for j in range(39):
                t.arc(
                    (j + 0.5) * t.w / 39,
                    h - 1.04,
                    t.w / 78 - 0.112,
                    0.28,
                    0.112,
                    -0.21,
                    0.026,
                    "Quay",
                    9,
                )
            t.box(0, t.w, -0.095, 0.36, h + 0.21, h + 0.93, "Ashlar")
            t.box(0, t.w, -0.22, 0.47, h + 0.9, h + 1.04, "Quay")
        if k in ["24", "10"] and zi == 1:
            balcony(t, t.w / 2, fs[0] + 0.08, t.w * 0.45)
            if k == "24":
                balcony(t, t.w / 2, sum(fs[:2]) + 0.084, 3.49)
        if k == "10":
            rails(t, 0, t.w, 0.037, h + 0.22, True)
        if k == "30":
            for s in [-1, 1]:
                balcony(t, half + s * 3 * gap, sum(fs[:2]) + 0.11, 2.95)
        if k in ["14", "16", "28", "22"] and (len(zones) == 1 or zi == 1):
            balcony(
                t,
                t.w * 0.5 - (gap if k == "16" else 0),
                fs[0] + 0.085,
                3.99,
                1.84,
                k == "28",
            )
        if k == "06":
            # The north attic and tall order are visible in PastVu 2059337.
            t.box(0, t.w, -0.135, 1.02, h + 0.18, h + 2.32, "Pavilion")
            t.box(0, t.w, -0.317, 1.13, h + 2.29, h + 2.58, L)
            for j in range(count):
                cx = (j + 0.5) * gap
                t.box(
                    cx - 0.487, cx + 0.487, -0.21, -0.062, h + 0.57, h + 1.79, "Glass"
                )
                t.box(cx - 0.6, cx + 0.6, -0.241, -0.056, h + 1.78, h + 1.91, L)
                t.box(
                    cx - 0.032, cx + 0.032, -0.245, -0.17, h + 0.56, h + 1.84, "Painted"
                )
                column(
                    t, j * gap + 0.035, -0.193, fs[0] + 0.086, h - 0.64, 0.328, L, True
                )
        if k == "08" and zi == 2:
            gable(t, t.w / 2, h + 0.13, 2.18, t.w / 2 + 0.42, 0.37, paint)
        if k == "08" and zi in (1, 3):
            balcony(t, t.w / 2, fs[0] + 0.1, t.w * 0.46, 2.53)
        if k == "12":
            canopy(t, 2.5 * gap, 3.87, 1.91, 2.18)
        x += count


def hip(b, rings, h, rise):
    # Constrained Delaunay. Keep courtyards open, explicitly sample all
    # eaves and grade the pitch by distance to the nearest wall.
    from mathutils.geometry import delaunay_2d_cdt

    segments = [
        (x, y, u - x, v - y, (u - x) ** 2 + (v - y) ** 2)
        for loop in rings
        for (x, y), (u, v) in edges(loop)
        if (x, y) != (u, v)
    ]

    def inside(x, y):
        return (
            sum(
                1
                for i, j, u, v, m in segments
                if (j > y) != (j + v > y) and x < i + u * (y - j) / v
            )
            % 2
        )

    def dist(x, y):
        best = 1.0e6
        for i, j, u, v, m in segments:
            a = x - i
            c = y - j
            t = max(0, min(1, (a * u + c * v) / m))
            best = min(best, (a - t * u) ** 2 + (c - t * v) ** 2)
        return best**0.5

    pts = []
    constraints = []
    for loop in rings:
        start = len(pts)
        for (x, y), (u, v) in edges(loop):
            n = max(1, ceil(math.hypot(u - x, v - y) / 2.31))
            pts.extend((x + (u - x) * i / n, y + (v - y) * i / n) for i in range(n))
        constraints.extend((i, i + 1) for i in range(start, len(pts) - 1))
        constraints.append((len(pts) - 1, start))

    def grid(values):
        return range(math.floor(min(values) / 1.44), math.ceil(max(values) / 1.44) + 1)

    xx, yy = zip(*rings[0])
    for i in grid(xx):
        for j in grid(yy):
            x = i * 1.44
            y = j * 1.44
            if inside(x, y) and dist(x, y) > 0.72:
                pts.append((x, y))
    vs, _, fs, *_ = delaunay_2d_cdt(pts, constraints, [], 0, 0.0001)
    verts = [(x, y, h + 0.18 + rise * min(1, dist(x, y) / 8.04)) for x, y in vs]
    use = [
        f
        for f in fs
        if abs(area([verts[j][:2] for j in f])) > 0.0001
        and inside(*(sum(verts[j][i] for j in f) / 3 for i in (0, 1)))
    ]
    actual = sum(abs(area([verts[j][:2] for j in f])) for f in use)
    assert abs(actual - sum(map(area, rings))) < 0.02, (actual, sum(map(area, rings)))
    b.add(verts, use, "Roof")
    W = rings[0][1][0]
    w = b.wall()
    for i in range(max(1, round(W / 10))):
        x = (i + 0.52) * W / max(1, round(W / 10))
        y = 6.9 + i % 3
        z = h + rise + 0.89 + (i % 3) * 0.153
        w.box(x - 0.52, x + 0.52, y - 0.38, y + 0.38, h, z, "OldLime")
        w.box(x - 0.64, x + 0.64, y - 0.46, y + 0.46, z - 0.21, z - 0.03, "Granite")
        w.box(x - 0.39, x + 0.39, y - 0.26, y + 0.26, z, z + 0.034, "Iron")


def fence():
    a, b = [
        lots[k]["rings"][0][lots[k]["front"][i]] for k, i in [("06A", 1), ("06", 0)]
    ]
    r, _ = site(a, b)
    r.update(NEV_ID=None, mode="candidate", number="06G")
    g = Body()
    w = g.wall((0, 0), (r["width_m"], 0))
    x = w.w / 2
    for u in [x - 3.1, x + 3.1]:
        w.box(u - 0.56, u + 0.56, -0.56, 0.56, -0.08, 4.87, "Granite", True)
        for z in [0.07, 0.59, 4.29, 4.65]:
            w.box(u - 0.673, u + 0.673, -0.673, 0.673, z, z + 0.16, M)
        w.instance("Urn", u, 0, 4.84)
    for a, d in [(0, x - 3.66), (x + 3.66, w.w)]:
        w.box(a, d, -0.297, 0.3, -0.08, 0.64, "Granite")
        w.box(a, d, -0.18, 0.18, -0.05, 3.8, None, True)
        for j in range(1, 4):
            u = a + (d - a) * j / 4
            w.box(u - 0.264, u + 0.264, -0.264, 0.264, 0, 3.94, "Granite")
            w.instance("Urn", u, 0, 3.91, 0.73, 0.73, 0.66)
        repeat(w, "Scroll", a, d, 0, 0.62, 0.38, 1, 1, 3.09)
        for z in [0.67, 3.38]:
            w.box(a, d, -0.085, 0.085, z, z + 0.14, "Iron")
    w.arc(x, 3.97, 2.77, 0.68, 0.113, -0.104, 0.126, "Iron", 18)
    w.arc(x, 4.58, 0.48, 0.42, 0.071, -0.176, 0.176, "Bronze", 18, 0, pi * 2)
    for j in [-1, 1]:
        w.instance("Swag", x + j * 1.31, 0, 4.44)
    r["passage_cm"] = [transform(r, (x, y, 0)) for y in [-3, 3]]
    return r, g


def gallery():
    a = (125.307, -613.2706)
    b = (141.2415, -632.3336)
    r, _ = site(a, b)
    r.update(NEV_ID="PQuay", number="Link", mode="preview")
    g = Body()
    W = r["width_m"]
    w = g.wall((0, 0), (W, 0))
    for f in [w, g.wall((W, 11.59), (0, 11.59))]:
        for i in range(7):
            pane(
                f,
                i * W / 7,
                (i + 1) * W / 7,
                9.12,
                17.33,
                "Theatre",
                True,
                False,
                True,
                "Link",
                1,
            )
        crown(f, 17.33, True)
    arch_fill(w, W / 2, 2.16, 9.23, W / 2, 6.51, "Theatre", 0, 11.59)
    w.arc(W / 2, 2.16, W / 2, 6.51, 0.34, -0.143, 0.1, L, 27)
    w.box(0, W, 0, 11.59, 8.94, 9.29, "Granite", True)
    w.box(0, W, 0, 11.59, 17.27, 17.49, "Roof")
    return r, g


def generate():
    data = {}
    models = mods()
    for k in list(lots) + ["06G", "Link"]:
        r, b = fence() if k == "06G" else gallery() if k == "Link" else shell(k)
        data[k] = r
        if not b:
            continue
        r["model"] = "B" + k
        r["groups"] = b.groups
        models[r["model"]] = b
    return data, models
