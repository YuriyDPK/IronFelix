"""Private material family. Keep M_PA_Masonry and its existing texture sets unchanged."""

import materials as shared
import types

root = "/Game/Environment/PalaceArt"
dest = root + "/Avenue1917"
folder = dest + "/Materials"
edit = u.MaterialEditingLibrary
tools = u.AssetToolsHelpers.get_asset_tools()


def named(p):
    ob = lib.load_asset(p)
    assert ob, p
    return ob


def sha(value):
    return hashlib.sha256(value).hexdigest()


code = (src / "surface.usf").read_text()
version = sha(code.encode())[:10]
# Build the same PA graph in a private folder with a separate pixel function.
shader_name = "M_AV17_Frontage_" + version


def maps(tile):
    return {
        tile + "_" + suffix: named(root + "/Tiles/T_PA_" + tile + "_" + suffix)
        for suffix in ("C", "N", "ORM")
    }


if not lib.does_asset_exist(folder + "/" + shader_name):
    assert mode == "apply"
    make = types.FunctionType(shared.master.__code__, dict(vars(shared), root=folder))
    shader = make(maps("Cast"), shader_name, code)
else:
    shader = named(folder + "/" + shader_name)
assert lib.get_metadata_tag(shader, "ArtShader") == sha(code.encode())
means = read(src / "survey.json")["means"]
made = {}


def finish(
    label,
    hexcolor,
    kind=0,
    rough=0.77,
    height=0.42,
    breadth=1.38,
    depth=0.34,
    period=1.52,
):
    tile = (
        "Cast" if 4 <= kind <= 7 else "Grain" if kind in (2, 3) else "grey_plaster_02"
    )
    if tile == "Grain":
        period = 0.67
    if tile == "Cast":
        depth = 0.045
    params = dict(
        Metres=period,
        Rough=rough,
        Metal=0.09 if tile == "Cast" else 0.0,
        Strength=depth,
        Kind=kind,
        Limit=height,
        Gray=breadth,
    )
    ident = sha(repr([version, params, tile, hexcolor, means[tile]]).encode())[:10]
    name = "MI_AV17_" + label + "_" + ident
    path = folder + "/" + name
    if lib.does_asset_exist(path):
        mat = named(path)
    else:
        assert mode == "apply"
        mat = tools.create_asset(
            name,
            folder,
            u.MaterialInstanceConstant,
            u.MaterialInstanceConstantFactoryNew(),
        )
        edit.set_material_instance_parent(mat, shader)
        color = [
            (int(hexcolor[i * 2 : i * 2 + 2], 16) / v) ** 2.2
            for i, v in enumerate(means[tile])
        ]
        assert edit.set_material_instance_vector_parameter_value(
            mat, "Paint", u.LinearColor(*color, 1)
        )
        for k, v in params.items():
            assert edit.set_material_instance_scalar_parameter_value(mat, k, float(v))
        textures = maps(tile)
        for k, ext in [("Tile", "C"), ("Packed", "ORM"), ("Bump", "N")]:
            assert edit.set_material_instance_texture_parameter_value(
                mat, k, textures[tile + "_" + ext]
            )
        edit.update_material_instance(mat)
        lib.set_metadata_tag(mat, "AV17", ident)
        shared.save(mat)
    assert lib.get_metadata_tag(mat, "AV17") == ident
    made[label] = mat
    return mat


def pa(label):
    return named(root + "/Finishes/MI_PA_" + label)


light = finish("Curtains", "778492", 4, 0.21)
shop = finish("Showcase", "728a98", 5, 0.2)
bank = finish("Blind", "6e8185", 6, 0.21)
lining = finish("Salon", "919ca2", 7, 0.25)
stone = finish("Serdobol", "767673", 2, 0.73, 0.495, 1.52, 0.62)
baseRock = finish("SerdobolBase", "595b59", 2, 0.75, 0.555, 1.22, 0.72)
red = finish("Junker", "9c645a", 2, 0.49, 0.59, 1.65, 0.43)
polished = finish("Polished", "73433c", 3, 0.34, 0.68, 2, 0.19)
trim = finish("Cream", "d8ccb4", 0, 0.71, depth=0.25)
plinth = finish("Foot", "756259", 2, 0.54, 0.39, 1.15, 0.42)
dressed = finish("HotelStone", "9b8071", 2, 0.63, 0.53, 1.34, 0.53)
granite = finish("Embassy", "885348", 2, 0.69, 0.66, 1.57, 0.61)
column = finish("Turned", "815248", 3, 0.37, 1.2, 1.45, 0.21)
orders = finish("Lions", "e5d7ba", 0, 0.74)
coats = dict(
    I02=finish("Palace", "c6ae91", 1, 0.71, 0.486),
    I07=finish("Ministry", "d1b078", 1, 0.76, 0.51),
    I08=finish("Hotel", "c3ae93", 8, 0.77, 0.53),
    I09=finish("Angleterre", "b3947a", 1, 0.8, 0.433),
    I10=granite,
)
secondary = [
    finish("Block" + str(i), rgb, 1, 0.78, h)
    for i, (rgb, h) in enumerate(
        [
            ("baa283", 0.405),
            ("b7ac99", 0.49),
            ("c7947a", 0.435),
            ("a7a48a", 0.45),
            ("c5ab8e", 0.42),
        ]
    )
]


def table(k):
    return dict(
        Facade=coats.get(k, trim),
        Order={"I07": orders, "I10": granite, "I08": dressed}.get(k, trim),
        Lights=bank if k == "I10" else light,
        Zinc=pa("Roof"),
        Sash=pa("Painted"),
        Dressed=dressed if k == "I08" else granite,
        Bronze=pa("Bronze"),
        Polished=column,
        Oak=pa("Wood"),
        Curtain=lining,
    )


west = read(repo / "Scripts/PalaceArt/NevskyWest/finishes.json")
west_coats = {
    k: finish(k, v[1], 1, 0.799, h, depth=0.4, period=period)
    for (k, h, period) in [
        ("Honey", 0.395, 1.7),
        ("Linen", 0.43, 1.3),
        ("Rose", 0.39, 1.23),
        ("Sage", 0.51, 1.52),
        ("Corn", 0.46, 1.41),
        ("Moss", 0.372, 1.31),
        ("Sand", 0.47, 1.22),
        ("Pearl", 0.44, 1.61),
        ("Umber", 0.49, 1.6),
        ("Salmon", 0.43, 1.72),
        ("Ochre", 0.42, 1.41),
    ]
    for v in [west[k]]
}
west_coats.update(Rock=stone, Rustic=baseRock, Rapakiwi=red, Polish=polished)
dump("materials", {k: m.get_path_name() for k, m in made.items()})
