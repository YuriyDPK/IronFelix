"""Bake per-rig walk cycles in UE. Use planted ankle targets and a two-link knee solve."""
import math, json, hashlib, os
from pathlib import Path
import unreal as u

src=Path(__file__).resolve().parent
repo=src.parents[2]
assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()==repo
assert json.loads((repo/'Saved/Architecture/Integration.lock').read_text())['pid']==os.getppid()
pool=repo/'Saved/Gates/People'
out=repo/'Saved/Gates'/os.environ['GATES_TAG']
library=u.EditorAssetLibrary
api=u.AnimPoseExtensions
spaces=u.AnimPoseSpaces
tools=u.AssetToolsHelpers.get_asset_tools()
lanes=json.loads((src/'lanes.json').read_text())
# full stride relative to original, upper arm swing, trunk pitch, counterrotation,
# lateral transfer, torso cant, elbow flex, foot clearance, resting head pitch (degrees)
profiles={
    'Promenade':(.81,.76,1,3.8,1.30,1.3,6,.86,0),
    'Brisk':(.98,1.17,4,5.4,.84,1.6,10,1.15,0),
    'Matron':(.65,.55,5,2,.98,2.1,12,.69,3),
    'Elder':(.68,.59,9,2.2,1.16,2.4,8,.72,4),
    'Patrol':(.95,1.02,-1,1.5,.67,.5,2,1.29,-1),
    'Shore':(.91,1.04,2,3.4,1.34,2,5,1.03,1),
    'Officer':(.85,.68,0,1.4,.72,.65,9,.98,0),
    'Leisure':(.86,.78,3,3,1,.95,6,.92,1),
    'Post':(.92,.64,-1,.8,.55,.3,1,1,0),
}
cast=['Shore','Shore','Leisure','Brisk','Elder','Officer','Elder','Leisure','Patrol',
      'Matron','Patrol','Elder','Leisure','Elder','Promenade','Brisk','Brisk','Promenade',
      'Matron','Matron','Post','Patrol','Leisure','Post']
def xyz(a):return a.x,a.y,a.z
def V(a,b,c):return u.Vector(float(a),float(b),float(c))
def dot(a,b):return a.x*b.x+a.y*b.y+a.z*b.z
def unit(a):return a/max(.000001,math.sqrt(dot(a,a)))
def quat(q):return q.x,q.y,q.z,q.w
def norm(q):
    den=math.sqrt(sum(t*t for t in q))
    return tuple(t/den for t in q)
def inv(q):
    x,y,z,w=q
    return -x,-y,-z,w
def mul(a,b):
    x,y,z,w=a
    X,Y,Z,W=b
    return w*X+x*W+y*Z-z*Y,w*Y+y*W+z*X-x*Z,w*Z+z*W+x*Y-y*X,w*W-x*X-y*Y-z*Z
def vec(q,p):return V(*mul(mul(q,(*xyz(p),0)),inv(q))[:3])
def align(a,b):
    a,b=unit(a),unit(b)
    return norm((a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x,1+dot(a,b)))
def rot(axis,degs):
    h=math.radians(degs)*.5
    v=[0.,0.,0.,math.cos(h)]
    v[axis]=math.sin(h)
    return tuple(v)
I=(0.,0.,0.,1.)
def key_at(s,f):
    return api.get_anim_pose_at_time(s,f/30.,u.AnimPoseEvaluationOptions())

def bake(i):
    key=f'P{i:02}'
    role,h,speed,*_=lanes[i]
    family=cast[i]
    stride,swing,bend,turn,sway,lean,elbow,lift,nod=profiles[family]
    stride*=1+((i*3)%7-3)*.008
    base=json.loads((pool/key/'unreal.json').read_text())
    spec=json.loads((pool/key/'spec.json').read_text())
    template=library.load_asset(base['motion'])
    assert template and abs(template.get_play_length()-133/30.)<.003
    dest='/Game/Characters/Petrograd1917/Cycles'
    name='A_'+key+'_'+family
    path=dest+'/'+name
    version=hashlib.sha256(Path(__file__).read_bytes()+json.dumps([base['asset'],h,family]).encode()).hexdigest()
    seq=library.load_asset(path) if library.does_asset_exist(path) else None
    hit=seq and library.get_metadata_tag(seq,'GaitKey')==version
    if not hit:
        assert not seq or library.get_metadata_tag(seq,'GaitKey'),path
        if not seq:
            seq=tools.duplicate_asset(name,dest,template)
        assert seq and seq!=template
        names=['Hips','Spine','Spine2','Head']+[s+j for s in ('Left','Right') for j in ('UpLeg','Leg','Foot','Arm','ForeArm')]
        tracks={k:[] for k in names}
        original=[key_at(template,j) for j in range(134)]
        assert set(names)<=set(map(str,api.get_bone_names(original[0])))
        def get(j,k,sp=spaces.WORLD):
            return api.get_bone_pose(original[j],k,sp)
        for f in range(134):
            j=0 if f==31 else f
            gait=min(1.,max(0.,(43-f)/12.))
            gait=gait*gait*(3-2*gait)
            angle=2*math.pi*min(f,31)/31.
            breath=2*math.pi*max(0,f-43)/90.
            step=math.cos(angle)*gait
            load=math.sin(angle)*gait
            def change(k,delta,parent=I,loc=None):
                l=get(j,k,spaces.LOCAL)
                q=quat(l.rotation)
                par=mul(quat(get(j,k).rotation),inv(q))
                result=norm(mul(mul(inv(par),mul(inv(parent),delta)),mul(par,q)))
                tracks[k].append((l.translation if loc is None else loc,u.Quat(*result),l.scale3d))
            hip=get(j,'Hips').translation
            bias=V((sway-1.)*hip.x*gait,0.,-gait*(1.-stride)*7)
            change('Hips',I,loc=get(j,'Hips',spaces.LOCAL).translation+bias)
            back=mul(rot(0,-bend),mul(rot(2,step*turn),rot(1,lean*load)))
            change('Spine',back)
            chest=mul(rot(2,turn*.42*step),back)
            change('Spine2',chest,back)
            change('Head',mul(rot(0,-nod+.85*math.sin(2*angle)*gait),rot(2,1.9*math.sin(breath+i)*(1-gait))),chest)
            for side,sign in [('Left',1),('Right',-1)]:
                up,knee,shoe=[side+x for x in ('UpLeg','Leg','Foot')]
                a,b,c=[get(j,n).translation for n in (up,knee,shoe)]
                femur,tibia=(b-a).length(),(c-b).length()
                # Feet move in the Y direction of these Mixamo rigs. Keep stance height.
                goal=V(c.x+bias.x*.12,c.y*(1-(1.-stride)*gait),c.z+max(0.,c.z-17)*(lift-1)*gait)
                pa=a+bias
                ray=unit(goal-pa)
                span=min((goal-pa).length(),femur+tibia-.001)
                shift=(femur*femur-tibia*tibia+span*span)/(2*span)
                pole=b-a-ray*dot(b-a,ray)
                if pole.y<.85:pole=V(.07*sign,1.,0.)
                pole=unit(pole-ray*dot(pole,ray))
                pb=pa+ray*shift+pole*math.sqrt(max(0,femur*femur-shift*shift))
                pc=pa+ray*span
                q1=align(b-a,pb-pa)
                q2=align(c-b,pc-pb)
                change(up,q1)
                change(knee,q2,q1)
                change(shoe,I,q2)
                arm=mul(rot(0,-sign*step*(swing-1)*31+bend*.55),chest)
                change(side+'Arm',arm,chest)
                fore=mul(rot(0,elbow*(.77+.23*sign*step)),arm)
                change(side+'ForeArm',fore,arm)
        ctrl=seq.controller
        ctrl.open_bracket('Street cycle '+family,False)
        try:
            for n,fr in tracks.items():
                assert ctrl.set_bone_track_keys(n,*map(list,zip(*fr)),False),n
        finally:
            ctrl.close_bracket(False)
        library.set_metadata_tag(seq,'GaitKey',version)
        assert library.save_loaded_asset(seq,False)
    assert seq.get_editor_property('skeleton')==template.get_editor_property('skeleton')
    def at(f,b):return api.get_bone_pose(key_at(seq,f),b,spaces.WORLD).translation
    seam=max((at(0,b)-at(31,b)).length() for b in ('LeftFoot','RightHand','Head'))
    assert seam<.8,(key,seam)
    ankle=[at(j,'LeftFoot') for j in range(0,31,2)]
    shoe=min(p.z for p in ankle)
    assert -5<shoe<28 and 126<at(0,'Head').z<195,(key,shoe)
    return dict(clip=path,role=role,style=family,stride=round(163*stride*h/spec['height'],2),closure_cm=round(seam,3),
        ankle_range_cm=round(max(p.y for p in ankle)-min(p.y for p in ankle),2),key=version)
data={}
for index in range(24):
    data[f'P{index:02}']=bake(index)
    print('GATES_GAIT',index,data[f'P{index:02}']['style'])
(out/'cycles.json').write_text(json.dumps(data,indent=2))
print('GATES_DONE gaits')
