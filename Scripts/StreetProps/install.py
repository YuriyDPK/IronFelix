"""UE 5.9 Editor Python. Only writes owned SP17 assets and the isolated demo level."""
from pathlib import Path
import unreal as u
import sys,json,hashlib,time

start=time.monotonic()
project=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
src=project/'Scripts/StreetProps'
sys.path.insert(0,str(src))
out=project/'Saved/StreetProps'
dest='/Game/Environment/StreetProps'
lib=u.EditorAssetLibrary
tools=u.AssetToolsHelpers.get_asset_tools()
edit=u.MaterialEditingLibrary
sub=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
worlds=u.get_editor_subsystem(u.UnrealEditorSubsystem)
assert worlds.get_editor_world().get_path_name().startswith('/Engine/Maps/Entry.'), 'Start in /Engine/Maps/Entry only'
models=json.loads((out/'source.json').read_text())
def sha(b): return hashlib.sha256(b).hexdigest()
def stamp(v): return sha(json.dumps(v,sort_keys=True).encode())
def setp(obj,**fields):
    for k,v in fields.items(): obj.set_editor_property(k,v)
    return obj
def asset(path):
    assert path.startswith(dest+'/')
    return lib.load_asset(path) if lib.does_asset_exist(path) else None
def check(path,key):
    ob=asset(path)
    if not ob: return None
    old=lib.get_metadata_tag(ob,'SP17')
    assert old,('Asset without SP17 signature',path)
    return ob if old==key else None
def save(ob,key):
    assert ob.get_path_name().startswith(dest+'/')
    lib.set_metadata_tag(ob,'SP17',key)
    assert lib.save_loaded_asset(ob,False)
def task(path,file):
    job=u.AssetImportTask()
    job.filename=str(file)
    job.automated=True
    job.destination_path=path.rsplit('/',1)[0]
    job.save=False
    job.replace_existing=bool(asset(path))
    job.replace_existing_settings=True
    return job

def textures():
    tex={}
    jobs={}
    info=json.loads((out/'textures.json').read_text())
    for fname,key in info['files'].items():
        assert sha((out/fname).read_bytes())==key
        path=dest+'/Materials/'+Path(fname).stem
        if not check(path,key): jobs[path]=task(path,out/fname)
    if jobs: tools.import_asset_tasks(list(jobs.values()))
    types=u.TextureCompressionSettings
    for fname,key in info['files'].items():
        path=dest+'/Materials/'+Path(fname).stem
        t=asset(path)
        k=Path(fname).stem.split('_')[-1]
        assert isinstance(t,u.Texture2D),path
        if path in jobs:
            setp(t,compression_settings=dict(C=types.TC_DEFAULT,N=types.TC_NORMALMAP,ORM=types.TC_MASKS)[k],srgb=k=='C')
            save(t,key)
        tex[k]=t
    print('SP17 textures',len(jobs))
    return tex

def materials():
    tex=textures()
    path=dest+'/Materials/M_SP17_Atlas'
    code=(src/'surface.usf').read_text()
    key=stamp([code,'graph-v1'])
    if not check(path,key):
        mat=asset(path) or tools.create_asset('M_SP17_Atlas',dest+'/Materials',u.Material,u.MaterialFactoryNew())
        edit.delete_all_material_expressions(mat)
        def node(name,x,y,**attrs):
            return setp(edit.create_material_expression(mat,getattr(u,'MaterialExpression'+name),x,y),**attrs)
        pins={'SheetUV':node('TextureCoordinate',-1050,-620),'Location':node('WorldPosition',-1050,-455)}
        for j,(label,k,mode) in enumerate([('Colour','C','COLOR'),('Packed','ORM','MASKS'),('Bump','N','NORMAL')]):
            pins[label]=node('TextureObjectParameter',-1080,j*274-224,parameter_name=label,texture=tex[k],
                             sampler_type=getattr(u.MaterialSamplerType,'SAMPLERTYPE_'+mode))
        for j,label in enumerate(['Wear','Dirt','Snow']):
            pins[label]=node('ScalarParameter',-918,589+154*j,parameter_name=label,default_value=0.)
        typ=u.CustomMaterialOutputType
        outputs={'OutMetal':('METALLIC',typ.CMOT_FLOAT1),'OutRough':('ROUGHNESS',typ.CMOT_FLOAT1),'OutNormal':('NORMAL',typ.CMOT_FLOAT3)}
        custom=node('Custom',-468,-72,description='SP17 | cast iron, wood and paper',code=code,output_type=typ.CMOT_FLOAT3,
            inputs=[setp(u.CustomInput(),input_name=k) for k in pins],
            additional_outputs=[setp(u.CustomOutput(),output_name=k,output_type=value) for k,(_,value) in outputs.items()])
        for k,expr in pins.items(): assert edit.connect_material_expressions(expr,'',custom,k)
        assert edit.connect_material_property(custom,'',u.MaterialProperty.MP_BASE_COLOR)
        for k,(p,_) in outputs.items(): assert edit.connect_material_property(custom,k,getattr(u.MaterialProperty,'MP_'+p))
        edit.set_material_usage(mat,u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
        edit.recompile_material(mat)
        save(mat,key)
    mat=asset(path)
    result={}
    for name,params in dict(New=(0,0,0),Worn=(.87,.08,0),Dirty=(.85,1,0),Snow=(.57,.32,1)).items():
        key=stamp([path,params])
        n='MI_SP17_'+name
        p=dest+'/Materials/'+n
        if not check(p,key):
            mi=asset(p) or tools.create_asset(n,dest+'/Materials',u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
            edit.set_material_instance_parent(mi,mat)
            for k,v in zip(['Wear','Dirt','Snow'],params): assert edit.set_material_instance_scalar_parameter_value(mi,k,float(v))
            edit.update_material_instance(mi)
            save(mi,key)
        result[name]=asset(p)
        assert result[name].get_editor_property('parent')==mat
    return result

def import_meshes(mats):
    jobs={}
    paths={}
    hashes={}
    for k,row in models.items():
        p=dest+('/Demo/' if row['group']=='set' else '/Meshes/')+row['mesh']
        paths[k]=p
        hashes[k]=stamp([row['geometry'],'UCX-LOD-3a'])
        file=out/(row['mesh']+'.fbx')
        assert sha(file.read_bytes())==row['fbx']
        if check(p,hashes[k]): continue
        ui=u.FbxImportUI()
        ui.automated_import_should_detect_type=False
        ui.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH
        ui.import_as_skeletal=ui.import_animations=ui.import_textures=ui.import_materials=False
        ui.import_mesh=True
        cfg=ui.static_mesh_import_data
        cfg.combine_meshes=cfg.auto_generate_collision=cfg.generate_lightmap_u_vs=False
        cfg.one_convex_hull_per_ucx=cfg.transform_vertex_to_absolute=cfg.convert_scene=True
        cfg.normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS
        jobs[k]=task(p,file)
        jobs[k].options=ui
    if jobs:
        u.SystemLibrary.execute_console_command(None,'Interchange.FeatureFlags.Import.FBX 0')
        tools.import_asset_tasks(list(jobs.values()))
    pending=[]
    result={}
    for k,row in models.items():
        mesh=asset(paths[k])
        assert isinstance(mesh,u.StaticMesh),paths[k]
        box=mesh.get_bounding_box()
        error=max(abs(a-b) for pt,bound in zip([box.min,box.max],row['bounds']) for a,b in zip([pt.x,pt.y,pt.z],bound))
        count=sub.get_convex_collision_count(mesh)
        assert count==len(row['ucx']),(k,count,len(row['ucx']))
        assert len(mesh.get_editor_property('static_materials'))==1,k
        if k in jobs:
            assert error<1,(k,error,box,row['bounds'])
            assert abs(mesh.get_num_triangles(0)-row['triangles'])<=max(2,.005*row['triangles']),k
            mesh.set_material(0,mats['Worn'])
            opts=u.StaticMeshReductionOptions()
            opts.auto_compute_lod_screen_size=False
            opts.reduction_settings=[u.StaticMeshReductionSettings(percent_triangles=f,screen_size=s)
                for f,s in [(1.,1.),(.55,.14),(.24,.047)]]
            assert sub.set_lods_with_notification(mesh,opts,True)==3,k
            lib.set_metadata_tag(mesh,'SP17',hashes[k])
            pending.append(mesh)
        assert mesh.get_material(0)==mats['Worn'],k
        assert mesh.get_num_lods()==3,k
        lod=[mesh.get_num_triangles(i) for i in range(3)]
        assert 0<lod[2]<=lod[1]<=lod[0],(k,lod)
        assert sub.get_convex_collision_count(mesh)==count
        result[k]=dict(path=paths[k],lod=lod,ucx=count,revision=hashes[k],vertices=[mesh.get_num_vertices(i) for i in range(3)])
        print('SP17 mesh',k,lod,count,error)
    if pending: assert lib.save_loaded_assets(pending,False)
    print('SP17 meshes saved',len(jobs),'cache hits',len(models)-len(jobs),'seconds',time.monotonic()-start)
    return result

def template():
    name='BP_SP17_Instances'
    p=dest+'/'+name
    version=stamp(name)
    if not check(p,version):
        assert not asset(p)
        bp=tools.create_asset(name,dest,u.Blueprint,setp(u.BlueprintFactory(),parent_class=u.Actor))
        subs=u.get_engine_subsystem(u.SubobjectDataSubsystem)
        handles=subs.k2_gather_subobject_data_for_blueprint(bp)
        _,err=subs.add_new_subobject(u.AddNewSubobjectParams(parent_handle=handles[0],
            new_class=u.InstancedStaticMeshComponent,blueprint_context=bp))
        assert not str(err),err
        u.BlueprintEditorLibrary.compile_blueprint(bp)
        save(bp,version)
    return lib.load_blueprint_class(p)
mats=materials()
inventory=import_meshes(mats)
bp=template()
(out/'import.json').write_text(json.dumps(inventory,indent=2))
print('SP17 IMPORT OK',len(inventory),bp)
if (src/'demo.py').is_file():
    from demo import assemble
    assemble(inventory,mats,bp)
print('SP17 FINISH',time.monotonic()-start)
