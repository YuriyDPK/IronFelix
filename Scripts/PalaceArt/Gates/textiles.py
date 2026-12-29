"""Compile game-size colour, normal and packed masks, without retaining FBX skins."""
from pathlib import Path
import json, hashlib, sys
from PIL import Image
import numpy as np
root=Path(__file__).resolve().parents[3]
data=json.loads((root/'Saved/NevskyGates/Handoff/NPC.json').read_text())
out=root/'Saved/Gates/People'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for i in list(map(int,sys.argv[1:])) or range(24):
    dst=out/f'P{i:02}'
    dst.mkdir(exist_ok=True)
    spec=dst/'cloth.json'
    if i<23:
        tex=data['packages'][i]['files'][3:]
        files=[Path(p['path']) for p in tex]
        assert all(not p.get('sha256') or sha(f)==p['sha256'] for f,p in zip(files,tex))
    else:files=[dst/('texture_0'+suffix+'.png') for suffix in ('','_normal','_metallic','_roughness')]
    key=hashlib.sha256((sha(Path(__file__))+''.join(map(sha,files))).encode()).hexdigest()
    if spec.exists() and json.loads(spec.read_text())['key']==key:continue
    def load(n,size):
        with Image.open(files[n]) as im:
            return im.resize((size,size),Image.Resampling.LANCZOS,reducing_gap=2.).convert('RGB' if n<2 else 'L')
    rgb=load(0,2048)
    normal=load(1,1024)
    metal=load(2,1024);rough=load(3,1024)
    if i in (0,1,8,10,20,21,23):
        # Exclude scarlet enamel insignia from 1917 winter uniforms.
        c=np.array(rgb);r,g,b=c.astype('float32').transpose(2,0,1)
        red=(r>1.75*g)&(r>1.65*b)&(r>50)
        c[red]=np.stack((g*1.08,g*1.02,g*.93),axis=-1)[red].astype('uint8')
        rgb=Image.fromarray(c)
        ext=Image.fromarray(red.astype('uint8')*255).resize(metal.size)
        metal.paste(0,(0,0,*metal.size),ext)
        rough.paste(202,(0,0,*rough.size),ext)
    # Meshy normals OpenGL to DirectX
    r,g,b=normal.split()
    normal=Image.merge('RGB',(r,g.point(lambda x:255-x),b))
    mask=Image.merge('RGB',(metal,rough.point(lambda x:max(55,x)),Image.new('L',rough.size,255)))
    hashes={}
    for suffix,im in [('D',rgb),('N',normal),('M',mask)]:
        path=dst/f'T_P{i:02}_{suffix}.png'
        im.save(path,compress_level=2)
        hashes[suffix]=sha(path)
    spec.write_text(json.dumps(dict(key=key,files=hashes)))
    print('TEXTILES_OK',i,flush=True)
