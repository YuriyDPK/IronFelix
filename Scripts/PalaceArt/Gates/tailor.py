"""Blender 5.2 batch. Keep the rig once. Bake walk, plant and rest in one clip."""
import bpy, math, sys, json, os, hashlib
from pathlib import Path
from mathutils import Quaternion, Vector
root=Path(__file__).resolve().parents[3]
data=json.loads((root/'Saved/NevskyGates/Handoff/NPC.json').read_text())
out=root/'Saved/Gates/People'
out.mkdir(exist_ok=True)
def version(path):return hashlib.sha256(path.read_bytes()).hexdigest()
code=version(Path(__file__))
for i in map(int,sys.argv[sys.argv.index('--')+1:]):
    row=data['packages'][i]['files'][1] if i<23 else data['standalone']
    if 'sha256' not in row:row['sha256']=version(Path(row['path']))
    dst=out/f'P{i:02}'
    dst.mkdir(exist_ok=True)
    file=dst/'Body.fbx'
    marker=dst/'spec.json'
    if marker.exists():
        d=json.loads(marker.read_text())
        if d['code']==code and d['input']==row['sha256'] and version(file)==d['sha256']:continue
    print('TAILOR_START',i,flush=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.render.fps=30
    sc.unit_settings.system='METRIC'
    sc.unit_settings.scale_length=.01
    assert version(Path(row['path']))==row['sha256']
    bpy.ops.import_scene.fbx(filepath=row['path'],use_image_search=False,automatic_bone_orientation=False)
    arm,=[o for o in sc.objects if o.type=='ARMATURE']
    ob,=[o for o in sc.objects if o.type=='MESH']
    assert len(ob.data.uv_layers) and len(ob.vertex_groups)>20
    if i==23:
        for tex in bpy.data.images:
            if tex.packed_file:(dst/tex.name).write_bytes(tex.packed_file.data)
    arm.data.pose_position='REST'
    ob.data.materials.clear()
    bpy.context.view_layer.update()
    h=ob.dimensions.z
    assert 135<h<240,(i,h,ob.scale[:])
    tris=len(ob.data.loop_triangles)
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True);bpy.context.view_layer.objects.active=ob
    dec=ob.modifiers.new('Street','DECIMATE');dec.ratio=min(1.,24500/tris);dec.use_collapse_triangulate=True
    bpy.ops.object.modifier_move_to_index(modifier=dec.name,index=0)
    bpy.ops.object.modifier_apply(modifier=dec.name)
    bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL',limit=4)
    bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL',lock_active=False)
    assert all(v.groups for v in ob.data.vertices)
    arm.data.pose_position='POSE'
    arm.name='Armature';ob.name='Street'
    bones=arm.pose.bones
    hip=bones['mixamorig:Hips']
    if i<23:
        low,high=map(round,arm.animation_data.action.frame_range)
        poses=[]
        for f in range(low,high+1):
            sc.frame_set(f)
            poses.append({p.name:[p.location[:],p.matrix_basis.to_quaternion()[:]] for p in bones})
        if i==0:
            (out/'donor.json').write_text(json.dumps(poses))
    else:
        poses=json.loads((out/'donor.json').read_text())
        # Match the donor's root motion to this rig while preserving its own bind lengths.
        ds=Vector(poses[0][hip.name][0])
        for pose in poses:
            for p in bones:
                pose[p.name][0]=list(Vector(pose[p.name][0])-ds) if p==hip else [0]*3
    arm.animation_data_clear()
    cycle=len(poses)-1
    assert 20<=cycle<=60,cycle
    # End on double support. Interpolate both swing extremes for a relaxed stance.
    pivot=round(cycle*.24)
    poses=poses[pivot:cycle]+poses[:pivot+1]
    sc.frame_start=1;sc.frame_end=1+cycle+12+90
    for p in bones:p.rotation_mode='QUATERNION'
    for f in range(cycle+103):
        t=f-cycle-12
        alpha=min(max((t+12)/12,0.),1.)
        alpha=alpha*alpha*(3-2*alpha)
        v=max(0,t)*2*math.pi/90
        for p in bones:
            key=p.name
            a,q=poses[min(f,cycle)][key]
            b,r=poses[cycle//2][key]
            p.location=Vector(a).lerp(Vector(b),.5*alpha)
            qt=Quaternion(q).slerp(Quaternion(r),.5*alpha)
            if key.endswith('Head'):qt=qt@Quaternion((0,1,0),.115*math.sin(v))
            if key.endswith('Spine2'):qt=qt@Quaternion((1,0,0),.016*math.sin(v))
            p.rotation_quaternion=qt
            p.keyframe_insert('location',frame=f+1)
            p.keyframe_insert('rotation_quaternion',frame=f+1)
    # Ground reference from deformed soles, including the settled idle pose.
    floors=[]
    for f in list(range(1,cycle+1,3))+[cycle+13]:
        sc.frame_set(f)
        g=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mw=g.matrix_world
        floors.append(round(min((mw@v.co).z for v in g.data.vertices),3))
    sc.frame_set(1)
    arm.select_set(True)
    bpy.ops.export_scene.fbx(filepath=str(file),use_selection=True,object_types={'ARMATURE','MESH'},
        axis_forward='-Y',axis_up='Z',apply_unit_scale=True,add_leaf_bones=False,
        bake_anim=True,bake_anim_use_all_actions=False,bake_anim_use_nla_strips=False,bake_anim_simplify_factor=0.)
    d=dict(id=i,input=row['sha256'],code=code,sha256=version(file),triangles=[tris,len(ob.data.loop_triangles)],height=h,
           bones=len(bones),cycle=cycle,floors=floors)
    marker.write_text(json.dumps(d,indent=2))
    print('TAILOR_OK',i,d['triangles'],h,cycle,floors,flush=True)
