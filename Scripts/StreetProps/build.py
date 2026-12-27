"""Blender background export. Pass -- preview to also render changed catalogue entries."""
from pathlib import Path
import bpy,sys,hashlib,time,json
from mathutils import Vector
from math import cos,sin,tau
src=Path(__file__).resolve().parent
sys.path.insert(0,str(src))
import forms

out=src.parents[1]/'Saved/StreetProps'
out.mkdir(parents=True,exist_ok=True)
def digest(b): return hashlib.sha256(b).hexdigest()
def hashfile(p): return digest(p.read_bytes()) if p.is_file() else None
start=time.monotonic()
preview='preview' in sys.argv
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
mat=bpy.data.materials.new('SP17')
mat.use_nodes=True
nt=mat.node_tree
image=bpy.data.images.load(str(out/'T_SP17_C.png'))
tex=nt.nodes.new('ShaderNodeTexImage')
tex.image=image
nt.links.new(tex.outputs['Color'],nt.nodes.get('Principled BSDF').inputs['Base Color'])
sc.render.engine='CYCLES'
sc.cycles.samples=6
sc.cycles.max_bounces=2
sc.cycles.use_denoising=True
sc.render.resolution_x=sc.render.resolution_y=480
sc.render.resolution_percentage=100
sc.render.film_transparent=True
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGBA'
sc.world=bpy.data.worlds.new('Studio')
sc.world.color=(.49,.53,.58)
def studio(name,data,loc):
    ob=bpy.data.objects.new(name,data)
    sc.collection.objects.link(ob)
    ob.location=loc
    ob.rotation_euler=(-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    return ob
light=studio('Window',bpy.data.lights.new('Window','SUN'),(-4,-6,9))
light.data.energy=3.1
light.data.angle=.31
rim=studio('Rim',bpy.data.lights.new('Rim','SUN'),(2,4,3))
rim.data.energy=2.2
sc.camera=cam=studio('Catalogue',bpy.data.cameras.new('Catalogue'),(4,-8,3))
cam.data.type='ORTHO'
def mesh(name,vs,fs):
    me=bpy.data.meshes.new(name)
    me.from_pydata(vs,[],fs)
    assert not me.validate(),name
    me.update()
    ob=bpy.data.objects.new(name,me)
    sc.collection.objects.link(ob)
    ob.select_set(True)
    return ob
def ucx(name,desc):
    x,y,z,w,d,h,n=desc
    unit=[(-1,-1),(1,-1),(1,1),(-1,1)] if n==4 else [(cos(tau*i/n),sin(tau*i/n)) for i in range(n)]
    p=[(x+a*w/2,y+b*d/2,z+k*h/2) for k in (-1,1) for a,b in unit]
    f=[list(range(n))[::-1],list(range(n,n*2))]+[[i,(i+1)%n,n+(i+1)%n,n+i] for i in range(n)]
    return mesh(name,p,f)

def render(ob,key,thumb):
    coords=[v.co.copy() for v in ob.data.vertices]
    direction=Vector((.45,-1,.37))
    if key in ['Hatch','Ring','Sled','Hawser','Landing','Grate','Track','Span']: direction.z=1.07
    if key in ['Hanging','Spout']: direction.x=1.62
    cam.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler()
    rot=cam.rotation_euler.to_matrix()
    p=list(zip(*(rot.transposed()@v for v in coords)))
    cam.data.ortho_scale=1.165*max(max(v)-min(v) for v in p[:2])
    cam.location=rot@Vector([(min(v)+max(v))/2 for v in p])+direction*12
    sc.render.filepath=str(thumb)
    bpy.ops.render.render(write_still=True)

cache=out/'source.json'
previous=json.loads(cache.read_text()) if cache.exists() else {}
exported={}
hits=0
rendered=0
# Version the FBX format separately from changes to the preview renderer.
# The first revision is the source digest of the exporter used for the delivered files.
# Bump this identifier when changing axes, tangents, triangulation or hull generation.
FBX_REVISION='e5860df9fc2eb0909ef66265f71055dd3917418aa0be65969441f8f62be1a434'
rev=FBX_REVISION+bpy.app.version_string
texture=hashfile(out/'T_SP17_C.png')
forms.generate()
for key,item in forms.scenery().items():
    name='SM_SP17_'+key
    old=previous.get(key,{})
    target=out/(name+'.fbx')
    thumb=out/(key+'.png')
    source=digest((rev+json.dumps(item,separators=(',',':'))).encode())
    bake=old.get('geometry')!=source or not target.exists() or hashfile(target)!=old.get('fbx')
    thumb_id=source+texture
    draw=preview and item['group']!='set' and (old.get('thumbnail')!=thumb_id or not thumb.exists() or hashfile(thumb)!=old.get('thumb_sha'))
    if not bake: hits+=1
    if not bake and not draw:
        exported[key]=old
        continue
    ob=mesh(name,item['v'],item['f'])
    bpy.context.view_layer.objects.active=ob
    me=ob.data
    me.materials.append(mat)
    layer=me.uv_layers.new(name='Surface')
    for f,uv,smooth in zip(me.polygons,item['uv'],item['smooth'],strict=True):
        f.use_smooth=smooth
        for j,st in zip(f.loop_indices,uv,strict=True): layer.data[j].uv=st
    tri=ob.modifiers.new('Triangulate','TRIANGULATE')
    tri.quad_method='FIXED'
    bpy.ops.object.modifier_apply(modifier=tri.name)
    me=ob.data
    me.calc_tangents()
    assert min(p.area for p in me.polygons)>1.e-10,key
    assert min(l.tangent.length for l in me.loops)>.99,key
    assert all(0<u<1 and 0<v<1 for u,v in [d.uv for d in me.uv_layers.active.data]),key
    if draw:
        render(ob,key,thumb)
        rendered+=1
    hulls=[]
    if bake:
        hulls=[ucx('UCX_'+name+f'_{i:03d}',desc) for i,desc in enumerate(item['ucx'])]
        result=bpy.ops.export_scene.fbx(filepath=str(target),use_selection=True,axis_forward='-Y',axis_up='Z',
            mesh_smooth_type='FACE',bake_anim=False,use_triangles=True,use_tspace=True,path_mode='STRIP',use_custom_props=False)
        assert result=={'FINISHED'}
    info={k:v for k,v in item.items() if k not in ('v','uv','smooth','f')}
    xyz=list(zip(*[(100*x,-100*y,100*z) for x,y,z in item['v']]))
    info.update(geometry=source,fbx=hashfile(target),mesh=name,triangles=len(me.polygons),
                bounds=[[round(func(v),4) for v in xyz] for func in (min,max)],
                thumbnail=thumb_id if draw else old.get('thumbnail'),thumb_sha=hashfile(thumb))
    assert bool(info['ucx'])==(info['policy'] in ['solid','support']),key
    exported[key]=info
    for o in hulls+[ob]:
        data=o.data
        bpy.data.objects.remove(o,do_unlink=True)
        bpy.data.meshes.remove(data)
assert len({i['geometry'] for i in exported.values()})==len(exported)
if previous!=exported: cache.write_text(json.dumps(exported,ensure_ascii=False,indent=2))
print('SP17 export',len(exported),'hit',hits,'previews',rendered,'seconds',round(time.monotonic()-start,2))
