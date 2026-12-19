import subprocess,time,os,signal
from pathlib import Path
root=Path(__file__).resolve().parents[2]
editor='/Users/Shared/Epic Games/UE_5.9/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor'
log=root/'Saved/Logs/IronFelixI6FactorsAB.log'
factors=[('gi','r.Lumen.DiffuseIndirect.Allow','0','1'),('reflections','r.Lumen.Reflections.Allow','0','1'),('shadows','r.ShadowQuality','0','5'),('vsm','r.Shadow.Virtual.Enable','0','1'),('resolution','r.ScreenPercentage','70','100'),('aa','r.AntiAliasingMethod','2','4')]
commands=['300:r.ScreenPercentage 100','300:r.AntiAliasingMethod 4','300:r.Lumen.DiffuseIndirect.Allow 1','300:r.Lumen.Reflections.Allow 1','300:r.ShadowQuality 5','300:r.Shadow.Virtual.Enable 1']
frame=400
for cycle in range(3):
 for name,key,off,on in factors:
  commands.append(f'{frame}:{key} {off}');commands.append(f'{frame+90}:{key} {on}')
  print('I6_AB_WINDOW',cycle,name,'test',frame+30,frame+89,'base',frame+120,frame+179,flush=True)
  frame+=180
args=[editor,str(root/'IronFelix.uproject'),'-game','-windowed','-ResX=1280','-ResY=720','-csvCaptureFrames='+str(frame+20),'-csvExecCmds='+','.join(commands),'-unattended','-nosplash','-nop4','-abslog='+str(log)]
with open(root/'Saved/Logs/IronFelixI6FactorsABConsole.log','w') as stream:
 p=subprocess.Popen(args,stdout=stream,stderr=subprocess.STDOUT)
 try:
  deadline=time.monotonic()+500
  while time.monotonic()<deadline and p.poll() is None:
   time.sleep(3)
   if log.exists() and 'Capture Ended' in log.read_text(errors='replace'):
    print('I6_AB_CAPTURE_FINISHED',flush=True);break
 finally:
  if p.poll() is None:p.terminate()
  try:p.wait(timeout=20)
  except subprocess.TimeoutExpired:p.kill();p.wait()
