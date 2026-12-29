"""Loaded from road.py after the supplied sectors have been loaded into the editor."""
routes=json.loads((src/'circuits.json').read_text())
previous=json.loads((repo/'Docs/Historical/Gates/Installed.json').read_text())['vehicles']
models=json.loads((src/'rolling_assets.json').read_text())
fleet={'Victoria':('Bay',177,'P03',-71,0,124),'Dray':('Draft',148,'P07',-71,0,124),
       'Delivery':('',387,'P15',22,-24,117),'Tourer':('',476,'P16',-5,-25,92)}
def get(path):
    item=lib.load_asset(path)
    assert item,path
    return item
def guid(a):return a.get_editor_property('actor_guid').export_text()
for k,old in previous.items():
    p=actors['NT17_'+k]
    assert p in parked and old['actor']==guid(p) and 'NT17' in map(str,p.tags)
active=[a for k,a in actors.items() if k.startswith('IFCarriage_')]
parked+=active
# Check wheel tracks and swept width along every segment before making any change.
bad=[]
tests=0
for k,path in routes.items():
    for i,p in enumerate(path):
        q=path[i-1]
        d=math.dist(p,q)
        assert 1<d<200
        a,b=(p[1]-q[1])/d,(q[0]-p[0])/d
        for sign in (-1,0,1):
            x,y=p[0]+a*sign*78,p[1]+b*sign*78
            ground=trace(x,y,49,-18)
            h,who=hit_info(ground) if ground else (-90,'gap')
            if abs(h-p[2])>3:bad.append([k,i,p,'wheel',sign,h,who])
            tests+=1
        hit=sweep([*q[:2],q[2]+104],[*p[:2],p[2]+104],89)
        if hit:bad.append([k,i,p,'volume',hit_info(hit)])
dump('roadcheck',dict(probes=tests,blocked=bad))
print('GATES_DRIVE_TESTS',tests,len(bad),bad[:4])
assert not bad,bad[:4]
skin_paths={'/Game/Environment/Street1917/Transport/M_NT_'+name for name in ('Draft','Bay')}
assert all(p.get_path_name() in skin_paths for p in dirty())
for name in sorted(skin_paths):
    mat=get(name)
    if not mat.get_editor_property('used_with_skeletal_mesh'):
        assert mode=='drive'
        mat.modify()
        mat.set_editor_property('used_with_skeletal_mesh',True)
        u.MaterialEditingLibrary.recompile_material(mat)
delivery={}
changed=set()
for k,(horse,speed,driver,dx,dy,dz) in fleet.items():
    name='IFCarriage_'+k
    path=routes[k]
    ver=hashlib.sha256(json.dumps([path,models,fleet,(src/'install_drive.py').read_text()],sort_keys=True).encode()).hexdigest()[:14]
    tag='Ride_'+ver
    a=actors.get(name)
    if a:
        assert isinstance(a,u.StreetTraffic) and 'StreetTraffic' in map(str,a.tags)
    elif mode=='drive':
        a=ed.spawn_actor_from_class(u.StreetTraffic,V(*path[0]),u.Rotator(),False)
        a.set_actor_label(name)
        actors[name]=a
    else:raise ValueError(name)
    if tag not in map(str,a.tags):
        assert mode=='drive'
        a.modify()
        a.tags=['StreetTraffic',tag,k]
        a.set_editor_property('enable_auto_lod_generation',False)
        a.set_editor_property('is_spatially_loaded',False)
        a.set_editor_property('lane',[V(*p) for p in path])
        a.set_editor_property('cruise',speed)
        a.set_editor_property('start_at',0.)
        ht=93 if horse else 87
        hull=a.get_editor_property('hull')
        hull.modify()
        hull.set_box_extent(V(253 if horse else 190,81,ht))
        a.set_actor_location(V(path[0][0],path[0][1],path[0][2]+ht+4),False,True)
        a.set_actor_rotation(u.Rotator(yaw=math.degrees(math.atan2(path[1][1]-path[0][1],path[1][0]-path[0][0]))),True)
        def part(prop,mesh,x=0,y=0,z=0):
            comp=a.get_editor_property(prop)
            comp.modify()
            asset=get(mesh if mesh.startswith('/') else models['Run'+mesh]['path'])
            comp.set_static_mesh(asset)
            comp.set_relative_location(V(x,y,z-ht-4),False,True)
            comp.set_collision_profile_name('NoCollision')
        part('chassis',k)
        part('driver','Driver'+driver,dx,dy,dz)
        if horse:
            sc=a.get_editor_property('horse')
            sc.modify()
            sc.set_skeletal_mesh_asset(get(models[horse]['path']))
            sc.set_relative_location(V(137,0,-ht-4),False,True)
            seq=get(models[horse]['seq'])
            sc.set_animation_mode(u.AnimationMode.ANIMATION_SINGLE_NODE)
            sc.override_animation_data(seq,False,False,0.,0.)
            a.set_editor_property('stride',seq)
            part('front_pair',k+'36',-70,0,36)
            part('rear_pair',k+'48',-222,0,48)
        else:
            for prop,offset,rad in [('front',135,39),('rear',-119,39)]:
                if k=='Delivery':
                    part(prop+'_pair',k+'39',offset,0,rad)
                else:
                    offset,rad=(147,38.3) if prop=='front' else (-120.8,37.9)
                    wheel='/Game/Vehicles/RussoBalt/Meshes/SM_C24_Wheel'+('F' if prop=='front' else 'R')
                    part(prop+'_pair',wheel+'L',offset,-60.7,rad)
                    part(prop+'_right',wheel+'R',offset,60.7,rad)
                a.set_editor_property(prop+'_radius',rad)
                a.set_editor_property(prop+'_offset',offset)
        changed.add(name)
    assert a.get_editor_property('chassis').static_mesh==get(models['Run'+k]['path'])
    assert len(a.get_editor_property('lane'))==len(path)
    assert not a.get_editor_property('is_spatially_loaded')
    delivery[k]=dict(id=guid(a),key=tag,meters=round(sum(math.dist(p,path[i-1]) for i,p in enumerate(path))/100,2),start=path[0],driver=driver)
for k in previous:
    old='NT17_'+k
    a=actors[old]
    if not a.get_editor_property('is_editor_only_actor'):
        assert mode=='drive'
        a.modify()
        a.set_actor_hidden_in_game(True)
        a.set_actor_enable_collision(False)
        a.set_editor_property('is_editor_only_actor',True)
        a.set_is_temporarily_hidden_in_editor(True)
        changed.add(old)
    assert not a.get_actor_enable_collision()
dump('delivery',delivery)
packages=dirty()
dump('dirty',[p.get_path_name() for p in packages])
actors_only=[p for p in packages if p.get_path_name() not in skin_paths]
assert len(actors_only)==len(changed)<=10 and all(p.get_path_name().startswith('/Game/__ExternalActors__/Maps/Petrograd/Main/Petrograd_Blockout/') for p in actors_only)
if packages:
    assert mode=='drive'
    assert save.save_packages(packages,True)
clean()
print('GATES_FLEET',len(delivery),len(changed))
