"""Launch only this checkout & demo. Use standard built-in viewpoint commands and CSV profiler."""
from pathlib import Path
import json,os,subprocess,sys
from layout import DEMO
root=Path(__file__).resolve().parents[2]
out=root/'Saved/StreetProps'
engine=Path(os.getenv('UE_ROOT','/Users/Shared/Epic Games/UE_5.9'))
editor=engine/'Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor'
out.mkdir(parents=True,exist_ok=True)
if (out/'checks.json').exists():
    cameras=json.loads((out/'checks.json').read_text())['cameras']
else:
    cameras=json.loads((root/'Docs/StreetProps/manifest.json').read_text())['checks']['cameras']
mode='shots' if 'bench' not in sys.argv else 'bench'
def command(frame,text): return 'defer '*frame+text
commands=['DisableAllScreenMessages','set DefaultPawn bHidden true']
if mode=='shots':
    for i,(name,cam) in enumerate(cameras.items()):
        frame=2+32*i
        commands.append(command(frame,'ViewActor '+cam['object']))
        filename=str(out/(name+'.png'))
        if ' ' in filename: filename="'"+filename+"'"
        commands.append(command(frame+28,'Shot filename='+filename+' -nosuffix'))
    if 'all' in sys.argv:
        commands.append(command(164,'ViewActor '+cameras['Press']['object']))
        commands.append(command(284,'CsvProfile Frames=360'))
    else:
        commands.append(command(172,'quit'))
else:
    commands.append(command(4,'ViewActor '+cameras['Press']['object']))
    commands.append(command(120,'CsvProfile Frames=360'))
args=[str(editor),str(root/'IronFelix.uproject'),DEMO+'?game=/Script/Engine.GameModeBase','-game',
      '-windowed','-ResX=1600','-ResY=900','-ForceRes','-RenderOffScreen','-unattended','-nosound',
      '-nop4','-nosplash','-culture=en','-ModelContextProtocolPort=18717','-DeviceProfile=IronFelix_M4_Development',
      '-GameUserSettingsIni='+str(out/'GameUserSettings.ini'),'-abslog='+str(out/(mode+'.log')),
      '-ExecCmds='+','.join(commands)]
if mode=='bench' or 'all' in sys.argv: args+=['-ExitAfterCsvProfiling']
with (out/(mode+'.stdout')).open('wb') as log:
    status=subprocess.run(args,cwd=root,stdout=log,stderr=subprocess.STDOUT)
    status.check_returncode()
