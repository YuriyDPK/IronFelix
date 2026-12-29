"""Drawing coordinates in metres, all transforms go through pf_common.world."""

import math

# Key, entrance x, central aisle y, number of 6 m bays, span, roof.
shops = [
    ("Machine", 108, 82, 20, 30, "bow"),
    ("Smith", 108, 164, 16, 24, "ridge"),
    ("Foundry", 114, 250, 22, 36, "lantern"),
]
# Starting centre and physical travel in the bay between pendants and flues.
cranes = {"Machine": (128.42, 6.38), "Smith": (133.19, 2.67), "Foundry": (134.28, 4.03)}
basins = [(357, 161, 608, 171), (330, 255, 531, 265)]
crossings = [(406, 416), (472, 493)]
gate = 82
sites = [
    ("Roll", 297, 136, 30, 42),
    ("Wagon", 276, 285, 23, 30),
    ("Repair", 329, 65, 21, 24),
    ("Boiler", 270, 171, 13, 24),
    ("Pattern", 54, 326, 12, 24),
    ("Store", 153, 333, 17, 18),
    ("Shed", 300, 334, 14, 18),
    ("Warehouse", 555, 340, 19, 30),
    ("Steel", 542, 240, 24, 36),
    ("Timber", 602, 82, 15, 24),
    ("Coal", 594, 144, 12, 18),
    ("Spares", 291, 26, 14, 18),
    ("Dispatch", 82, 369, 13, 18),
    ("Tool", 60, 259, 5, 18),
    ("Fitting", 423, 311, 9, 24),
    ("RepairWest", 543, 282, 10, 24),
    ("Dry", 600, 40, 9, 18),
    ("BoilerWest", 534, 138, 7, 30),
    ("Storage", 143, 26, 17, 18),
    ("CastStore", 303, 242, 14, 18),
]
# The church parcel around (-125,270) is a holdout.
homes = []
for j, y in enumerate([20, 62, 107, 148, 191, 232, 305, 356]):
    for i, x in enumerate([-50, -113, -176]):
        if (i, j) in ((0, 1), (0, 3), (1, 5), (2, 6)):
            continue
        homes.append((x, y, (i + j * 2) % 4))
routes = [
    ("Entry", -23, 82, 121, 82),
    ("LatheAisle", 111, 82, 219, 82),
    ("ForgeAisle", 103, 164, 196, 164),
    ("Casting", 105, 250, 238, 250),
    ("CrossRail", 97, 65, 97, 286),
    ("Loading", 131, 188, 259, 188),
    ("Highway", -4, 22, -4, 150),
    ("Market", -79, 75, -79, 191),
    ("Backyard", -190, 82, -23, 82),
    ("Boilers", 263, 173, 263, 280),
    ("Crossings", 487, 112, 487, 317),
]
office_routes = [
    ("OfficeEntry", 49, 51, 49, 33),
    ("OfficeHall", 18, 33, 80, 33),
    ("StairUp", 36.85, 29.4, 65, 29.4),
    ("StairDown", 65, 29.4, 36.85, 29.4),
    ("Accounts", 30.6, 32.74, 30.6, 40.86),
]
tests = [r[1:] for r in routes + office_routes] + [
    (12, 82, 12, 86),
    (33, 86, 33, 197),
    (104, 82, 104, 252),
    (240, 82, 240, 158),
    (255, 164, 255, 255),
    (100, 116, 249, 116),
    (32, 205, 470, 205),
    (100, 308, 265, 308),
    (-69, 14, -69, 200),
    (-145, 20, -145, 194),
    (482, 205, 594, 205),
    (7, 82, 7, 181),
    (-192, 209, -30, 209),
    (-189, 170, -32, 170),
    (75, 4, 451, 4),
    (225, 425, 444, 425),
    (552, 400, 679, 400),
]
for _, x, y, n, w, _ in shops:
    tests += [(x + 3, y + off, x + 6 * n - 3, y + off) for off in (-2.2, 2.2)]


def pedestrian_tracks():
    from crew import stations

    return [(*pts[0], *pts[-1]) for _, _, _, _, pts in stations]


tracks = tests
barriers = [
    (9, 65, 22, 65, 1.3),
    (14, 81, 14, 76, 1.4),
    (43, 49, 43, 35, 1.1),
    (117, 82, 117, 76, 1.04),
    (116, 164, 116, 159, 1.4),
    (126, 250, 126, 244, 1.35),
    (114, 66, 114, 71, 1.4),
    (-78, 107, -50, 107, 1.4),
    (322, 111, 322, 120, 1.3),
    (276, 189, 276, 175, 1.5),
    (499, 157, 499, 166, 1.1),
    (265, 47, 274, 47, 1.22),
    (40, 33, 40, 30, 4.3),
    (31.7, 38, 33.2, 40.7, 0.76),
]


def ground(x, y):
    if 14.2 <= x <= 83.8 and 22.72 <= y <= 43.28:
        if 28.12 < y < 30.68:
            return 0.18 + 0.174 * sum(
                max(0, min(20, 1 + math.floor((x - start) / 0.34))) for start in (39, 53)
            )
        return 0.18
    for _, a, b, n, w, _ in shops:
        if a <= x <= a + 6 * n and abs(y - b) < w * 0.5:
            return 0.18
    return 0.12


def samples():
    for i, (x, y, a, b) in enumerate(tracks + pedestrian_tracks()):
        n = max(1, math.ceil(2.5 * math.hypot(a - x, b - y)))
        for j in range(n + 1):
            p = x + (a - x) * j / n
            q = y + (b - y) * j / n
            yield i, p, q, ground(p, q)


views = {
    "Panorama": (-169, -113, 253, 233, 200, 7),
    "Survey": (254, 156, 642, 254, 178, 0),
    "Gate": (-14, 77, 2.7, 16, 82, 4.2),
    "Front": (65, 60, 2.7, 117, 84, 6),
    "Siding": (242, 211, 2.7, 324, 199, 5),
    "Boiler": (241, 144, 2.65, 281, 163, 14),
    "Machine": (112, 81, 2.26, 140, 80, 3.55),
    "Turning": (115.6, 79.7, 2.02, 117, 77.52, 1.39),
    "Steam": (124, 85, 2.33, 128, 90, 2.1),
    "Smith": (112, 166, 2.46, 136, 163, 3.29),
    "Hearth": (115, 165.1, 2.31, 118, 170, 1.7),
    "Foundry": (120, 248, 2.4, 157, 251, 4.5),
    "Court": (-124, 81, 2.28, -80, 91, 3.4),
    "Shops": (-9, 113, 2.25, -34, 99, 3.21),
    "OfficeDoor": (50.7, 54, 2.1, 49, 43, 3.8),
    "OfficeDesk": (30.35, 37.57, 1.22, 32.3, 40.5, 1.34),
    "OfficeStairs": (37.72, 29.49, 1.21, 43.72, 29.41, 3.57),
    "Canal": (497, 253, 3.25, 451, 260, 2.92),
}
