"""Blender 5.2, centimetres, +X forward. Two harnesses, two bodies and a service van.
Download the two original GLBs via fetch_stock.py first. No rig/level writes here.
"""
import bpy, hashlib, math, json, struct
from pathlib import Path
from mathutils import Vector
from math import sin,cos,pi,tau
root=Path(__file__).resolve().parents[3]
store=root/'Saved/Gates/Transit'
store.mkdir(exist_ok=True,parents=True)
index={}
sha=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
wood,edge,oak,leather,coal,tyre,bronze,steel,cloth,red,green,cream,glass,rope,silver,light=range(16)
paint=['59351e','ab7847','895933','372622','242524','1b1b19','b28b4f','434243','393937','622d28','1c3e38','dbbf86','405459','9d815e','86796a','f4dbab']
def palette():
    # 16 materials in one opaque surface, a stripe for each finish. B/G channels of the PBR strip.
    for title in ['Paint','Finish']:
        stream=bytearray(struct.pack('<BBBHHBHHHHBB',0,0,2,0,0,0,0,0,256,256,24,0))
        for y in range(256):
            for x in range(256):
                i=x//16
                if title=='Paint':
                    t=1+.09*sin(y*.16+i)+.17*sin(x*5+.6*sin(y*.15))*int(i<3)+.025*cos(x*3+y*7)
                    col=[min(255,round(int(paint[i][k:k+2],16)*t)) for k in (0,2,4)]
                else:
                    col=[255, (87 if i in (4,6,9,10,12,14,15) else 168)+round(9*sin(y*.14)),215 if i in (6,7,14) else 0]
                stream.extend(reversed(col))
        (store/('T_NT_'+title+'.tga')).write_bytes(stream)
def clear():
    global vertices,faces,pigment,hulls
    vertices,faces,pigment,hulls=[],[],[],[]
    bpy.ops.wm.read_factory_settings(use_empty=True)
def patch(v,f,m):
    start=len(vertices)
    vertices.extend(v)
    faces.extend([tuple(start+i for i in p) for p in f])
    pigment.extend([m]*len(f))
def plank(c,d,m,bevel=.8):
    x,y,z=c;a,b,h=[v/2 for v in d]
    r=min(bevel,.4*a,.4*b)
    rim=[(-a+r,-b),(a-r,-b),(a,-b+r),(a,b-r),(a-r,b),(-a+r,b),(-a,b-r),(-a,-b+r)]
    patch([(x+i,y+j,z+k) for k in (-h,h) for i,j in rim],
        [tuple(reversed(range(8))),tuple(range(8,16))]+[(i,(i+1)%8,(i+1)%8+8,i+8) for i in range(8)],m)
def rod(p,q,r,m,n=10,r2=None):
    a=Vector(p);b=Vector(q);w=(b-a).normalized()
    u=w.orthogonal().normalized();v=w.cross(u)
    patch([tuple(t+radius*(u*cos(tau*i/n)+v*sin(tau*i/n))) for t,radius in ((a,r),(b,r2 if r2 is not None else r)) for i in range(n)],
          [tuple(reversed(range(n))),tuple(range(n,n*2))]+[(i,(i+1)%n,n+(i+1)%n,i+n) for i in range(n)],m)
def line(pts,r,m,n=8):
    for p,q in zip(pts,pts[1:]):rod(p,q,r,m,n)
def hoop(x,y,z,r,thick,width,m,n=32):
    v=[(x+rr*cos(tau*i/n),y+yy,z+rr*sin(tau*i/n)) for i in range(n)
           for rr,yy in ((r,-width/2),(r-thick,-width/2),(r-thick,width/2),(r,width/2))]
    patch(v,[(i*4+j,i*4+(j+1)%4,(i*4+(j+1)%4+4)%(4*n),(i*4+j+4)%(4*n)) for i in range(n) for j in range(4)],m)
def axle(x,z,half,paint,auto=False):
    rod((x,-half,z),(x,half,z),3.7,steel)
    for sign in (-1,1):
        y=sign*half
        r=z-(6 if auto else 1.6)
        hoop(x,y,z,z,z-r,8 if auto else 4,tyre if auto else steel)
        hoop(x,y,z,r,3.8,4,paint)
        for i in range(12):
            t=tau*i/12
            rod((x,y,z),(x+(r-2)*cos(t),y,z+(r-2)*sin(t)),1.85,paint,7,1.22)
        rod((x,y-8,z),(x,y+8,z),6.5,paint,14)
        rod((x,y+7*sign,z),(x,y+10*sign,z),4,bronze,14)
        for h in range(3):
            line([(x+v,y*.75,z+9+h*1.65+.005*v*v) for v in range(-38+6*h,39-6*h,8)],1.2,steel,6)
def lamp(x,y,z):
    rod((x-5,y,z),(x+6,y,z),6.2,bronze,14,10)
    rod((x+6,y,z),(x+7,y,z),8.7,light,14)
    rod((x-1,y,z+6),(x-1,y,z+12),3,coal)
def harness(dray):
    # Shafts to the hames, breeching, leather traces, reins and bow.
    h=137
    dh=-10 if dray else 0
    for s in (-1,1):
        rod((-78,57*s,85),(184,45*s,106),3.3,oak,10,2.1)
        line([(h+42,s*45,106),(h+47,s*28,145),(h+43,s*16,167),(h+32,0,172)],4.6,leather)
        line([(h+45,s*43,106),(h+52,s*34,97),(h+56,0,92)],4,leather)
        line([(h-9,s*38,91),(h-6,s*33,128),(h-7,s*22,143),(h-7,0,151)],2.5,leather)
        line([(h-5,s*39,100),(h-56,s*36,101),(h-88,s*31,104),(h-108,0,106)],2,leather)
        line([(h+72,0,202+dh*.42),(h+85,s*13,183+dh),(h+102,s*9,155+dh),(h+102,0,152+dh)],1.65,leather)
        line([(h+101,s*10,155+dh),(h+78,s*19,150+dh),(h+5,s*35,128),(46,s*39,123),(-67,s*27,133)],.98,leather)
        rod((h+100,8*s,157+dh),(h+100,13*s,157+dh),3.8,bronze)
        rod((h+39,39*s,108),(h+39,47*s,108),5,bronze)
    line([(180,45*cos(t),106+91*sin(t)) for t in (i*pi/22 for i in range(23))],3.1,oak)
    rod((180,0,194),(180,0,186),2,bronze,10,4)
def carriage(dray):
    clear()
    harness(dray)
    a=oak if dray else red
    axle(-222,48,77,a)
    axle(-70,36,77,a)
    for s in (-1,1):
        plank((-144,s*44,59),(212,10,10),wood)
        plank((-65,s*50,106),(8,6,58),a)
        if not dray:lamp(-63,61*s,124)
        # Driver footboard.
        rod((-71,49*s,87),(-15,49*s,66),2,steel)
    plank((-9,0,67),(29,100,6),wood)
    for j in range(-4,5):plank((-145,j*13,68),(224,12.7,7),oak if j%2 else wood)
    plank((-69,0,114),(40,108,11),leather)
    plank((-70,0,92),(34,95,34),a)
    plank((-85,0,128),(5,104,27),a)
    if dray:
        for s in (-1,1):
            for x in [-250,-190,-130,-48]:
                plank((x,s*61,96),(5,5,62),steel)
            for i in range(3):plank((-145,s*57,80+16*i),(222,4,14),a)
        for i in range(3):plank((-254,0,80+16*i),(4,111,14),wood)
        for x,y,z,h in [(-209,-25,96,49),(-196,26,96,49),(-210,-25,139,36),(-129,0,98,53)]:
            plank((x,y,z),(62,46,h),edge)
            for dx in [-26,26]:
                plank((x+dx,y,z),(4,48,h+2),wood)
            for dz in [-h*.41,h*.41]:plank((x,y,z+dz),(64,48,3),oak)
        for s in [-1,1]:
            line([(-225,s*63,90),(-218,s*40,160),(-220,0,161)],1.3,rope)
    else:
        plank((-204,0,87),(78,116,32),red)
        plank((-208,0,107),(63,112,19),leather)
        plank((-240,0,132),(15,116,66),leather)
        for s in (-1,1):
            plank((-180,s*56,103),(124,7,46),red)
            plank((-180,s*56,127),(124,8,4),bronze)
            plank((-137,s*76,45),(55,32,5),coal)
            rod((-142,s*48,65),(-142,s*76,45),2.6,steel)
            for i in range(6):
                t=i*pi/10
                rod((-189,s*57,119),(-188-69*cos(t),s*60,132+70*sin(t)),1.4,bronze)
        for j in range(13):
            t=j*pi/24
            p=(-188-69*cos(t),132+70*sin(t))
            if j:
                for s in [-1,1]:
                    rod((p[0],60*s,p[1]),(prev[0],60*s,prev[1]),2.3,leather)
                patch([(a,b,c) for (a,c),b in ((prev,-60),(prev,60),(p,60),(p,-60))],[(0,1,2,3),(3,2,1,0)],cloth)
            prev=p
        plank((-174,0,201),(32,123,5),cloth)
    hulls.extend([((-145,0,69),(230,157,120)),((-200,0,149),(106,119,50 if dray else 93)),((33,0,88),(137,95,13))])
    emit('Dray' if dray else 'Victoria')
def van():
    clear()
    axle(135,39,75,edge,True);axle(-119,39,75,edge,True)
    plank((0,0,57),(362,105,14),steel)
    plank((-52,0,69),(256,133,11),green)
    plank((-91,0,131),(185,135,125),green)
    for s in (-1,1):
        for x in range(-175,0,14):plank((x,s*68,130),(1.2,1.3,118),wood)
        for z in [79,184]:
            plank((-91,s*69,z),(190,4,7),oak)
        for x in (-181,-91,0,59):
            plank((x,s*69,132),(6,5,121),oak)
        for z in (101,152):plank((-92,s*70,z),(179,1.6,2),cream)
        plank((28,s*69,99),(58,6,56),green)
        plank((28,s*69,126),(58,6,5),edge)
        plank((28,s*69,49),(135,30,7),coal)
        lamp(164,54*s,101)
        rod((161,54*s,62),(161,54*s,99),3,coal)
        for x in (-119,135):
            for i in range(-7,8):
                t=i*pi/16
                p=(x+51*sin(t),s*76,39+51*cos(t))
                if i>-7:
                    m=(Vector(p)+Vector(prev))*.5
                    for y in range(-10,11,5):
                        rod((p[0],p[1]+y,p[2]),(prev[0],p[1]+y,prev[2]),2.6,coal,7)
                prev=p
    plank((-60,0,196),(261,152,8),coal)
    for s in (-1,1):
        plank((-185,s*32,132),(4,60,101),wood)
        plank((-188,s*32,134),(3,54,93),green)
        for z in (91,169):plank((-191,s*48,z),(3,35,5),steel)
        plank((-191,s*6,130),(3,5,13),bronze)
    plank((25,0,107),(35,114,12),leather)
    plank((7,0,123),(8,110,37),leather)
    plank((59,0,152),(4,130,61),glass)
    for z in [121,155,183]:plank((62,0,z),(5,134,3.8),bronze)
    plank((66,0,91),(8,129,56),green)
    plank((112,0,88),(91,80,54),green)
    for s in (-1,1):
        for x in range(89,140,6):plank((x,s*40,88),(3,3,33),coal)
        lamp(75,s*58,120)
    plank((159,0,89),(8,85,62),bronze)
    plank((164,0,89),(4,76,51),coal)
    for i in range(-31,32,4):plank((166,i,89),(2,1,45),steel)
    rod((160,0,113),(160,0,128),4.4,bronze)
    rod((170,-69,46),(170,69,46),3.7,steel)
    rod((158,0,55),(180,0,55),2.6,steel)
    rod((180,0,55),(180,0,43),2,bronze)
    hulls.extend([((-61,0,110),(247,142,171)),((119,0,73),(106,99,93))])
    for s in (-1,1):
        for x in (-119,135):hulls.append(((x,73*s,43),(79,23,77)))
    emit('Delivery')
def equipment():
    # Static museum silhouette, with a folded leather sling. No operating components.
    clear()
    plank((0,0,15),(12,5,30),wood)
    plank((-1,0,2),(12,5.3,3),steel)
    rod((2,0,25),(5,0,38),4,wood,10,3)
    rod((5,0,37),(6,0,103),3.7,oak,10,1.9)
    rod((7.5,0,36),(7.5,0,53),2.7,steel)
    rod((8.1,0,50),(8.1,0,130),1.25,steel)
    for z in (68,98):rod((6,0,z),(6,0,z+2),3.6,steel)
    rod((7,0,128),(7,0,130),1.2,steel,10,1.4)
    line([(-3,0,9),(-7,0,40),(-6,0,73),(5,0,95)],1.35,leather)
    emit('Sling')
def export(ob,key,mat):
    name='SM_NT_'+key
    ob.name=ob.data.name=name
    ob.data.materials.clear()
    ob.data.materials.append(bpy.data.materials.new('Slot'))
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=ob
    ob.select_set(True)
    for i,(pos,size) in enumerate(hulls):
        bpy.ops.mesh.primitive_cube_add(size=1,location=Vector(pos)*.01)
        obj=bpy.context.object
        obj.name=f'UCX_{name}_{i:02}'
        obj.dimensions=Vector(size)*.01
        bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    bpy.ops.object.select_all(action='SELECT')
    box=list(zip(*[(100*x,-100*y,100*z) for x,y,z in (p.co for p in ob.data.vertices)]))
    f=store/(name+'.fbx')
    bpy.ops.export_scene.fbx(filepath=str(f),use_selection=True,object_types={'MESH'},axis_forward='-Y',axis_up='Z',
        bake_anim=False,use_triangles=True,mesh_smooth_type='FACE',path_mode='STRIP')
    index[key]=dict(mesh=name,material=mat,ucx=len(hulls),sha=sha(f),
        bounds=[[round(func(v),2) for v in box] for func in (min,max)])
    print('STOCK',key,len(ob.data.polygons),index[key]['bounds'],flush=True)
def emit(key):
    mesh=bpy.data.meshes.new(key)
    mesh.from_pydata([Vector(p)*.01 for p in vertices],[],faces)
    mesh.update()
    uv=mesh.uv_layers.new()
    for poly,idx in zip(mesh.polygons,pigment,strict=True):
        for j in poly.loop_indices:
            x,y,z=mesh.vertices[mesh.loops[j].vertex_index].co
            uv.data[j].uv=((idx+.5+.31*sin(x+4*y+z*2))/16,.5+.48*sin(x*2+z+y*.8))
    ob=bpy.data.objects.new(key,mesh)
    bpy.context.collection.objects.link(ob)
    export(ob,key,'Livery')
def horse(filename,key):
    clear()
    file=store/(filename+'.glb')
    raw=file.read_bytes()
    length=struct.unpack('<I',raw[12:16])[0]
    meta=json.loads(raw[20:20+length])
    for img in meta['images']:
        v=meta['bufferViews'][img['bufferView']]
        n=length+28+v['byteOffset']
        (store/('T_NT_'+key+'_'+img['name']+'.jpg')).write_bytes(raw[n:n+v['byteLength']])
    bpy.ops.import_scene.gltf(filepath=str(file))
    ob,=[o for o in bpy.context.scene.objects if o.type=='MESH']
    bottom=min(v.co.z for v in ob.data.vertices)
    for v in ob.data.vertices:
        x,y,z=v.co
        v.co=Vector((-y,x,z-bottom))*1.20
    ob.data.update()
    assert max(v.co.z for v in ob.data.vertices if v.co.x>.04)>1.95
    hulls.extend([((-22,0,108),(148,60,80)),((59,0,151),(61,40,83)),((93,0,166),(38,27,42)),
                  ((-81,0,45),(34,46,89)),((32,0,45),(36,41,90))])
    export(ob,key,key)
def automobile():
    clear()
    assets=root/'Saved/Auto/Parts'
    parts=json.loads((assets/'parts.json').read_text())
    for key,p in parts.items():
        name='SM_C24_'+key+'.fbx'
        path=root/'Saved/Half'/name
        prior=set(bpy.context.scene.objects)
        bpy.ops.import_scene.fbx(filepath=str(path if path.is_file() else assets/name),use_image_search=False)
        ob,=[o for o in bpy.context.scene.objects if o not in prior and o.type=="MESH"]
        bpy.context.view_layer.objects.active=ob
        ob.location=Vector((p[0],-p[1],p[2]))*.01
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.join()
    ob=bpy.context.object
    bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    assert 3.7<ob.dimensions.x<4.2,ob.dimensions
    hulls.extend([((0,0,72),(374,148,88)),((-56,0,137),(216,130,66))])
    for x in (147,-121):
        for s in (-1,1):hulls.append(((x,61*s,37),(70,29,69)))
    export(ob,'Tourer','C24')
def bake():
    # FBX has a time of export. Re-exporting identical geometry changes the
    # provenance hash on every run, invalidating already imported UE packages.
    recipe = root/'Docs/Historical/Gates/StreetSources.json'
    if recipe.is_file():
        expected = json.loads(recipe.read_text())
        for name,digest in expected['inputs'].items():
            if sha(root/name) != digest:
                raise ValueError(f'Source changed: {name}. Prepare a new delivery before reimport.')
        outputs = expected['outputs']
        present = [k for k in outputs if (store/k).exists()]
        if present:
            if len(present)!=len(outputs) or any(sha(store/k)!=outputs[k] for k in present):
                raise ValueError('Partial or changed transit delivery. Preserving existing files.')
            print('STOCK HIT',len(present))
            return
    palette()
    equipment()
    horse('brown-horse','Bay')
    horse('draft-horse','Draft')
    carriage(False)
    carriage(True)
    van()
    automobile()
    (store/'stock.json').write_text(json.dumps(index,indent=2))

if __name__ == '__main__':
    bake()
