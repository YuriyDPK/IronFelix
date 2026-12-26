# tile, desired median sRGB, metres, roughness, metallic, relief, treatment
palette = {
    "Winter": ("grey_plaster_03", "985f4e", 1.25, 0.78, 0, 0.32, 6),
    "WinterFrame": ("grey_plaster_03", "98604e", 1, 0.72, 0, 0.22, 6),
    "Rossi": ("grey_plaster_03", "99624f", 1.45, 0.78, 0, 0.3, 6),
    "Pavilion": ("grey_plaster_03", "cfb58b", 1.22, 0.7, 0, 0.33, 6),
    "Museum": ("grey_plaster_02", "b59d7c", 1.7, 0.79, 0, 0.22, 6),
    "OldLime": ("grey_plaster_02", "b3a080", 1.2, 0.83, 0, 0.43, 6),
    "Limestone": ("grey_plaster_03", "d4caba", 0.82, 0.73, 0, 0.3, 0),
    "Marble": ("marble_01", "cec1aa", 1.5, 0.38, 0, 0.17, 0),
    "Quay": ("granite_tile_03", "8d786e", 2.45, 0.63, 0, 0.46, 0),
    "Column": ("Grain", "824f41", 0.53, 0.32, 0, 0.13, 0),
    "Granite": ("Grain", "897972", 0.48, 0.67, 0, 0.46, 0),
    "Bronze": ("Cast", "61543d", 0.5, 0.49, 0.73, 0.33, 0),
    "Copper": ("Cast", "567067", 0.7, 0.65, 0.42, 0.3, 0),
    "Roof": ("Folds", "5c635f", 2.65, 0.58, 0.35, 0.6, 0),
    "Glass": ("Cast", "3c4850", 1, 0.14, 0.08, 0.08, 1),
    "Iron": ("Cast", "333739", 0.45, 0.56, 0.47, 0.44, 0),
    "Painted": ("Cast", "3c4746", 0.77, 0.53, 0.14, 0.29, 0),
    "Wood": ("dark_wooden_planks", "674938", 1.55, 0.65, 0, 0.38, 0),
    "Rails": ("dark_wooden_planks", "766354", 2, 0.66, 0, 0.35, 3),
    "Deck": ("dark_wooden_planks", "76624e", 2, 0.74, 0, 0.62, 8),
    "Brick": ("brick_wall_001", "924f3c", 3, 0.84, 0, 0.8, 0),
    "Sets": ("cobblestone_floor_08", "585855", 2, 0.7, 0, 0.67, 10),
    "Cobbles": ("cobblestone_02", "867f76", 2.55, 0.76, 0, 0.85, 0),
    "Square": ("cobblestone_02", "555250", 2.88, 0.75, 0, 0.64, 4),
    "Bark": ("bark_brown_02", "51443a", 1, 0.87, 0, 0.9, 0),
    "Earth": ("park_dirt", "625548", 3, 0.82, 0, 0.65, 0),
    "Grass": ("sparse_grass", "554827", 2.45, 0.9, 0, 0.32, 5),
    "River": ("Neva", "415961", 5, 0.29, 0.02, 0.3, 2),
    "Rose": ("Rose", "d7c3a5", 1, 0.75, 0, 0.93, 9),
    "TerraRose": ("Rose", "a96b56", 1, 0.73, 0, 0.95, 9),
}
houses = {
    "PWinter": "Winter",
    "PSmall": "Pavilion",
    "PNew": "Museum",
    "POld": "OldLime",
    "PStaffWest": "Rossi",
    "PStaffEast": "Rossi",
    "PStaffReturn": "Rossi",
    "PGuard": "Pavilion",
    "PTheatre": "Pavilion",
}
overrides = {
    k: dict(
        Lime=v,
        Trim="WinterFrame" if k == "PWinter" or k.startswith("PStaff") else "Limestone",
        Reveal="Glass",
        Zinc="Roof",
    )
    for k, v in houses.items()
}
overrides.update(
    PArch=dict(Lime="Rossi", Trim="WinterFrame", Zinc="Bronze"),
    PAlexander=dict(Lime="Column", Trim="Granite", Zinc="Bronze"),
    PQuay=dict(
        Lime="Square",
        Trim="Quay",
        Zinc="Iron",
        Street="Sets",
        Water="River",
        Reveal="Glass",
    ),
    PGarden=dict(Lime="Earth", Trim="Granite", Zinc="Grass", Water="River"),
    FExtVBridgePalace=dict(Lime="Painted", Trim="Quay", Zinc="Rails", Paving="Sets"),
)
gray = dict(Lime=0.59, Trim=0.76, Reveal=0.075, Zinc=0.31, Street=0.315, Water=0.17)
