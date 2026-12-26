"""Hand-drawn gilded frieze lettering. X reads left to right, Y out, Z up."""

from math import hypot
from modules import Batch

# South, west, north, east. Letter forms and sources in NotesFinishes.md.
TEXT = (
    "ХРАМЪ МОЙ ХРАМЪ МОЛИТВЫ НАРЕЧЕТСЯ",
    "ЦАРЮ ЦАРСТВУЮЩИХЪ",
    "ГОСПОДИ СИЛОЮ ТВОЕЮ ВОЗВЕСЕЛИТСЯ ЦАРЬ",
    "НА ТЯ ГОСПОДИ УПОВАХОМЪ ДА НЕ ПОСТЫДИМСЯ ВО ВѢКИ",
)
WIDTH = (23.5, 13.4, 26.8, 30.5)


def _stem(x, bottom=0, top=100, width=16):
    return [
        (x, bottom, width + 11),
        (x, bottom + 6, width),
        (x, top - 6, width),
        (x, top, width + 11),
    ]


def _bowl(x, floor):
    # Right-hand lobe with swelling outside edge.
    return [
        (x, floor + 44, 9),
        (x + 30, floor + 44, 9),
        (x + 42, floor + 41, 12),
        (x + 49, floor + 34, 15),
        (x + 51, floor + 23, 18),
        (x + 49, floor + 12, 16),
        (x + 42, floor + 5, 13),
        (x + 30, floor + 2, 10),
        (x, floor + 2, 9),
    ]


def _oval(x):
    return [
        (x, 97, 9),
        (x + 13, 94, 10),
        (x + 24, 84, 14),
        (x + 30, 68, 16),
        (x + 32, 50, 18),
        (x + 30, 32, 16),
        (x + 24, 16, 14),
        (x + 13, 6, 10),
        (x, 3, 9),
        (x - 13, 6, 10),
        (x - 24, 16, 14),
        (x - 30, 32, 16),
        (x - 32, 50, 18),
        (x - 30, 68, 16),
        (x - 24, 84, 14),
        (x - 13, 94, 10),
        (x, 97, 9),
    ]


def _bar(x1, x2, z, width=9):
    return [
        (x1, z, width + 8),
        (x1 + 8, z, width),
        (x2 - 8, z, width),
        (x2, z, width + 8),
    ]


# The em square is 100 units high. Each sample specifies x, z, and full pen width.
_I = [_stem(13), _stem(74), [(15, 12, 10), (72, 88, 10)]]
_SOFT = [_stem(13), _bowl(13, 2)]
_A = [[(6, 1, 18), (12, 9, 10), (40, 99, 10)], [(38, 99, 10), (71, 9, 17), (76, 1, 24)]]
_CHARS = {
    "А": _A + [[(19, 34, 10), (59, 34, 10)]],
    "В": [_stem(13), _bowl(13, 53), _bowl(13, 2)],
    "Г": [_stem(13), _bar(8, 70, 95), [(69, 98, 11), (66, 75, 7)]],
    "Д": [
        [(13, 6, 12), (21, 27, 9), (26, 60, 10), (27, 96, 10)],
        _bar(20, 77, 95),
        _stem(67, 7),
        _bar(3, 83, 6),
        [(4, 9, 9), (1, -11, 11)],
        [(82, 9, 9), (85, -11, 11)],
    ],
    "Е": [_stem(13), _bar(11, 70, 95), _bar(12, 56, 52), _bar(11, 70, 5)],
    "З": [
        [
            (8, 74, 14),
            (12, 88, 13),
            (22, 95, 10),
            (36, 97, 9),
            (51, 93, 13),
            (59, 84, 17),
            (60, 74, 18),
            (56, 62, 15),
            (46, 55, 12),
            (30, 52, 10),
        ],
        [
            (29, 52, 10),
            (44, 51, 12),
            (57, 45, 14),
            (63, 34, 17),
            (63, 22, 18),
            (55, 10, 14),
            (42, 4, 10),
            (26, 4, 10),
            (13, 11, 14),
            (8, 23, 16),
        ],
    ],
    "И": _I,
    "Й": _I
    + [[(23, 116, 11), (33, 110, 8), (44, 108, 7), (55, 110, 8), (65, 116, 11)]],
    "К": [
        _stem(13),
        [(14, 44, 10), (32, 56, 10), (63, 93, 11), (73, 98, 16)],
        [(34, 54, 14), (64, 9, 18), (74, 3, 18)],
    ],
    "Л": [
        [
            (0, 10, 17),
            (9, 6, 14),
            (18, 9, 13),
            (24, 21, 10),
            (28, 50, 10),
            (31, 96, 10),
        ],
        _bar(21, 83, 95),
        _stem(72),
    ],
    "М": [
        _stem(11, 0, 100, 11),
        [(11, 97, 16), (50, 6, 13)],
        [(50, 6, 10), (89, 98, 10)],
        _stem(89),
    ],
    "Н": [_stem(13), _stem(74), [(14, 52, 10), (73, 52, 10)]],
    "О": [_oval(41)],
    "П": [_stem(13), _stem(74), _bar(2, 85, 95)],
    "Р": [_stem(13), _bowl(13, 53)],
    "С": [
        [
            (71, 73, 11),
            (65, 91, 15),
            (54, 96, 11),
            (39, 97, 9),
            (24, 92, 12),
            (13, 78, 16),
            (8, 60, 17),
            (8, 39, 17),
            (13, 22, 16),
            (24, 8, 12),
            (39, 3, 9),
            (54, 4, 11),
            (65, 9, 15),
            (71, 27, 11),
        ]
    ],
    "Т": [
        _stem(41),
        _bar(3, 79, 95),
        [(4, 98, 10), (0, 79, 7)],
        [(78, 98, 10), (82, 79, 7)],
    ],
    "У": [
        [(7, 99, 23), (14, 91, 16), (44, 36, 13)],
        [
            (79, 99, 17),
            (73, 91, 10),
            (39, 25, 11),
            (30, 10, 13),
            (20, 6, 15),
            (8, 12, 16),
        ],
    ],
    "Х": [
        [(8, 98, 22), (14, 90, 16), (66, 10, 16), (74, 2, 22)],
        [(74, 98, 16), (67, 91, 10), (13, 9, 10), (5, 2, 16)],
    ],
    "Ц": [_stem(13), _stem(73), _bar(3, 88, 5), [(86, 8, 10), (90, -12, 11)]],
    "Ч": [
        [
            (12, 100, 24),
            (12, 93, 16),
            (12, 67, 16),
            (15, 56, 14),
            (23, 49, 11),
            (36, 46, 10),
            (54, 47, 10),
            (72, 54, 9),
        ],
        _stem(71),
    ],
    "Щ": [
        _stem(13),
        _stem(60),
        _stem(107),
        _bar(3, 122, 5),
        [(120, 8, 10), (124, -12, 11)],
    ],
    "Ъ": [_stem(31), _bowl(31, 2), _bar(3, 42, 95), [(4, 98, 10), (1, 79, 8)]],
    "Ы": _SOFT + [_stem(94)],
    "Ь": _SOFT,
    "Ю": [_stem(13), [(14, 52, 10), (49, 52, 10)], _oval(81)],
    "Я": [
        _stem(70),
        [(83 - x, z, w) for x, z, w in _bowl(13, 53)],
        [(53, 56, 13), (18, 8, 17), (7, 3, 19)],
    ],
    "Ѣ": _SOFT + [_bar(-4, 47, 77)],
}


def _cast(batch, path, layer):
    # Faceted crown above short vertical sides. Slightly offset intersecting
    # strokes in depth so their ridges do not share coplanar faces.
    closed = path[-1] == path[0]
    if closed:
        path = path[:-1]
    outline = [
        (-1, 0),
        (1, 0),
        (1, 0.038),
        (0.79, 0.054),
        (0, 0.069),
        (-0.79, 0.054),
        (-1, 0.038),
    ]
    n = len(outline)
    points, faces = [], []
    for i, (x, z, width) in enumerate(path):
        start = path[i - 1] if i or closed else path[0]
        end = path[(i + 1) % len(path)] if closed or i + 1 < len(path) else path[-1]
        dx, dz = end[0] - start[0], end[1] - start[1]
        scale = width / (2 * hypot(dx, dz))
        for u, y in outline:
            points.append((x + u * scale * dz, y + 0.0015 * layer, z - u * scale * dx))
    for i in range(len(path) if closed else len(path) - 1):
        a, b = i * n, ((i + 1) % len(path)) * n
        for j in range(n):
            k = (j + 1) % n
            faces.append((a + j, a + k, b + k, b + j))
    if not closed:
        faces.extend(
            [tuple(reversed(range(n))), tuple(range(len(points) - n, len(points)))]
        )
    batch.add(points, faces, "Gold")


def inscription(j):
    batch = Batch()
    offset = 0
    for ch in TEXT[j]:
        if ch == " ":
            offset += 49
            continue
        start = len(batch.verts)
        for i, path in enumerate(_CHARS[ch]):
            # The breve and the separate stem of Ы each need a fixing plane.
            independent = ch in "ЙЫ" and i == len(_CHARS[ch]) - 1
            _cast(batch, path, 0 if independent else i)
        local = batch.verts[start:]
        left, right = min(p[0] for p in local), max(p[0] for p in local)
        batch.verts[start:] = [(x + offset - left, y, z) for x, y, z in local]
        offset += right - left + 14
    w = offset - 14
    bottom = min(p[2] for p in batch.verts)
    top = max(p[2] for p in batch.verts)
    batch.verts = [
        ((x / w - 0.5) * WIDTH[j], y, ((z - bottom) / (top - bottom) - 0.5) * 0.74)
        for x, y, z in batch.verts
    ]
    return batch
