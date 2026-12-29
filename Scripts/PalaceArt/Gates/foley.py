"""Original short, nonmusical noise transients for the street scene."""
from pathlib import Path
import math,random,wave,struct
out=Path(__file__).resolve().parents[3]/'Saved/Gates/Drive/Forge'
out.mkdir(parents=True,exist_ok=True)
def write(key,events):
    rng=random.Random(key)
    rate=32000
    a=[0.0]*int((max(d+life*9 for d,_,life,_ in events)+.03)*rate)
    for t,amp,length,edge in events:
        s=0
        for i in range(round(9*length*rate)):
            s+=edge*(rng.uniform(-1,1)-s)
            a[int(rate*t)+i]+=amp*s*math.exp(-i/(rate*length))
    with wave.open(str(out/(key+'.wav')),'wb') as f:
        f.setparams((1,2,rate,len(a),'NONE','uncompressed'))
        f.writeframes(b''.join(struct.pack('<h',int(30500*math.tanh(v))) for v in a))
write('S_Report',[(0,1.9,.012,.98),(.004,8,.071,.036),(.011,1.6,.039,.41),(.071,.92,.16,.069),(.168,.68,.13,.057),(.29,.19,.12,.19)])
write('S_Action',[(0,1.1,.01,.79),(.03,.63,.03,.35),(.21,.8,.013,.93),(.27,.59,.008,.9)])
write('S_Hoof',[(0,1,.008,.58),(.007,2,.028,.075),(.024,.55,.013,.27)])
