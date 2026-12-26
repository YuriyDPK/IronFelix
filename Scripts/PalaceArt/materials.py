"""Install palace materials in an isolated content folder. Run through UE Python."""

from pathlib import Path
import unreal as u
import json, sys, hashlib

project = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
src = project / "Scripts/PalaceArt"
out = project / "Saved/Art"
sys.path.insert(0, str(src))
from palette import palette, gray, overrides

lib = u.EditorAssetLibrary
tools = u.AssetToolsHelpers.get_asset_tools()
edit = u.MaterialEditingLibrary
root = "/Game/Environment/PalaceArt"


def asset(path):
    return lib.load_asset(path) if lib.does_asset_exist(path) else None


def save(obj):
    assert lib.save_loaded_asset(obj, False), obj.get_name()


def textures():
    tasks = []
    for p in sorted((out / "Tiles").glob("*.png")):
        if asset(root + "/Tiles/" + p.stem):
            continue
        task = u.AssetImportTask()
        task.filename = str(p)
        task.destination_path = root + "/Tiles"
        task.automated = True
        task.save = False
        tasks.append(task)
    if tasks:
        tools.import_asset_tasks(tasks)
    images = {}
    for p in sorted((out / "Tiles").glob("*.png")):
        t = asset(root + "/Tiles/" + p.stem)
        assert t, p
        mode = p.stem.split("_")[-1]
        cfg = u.TextureCompressionSettings
        settings = {"C": cfg.TC_DEFAULT, "N": cfg.TC_NORMALMAP, "ORM": cfg.TC_MASKS}
        for key, v in [
            ("compression_settings", settings[mode]),
            ("srgb", mode == "C"),
            ("never_stream", False),
        ]:
            if t.get_editor_property(key) != v:
                t.set_editor_property(key, v)
        if any(Path(task.filename) == p for task in tasks):
            save(t)
        images[p.stem[5:]] = t
    print("PILOT_TEXTURES", len(images), len(tasks))
    return images


def master(images, name="M_PA_Masonry", code=None):
    code = code or (src / "finish.usf").read_text()
    mat = asset(root + "/" + name)
    if (
        mat
        and lib.get_metadata_tag(mat, "ArtShader")
        == hashlib.sha256(code.encode()).hexdigest()
    ):
        return mat
    if not mat:
        mat = tools.create_asset(name, root, u.Material, u.MaterialFactoryNew())
    else:
        edit.delete_all_material_expressions(mat)

    def node(typ, x, y, **attrs):
        ob = edit.create_material_expression(
            mat, getattr(u, "MaterialExpression" + typ), x, y
        )
        for k, v in attrs.items():
            ob.set_editor_property(k, v)
        return ob

    pins = {
        "PosCm": node("WorldPosition", -1200, -620),
        "ClockSec": node("Time", -1200, -830),
        "LocalUV": node("TextureCoordinate", -1200, -1020),
    }
    for i, (k, suffix, typ) in enumerate(
        [("Tile", "C", "COLOR"), ("Bump", "N", "NORMAL"), ("Packed", "ORM", "MASKS")]
    ):
        pins[k] = node(
            "TextureObjectParameter",
            -1200,
            -340 + i * 270,
            parameter_name=k,
            texture=images["Cast_" + suffix],
            sampler_type=getattr(u.MaterialSamplerType, "SAMPLERTYPE_" + typ),
        )
    pins["Paint"] = node(
        "VectorParameter",
        -1200,
        500,
        parameter_name="Paint",
        default_value=u.LinearColor(1, 1, 1, 1),
    )
    for j, (k, val) in enumerate(
        dict(
            Metres=1.0,
            Rough=0.75,
            Metal=0.0,
            Strength=0.4,
            Kind=0.0,
            Limit=0.0,
            Gray=0.59,
        ).items()
    ):
        pins[k] = node(
            "ScalarParameter", -910, 690 + j * 155, parameter_name=k, default_value=val
        )
    typ = u.CustomMaterialOutputType
    outputs = {
        "OutNormal": ("NORMAL", typ.CMOT_FLOAT3),
        "OutRough": ("ROUGHNESS", typ.CMOT_FLOAT1),
        "OutMetal": ("METALLIC", typ.CMOT_FLOAT1),
        "OutAO": ("AMBIENT_OCCLUSION", typ.CMOT_FLOAT1),
    }

    def field(obj, **attrs):
        for k, v in attrs.items():
            obj.set_editor_property(k, v)
        return obj

    expr = node(
        "Custom",
        -480,
        -100,
        description="Palace | metre projection",
        output_type=typ.CMOT_FLOAT3,
        inputs=[field(u.CustomInput(), input_name=k) for k in pins],
        code=code,
        additional_outputs=[
            field(u.CustomOutput(), output_name=k, output_type=v)
            for k, (_, v) in outputs.items()
        ],
    )
    for k, obj in pins.items():
        assert edit.connect_material_expressions(obj, "", expr, k), k
    assert edit.connect_material_property(expr, "", u.MaterialProperty.MP_BASE_COLOR)
    for k, (prop, _) in outputs.items():
        assert edit.connect_material_property(
            expr, k, getattr(u.MaterialProperty, "MP_" + prop)
        ), k
    for usage in (
        u.MaterialUsage.MATUSAGE_NANITE,
        u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES,
    ):
        edit.set_material_usage(mat, usage)
    edit.recompile_material(mat)
    lib.set_metadata_tag(mat, "ArtShader", hashlib.sha256(code.encode()).hexdigest())
    save(mat)
    print("PILOT_MASTER", mat)
    return mat


def materials():
    images = textures()
    parent = master(images)
    means = json.loads((out / "means.json").read_text())

    def make(k, limit=0, base=0.59):
        name = "MI_PA_" + k + ("_" + str(limit) if limit else "")
        params = palette[k]
        stamp = hashlib.sha256(
            str((params, limit, base, means[params[0]])).encode()
        ).hexdigest()
        mi = asset(root + "/Finishes/" + name)
        if mi and lib.get_metadata_tag(mi, "ArtPalette") == stamp:
            return
        if not mi:
            mi = tools.create_asset(
                name,
                root + "/Finishes",
                u.MaterialInstanceConstant,
                u.MaterialInstanceConstantFactoryNew(),
            )
        edit.set_material_instance_parent(mi, parent)
        tile, color, size, rough, metal, depth, kind = params
        rgb = [
            (int(color[i * 2 : i * 2 + 2], 16) / v) ** 2.2
            for i, v in enumerate(means[tile])
        ]
        assert edit.set_material_instance_vector_parameter_value(
            mi, "Paint", u.LinearColor(*rgb, 1)
        )
        for p, v in dict(
            Metres=size,
            Rough=rough,
            Metal=metal,
            Strength=depth,
            Kind=kind,
            Limit=limit,
            Gray=base,
        ).items():
            assert edit.set_material_instance_scalar_parameter_value(mi, p, float(v)), p
        for p, t in [("Tile", "C"), ("Bump", "N"), ("Packed", "ORM")]:
            assert edit.set_material_instance_texture_parameter_value(
                mi, p, images[tile + "_" + t]
            ), p
        edit.update_material_instance(mi)
        lib.set_metadata_tag(mi, "ArtPalette", stamp)
        save(mi)

    for key in palette:
        make(key)
    for idx, group in enumerate(("PQuay", "PGarden"), 1):
        for slot, key in overrides[group].items():
            make(key, idx, gray[slot])
    print("PILOT_MATERIALS_OK")


if __name__ == "__main__":
    materials()
