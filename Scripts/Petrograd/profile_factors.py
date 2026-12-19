import time,os,math,unreal as u
levels=u.get_editor_subsystem(u.LevelEditorSubsystem); es=u.get_editor_subsystem(u.UnrealEditorSubsystem)
name=os.environ.get('PETRO_BENCH_NAME','map'); is_main=(name=='petrograd')
stage='start'; entered=time.monotonic(); point=0; positions=[]; variant=0; handle=None
original = {key:u.SystemLibrary.get_console_variable_int_value(key) for key in ['r.ShadowQuality','r.DynamicGlobalIlluminationMethod','r.ReflectionMethod']}
print('BENCH_ORIGINAL_CVARS',name,original)
cases=['idle','no_character_mesh','no_shadows','no_lumen','no_generated_geometry']
waypoints=[(1100,500),(1100,1100),(500,1100),(500,500)]
def go(s):
 global stage,entered
 stage=s;entered=time.monotonic()
def cmd(text):
 u.SystemLibrary.execute_console_command(es.get_game_world() or es.get_editor_world(),text)
def state():
 game=es.get_game_world(); pawn=u.GameplayStatics.get_player_pawn(game,0); pc=u.GameplayStatics.get_player_controller(game,0)
 return game,pawn,pc
def tick_impl(dt):
 global point,positions,variant,handle
 t=time.monotonic()-entered
 if stage=='start' and t>8:
  cmd('t.IdleWhenNotForeground 0');cmd('Slate.bAllowThrottling 0');levels.editor_request_begin_play();go('warm')
 elif stage=='warm' and t>35:
  game,pawn,pc=state();print('BENCH_CONTEXT',name,'viewport',pc.get_viewport_size(),'rhi','Metal')
  go('prepare')
 elif stage=='prepare':
  game,pawn,pc=state(); pawn.disable_input(pc); pawn.get_component_by_class(u.CharacterMovementComponent).stop_movement_immediately(); pawn.set_actor_location(u.Vector(500,500,110),False,True);pc.set_control_rotation(u.Rotator(roll=0,pitch=-10,yaw=0))
  point=0;positions=[];case=cases[variant]
  if case=='no_character_mesh': pawn.get_component_by_class(u.SkeletalMeshComponent).set_visibility(False,True)
  if case=='no_shadows': cmd('r.ShadowQuality 0')
  if case=='no_lumen': cmd('r.DynamicGlobalIlluminationMethod 0');cmd('r.ReflectionMethod 0')
  if case=='no_generated_geometry':
   for a in u.GameplayStatics.get_all_actors_of_class(game,u.StaticMeshActor):
    if 'IronFelix_Petrograd_Generated' in [str(tag) for tag in a.tags] and a.get_actor_label()!='Ground': a.set_actor_hidden_in_game(True)
  print('BENCH_PREPARE',name,case, {k:u.SystemLibrary.get_console_variable_int_value(k) for k in original});go('settle')
 elif stage=='settle' and t>10:
  game,pawn,pc=state(); v=pawn.get_actor_location();print('BENCH_START',name,cases[variant],v);cmd('csvprofile start');go('capture')
 elif stage=='capture':
  game,pawn,pc=state();case=cases[variant];v=pawn.get_actor_location()
  if case=='route':
   tx,ty=waypoints[point%len(waypoints)];dx=tx-v.x;dy=ty-v.y;dist=math.hypot(dx,dy)
   if dist<90:
    print('BENCH_WAYPOINT',name,point,v);point+=1;tx,ty=waypoints[point%len(waypoints)];dx=tx-v.x;dy=ty-v.y;dist=math.hypot(dx,dy)
   if dist: pawn.add_movement_input(u.Vector(dx/dist,dy/dist,0),1.0,False)
  if t>(20 if case=='route' else 10):
   cmd('csvprofile stop');print('BENCH_STOP',name,case,'waypoints',point,'position',v);go('finish')
 elif stage=='finish' and t>4:
  game,pawn,pc=state();case=cases[variant]
  if case=='no_character_mesh': pawn.get_component_by_class(u.SkeletalMeshComponent).set_visibility(True,True)
  if case=='no_shadows': cmd('r.ShadowQuality '+str(original['r.ShadowQuality']))
  if case=='no_lumen': cmd('r.DynamicGlobalIlluminationMethod '+str(original['r.DynamicGlobalIlluminationMethod']));cmd('r.ReflectionMethod '+str(original['r.ReflectionMethod']))
  if case=='no_generated_geometry':
   for a in u.GameplayStatics.get_all_actors_of_class(game,u.StaticMeshActor):
    if 'IronFelix_Petrograd_Generated' in [str(tag) for tag in a.tags]: a.set_actor_hidden_in_game(False)
  variant+=1
  if variant<len(cases): go('prepare')
  else:
   print('BENCH_DONE',name);u.unregister_slate_post_tick_callback(handle);go('done')
def tick(dt):
 try: tick_impl(dt)
 except Exception as e:
  print('BENCH_EXCEPTION',name,stage,repr(e));u.unregister_slate_post_tick_callback(handle)
handle=u.register_slate_post_tick_callback(tick)
