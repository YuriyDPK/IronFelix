"""Only import the additional street motion assets. No edits to prior transport or rigs."""
from pathlib import Path
src=Path(__file__).resolve().parent
code=(src/'transit.py').read_text()
exec(code[:code.index('models = ')],globals())
previous=dest
dest=previous+'/Motion'
pool=repo/'Saved/Gates/Drive/Forge'
out=repo/'Saved/Gates'/os.environ['GATES_TAG']
stamp=json.loads((pool/'forge.json').read_text())
models=json.loads((pool/'stock.json').read_text())
assert len(stamp['files'])==16
assert all(hashlib.sha256((pool/k).read_bytes()).hexdigest()==sha for k,sha in stamp['files'].items())
exec(code[code.index('def load('):code.index('jobs = []')],globals())
mats={name:load(previous+'/M_NT_'+name) for name in ['Bay','Draft','Livery']}
mats['C24']=load(previous+'/SM_NT_Tourer').get_material(0)
mats.update({k:load('/Game/Characters/Petrograd1917/'+k+'/MI_'+k) for k in ['P03','P07','P15','P16']})
assert all(mats.values())
jobs=[]
exec(code[code.index('for k, m in models.items()'):code.index('out = repo /')],globals())
sk=u.get_default_object(u.SkeletalMeshEditorSubsystem)
api=u.AnimPoseExtensions
for key in ('Bay','Draft'):
    name='SK_Run'+key
    path=dest+'/'+name
    sub=dest+'/'+key
    path=sub+'/'+name
    if not load(path):
        job=task(pool/(name+'.fbx'))
        job.destination_path=sub
        cfg=u.FbxImportUI()
        cfg.automated_import_should_detect_type=False
        cfg.mesh_type_to_import=u.FBXImportType.FBXIT_SKELETAL_MESH
        cfg.import_as_skeletal=cfg.import_mesh=cfg.import_animations=True
        cfg.create_physics_asset=cfg.import_materials=cfg.import_textures=False
        cfg.skeletal_mesh_import_data.normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
        job.options=cfg
        tools.import_asset_tasks([job])
        print('GATES_RIG',list(job.imported_object_paths))
    mesh=load(path)
    seq,=[a for a in map(load,lib.list_assets(sub)) if isinstance(a,u.AnimSequence)]
    assert mesh and abs(seq.get_play_length()-1.2)<.01
    tag=lib.get_metadata_tag(mesh,'TransportFBX')
    if not tag:
        slot=mesh.get_editor_property('materials')[0].copy()
        slot.set_editor_property('material_interface',mats[key])
        mesh.set_editor_property('materials',[slot])
        if sk.get_lod_count(mesh)<3:sk.regenerate_lod(mesh,3,False,False)
        lib.set_metadata_tag(mesh,'TransportFBX',stamp['files'][name+'.fbx'])
        for o in [mesh.get_editor_property('skeleton'),seq,mesh]:save(o)
    assert lib.get_metadata_tag(mesh,'TransportFBX')==stamp['files'][name+'.fbx']
    assert sk.get_lod_count(mesh)==3
    opts=u.AnimPoseEvaluationOptions()
    vals=[api.get_bone_pose(api.get_anim_pose_at_time(seq,t/30,opts),'Hoof0',u.AnimPoseSpaces.WORLD).translation for t in range(37)]
    print('GATES_HORSE',key,seq.get_path_name(),mesh.get_imported_bounds().box_extent,vals[0],vals[18],vals[-1])
    assert 52<(vals[18]-vals[0]).length()<86 and (vals[-1]-vals[0]).length()<1
    models[key]=dict(path=path,seq=seq.get_path_name(),mesh=name,sha=stamp['files'][name+'.fbx'])
(out/'moving.json').write_text(json.dumps(models,indent=2))
print('GATES_DONE rolling')
for wav in sorted(pool.glob('S_*.wav')):
    if not load(dest+'/'+wav.stem):
        t=task(wav)
        tools.import_asset_tasks([t])
        sound,=t.get_objects()
        assert isinstance(sound,u.SoundWave)
        save(sound)
    assert load(dest+'/'+wav.stem)
print('GATES_AUDIO imported')
