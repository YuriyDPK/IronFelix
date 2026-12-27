"""Only the gallery may be opened or saved here. Replay checks the serialized instances."""
from pathlib import Path
from math import sin,cos,radians
import json,time,os
import unreal as u
from layout import rows,views,point,DEMO,ANGLE

out=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir()))/'StreetProps'
levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
worlds=u.get_editor_subsystem(u.UnrealEditorSubsystem)
lib=u.EditorAssetLibrary
V,R=u.Vector,u.Rotator
def world():
    w=worlds.get_editor_world()
    assert w.get_path_name().split('.')[0]==DEMO,w
    return w
def spawn(cls,label,loc,rot):
    world()
    ob=actors.spawn_actor_from_class(cls,V(*loc),rot,False)
    ob.set_actor_label('SP17_'+label)
    ob.tags=[u.Name('SP17'),u.Name('SP17_'+label)]
    return ob
def tm(row):
    t=u.Transform()
    t.translation=V(*row['at'])
    t.rotation=R(yaw=row['yaw']).quaternion()
    return t

def validate(data,groups,cameras):
    result={}
    labels={a.get_actor_label():a for a in actors.get_all_level_actors() if 'SP17' in map(str,a.tags)}
    assert len(labels)==len(groups)+len(cameras)+4,len(labels)
    for (k,state),items in groups.items():
        a=labels['SP17_'+k+'_'+state]
        c=a.get_component_by_class(u.InstancedStaticMeshComponent)
        assert c.get_instance_count()==len(items)
        assert c.static_mesh.get_name()==data[k]['mesh']
        assert c.get_material(0).get_name()=='MI_SP17_'+state
        assert str(c.get_collision_profile_name())==('BlockAll' if data[k]['ucx'] else 'NoCollision')
        for i,row in enumerate(items):
            t=c.get_instance_transform(i,True)
            e=tm(row)
            assert (t.translation-e.translation).length()<.1 and (t.scale3d-V(1,1,1)).length()<.0001,(k,i)
            assert abs((t.rotation.rotator().yaw-row['yaw']+180)%360-180)<.01,(k,i)
    w=world()
    opts=[u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,False]
    by_path={a.get_component_by_class(u.InstancedStaticMeshComponent).get_path_name():a
             for a in labels.values() if a.get_component_by_class(u.InstancedStaticMeshComponent)}
    def trace(p,q):
        hit=u.SystemLibrary.line_trace_single(w,p,q,*opts)
        if not hit: return None
        details=hit.export_text()
        assert 'bBlockingHit=True' in details,details
        found=[a for path,a in by_path.items() if "'"+path+"'" in details]
        assert len(found)==1,details
        return found[0]
    blocked=[]
    for (k,state),items in groups.items():
        if not data[k]['ucx'] or data[k]['group']=='set': continue
        row=items[0]
        x,y,z,dx,dy,dz,_=data[k]['ucx'][0]
        a=radians(row['yaw'])
        center=V(*row['at'])+V(100*(cos(a)*x+sin(a)*y),100*(sin(a)*x-cos(a)*y),z*100)
        offset=V(-sin(a),cos(a),0)*(dy*50+4)
        hit=trace(center+offset,center)
        label=hit.get_actor_label() if hit else None
        assert label=='SP17_'+k+'_'+state,(k,label)
        blocked.append(label)
    print('SP17 trace blocking',len(blocked))
    supports=[]
    for y,z in [(-5.91,0),(0,-.12),(6.37,0)]:
        for i in range(-29,30):
            p=V(*point(i*.5,y,z))
            hit=trace(p+V(0,0,20),p-V(0,0,22))
            assert hit and hit.get_actor_label().startswith(('SP17_Road','SP17_Walk')),(i,y,hit)
            supports.append(hit.get_actor_label())
        ends=[V(*point(x,y,z+1)) for x in [-14.45,14.45]]
        assert not u.SystemLibrary.capsule_trace_single(w,*ends,42.,96.,*opts),y
    print('SP17 trace supports',len(supports))
    for k in cameras:
        cameras[k]['object']=labels['SP17_Camera_'+k].get_name()
    result.update(blocked=blocked,supports=len(supports),clear_corridors=3,instance_groups=len(groups),
                  instances=sum(map(len,groups.values())),cameras=cameras)
    return result

def assemble(inventory,mats,bp):
    start=time.monotonic()
    data=json.loads((out/'source.json').read_text())
    groups={}
    for row in rows(): groups.setdefault((row['id'],row['state']),[]).append(row)
    assert set(inventory)=={k for k,_ in groups}
    cameras={name:dict(at=p,yaw=yaw,pitch=pitch,fov=fov) for name,(p,yaw,pitch,fov) in views().items()}
    assert worlds.get_editor_world().get_path_name().startswith('/Engine/Maps/Entry.')
    existing=lib.does_asset_exist(DEMO)
    if existing: assert levels.load_level(DEMO)
    else: assert levels.new_level(DEMO)
    print('SP17 world',world())
    generated=[a for a in actors.get_all_level_actors() if 'SP17' in map(str,a.tags)]
    if not generated or os.getenv('SP17_REFRESH_DEMO')=='1':
        if not generated:
            assert not any(isinstance(a,(u.StaticMeshActor,u.CameraActor,u.PlayerStart)) for a in actors.get_all_level_actors())
        previous={a.get_actor_label():a for a in generated}
        assert len(previous)==len(generated)
        def owned(cls,label,loc,rot):
            if 'SP17_'+label not in previous: return spawn(cls,label,loc,rot)
            ob=previous['SP17_'+label]
            assert 'SP17_'+label in map(str,ob.tags)
            ob.modify()
            ob.set_actor_location_and_rotation(V(*loc),rot,False,True)
            return ob
        for (k,state),items in groups.items():
            a=owned(bp,k+'_'+state,[0,0,0],R())
            c=a.get_component_by_class(u.InstancedStaticMeshComponent)
            a.root_component.set_mobility(u.ComponentMobility.STATIC)
            c.modify()
            c.clear_instances()
            c.set_mobility(u.ComponentMobility.STATIC)
            c.set_static_mesh(lib.load_asset(inventory[k]['path']))
            c.set_material(0,mats[state])
            c.set_collision_profile_name('BlockAll' if data[k]['ucx'] else 'NoCollision')
            c.add_instances([tm(row) for row in items],False,False,False)
            assert c.get_instance_count()==len(items)
        print('SP17 placements',len(groups))
        owned(u.PlayerStart,'Start',point(-8,-5.91,1.08),R(yaw=ANGLE))
        sun=owned(u.DirectionalLight,'Sun',point(0,0,11),R(pitch=-31,yaw=ANGLE-56))
        lc=sun.get_component_by_class(u.DirectionalLightComponent)
        lc.set_mobility(u.ComponentMobility.MOVABLE)
        lc.set_editor_property('atmosphere_sun_light',True)
        lc.set_editor_property('light_source_angle',1.45)
        lc.set_intensity(4.3)
        lc.set_light_color(u.LinearColor(1,.914,.818,1))
        owned(u.SkyAtmosphere,'Sky',point(0,0,0),R())
        sky=owned(u.SkyLight,'Ambient',point(0,0,10),R()).get_component_by_class(u.SkyLightComponent)
        sky.set_mobility(u.ComponentMobility.MOVABLE)
        sky.set_editor_property('real_time_capture',True)
        sky.set_intensity(1.28)
        for k,r in cameras.items():
            cam=owned(u.CameraActor,'Camera_'+k,r['at'],R(yaw=r['yaw'],pitch=r['pitch']))
            cam.camera_component.set_field_of_view(r['fov'])
            # Per-shot compensation on gallery cameras only.
            pp=cam.camera_component.get_editor_property('post_process_settings')
            pp.set_editor_property('override_auto_exposure_bias',True)
            pp.set_editor_property('auto_exposure_bias',.22 if k in ['Market','Press','Top'] else .72)
            cam.camera_component.set_editor_property('post_process_settings',pp)
            if k=='Press': cam.set_editor_property('auto_activate_for_player',u.AutoReceiveInput.PLAYER0)
            print('SP17 camera',k,cam.get_name())
        result=validate(data,groups,cameras)
        world()
        assert levels.save_current_level()
        print('SP17 map saved')
        assert levels.load_level(DEMO)
    result=validate(data,groups,cameras)
    elapsed=round(time.monotonic()-start,3)
    print('SP17 validated',elapsed,'cached',bool(generated) and os.getenv('SP17_REFRESH_DEMO')!='1')
    (out/'checks.json').write_text(json.dumps(result,indent=2))
