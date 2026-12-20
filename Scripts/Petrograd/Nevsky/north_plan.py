"""Petrograd, late 1917. Coordinates are tangent east/north metres until export."""

from functools import lru_cache
from math import dist, floor
from geography import load, local
from castle_terrain import point

TILE = 128
BRIDGES = {
    # Two opposite parapets follow the real deck edges, not its bounding box.
    "D15": ((0, 1), (10, 9), "Михайловский мост"),
    "D16": ((0, 5), (10, 9), "1-й Инженерный мост"),
    "D17": ((0, 1), (10, 9), "Пантелеймоновский мост"),
    "D18": ((0, 1), (6, 5), "Верхний Лебяжий мост"),
    "D19": ((1, 0), (2, 3), "Нижний Лебяжий мост"),
    "D20": ((0, 1), (6, 5), "Прачечный мост"),
}


@lru_cache(None)
def source():
    return {f["id"]: f for f in load("../../../Docs/Historical/Completion_A.geojson")["features"]}


@lru_cache(None)
def survey():
    data = {}
    for f in load("expansion/survey.geojson")["features"]:
        if not f["id"].startswith("D"):
            continue
        p = f["geometry"]
        if p["type"] == "Polygon":
            data[f["id"]] = [list(map(local, r[:-1])) for r in p["coordinates"]]
        elif p["type"] == "Point":
            data[f["id"]] = local(p["coordinates"])
    return data


def signed(r):
    return sum(a * d - b * c for (a, b), (c, d) in zip(r, r[1:] + r[:1])) * 0.5


def drawing_rings(rings):
    # Reflection into the Nevsky drawing reverses winding. Wall +Y faces out.
    return [
        [point(*p) for p in (r if (signed(r) > 0) == (i == 0) else r[::-1])] for i, r in enumerate(rings)
    ]


def simple(r, tolerance=0.015):
    result = []
    for p in r:
        if not result or dist(result[-1], p) > tolerance:
            result.append(p)
    if len(result) > 1 and dist(result[0], result[-1]) < tolerance:
        result.pop()
    return result


@lru_cache(None)
def geography():
    def bank(key, count):
        r = source()[key]["geometry"]["coordinates"][0]
        if len(r) != count:
            raise ValueError(f"{key} topology changed. Review cut points.")
        return list(map(local, r))

    m, f, n, l = (
        bank(k, c) for k, c in (("r1201708", 470), ("r1201709", 345), ("r2599821", 3699), ("r2653741", 20))
    )
    # Boundaries shared by the same OSM ways. Never draw rails across a bridgehead.
    assert m[232] == f[189] and m[227] == f[194] and l[9] == m[217] and l[10] == m[218]
    assert n[1450] == f[217] and n[1463] == l[0] and n[1464] == l[1]
    land = [
        # Complete the castle island over a small underlap with the accepted southern city.
        [[(1180, -65), (1731, -65)] + f[176:190] + m[233:262]],
        [m[150:218] + l[8:0:-1] + n[1465:1530]],
        [m[218:228] + f[195:218] + n[1451:1464] + l[18:10:-1], survey()["D04"][0]],
        # East abutments must terminate on solid ground on both approaches.
        [f[218:244] + [(1820, -68), (1820, 1288), (1625, 1309)] + n[1437:1449]],
        # West end of the stable yard and the missing strip on the left bank.
        [m[285:305] + [(470, 50), (687, 50)]],
    ]
    water = [
        [m[150:305]],
        [f[175:244]],
        [n[1436:1530] + [(420, 1420), (1625, 1420)]],
        [l[:-1]],
        [survey()["D04"][0]],
    ]
    banks = [
        m[150:181],
        m[184:206],
        m[213:218],
        m[218:224],
        m[235:252],
        f[176:190],
        f[194:198],
        f[202:214],
        f[222:229],
        f[233:244],
        l[5:9],
        l[11:16],
        n[1436:1450],
        n[1450:1464],
        n[1464:1529],
    ]
    return land, water, banks


def clip(ring, tx, ty):
    """Clip the original survey to a cell. No snapping of the shoreline to a raster."""
    for axis, tile in enumerate((tx, ty)):
        for edge, sign in ((tile * TILE, 1), ((tile + 1) * TILE, -1)):
            if not ring:
                return []
            result = []
            for a, b in zip(ring[-1:] + ring[:-1], ring):
                left = sign * (a[axis] - edge) >= 0
                right = sign * (b[axis] - edge) >= 0
                if left != right:
                    t = (edge - a[axis]) / (b[axis] - a[axis])
                    p = [a[j] + t * (b[j] - a[j]) for j in (0, 1)]
                    p[axis] = edge
                    result.append(tuple(p))
                if right:
                    result.append(b)
            ring = result
    return simple(ring, 0.0003)


def tiles(rings):
    (x0, x1), (y0, y1) = [(floor(min(v) / TILE), floor(max(v) / TILE)) for v in zip(*rings[0])]
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            outer = clip(rings[0], x, y)
            if abs(signed(outer)) < 0.0001:
                continue
            holes = [clip(r, x, y) for r in rings[1:]]
            yield (x, y), [outer] + [r for r in holes if abs(signed(r)) > 0.0001]


def divide(line):
    for a, b in zip(line, line[1:]):
        cuts = {0, 1}
        for p, q in zip(a, b):
            for i in range(floor(min(p, q) / TILE) + 1, floor(max(p, q) / TILE) + 1):
                cuts.add((i * TILE - p) / (q - p))
        pts = [(a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])) for t in sorted(cuts)]
        for p, q in zip(pts, pts[1:]):
            if dist(p, q) > 0.005:
                yield tuple(floor((i + j) / 2 / TILE) for i, j in zip(p, q)), p, q


def strip(line, width, offset=0):
    """A continuous road ribbon with shared, mitred vertices at bends."""
    normals = []
    for a, b in zip(line, line[1:]):
        length = dist(a, b)
        normals.append(((a[1] - b[1]) / length, (b[0] - a[0]) / length))
    left, right = [], []
    for i, (x, y) in enumerate(line):
        a, b = normals[max(i - 1, 0)], normals[min(i, len(normals) - 1)]
        denom = max(0.65, 1 + a[0] * b[0] + a[1] * b[1])
        for side, out in ((offset + width / 2, left), (offset - width / 2, right)):
            out.append((x + (a[0] + b[0]) * side / denom, y + (a[1] + b[1]) * side / denom))
    return left + right[::-1]


def axis(*ids):
    line = []
    for k in ids:
        path = [local(v) for v in source()["w" + str(abs(k))]["geometry"]["coordinates"]]
        if k < 0:
            path.reverse()
        if line and dist(line[-1], path[0]) > 0.1:
            raise ValueError((ids, line[-1], path[0]))
        line += path[bool(line) :]
    return simple(line, 0.12)


def road_axes():
    # Width and kerb offsets are provisional. Omit contemporary traffic islands.
    return [
        ("Пантелеймоновская улица", [(1476, 545), (1489, 546)] + axis(202246653)[1:], 13),
        ("Набережная Фонтанки", axis(418623323), 12),
        ("Набережная Фонтанки", axis(-325785120, -173168380, -237297834, -534569449), 12),
        (
            "Соляной переулок",
            [(1641, 574), (1633, 641), (1617, 751), (1607, 850), (1599, 965), (1594, 1036)],
            9,
        ),
        ("Набережная Фонтанки", axis(-733958345, -466200209, -172311192, -1082134873, -418623324), 10),
        ("Замковая улица", axis(31376331), 10),
        ("Инженерная улица", axis(186743345) + axis(188179586), 13),
        (
            "Садовая улица",
            [(1297, 409), (1324, 332), (1358, 237), (1365, 213), (1369, 187), (1367, 161), (1346, 6)],
            14,
        ),
        ("Набережная Мойки", axis(31378160)[::-1] + axis(1463536255, 721749460)[1:] + [(1318, 458)], 11),
        ("Набережная Мойки", [(1325, 462), (1373, 489), (1414, 514), (1434, 534)], 11),
        ("Набережная Лебяжьей канавки", [(1291, 440), (1272, 512), (1092, 1054)], 14),
        ("Марсово поле", axis(657071613), 13),
        (
            "Миллионная улица",
            axis(31401234, 204422527, 733730962)[:-1] + [(788, 810), (880, 855), (978, 895), (1114, 957)],
            12,
        ),
        (
            "Дворцовая набережная",
            [(448, 720)]
            + axis(-685598597, -548349608, 548349416, 548349401, 4455797, 131114693, 131114692)
            + [(1116, 1070), (1128, 1075), (1208, 1112), (1320, 1161), (1334, 1167)],
            13,
        ),
        ("Суворовская площадь", [(953, 957), (977, 900)], 11),
        ("Аптекарский переулок", axis(677001370, 31388952), 9),
        ("Рыночная улица", axis(364437376), 10),
        ("Косой переулок", axis(514601753), 8),
        ("Сергиевская улица", axis(31389763), 11),
        ("Мошков переулок", axis(204422245, -9873957, -372224048), 9),
    ]


# Only individually reviewed addresses, never infer a 1917 elevation from the OSM level count.
# ID, survey, name, estimated storey heights, street rhythm, treatment, roof rise.
HOUSES = [
    ("D06", "D06", "Летний дворец Петра I", [4.35, 4.35], 3.48, "plain", 4.35),
    ("D07", "D07", "Кофейный домик", [5.7], 3.65, "arched", 1.3),
    ("D08", "D08", "Чайный домик", [5.1], 3.15, "arched", 2.25),
    ("D13", "D13", "Казармы Павловского полка", [4.9, 5.25, 4.25], 3.52, "plain", 2.75),
    ("D14", "D14", "Дом Адамини", [4.25, 5.18, 4.4], 3.32, "arched", 2.96),
    ("DMarble", "r969622", "Мраморный дворец", [5.24, 6.6, 4.75], 3.78, "order", 3.3),
    ("DService", "r1413513", "Служебный корпус Мраморного дворца", [4.6, 5.4, 4.15], 3.48, "arched", 2.7),
    ("DSaltykov", "r1361783", "Дом Салтыкова", [4.35, 5.75, 4.25], 3.38, "palace", 2.7),
    ("DBetskoy", "r1361784", "Дом Бецкого", [4.72, 5.62, 4.05], 3.74, "order", 2.96),
    ("DMarket", "r1410730", "Круглый рынок", [5.65], 3.74, "arched", 2.13),
    ("DCourtStables", "r7033683", "Придворное конюшенное ведомство", [4.9, 4.05], 4.24, "arched", 2.2),
    ("DPestel5", "r1392821", "Пантелеймоновская, 5", [4.52, 4.12, 3.98, 3.8, 3.68], 2.92, "hotel", 2.04),
    (
        "DPestel7",
        "r1392820",
        "Пантелеймоновская, 7",
        [4.4, 4.02, 3.87, 3.65, 3.65, 3.55],
        3.19,
        "gables",
        2.52,
    ),
    ("DChurch", "w96827444", "Пантелеймоновская церковь", [9.4], 4.33, "arched", 2.8),
    ("DStieglitz", "r1394028", "Музей училища барона Штиглица", [6.18, 7.65], 4.0, "arched", 2.63),
    ("DSalt", "r18231936", "Соляной городок", [6.6], 5.19, "arched", 2.4),
    ("DSaltSchool", "r14136608", "Соляной переулок, 13", [5.6, 5.7], 3.89, "arched", 2.83),
    ("DLaw", "r1394710", "Училище правоведения", [4.52, 5.28, 4.0], 3.33, "palace", 2.81),
    ("DNewMichael", "r17343294", "Ново-Михайловский дворец", [5.3, 6.23, 4.7], 3.67, "palace", 3.1),
    ("DMil04", "r17339774", "Главная аптека", [4.5, 5.2, 4.45], 3.51, "order", 2.56),
    ("DMil06", "r1421498", "Запасной дворец", [4.58, 5.34, 4.18], 3.65, "palace", 2.92),
    ("DMil07", "w98932262", "Миллионная, 7", [4.55, 5.27, 4.34], 3.35, "gables", 2.68),
    ("DMil07Quay", "w98932259", "Дом Громова", [5.03, 5.39, 4.31], 3.91, "palace", 2.86),
    ("DMil08", "w99310276", "Дом Глинки-Маврина", [4.56, 4.91, 4.21], 3.19, "arched", 2.58),
    ("DMil09", "w98940061", "Дом Бортнянского", [4.16, 4.6, 4.14], 3.06, "gables", 2.37),
    ("DMil10", "r1422277", "Дом Штакеншнейдеров", [4.3, 4.95, 4.01, 3.68], 3.24, "hotel", 2.37),
    ("DMil11", "r1417762", "Миллионная, 11", [4.68, 5.25, 4.2], 3.42, "order", 2.52),
    (
        "DMil11Quay",
        "r1417763",
        "Миллионная, 11 · корпус со стороны Невы",
        [4.81, 5.48, 4.22],
        3.7,
        "palace",
        3.2,
    ),
    ("DMil12", "r1422278", "Дом Петровых", [4.6, 4.55, 3.98, 3.79, 3.53], 3.26, "arched", 2.18),
    ("DMil13", "w98945339", "Дом Чевкина", [4.45, 4.96, 4.11], 3.12, "gables", 2.12),
    ("DMil14", "w99315503", "Особняк Гинцбурга", [5.08, 5.47], 3.7, "palace", 4.34),
    ("DMil15", "w98945340", "Дом Д. П. Салтыковой", [4.15, 4.78, 4.16], 3.2, "hotel", 2.64),
    ("DMil16", "w99318932", "Дом Штакельберг", [4.56, 5.08, 4.23, 3.72], 3.49, "palace", 2.18),
    ("DMil17", "r22661552", "Дом Английского собрания", [4.75, 4.65, 4.25, 4.16, 3.95], 3.27, "hotel", 2.7),
    ("DMil19", "w99028173", "Шталмейстерский корпус", [4.85, 4.93, 4.24], 3.47, "arched", 2.7),
    ("DMil21", "r17343293", "Дом Барятинских", [4.23, 5.1, 4.25], 3.2, "gables", 2.69),
]


@lru_cache(None)
def outline(ref):
    if ref.startswith("D"):
        return survey()[ref]
    obj = source()[ref]
    if obj["properties"]["coverage"] > 0.1 or obj["geometry"]["type"] != "Polygon":
        raise ValueError(f"{ref} overlaps an accepted building or needs review")
    return [simple(list(map(local, r[:-1]))) for r in obj["geometry"]["coordinates"]]


PASSAGES = {
    # Two explicitly paired mouths. Contemporary surveyed axes, not a historical traffic claim.
    "DSaltykov": (1113196348, 1113196349),
    "DService": (940152128,),
    "DMil12": (906291849,),
    "DMil04": (254165429,),
}


def garden_point(u, v):
    return 1327 + 0.944 * u - 0.33 * v, 500 + 0.33 * u + 0.944 * v


def walks():
    # Keep a free loop around the Carp Pond and leave openings at both ends.
    for u, a, b, width in (
        (0, -16, 591, 4),
        (43, 81, 598, 7),
        (88, 7, 601, 5),
        (132, 132, 604, 4),
        (175, 317, 609, 4),
    ):
        yield garden_point(u, a), garden_point(u, b), width
    for v, b in (
        (3, 86),
        (83, 123),
        (150, 135),
        (228, 158),
        (315, 179),
        (399, 193),
        (458, 210),
        (511, 207),
        (555, 201),
        (587, 185),
    ):
        yield garden_point(0, v), garden_point(b, v), 4
    yield garden_point(86, 13), garden_point(112, 12), 4
    yield garden_point(175, 556), garden_point(197, 565), 4
