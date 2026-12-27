"""Import only new, content-addressed surface meshes. No writes to the original material library."""

import json, sys, hashlib
from pathlib import Path
import unreal as u

src = Path(__file__).parent
sys.path.insert(0, str(src.parent))
import materials as m

lib, asset, save, edit = m.lib, m.asset, m.save, m.edit
root = m.root + "/City"
out = m.project / "Saved/FullCity/Fbx"
models = json.loads((m.project / "Docs/Historical/FullCity/Streets.json").read_text())[
    "tiles"
]


def master(images, name, code):
    folder = root
    tools = m.tools
    mat = asset(folder + "/" + name)
    if (
        mat
        and lib.get_metadata_tag(mat, "ArtShader")
        == hashlib.sha256(code.encode()).hexdigest()
    ):
        return mat
    if not mat:
        mat = tools.create_asset(name, folder, u.Material, u.MaterialFactoryNew())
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
    pins["BankUV"] = node("TextureCoordinate", -1200, -1210, coordinate_index=1)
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
    print("CI_MASTER", mat)
    return mat


def finishes():
    # Keep the pilot shader graph intact; add the extra UV pin to this isolated graph only.
    def tex(k):
        a = asset(m.root + "/Tiles/T_PA_" + k)
        assert a, k
        return a

    means = json.loads((m.out / "means.json").read_text())
    shader = (
        (src.parent / "finish.usf")
        .read_text()
        .replace("float mask=1;", (src / "winter.usf").read_text() + "\nfloat mask=1;")
    )
    parent = master(
        {"Cast_" + k: tex("Cast_" + k) for k in ["C", "N", "ORM"]},
        "M_CI17_Bank",
        shader,
    )
    result = {}
    for k, (base, color, size, rough, relief, mode) in {
        "Setts": ("Sets", "646163", 1.8, 0.58, 0.91, 15),
        "Cobbles": ("Square", "797875", 2.24, 0.68, 0.84, 15),
        "EndGrain": ("Wood", "6e5e51", 1.08, 0.61, 0.32, 16),
        "Walk": ("Quay", "978d83", 2.15, 0.59, 0.48, 17),
        "Kerb": ("Granite", "988780", 0.83, 0.56, 0.63, 18),
        "Rille": ("Granite", "615a56", 0.44, 0.45, 0.5, 15),
        "Lane": ("Square", "84766b", 2.45, 0.65, 0.67, 15),
        "Apron": ("Sets", "676565", 1.8, 0.58, 0.91, 15),
        "Neva": ("River", "45646c", 4.72, 0.24, 0.31, 2),
    }.items():
        name = "MI_CI17_" + k
        tile = m.palette[base][0]
        mi = asset(root + "/" + name) or m.tools.create_asset(
            name,
            root,
            u.MaterialInstanceConstant,
            u.MaterialInstanceConstantFactoryNew(),
        )
        rev = hashlib.sha256(
            repr((tile, color, size, rough, relief, mode, means[tile])).encode()
        ).hexdigest()
        if lib.get_metadata_tag(mi, "CityFinish") != rev:
            edit.set_material_instance_parent(mi, parent)
            rgb = [
                (int(color[i * 2 : i * 2 + 2], 16) / v) ** 2.2
                for i, v in enumerate(means[tile])
            ]
            assert edit.set_material_instance_vector_parameter_value(
                mi, "Paint", u.LinearColor(*rgb, 1)
            )
            for p, v in dict(
                Metres=size, Rough=rough, Metal=0, Strength=relief, Kind=mode
            ).items():
                assert edit.set_material_instance_scalar_parameter_value(
                    mi, p, float(v)
                ), p
            for p, t in [("Tile", "C"), ("Bump", "N"), ("Packed", "ORM")]:
                assert edit.set_material_instance_texture_parameter_value(
                    mi, p, tex(tile + "_" + t)
                ), p
            edit.update_material_instance(mi)
            lib.set_metadata_tag(mi, "CityFinish", rev)
            save(mi)
        result[k] = mi
    return result


def load():
    finishes_by_key = finishes()
    jobs = []
    for name, row in models.items():
        if asset(row["path"]):
            continue
        task = u.AssetImportTask()
        task.filename = str(out / row["file"])
        task.destination_path = row["path"].rsplit("/", 1)[0]
        task.destination_name = name
        ui = u.FbxImportUI()
        ui.automated_import_should_detect_type = False
        ui.mesh_type_to_import = u.FBXImportType.FBXIT_STATIC_MESH
        ui.import_as_skeletal = ui.import_animations = ui.import_materials = (
            ui.import_textures
        ) = False
        ui.import_mesh = True
        cfg = ui.static_mesh_import_data
        cfg.combine_meshes = cfg.auto_generate_collision = (
            cfg.generate_lightmap_u_vs
        ) = False
        cfg.transform_vertex_to_absolute = cfg.convert_scene = True
        cfg.normal_import_method = u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
        task.options = ui
        task.automated = True
        task.save = False
        jobs.append(task)
    if jobs:
        m.tools.import_asset_tasks(jobs)
    for name, row in models.items():
        mesh = asset(row["path"])
        assert mesh, (name, lib.list_assets(row["path"].rsplit("/", 1)[0]))
        if lib.get_metadata_tag(mesh, "CityTile") == row["hash"]:
            continue
        slots = [
            str(s.get_editor_property("material_slot_name"))
            for s in mesh.get_editor_property("static_materials")
        ]
        assert sorted(slots) == row["slots"], (name, slots, row["slots"])
        for i, k in enumerate(slots):
            mesh.set_material(i, finishes_by_key[k])
        if row["collision"]:
            body = mesh.get_editor_property("body_setup")
            body.modify()
            body.set_editor_property(
                "collision_trace_flag", u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
            )
        lib.set_metadata_tag(mesh, "CityTile", row["hash"])
        save(mesh)
    print("CITY_TILES", len(models), len(jobs))
