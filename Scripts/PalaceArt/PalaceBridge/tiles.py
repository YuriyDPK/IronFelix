"""Two seamless 2.56 metre timber finishes, Blender linear buffers. No image inputs."""
from pathlib import Path
import math,sys,struct,zlib
import numpy as np
sys.path.insert(0,str(Path(__file__).parent))
from bridge import OUT,sha,write

def png(path,image):
    # RGB8, top row first, preserve linear non-colour data.
    def chunk(key,b):
        return struct.pack('>I',len(b))+key+b+struct.pack('>I',zlib.crc32(key+b))
    data=b''.join(b'\0'+row.tobytes() for row in np.clip(image,0,255).astype('uint8'))
    blob=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',n,n,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(data,5))+chunk(b'IEND',b'')
    path.write_bytes(blob)

def tile(kind):
    rng=np.random.default_rng(1917)
    a,b=np.indices((n,n))
    def noise(u,v):
        arr=rng.standard_normal((u,v))
        x,y=a*u/n,b*v/n
        i,j=x.astype(int),y.astype(int)
        x-=i;y-=j
        return sum(arr[(i+di)%u,(j+dj)%v]*(x if di else 1-x)*(y if dj else 1-y)
                   for di in range(2) for dj in range(2))
    grain=noise(12,9)*.3+noise(43,54)*.35+noise(200,225)*.16+noise(700,666)*.12
    block=kind=='EndGrain'
    u,v=(20,12) if block else (1,14)
    x=a*u/n+noise(6,7)*.009
    y=b*v/n+(np.floor(x)%2)*.5+noise(8,5)*.004
    i,j=np.floor(x).astype(int)%u,np.floor(y).astype(int)%v
    rand=lambda:rng.standard_normal((u,v))[i,j]
    edge=np.minimum((.5-abs(y%1-.5))*n/v,(.5-abs(x%1-.5))*n/u)
    bevel=np.clip((edge-.35+grain*.42)/(2.2 if block else 2.6),0,1)
    if block:
        rings=np.hypot((x%1-.5+rand()*.31)*.72,(y%1-.5+rand()*.32))
        g=np.sin(113*rings+grain*1.42)*.53+noise(184,229)*.5
    else:
        g=noise(5,435)+.43*np.sin(29*y+2*noise(9,7))+noise(75,661)*.3
    stain=rand()
    height=bevel*(2.15+.21*stain)+.17*grain+.095*g
    dx=np.roll(height,1,1)-np.roll(height,-1,1)
    dy=np.roll(height,1,0)-np.roll(height,-1,0)
    normal=np.stack([dx*.44,dy*.44,np.ones_like(dx)],axis=-1)
    normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
    value=(.39+.61*bevel)*(1+stain*.102+grain*.16+g*.079)
    c=value[:,:,None]*np.array([115,98,80] if block else [145,116,85])
    orm=np.stack([140+114*bevel,190+25*grain-6*g-7*stain,np.zeros_like(dx)],axis=-1)
    for k,data in [('C',c),('N',127.5*(1+normal)),('ORM',orm)]:
        png(folder/f'T_PB17_{kind}_{k}.png',data)

n=1024
folder=OUT/'Tiles'/sha(Path(__file__))[:12]
folder.mkdir(parents=True,exist_ok=True)
for k in ('EndGrain','Plank'):
    if not all((folder/f'T_PB17_{k}_{s}.png').exists() for s in ('C','N','ORM')):tile(k)
write(OUT/'tiles.json',dict(version=folder.name,files={p.name:sha(p) for p in sorted(folder.glob('*.png'))}))
print('PB17_TILES',folder)
