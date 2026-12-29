"""An explicitly hypothetical three-storey factory counting house inside the sheet B shell."""


def interior(Part, block, pole, solo, text_mesh):
    wood, oak, metal, paper = "Board", "Wood", "Iron", "Painted"
    floor = solo("D_Floors")
    trim = Part("D_Opening")
    partition = Part("D_Office")
    stairs = Part("D_Stair")
    table = Part("D_Desk")
    records = Part("D_Archive")
    bench = Part("D_Seat")
    lamp = Part("D_Pendant")

    def slab(x, y, a, b, z, mat=oak):
        block(floor, (x + a) / 2, (y + b) / 2, z - 0.188, a - x, b - y, 0.188, mat, True)

    # Ground reception and clear central corridor. Two straight flights
    # occupy different floor openings with full-width return landings.
    slab(14.2, 22.72, 83.8, 43.28, 0.18)
    for x, z in [(39, 3.66), (53, 7.14)]:
        slab(14.2, 22.72, 83.8, 28.12, z)
        slab(14.2, 30.68, 83.8, 43.28, z)
        slab(14.2, 28.12, x, 30.68, z)
        slab(x + 6.8, 28.12, 83.8, 30.68, z)
        stairs.put(x, 29.4, z - 3.48)
        block(floor, x - 0.05, 29.4, z, 0.096, 2.52, 1.08, None, True)
        block(floor, x - 0.05, 29.4, z + 1, 0.13, 2.61, 0.12, oak)
        for i in range(9):
            pole(floor, x - 0.05, 28.2 + 0.302 * i, z, 1.02, 0.037, metal)
        for y in (28.06, 30.74):
            block(floor, x + 3.4, y, z, 6.91, 0.132, 1.03, None, True)
            block(floor, x + 3.4, y, z + 1.01, 6.97, 0.146, 0.11, oak)
            for i in range(21):
                pole(floor, x + i * 0.34, y, z, 1.03, 0.026, metal)
    slab(14.2, 22.72, 83.8, 43.28, 10.69, "Mortar")
    for j in range(20):
        top = (j + 1) * 0.174
        block(stairs, 0.17 + j * 0.34, 0, top - 0.197, 0.34, 2.54, 0.197, "Stone", True)
        block(stairs, j * 0.34 + 0.029, 0, top - 0.056, 0.105, 2.551, 0.057, "Mortar")
        for side in (-1, 1):
            pole(stairs, 0.147 + j * 0.34, 1.137 * side, top, 0.96, 0.029, metal)
            block(stairs, 0.17 + j * 0.34, side * 1.215, top, 0.34, 0.11, 0.941, None, True)
    for s in (-1, 1):
        stairs.bar((0.04, s * 1.137, 1.08), (6.8, s * 1.137, 4.535), 0.097, 0.105, oak)
        stairs.bar((0.015, s * 1.123, -0.13), (6.8, s * 1.123, 3.342), 0.155, 0.24, wood)
    # Each 9 m bay opens onto the corridor through a 1.94 m door.
    for s in (-1, 1):
        for z, h, m in [(0, 0.924, wood), (0.924, 2.376, "Mortar")]:
            block(partition, s * 2.735, 0, z, 3.53, 0.174, h, m)
        block(partition, s * 2.735, 0, 0.01, 3.53, 0.182, 3.26, None, True)
        for z in (0.035, 0.896):
            block(partition, s * 2.735, 0, z, 3.53, 0.243, 0.106, oak)
        block(trim, s * 0.986, 0, 0, 0.124, 0.248, 2.571, oak)
        for side in (-1, 1):
            block(trim, s * 1.074, side * 0.126, 0, 0.13, 0.057, 2.72, wood)
    block(trim, 0, 0, 2.543, 2.27, 0.263, 0.165, oak)
    block(trim, 0, 0, 2.701, 2.126, 0.19, 0.61, "Mortar", True)
    block(partition, 4.45, 3.892, 0, 0.174, 7.6, 3.311, "Mortar", True)
    block(partition, 4.45, 3.892, 0.015, 0.211, 7.6, 0.982, wood)
    # Furniture including inkwell, blotter, ledger stacks, bound folios and drawers.
    block(table, 0, 0, 0, 1.91, 0.92, 0.794, None, True)
    block(table, 0, 0, 0.762, 2.067, 1.011, 0.088, oak)
    for s in (-1, 1):
        block(table, 0.697 * s, 0, 0.078, 0.561, 0.837, 0.688, wood)
        for j in range(3):
            block(table, 0.697 * s, -0.428, 0.127 + 0.199 * j, 0.507, 0.064, 0.175, oak)
            block(table, 0.697 * s, -0.475, 0.202 + 0.199 * j, 0.135, 0.064, 0.032, "Bronze")
    block(table, 0, 0, 0.854, 0.881, 0.71, 0.019, "Leather")
    for i in range(7):
        block(table, -0.56 + i * 0.018, 0.14, 0.863 + 0.018 * i, 0.413, 0.48, 0.015, paper)
    block(table, 0.127, 0, 0.875, 0.364, 0.487, 0.012, paper)
    pole(table, 0.634, 0.142, 0.851, 0.13, 0.084, "Oil")
    table.bar((0.618, 0.139, 0.938), (0.743, 0.203, 1.182), 0.013, 0.018, oak)
    for y in (-0.24, 0.24):
        for x in (-0.235, 0.235):
            block(bench, x, y, 0, 0.065, 0.067, 1.036 if y < 0 else 0.49, oak)
    block(bench, 0, 0, 0.45, 0.573, 0.586, 0.074, wood)
    block(bench, 0, -0.24, 0.741, 0.52, 0.085, 0.244, wood)
    block(bench, 0, 0, 0, 0.53, 0.56, 0.854, None, True)
    block(records, 0, 0.21, 0, 2.23, 0.085, 2.432, wood)
    block(records, 0, 0, 0, 2.22, 0.55, 2.43, None, True)
    for x in (-1.085, 0, 1.085):
        block(records, x, 0, 0, 0.077, 0.557, 2.451, oak)
    for j in range(6):
        block(records, 0, 0, 0.042 + 0.467 * j, 2.22, 0.557, 0.066, oak)
        for i in range(13):
            if (i + j) % 9 == 0:
                continue
            x = -0.991 + i * 0.163
            if abs(x) < 0.096:
                continue
            block(
                records,
                x,
                -0.044,
                0.108 + 0.467 * j,
                0.141,
                0.373,
                0.319 + 0.021 * ((i + 2 * j) % 4),
                ["Leather", "Board", "Pine", "Clinker"][(i + j) % 4],
            )
            block(records, x, -0.237, 0.186 + 0.467 * j, 0.103, 0.015, 0.068, paper)
    pole(lamp, 0, 0, 0, 0.199, 0.151, "Glow", 12)
    pole(lamp, 0, 0, 0.086, 0.173, 0.341, "Painted", 20, 0.094)
    pole(lamp, 0, 0, 0.235, 0.508, 0.024, metal)
    for story in range(3):
        z = 0.18 + 3.48 * story
        for i, x in enumerate((22, 31, 40, 49, 58, 67, 76)):
            if story > 0 or i != 3:
                partition.put(x, 35.22, z)
                trim.put(x, 35.22, z)
                table.put(x + 1.21, 39.717, z, 180 if i % 2 else 0)
                bench.put(x + 1.21, 39.717 + (-1 if i % 2 == 0 else 1), z, 180 if i % 2 else 0)
                records.put(x - 2.198, 42.608, z)
                lamp.put(x, 39.42, z + 2.55)
            else:
                block(floor, 53.45, 39.16, z, 0.171, 7.69, 3.31, "Mortar", True)
            if i in (0, 1, 6):
                partition.put(x, 31.28, z, 180)
                trim.put(x, 31.28, z, 180)
                table.put(x - 1.11, 26.8, z)
                bench.put(x - 1.11, 25.79, z)
                records.put(x + 2, 23.42, z, 180)
                lamp.put(x, 26.64, z + 2.55)
            if i % 2:
                lamp.put(x, 33.2, z + 2.55)
        for x in (35.52, 71.48):
            block(floor, x, 26.855, z, 0.17, 8.02, 3.31, "Mortar", True)
    for x in (43, 55):
        records.put(x, 23.46, 0.18, 180)
    block(floor, 49, 35.9, 3.163, 3.3, 0.145, 0.431, "Board")
    # Interior lamp backs and a framed counter for the records clerk.
    counter = solo("D_Counter", 59, 36.57, 0.18)
    block(counter, 0, 0, 0, 2.17, 0.57, 1.08, wood, True)
    block(counter, 0, 0, 1.055, 2.31, 0.76, 0.105, oak)
    for j in range(4):
        block(counter, j * 0.54 - 0.811, -0.3, 0.144, 0.461, 0.066, 0.788, oak)
