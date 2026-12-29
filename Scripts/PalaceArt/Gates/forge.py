"""Additional street assets in Blender, leaving the original static deliveries intact."""
import sys,json,hashlib,math
from pathlib import Path
src=Path(__file__).resolve().parent
sys.path.insert(0,str(src))
import coachworks as c
import bpy
from mathutils import Vector, Matrix, Quaternion
root=c.root
out=root/'Saved/Gates/Drive/Forge'
out.mkdir(parents=True,exist_ok=True)
original=c.store
c.store=out
orig_export=c.export
def export(ob,k,m):
    orig_export(ob,'Run'+k,m)
c.export=export
# Keep the chassis and suspension on the sprung body. The rotating pair has its own origin.
def bare(x,z,half,paint,auto=False):
    c.rod((x,-half,z),(x,half,z),3.7,c.steel)
    for s in (-1,1):
        for h in range(3):
            c.line([(x+v,s*half*.75,z+9+h*1.65+.005*v*v) for v in range(-38+6*h,39-6*h,8)],1.2,c.steel,6)
def wheel(z,half,paint,key):
    c.clear()
    auto=z==39
    for s in (-1,1):
        y=s*half
        r=z-(6 if auto else 1.6)
        c.hoop(0,y,0,z,z-r,8 if auto else 4,c.tyre if auto else c.steel)
        c.hoop(0,y,0,r,3.8,4,paint)
        for i in range(12):
            t=math.tau*i/12
            c.rod((0,y,0),((r-2)*math.cos(t),y,(r-2)*math.sin(t)),1.85,paint,7,1.22)
        c.rod((0,y-8,0),(0,y+8,0),6.5,paint,14)
        c.rod((0,y+7*s,0),(0,y+10*s,0),4,c.bronze,14)
    c.emit(key)
def tourer():
    c.clear()
    parts=root/'Saved/Auto/Parts'
    for k,p in json.loads((parts/'parts.json').read_text()).items():
        if k.startswith('Wheel'):continue
        f=root/'Saved/Half'/('SM_C24_'+k+'.fbx')
        prev=set(bpy.context.scene.objects)
        bpy.ops.import_scene.fbx(filepath=str(f if f.exists() else parts/f.name),use_image_search=False)
        ob,=[o for o in bpy.context.scene.objects if o not in prev and o.type=='MESH']
        ob.location=Vector((p[0],-p[1],p[2]))*.01
        bpy.context.view_layer.objects.active=ob
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.join()
    bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    export(bpy.context.object,'Tourer','C24')
def sidearm():
    # Non-functional exterior prop for the hand socket.
    c.clear()
    c.rod((-2,0,-6),(1,0,4),2.35,c.wood,12,1.85)
    c.plank((.7,0,4),(7,3.5,5),c.steel)
    c.plank((4,0,7.4),(9,2,1.0),c.coal)
    c.rod((1,0,4.7),(7,0,4.7),2.7,c.coal,20)
    for j in range(7):
        a=j*math.tau/7
        c.rod((1.6,2.38*math.cos(a),4.7+2.38*math.sin(a)),(6.6,2.38*math.cos(a),4.7+2.38*math.sin(a)),.42,c.steel)
    c.rod((7,0,6),(19,0,6),1.2,c.steel,16,.91)
    c.rod((8,0,4.4),(16,0,4.4),.56,c.coal)
    c.rod((-1,0,6),(-3,0,8),.64,c.coal)
    c.hoop(4,0,1.2,2.2,.36,.95,c.steel,16)
    c.plank((18,0,7),(1,.35,1.3),c.coal)
    c.emit('Revolver')

def coachman(key):
    # Apply the sitting pose once. No anim graph is required to ride as a passenger.
    c.clear()
    sc=bpy.context.scene
    sc.unit_settings.system='METRIC'
    sc.unit_settings.scale_length=.01
    bpy.ops.import_scene.fbx(filepath=str(root/'Saved/Gates/People'/key/'Body.fbx'),use_image_search=False)
    arm,=[o for o in sc.objects if o.type=='ARMATURE']
    ob,=[o for o in sc.objects if o.type=='MESH']
    sc.frame_set(2);arm.animation_data_clear()
    bones={b.name.split(':')[-1]:b for b in arm.pose.bones}
    def world(b):return arm.matrix_world@bones[b].head
    hip=world('Hips')
    # Feet of an imported Mixamo figure point down -Y in Blender.
    for sign,side in [(1,'Left'),(-1,'Right')]:
        for start,end,goal in [('UpLeg','Leg',(sign*.13,-1,-.12)),('Leg','Foot',(sign*.04,-.35,-1)),
                  ('Foot','ToeBase',(0,-1,-.26)),('Arm','ForeArm',(sign*.24,-.56,-.88)),('ForeArm','Hand',(-sign*.36,-1,.19))]:
            b=bones[side+start]
            v=(world(side+end)-world(side+start)).normalized()
            rot=v.rotation_difference(Vector(goal).normalized()).to_matrix().to_4x4()
            x=arm.matrix_world@b.matrix
            origin=x.translation.copy()
            y=rot@x
            y.translation=origin
            b.matrix=arm.matrix_world.inverted()@y
            bpy.context.view_layer.update()
    mesh=bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    obj=bpy.data.objects.new('Driver',mesh)
    sc.collection.objects.link(obj)
    for v in mesh.vertices:
        x,y,z=ob.matrix_world@v.co-hip
        v.co=Vector((-y,x,z))*.01
    bpy.data.objects.remove(ob,do_unlink=True)
    bpy.data.objects.remove(arm,do_unlink=True)
    sc.unit_settings.scale_length=1
    print('DRIVER',key,list(hip),list(obj.dimensions))
    export(obj,'Driver'+key,key)

def steeds(source,key):
    c.clear()
    bpy.ops.import_scene.gltf(filepath=str(original/(source+'.glb')))
    ob,=[o for o in bpy.context.scene.objects if o.type=='MESH']
    bottom=min(v.co.z for v in ob.data.vertices)
    for v in ob.data.vertices:
        x,y,z=v.co
        v.co=Vector((-y,x,z-bottom))*120.
    ob.data.update()
    sc=bpy.context.scene
    sc.unit_settings.system='METRIC'
    sc.unit_settings.scale_length=.01
    sc.render.fps=30
    sc.frame_start=1; sc.frame_end=37
    bpy.ops.object.select_all(action='DESELECT')
    bpy.ops.object.armature_add()
    arm=bpy.context.object
    arm.name='Armature'
    bpy.ops.object.mode_set(mode='EDIT')
    rootbone=arm.data.edit_bones[0]
    rootbone.name='Harness'
    rootbone.head=(0,0,0);rootbone.tail=(0,0,12)
    def bone(name,base,tip,parent):
        b=arm.data.edit_bones.new(name);b.head=base;b.tail=tip;b.parent=parent;return b
    body=bone('Body',(0,0,108),(0,0,138),rootbone)
    bone('Neck',(49,0,138),(88,0,181),body)
    bone('Tail',(-73,0,141),(-101,0,61),body)
    pivots={}
    for i,(front,left) in enumerate([(1,1),(-1,-1),(1,-1),(-1,1)]):
        low=[v.co for v in ob.data.vertices if v.co.x*front>12 and v.co.y*left>0 and v.co.z<12 and v.co.x>-99]
        assert low
        center=sum(low,Vector())/len(low)
        print('HOOF',key,i,center)
        x,y=center.x,center.y
        top=Vector((x-3*front,y,104));knee=Vector((x-4 if front>0 else x-12,y,51))
        foot=Vector((x,y,4))
        thigh=bone('Limb'+str(i),top,knee,body)
        shin=bone('Shank'+str(i),knee,foot,thigh)
        bone('Hoof'+str(i),foot,(x+7,y,3),shin)
        pivots[(front,left)]=(i,top,knee,foot)
    bpy.ops.object.mode_set(mode='OBJECT')
    groups={b.name:ob.vertex_groups.new(name=b.name) for b in arm.data.bones}
    def smooth(x):
        a=max(0,min(1,x));return a*a*(3-2*a)
    for v in ob.data.vertices:
        x,y,z=v.co
        i,*_=pivots[(1 if x>=0 else -1,1 if y>=0 else -1)]
        tail=smooth((-x-81)/16)*smooth((154-z)/35)
        neck=smooth((x-43)/34)*smooth((z-119)/45)
        leg=smooth((108-z)/38)*(1-tail)
        tip=smooth((20-z)/14)
        h=smooth((63-z)/24)
        for k,w in (('Neck',neck),('Tail',tail),('Body',1-leg-tail-neck),('Limb'+str(i),leg*(1-h)),
                        ('Shank'+str(i),leg*h*(1-tip)),('Hoof'+str(i),leg*tip)):
            if w>0:groups[k].add([v.index],w,'REPLACE')
    mod=ob.modifiers.new('Travel','ARMATURE')
    mod.object=arm;ob.parent=arm
    bones=arm.pose.bones
    def pose(n,d,angle=0):
        p=bones[n]
        r=Matrix.Rotation(angle,4,'Y')@p.bone.matrix_local
        r.translation=d
        p.matrix=r
        p.keyframe_insert('location')
        p.keyframe_insert('rotation_quaternion')
        bpy.context.view_layer.update()
    for j in range(37):
        sc.frame_set(j+1)
        t=j*math.tau/36
        bob=Vector((0,.9*math.sin(t),1.2*math.cos(2*t)))
        pose('Body',Vector((0,0,108))+bob)
        pose('Neck',Vector((49,0,138))+bob,.052*math.sin(2*t+.45))
        pose('Tail',Vector((-73,0,141))+bob,.072*math.cos(t))
        for (f,l),(i,top,knee,foot) in pivots.items():
            phase=t+math.pi*(l<0)+math.pi*.5*(f<0)
            # Planted hoof retreats with the road. The free hoof clears the pavement.
            u=(phase/math.tau)%1.
            stance=.57
            air=max(0,(u-stance)/(1-stance))
            reach=36.
            shift=reach*(1-2*u/stance) if u<stance else reach*(-math.cos(air*math.pi))
            lift=13*math.sin(math.pi*air)**2
            alpha=-math.asin(shift/100.)
            bend=(.42 if f>0 else -.38)*math.sin(air*math.pi)
            start=top+bob
            mid=start+Quaternion((0,1,0),alpha-bend*.5)@(knee-top)
            end=mid+Quaternion((0,1,0),alpha+bend*.5)@(foot-knee)
            mid.z+=(foot.z+lift-end.z)*.46
            end.z=foot.z+lift
            pose('Limb'+str(i),start,alpha-bend*.5)
            pose('Shank'+str(i),mid,alpha+bend*.5)
            pose('Hoof'+str(i),end,.25*math.sin(air*math.tau))
    bpy.ops.object.select_all(action='SELECT')
    ob.data.materials.clear()
    ob.data.materials.append(bpy.data.materials.new('Hair'))
    bpy.ops.export_scene.fbx(filepath=str(out/('SK_Run'+key+'.fbx')),use_selection=True,object_types={'ARMATURE','MESH'},
            axis_forward='-Y',axis_up='Z',apply_unit_scale=True,add_leaf_bones=False,bake_anim=True,
            bake_anim_use_all_actions=False,bake_anim_use_nla_strips=False,bake_anim_simplify_factor=0.)
    print('HORSE',key,ob.dimensions[:])
drivers=('P03','P07','P15','P16')
sources=[Path(__file__),Path(c.__file__),original/'brown-horse.glb',original/'draft-horse.glb',
         root/'Saved/Auto/Parts/parts.json',*(root/'Saved/Gates/People'/k/'Body.fbx' for k in drivers)]
for k in json.loads(sources[4].read_text()):
    if not k.startswith('Wheel'):
        f=root/'Saved/Half'/('SM_C24_'+k+'.fbx')
        sources.append(f if f.exists() else sources[4].parent/f.name)
digest=hashlib.sha256(''.join(c.sha(f) for f in sources).encode()).hexdigest()
cache=out/'forge.json'
if cache.exists():
    stamp=json.loads(cache.read_text())
    assert digest==stamp['key'] and all(c.sha(out/k)==v for k,v in stamp['files'].items()),'Changed inputs, stage a reviewed revision'
    print('STREET_CACHE_HIT')
else:
    c.axle=bare
    for name,color in [('Dray',c.oak),('Victoria',c.red)]:
        c.carriage(name=='Dray')
        for z in [36,48]:wheel(z,77,color,name+str(z))
    c.van();wheel(39,75,c.edge,'Delivery39')
    tourer()
    sidearm()
    for key in drivers:coachman(key)
    steeds('brown-horse','Bay');steeds('draft-horse','Draft')
    (out/'stock.json').write_text(json.dumps(c.index,indent=2))
    cache.write_text(json.dumps(dict(key=digest,files={f.name:c.sha(f) for f in out.glob('*.fbx')}),indent=2))
    print('STREET_BAKE_DONE')
