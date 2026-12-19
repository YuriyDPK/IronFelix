"""Blender background import of the Meshy C24 zip passed after --. Units in metres."""
import bpy
import bmesh
import json
import sys
import zipfile
from pathlib import Path
from mathutils import Vector

archive = Path(sys.argv[sys.argv.index("--") + 1])
out = Path.cwd() / "Saved/Auto/Parts"
out.mkdir(exist_ok=True, parents=True)
with zipfile.ZipFile(archive) as src:
    for suffix in (".fbx", ".png", "_metallic.png", "_roughness.png", "_normal.png"):
        name, = [n for n in src.namelist() if n.endswith("_quad" + suffix)]
        (out / ("RB" + suffix)).write_bytes(src.read(name))

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(out/"RB.fbx"), use_image_search=False)
source, = bpy.context.scene.objects
assert len(source.data.vertices) == 31663 and len(source.data.uv_layers) == 1
bm = bmesh.new()
bm.from_mesh(source.data)
bm.transform(source.matrix_world)
bpy.data.objects.remove(source, do_unlink=True)

# Meshy's steering rim is a disconnected island. Keep the column on the body.
def island(seed, allowed):
    todo = [seed]
    found = {seed}
    while todo:
        face = todo.pop()
        for edge in face.edges:
            for n in edge.link_faces:
                if n not in found and n in allowed:
                    found.add(n)
                    todo.append(n)
    return found

# Cut through the side skins and hubs. Blender interpolates the existing UVs.
for axis, planes in [(0,[-.372,.27,.34,.792]),(1,[-.5,-.4,.4,.5]),(2,[.64,1.165])]:
    for value in planes:
        normal = Vector((0,0,0))
        normal[axis] = 1
        faces = [f for f in bm.faces if min(v.co[axis] for v in f.verts) < value
                 and max(v.co[axis] for v in f.verts) > value]
        subset = set(faces)
        for f in faces:
            subset.update(f.edges)
            subset.update(f.verts)
        bmesh.ops.bisect_plane(bm,geom=list(subset),plane_co=normal*value,plane_no=normal,dist=1e-6)

centres = {f:f.calc_center_median() for f in bm.faces}
parts = {}
remaining = set(centres)
def take(name, pivot, faces):
    assert faces and faces <= remaining, name
    parts[name] = (Vector(pivot), faces)
    remaining.difference_update(faces)

seed = min(remaining,key=lambda f:(centres[f]-Vector((-.155,.405,1.36))).length)
rim = island(seed,remaining)
assert 80 < len(rim) < 450
take("Steering",(-.155,.218,1.36),rim)
for side, sign in [('L',-1),('R',1)]:
    for axle,x,z in [('F',-1.47,.383),('R',1.208,.379)]:
        allowed = {f for f in remaining if centres[f].y*sign > .5 and
                   (centres[f].x-x)**2 + (centres[f].z-z)**2 < .408**2}
        seed = min(allowed,key=lambda f:centres[f].z)
        wheel = island(seed,allowed)
        assert len(wheel)>1000
        take("Wheel"+axle+side,(x,sign*.607,z),wheel)
    for row,a,b in [('F',-.372,.27),('R',.34,.792)]:
        panel = {f for f in remaining if a < centres[f].x < b and
                 .64 < centres[f].z < 1.165 and centres[f].y*sign > .4}
        take("Door"+row+side,(a,sign*.531,.68),panel)
take('Body',(0,0,0),remaining.copy())
assert not remaining
bm.verts.index_update()
bm.faces.index_update()
layer = bm.loops.layers.uv.active
assert layer
# FBX exporter uses -Y forward, UE reflects Y. Vehicle nose is +X in UE.
def orient(p):
    return Vector((-p.x,-p.y,p.z))

manifest = {}
mat = bpy.data.materials.new("C24")
mat.use_nodes=True
tex=mat.node_tree.nodes.new('ShaderNodeTexImage')
tex.image=bpy.data.images.load(str(out/'RB.png'))
mat.node_tree.links.new(tex.outputs[0],mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'])
for key,(pivot,faces) in parts.items():
    name = 'SM_C24_'+key
    faces = sorted(faces,key=lambda f:f.index)
    verts = sorted({v for f in faces for v in f.verts},key=lambda v:v.index)
    indices = {v:i for i,v in enumerate(verts)}
    m = bpy.data.meshes.new(name)
    m.from_pydata([orient(v.co-pivot) for v in verts],[],[[indices[v] for v in f.verts] for f in faces])
    uv = m.uv_layers.new()
    for poly,face in zip(m.polygons,faces):
        poly.use_smooth = True
        for i,l in zip(poly.loop_indices,face.loops):
            uv.data[i].uv = l[layer].uv
    m.update()
    m.materials.append(mat)
    obj=bpy.data.objects.new(name,m)
    bpy.context.collection.objects.link(obj)
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active=obj
    bpy.ops.export_scene.fbx(filepath=str(out/(name+'.fbx')),use_selection=True,
        axis_forward="-Y",axis_up="Z",mesh_smooth_type="FACE",bake_anim=False,
        use_triangles=True,path_mode="STRIP",use_custom_props=False)
    obj.location=orient(pivot)
    manifest[key]=[round(100*t,4) for t in (-pivot.x,pivot.y,pivot.z)]
    print('C24',key,len(faces),manifest[key],[round(t,3) for t in obj.dimensions])
bm.free()
(out/'parts.json').write_text(json.dumps(manifest,indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(out/'C24.blend'))
