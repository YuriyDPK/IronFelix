"""Compile surveyed placement rows. UE may stage them only in a NEW collection-owned map."""
from pathlib import Path
from math import cos,sin,radians,isfinite,dist
import os,json,sys,re,hashlib
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from layout import ue,ANGLE,BASE
root=here.parents[1]
registry=json.loads((root/'Docs/StreetProps/manifest.json').read_text())
def require(ok,reason):
    if not ok: raise ValueError(reason)
def fingerprint(data): return hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()
def xyz(p,yaw,local):
    x,y,z=local
    c,s=cos(radians(yaw)),sin(radians(yaw))
    return [round(a+b,4) for a,b in zip(p,(x*c-y*s,x*s+y*c,z))]
def separated(left,right,epsilon=.5):
    # Separating axes for two vertical oriented boxes, including projected Y and X.
    a,b=left
    c,d=right
    for axis in [(0,0,1)]+[(cos(radians(v)),sin(radians(v)),0) for v in (b,b+90,d,d+90)]:
        def extent(points):
            values=[sum(x*y for x,y in zip(p,axis)) for p in points]
            return min(values),max(values)
        lo,hi=extent(a)
        low,high=extent(c)
        if min(hi,high)-max(lo,low)<=epsilon: return True
    return False

def compile_plan(spec):
    require(spec['month_julian']==registry['month_julian'],'Month outside the evidence register')
    require(re.fullmatch('[A-Za-z][A-Za-z0-9_]{0,40}',spec['zone']),'Invalid zone')
    output={}
    boxes=[]
    for row in spec['entries']:
        name=row['key']
        k=row['id']
        a=registry['assets'][k]
        require(name not in output and re.fullmatch('[A-Za-z0-9_]+',name),'Duplicate or invalid key')
        require(row['state'] in registry['states'] and 'scale' not in row,'Unknown state or non-unit scale')
        require(row.get('support_id') and row.get('evidence'),'Missing support or location evidence')
        require(len(row['survey_m'])==3 and all(isfinite(x) for x in row['survey_m']+[row['angle']]),name)
        p=ue(*row['survey_m'])
        yaw=ANGLE+row['angle']
        sockets=[xyz(p,yaw,v) for v in a['anchors_local_cm']]
        join=row.get('join_previous')
        if join:
            require(len(sockets)>1 and join in output and len(output[join]['anchors_cm'])>1 and
                    dist(output[join]['anchors_cm'][-1],sockets[0])<.5,'Connector mismatch '+name)
        b0,b1=a['bounds_cm']
        corners=[xyz(p,yaw,[x,y,z]) for x in (b0[0],b1[0]) for y in (b0[1],b1[1]) for z in (b0[2],b1[2])]
        box=[list(map(min,zip(*corners))),list(map(max,zip(*corners)))]
        if a['profile']=='BlockAll':
            for area in spec['reserved']:
                l,h=area['bounds_cm']
                pts=[[x,y,z] for x in (l[0],h[0]) for y in (l[1],h[1]) for z in (l[2],h[2])]
                require(separated((corners,yaw),(pts,0)),'Reserved corridor '+area['id'])
            for other,limits in boxes:
                # The cornices on connected fence posts overhang the module ends by 22 mm.
                overlap=4.5 if other==join and a['category']=='fence' else .5
                require(separated((corners,yaw),limits,overlap),'Check clearance '+name+' / '+other)
            boxes.append((name,(corners,yaw)))
        output[name]=dict(mesh=a['path'],material=registry['states'][row['state']],position_cm=p,
            yaw_deg=yaw,anchors_cm=sockets,bounds_cm=box,profile=a['profile'],support_id=row['support_id'],
            evidence=row['evidence'],revision=a['revision'])
    require(bool(output),'Empty plan')
    return dict(level=BASE+'/Stages/L_SP17_'+spec['zone'],placements=output)

def stage(u,plan):
    # No load/save of the shared world, no actor deletion. Refuse changes to existing stage IDs.
    lib=u.EditorAssetLibrary
    levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
    actors=u.get_editor_subsystem(u.EditorActorSubsystem)
    def current(): return u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world().get_path_name().split('.')[0]
    level=plan['level']
    require(current()=='/Engine/Maps/Entry' and level.startswith(BASE+'/Stages/L_SP17_'),'Start from Entry')
    loaded={}
    for name,r in plan['placements'].items():
        mesh=lib.load_asset(r['mesh'])
        mat=lib.load_asset(r['material'])
        require(mesh and mat and lib.get_metadata_tag(mesh,'SP17')==r['revision'],name)
        loaded[name]=(mesh,mat)
    existed=lib.does_asset_exist(level)
    require((levels.load_level(level) if existed else levels.new_level(level)) and current()==level,'Wrong stage')
    existing={a.get_actor_label():a for a in actors.get_all_level_actors() if 'SP17_STAGE' in map(str,a.tags)}
    if existed:
        require(set(existing)==set(plan['placements']),'Stage changed, choose another zone')
    for name,r in plan['placements'].items():
        sig='SP17_'+fingerprint(r)[:16]
        pos=u.Vector(*r['position_cm'])
        rot=u.Rotator(yaw=r['yaw_deg'])
        if existed:
            a=existing[name]
            c=a.static_mesh_component
            require(sig in map(str,a.tags) and (a.get_actor_location()-pos).length()<.1 and
                    abs((a.get_actor_rotation().yaw-rot.yaw+180)%360-180)<.01 and
                    (a.get_actor_scale3d()-u.Vector(1,1,1)).length()<1.e-5 and
                    (c.static_mesh,c.get_material(0))==loaded[name] and str(c.get_collision_profile_name())==r['profile'],name)
            continue
        a=actors.spawn_actor_from_class(u.StaticMeshActor,pos,rot,False)
        a.set_actor_label(name)
        a.tags=[u.Name('SP17_STAGE'),u.Name(sig)]
        c=a.static_mesh_component
        c.set_static_mesh(loaded[name][0])
        c.set_material(0,loaded[name][1])
        c.set_collision_profile_name(r['profile'])
    if not existed: require(current()==level and levels.save_current_level(),'Save failed')
    print('SP17 stage',level,'cache',existed)

if __name__=='__main__':
    if 'SP17_PLAN' in os.environ:
        import unreal
        stage(unreal,compile_plan(json.loads(Path(os.environ['SP17_PLAN']).read_text())))
    else:
        plan=compile_plan(json.loads(Path(sys.argv[1]).read_text()))
        print(json.dumps(plan,ensure_ascii=False,indent=2))
