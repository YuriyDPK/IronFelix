"""Regenerate tagged Petrograd actors in a running UE Editor, not a commandlet.

The editor completes the operation asynchronously. Wait for PETRO_REGEN_VERIFIED.
Never attach the generator tag to manually placed actors.
"""
import json
import os
import time
import unreal as u

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
LAYOUT = os.environ.get('IRONFELIX_PETROGRAD_LAYOUT', os.path.join(ROOT, 'Scripts/Petrograd/layout.json'))
with open(LAYOUT, encoding='utf-8') as stream:
    cfg = json.load(stream)
path = os.environ.get('IRONFELIX_PETROGRAD_MAP', cfg['map'])
if not path.startswith('/Game/Maps/Petrograd/'):
    raise RuntimeError('Target must be a Petrograd map')
if '-run=pythonscript' in u.SystemLibrary.get_command_line().lower():
    raise RuntimeError('Run in interactive Unreal Editor; commandlet cannot safely complete async external-actor saves')
levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
saver = u.EditorLoadingAndSavingUtils
if levels.is_in_play_in_editor():
    raise RuntimeError('Stop PIE before running the generator')
if saver.get_dirty_content_packages() or saver.get_dirty_map_packages():
    raise RuntimeError('Save or discard existing editor changes before generation')
if not u.EditorAssetLibrary.does_asset_exist(path) or not levels.load_level(path):
    raise RuntimeError('Cannot open existing target map: ' + path)

tag = 'IronFelix_Petrograd_Generated'
specs = {}
def add(label, location, size=None):
    if label in specs:
        raise ValueError('Duplicate generated label: ' + label)
    specs[label] = (u.TargetPoint if size is None else u.StaticMeshActor, location, size)

def box(label, center, size):
    add(label, center, size)

box('Ground',(0,0,-50),(cfg['extent_cm'],cfg['extent_cm'],100))
for b in cfg['buildings']:
    x,y,w,d=b['x'],b['y'],b['width'],b['depth']
    h=b['floors']*cfg['floor_height_cm']; n=b['name']; wall=100; opening=500
    if not isinstance(b['floors'], int) or b['floors'] < 2 or w <= opening or d <= 0 or cfg['floor_height_cm'] <= 0:
        raise ValueError('Invalid building dimensions: ' + n)
    for floor in range(b['floors']):
        z=floor*cfg['floor_height_cm']; pitch=w/5
        box(n+'_WindowSill'+str(floor),(x,y+d/2,z+50),(w,wall,100))
        box(n+'_WindowHeader'+str(floor),(x,y+d/2,z+290),(w,wall,120))
        for i in range(6):
            box(n+'_WindowPier'+str(floor)+'_'+str(i),(x-w/2+i*pitch,y+d/2,z+170),(160,wall,140))
    box(n+'_East',(x+w/2,y,h/2),(wall,d,h))
    box(n+'_West',(x-w/2,y,h/2),(wall,d,h))
    segment=(w-opening)/2
    for side in (-1,1): box(n+'_GateSide'+str(side),(x+side*(opening/2+segment/2),y-d/2,h/2),(segment,wall,h))
    box(n+'_GateLintel',(x,y-d/2,(h+400)/2),(opening,wall,h-400))
    for side in (-1,1): box(n+'_Sidewalk'+str(side),(x+side*(opening/2+segment/2),y-d/2-250,12),(segment,400,24))
    for i in range(-2,3): box(n+'_FacadePier'+str(i),(x+i*w/5,y+d/2-80,h/2),(80,80,h))
x,y=5200,-5200
box('InteriorFloor',(x,y,10),(1800,1500,20))
box('InteriorBack',(x,y+750,175),(1800,80,350))
box('InteriorLeft',(x-900,y,175),(80,1500,350))
box('InteriorRight',(x+900,y,175),(80,1500,350))
box('InteriorRoof',(x,y,360),(1800,1500,20))
for side in (-1,1): box('InteriorDoorSide'+str(side),(x+side*650,y-750,175),(500,80,350))
box('InteriorDoorHeader',(x,y-750,310),(800,80,80))
for i in range(5): box('Steps_%02d'%i,(-1000+i*120,-800,10+i*20),(120,350,20+i*40))
for name,loc in [('FutureNPC',(1200,1000,30)),('FutureQuest',(-1200,1000,30)),('MissionBuilding',(5200,-5200,30))]: add(name,loc)

cube=u.load_asset('/Engine/BasicShapes/Cube.Cube')
if not cube: raise RuntimeError('Engine cube is unavailable')
existing={}; manual={}
for a in actors.get_all_level_actors():
    if "IronFelix_Nevsky" in map(str,a.tags): raise RuntimeError("Nevsky map detected. Use Nevsky/apply_level.py.")
    label=a.get_actor_label()
    generated=tag in [str(t) for t in a.tags]
    if generated:
        if label in existing: raise RuntimeError('Duplicate tagged actor: '+label)
        existing[label]=a
    else:
        if label in manual: raise RuntimeError('Duplicate manual actor label; refusing ambiguous verification: '+label)
        manual[label]=a
for label,(cls,location,size) in specs.items():
    if label in manual: raise RuntimeError('Manual actor uses generated name: '+label)
    if label in existing and not isinstance(existing[label], cls): raise RuntimeError('Wrong actor class: '+label)
# The identity and transform of every untagged actor must survive a save and reload.
def snap(a):
    v=a.get_actor_location(); r=a.get_actor_rotation(); s=a.get_actor_scale3d()
    return (a.get_class().get_name(), tuple(round(x,3) for x in (v.x,v.y,v.z,r.roll,r.pitch,r.yaw,s.x,s.y,s.z)))
manual_before={name:snap(a) for name,a in manual.items()}
obsolete=set(existing)-set(specs)
with u.ScopedEditorTransaction('Regenerate Petrograd'):
    for name in sorted(obsolete):
        if not actors.destroy_actor(existing[name]): raise RuntimeError('Could not remove obsolete generated actor '+name)
    for name,(cls,location,size) in specs.items():
        a=existing.get(name)
        if not a:
            a=actors.spawn_actor_from_class(cls,u.Vector(*location))
            if not a: raise RuntimeError('Could not create '+name)
            a.set_actor_label(name); a.tags=[u.Name(tag)]
        else:
            a.modify()
            a.set_actor_location(u.Vector(*location),False,False)
        if size is not None:
            a.static_mesh_component.set_static_mesh(cube)
            a.set_actor_scale3d(u.Vector(*[v/100 for v in size]))
print('PETRO_REGEN_APPLIED',path,'expected',len(specs),'obsolete',len(obsolete),'created',len(set(specs)-set(existing)))
started=time.monotonic(); state=0

def tick(delta):
    global state, callback
    try:
        elapsed=time.monotonic()-started
        if state==0 and elapsed>=5:
            if not saver.save_dirty_packages(True,True) or not levels.save_current_level(): raise RuntimeError('Failed to save level and external actors')
            print('PETRO_REGEN_SAVED',path); state=1
        elif state==1 and elapsed>=8:
            if not levels.load_level(path): raise RuntimeError('Reload failed')
            state=2
        elif state==2 and elapsed>=11:
            now=actors.get_all_level_actors()
            gen=[a.get_actor_label() for a in now if tag in [str(t) for t in a.tags]]
            other={a.get_actor_label():snap(a) for a in now if tag not in [str(t) for t in a.tags]}
            if len(gen)!=len(specs) or set(gen)!=set(specs): raise RuntimeError('Generated actor set does not match layout after reload')
            generated_now={a.get_actor_label():a for a in now if tag in [str(t) for t in a.tags]}
            for name,(_,location,size) in specs.items():
                a=generated_now[name]; v=a.get_actor_location()
                if any(abs(actual-expected)>0.05 for actual,expected in zip((v.x,v.y,v.z),location)): raise RuntimeError('Incorrect saved position: '+name)
                if size is not None:
                    v=a.get_actor_scale3d()
                    if any(abs(actual-expected/100)>0.001 for actual,expected in zip((v.x,v.y,v.z),size)): raise RuntimeError('Incorrect saved scale: '+name)
            changed=[n for n,v in manual_before.items() if other.get(n)!=v]
            if changed: raise RuntimeError('Untagged actors changed or missing: '+str(changed))
            print('PETRO_REGEN_VERIFIED',path,'generated',len(gen),'manual',len(manual_before))
            u.unregister_slate_post_tick_callback(callback); state=3
    except Exception as exc:
        print('PETRO_REGEN_FAILED',repr(exc)); u.unregister_slate_post_tick_callback(callback); state=3
callback=u.register_slate_post_tick_callback(tick)
