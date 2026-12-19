"""UE Python commandlet. Reuse existing assets, never replace edited packages."""
import json
from pathlib import Path
import unreal as u

src = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir())) / 'Auto/Parts'
root = '/Game/Vehicles/RussoBalt'
lib = u.EditorAssetLibrary
tools = u.AssetToolsHelpers.get_asset_tools()
edit = u.MaterialEditingLibrary

def load(folder, name, filename, opts=None):
    path = root+'/'+folder
    if lib.does_asset_exist(path+'/'+name):
        return lib.load_asset(path+'/'+name)
    task = u.AssetImportTask()
    task.filename = str(src/filename)
    task.destination_name = name
    task.destination_path = path
    task.automated = True
    task.save = False
    task.replace_existing = False
    if opts:
        task.options = opts
    tools.import_asset_tasks([task])
    obj, = task.get_objects()
    if obj.get_name()!=name:
        raise RuntimeError(obj.get_path_name())
    return obj

mat_path = root+'/M_C24'
if lib.does_asset_exist(mat_path):
    mat = lib.load_asset(mat_path)
else:
    mat = tools.create_asset('M_C24',root,u.Material,u.MaterialFactoryNew())
    mat.set_editor_property('two_sided',True)
    for i,(suffix,key,pin) in enumerate([
        ('','BaseColor',u.MaterialProperty.MP_BASE_COLOR),
        ('_normal','Normal',u.MaterialProperty.MP_NORMAL),
        ('_metallic','Metallic',u.MaterialProperty.MP_METALLIC),
        ('_roughness','Roughness',u.MaterialProperty.MP_ROUGHNESS)]):
        t=load('Textures','T_C24_'+key,'RB'+suffix+'.png')
        if i:
            t.set_editor_property("srgb",False)
            t.set_editor_property("compression_settings",u.TextureCompressionSettings.TC_NORMALMAP if i==1 else u.TextureCompressionSettings.TC_MASKS)
        if i==1:
            t.set_editor_property("flip_green_channel",True)
        assert lib.save_loaded_asset(t,False)
        sample=edit.create_material_expression(mat,u.MaterialExpressionTextureSample,-510,i*330-450)
        sample.set_editor_property('texture',t)
        sampler = [u.MaterialSamplerType.SAMPLERTYPE_COLOR,u.MaterialSamplerType.SAMPLERTYPE_NORMAL,u.MaterialSamplerType.SAMPLERTYPE_MASKS]
        sample.set_editor_property('sampler_type',sampler[min(i,2)])
        assert edit.connect_material_property(sample,"R" if i>=2 else "RGB",pin)
    edit.recompile_material(mat)
    assert lib.save_loaded_asset(mat,False)

for key in json.loads((src/'parts.json').read_text()):
    ui=u.FbxImportUI()
    ui.automated_import_should_detect_type=False
    ui.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH
    ui.import_mesh=True
    ui.import_as_skeletal=ui.import_textures=ui.import_materials=ui.import_animations=False
    data=ui.static_mesh_import_data
    data.combine_meshes=False
    data.auto_generate_collision=False
    data.generate_lightmap_u_vs=False
    data.transform_vertex_to_absolute=True
    data.convert_scene=True
    data.normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    name="SM_C24_"+key
    mesh=load('Meshes',name,name+'.fbx',ui)
    bounds=mesh.get_bounding_box()
    print("C24_PART",name,bounds.min,bounds.max)
    if key=='Body':
        assert 385 < bounds.max.x-bounds.min.x < 390
    if mesh.get_material(0)!=mat:
        mesh.set_material(0,mat)
        assert lib.save_loaded_asset(mesh,False)
print("C24_IMPORTED")
