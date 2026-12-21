"""Blender background, run from project root. Export only the six reduced parts."""
from pathlib import Path
import bpy, hashlib, json
root = Path(__file__).resolve().parents[2]
out = root/'Saved/Half'
out.mkdir(exist_ok=True)
report = root/'Saved/Profiling/FelixC24Half/results.json'
checks = json.loads(report.read_text())['hashes'] if report.exists() else {}
files = list((root/'RawAssets/Characters/Dzerzhinsky').glob('*_animate.fbx'))
assert len(files)==1
files += [root/'Saved/Auto/Parts'/('SM_C24_'+part+'.fbx') for part in ('Body','WheelFL','WheelFR','WheelRL','WheelRR')]
for i,path in enumerate(files):
    if checks:
        assert hashlib.sha256(path.read_bytes()).hexdigest()==checks[path.name]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path),use_anim=False,use_image_search=False)
    mesh,=[o for o in bpy.context.scene.objects if o.type=='MESH']
    bpy.context.view_layer.objects.active=mesh
    bpy.ops.object.select_all(action='DESELECT')
    mesh.select_set(True)
    mod=mesh.modifiers.new('Half','DECIMATE')
    mod.use_collapse_triangulate=True
    mod.ratio=[.5,24249/54742,.6,.6,.6,.6][i]
    bpy.ops.object.modifier_move_to_index(modifier=mod.name,index=0)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    if i==0:
        arm=mesh.find_armature()
        assert arm and len(arm.data.bones)==56
        print('RIG',arm.name,arm.scale,mesh.scale,arm.data.bones[0].name,flush=True)
        bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL',limit=4)
        bpy.ops.object.vertex_group_normalize_all(lock_active=False)
        assert all(1<=sum(g.weight>0 for g in v.groups)<=4 for v in mesh.data.vertices)
        arm.name='Armature'
        arm.select_set(True)
    name=path.stem if i else 'SK_Dzerzhinsky'
    print('REDUCED',name,len(mesh.data.loop_triangles),mesh.dimensions,flush=True)
    assert bpy.ops.export_scene.fbx(filepath=str(out/(name+'.fbx')),use_selection=True,
        axis_forward='-Y',axis_up='Z',mesh_smooth_type='FACE',bake_anim=False,
        use_triangles=True,path_mode='STRIP',add_leaf_bones=False,use_custom_props=False)=={'FINISHED'}
