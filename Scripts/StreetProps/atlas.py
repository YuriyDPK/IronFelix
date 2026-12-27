"""One UV sheet for every prop, with a matching direct-X normal and mask atlas."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from hashlib import sha256
import time, json

start=time.monotonic()
out=Path(__file__).resolve().parents[2]/'Saved/StreetProps'
out.mkdir(parents=True,exist_ok=True)
font=Path('/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf')
key=sha256(Path(__file__).read_bytes()+font.read_bytes()+np.__version__.encode()+Image.__version__.encode()).hexdigest()
cache=out/'textures.json'
old=json.loads(cache.read_text()) if cache.exists() else {}
def digest(p):
    return sha256(p.read_bytes()).hexdigest() if p.exists() else None
if old.get('key')==key and all(digest(out/f)==h for f,h in old['files'].items()):
    print('SP17 texture cache hit')
    raise SystemExit
N=512
rng=np.random.default_rng(191712)
def noise(x=32,y=None):
    a=Image.fromarray(rng.standard_normal((y or x,x)).astype('f'))
    return np.array(a.resize((N,N),Image.Resampling.BICUBIC))
Y,X=np.mgrid[0:N,0:N]
def rgb(h):
    return np.array(list(bytes.fromhex(h)))
def panel(text,base,ink,w,h,body=False):
    im=Image.new('RGB',(w,h),base)
    d=ImageDraw.Draw(im)
    for i in [3,8]:
        d.rectangle((i,i,w-1-i,h-1-i),outline=ink,width=2 if i==3 else 1)
    parts=text.split('|')
    for j,t in enumerate(parts):
        y=0.5*h if len(parts)==1 else (0.13+j*.113)*h
        size=int(h*.75 if len(parts)==1 else h*(.115 if j==0 else .085))
        while True:
            f=ImageFont.truetype(str(font),size)
            if f.getlength(t)<=w-34: break
            size-=1
        d.text((w/2,y),t,font=f,anchor='mm',fill=ink)
    if body:
        d.line((19,h*.43,w-19,h*.43),ink,width=3)
        if parts[0]=='ПОДПИСКА':
            for j in range(3):
                d.ellipse((35+j*6,232+j*6,w-35-j*6,399-j*6),outline=ink,width=3)
            d.text((w/2,316),'1918',fill=ink,font=ImageFont.truetype(str(font),54),anchor='mm')
            d.text((w/2,441),'ПЕТРОГРАДЪ',fill=ink,font=ImageFont.truetype(str(font),24),anchor='mm')
        else:
            d.line((w//2,228,w//2,479),ink,width=1)
            for col in range(2):
                for j in range(32):
                    x=18+col*(w//2-9)
                    y=int(h*.47)+j*7
                    if j%11==0: x+=12
                    while x<(col+1)*(w//2)-21:
                        length=int(rng.integers(5,16))
                        d.line((x,y,x+length,y),ink,width=int(rng.integers(1,4)))
                        x+=length+4
    return im

palette=[
('353d40',.43,.67),('c19753',.33,.81),('825137',.64,0),('ac794c',.69,0),
('482722',.32,.08),('e4d4ae',.51,.02),('27554d',.43,.08),('3e515d',.19,.25),
('858686',.47,.66),('a7a099',.8,.01),('88362c',.48,.04),('756f66',.87,0)]
panels=[
 ['ГАЗЕТЫ И ЖУРНАЛЫ','МУЗЫКАЛЬНАЯ ТОРГОВЛЯ','БУЛОЧНАЯ','НЕВСКІЙ ПРОСПЕКТЪ'],
 ['НОТЫ','АПТЕКА','ГАЗЕТЫ','САДОВАЯ УЛИЦА'],
 ['ПРАВДА|ПЕТРОГРАДЪ|ДЕКАБРЬ 1917','ПОДПИСКА|НА 1918 ГОДЪ|ГАЗЕТЫ И ЖУРНАЛЫ'],
 ['54','10','КНИГИ','ЧАЙ']]
tones=[('#193532','#f1d497'),('#eee0b9','#40281a'),('#7c2d27','#ffdf9a'),('#1a2c39','#ffeed4')]
maps={k:Image.new('RGB',(N*4,N*4)) for k in ('C','N','ORM')}
for i in range(16):
    rough=.73
    metal=0
    grit=noise(512)
    stains=noise(12)*.6+noise(43)*.35+noise(4)*.5
    b=noise(138)*.23+grit*.15+stains*.34
    if i<12:
        base,rough,metal=palette[i]
        color=rgb(base)
        if i in (2,3,4,6,10):
            warp=Y+7*np.sin(X/136+Y/80)+stains*1.6
            grain=noise(7,177)+np.sin(.65*warp+noise(5,35)*2)
            b+=grain*(.62 if i in (2,3) else .28)+noise(5,46)*.42
            for _ in range(4):
                x,y=rng.integers(30,480,size=2)
                r=np.hypot((X-x)*.47,Y-y)
                b-=np.exp(-r/14)*(1.6+np.cos(r*.98))
        if i in (0,1,8):
            b+=.3*grit+.18*noise(4,240)
        if i==9:
            b+=noise(270)*.5+np.maximum(0,noise(66)-1)*1.3
        if i==11:
            y=Y+2*noise(9)
            x=X+64*(y//64%2)+3*noise(12)
            edge=np.minimum(32-abs(y%64-32),64-abs(x%128-64))
            b+=1.2*noise(7,11)+grit*.4-np.maximum(0,5-edge)*1.4
        if i==7: b=stains*.18+np.sin((X+Y)/109)*.65
        color=color*(1+b[...,None]*.118)
    else:
        sheet=Image.new('RGB',(N,N),'#d7c59f')
        for j,t in enumerate(panels[i-12]):
            c=tones[j] if i in (12,13) else [('#e2d4b8','#282323'),('#dfba84','#7d1916')][j] if i==14 else tones[(j+3)%4]
            w,h=(256,512) if i==14 else (512,128) if i<14 else (256,256)
            p=panel(t,*c,w-12,h-12,i==14)
            sheet.paste(p,((j*w)%512+6,(j*w//512)*h+6))
        color=np.array(sheet)*(1+b[...,None]*.065)
    dy,dx=np.gradient(b)
    factor=.037 if i!=11 else .16
    v=np.stack([-dx*factor,dy*factor,np.ones_like(b)],axis=-1)
    v/=np.linalg.norm(v,axis=-1,keepdims=True)
    mask=np.stack([.5+stains*.18+grit*.055,rough+stains*.055+grit*.027,metal+0*b],axis=-1)
    for key2,arr in zip(maps,[color,(v+1)*127.5,mask*255]):
        maps[key2].paste(Image.fromarray(arr.clip(0,255).astype('uint8')),((i%4)*N,(i//4)*N))
files={}
for name,im in maps.items():
    p=out/('T_SP17_'+name+'.png')
    im.save(p,compress_level=3)
    files[p.name]=digest(p)
cache.write_text(json.dumps(dict(key=key,files=files),indent=2))
print('SP17 atlas built',round(time.monotonic()-start,2))
