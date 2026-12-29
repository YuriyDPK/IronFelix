"""Road surface sampling and traffic deployment in the existing WP coordinates."""
from pathlib import Path
src=Path(__file__).resolve().parent
scene=(src/'scene.py').read_text()
exec(scene[:scene.index('def component(')],globals())
u.SystemLibrary.execute_console_command(world, "Editor.AsyncAssetCompilationFinishAll")
exec(scene[scene.index('parked = '):scene.index('steps = 0')],globals())
assert len(parked)==6
assert trace(4850,-19240,270,-20), 'surface data unavailable'
if mode=='survey':
    # Height and the visible surface at one metre intervals, including buildings/curbs.
    names=[]
    for key,x0,y0,nx,ny in [('Nev',0,-26800,134,182),('Guards',24400,-4800,168,173)]:
        rows=[]
        for j in range(ny):
            row=[]
            y=y0+100*j
            for i in range(nx):
                x=x0+100*i
                h=trace(x,y,270,-20)
                if h:
                    z,k=hit_info(h)
                    if k not in names:names.append(k)
                    row.append([min(270,z),names.index(k)])
                else:row.append([-99,-1])
            rows.append(row)
        assert names
        dump(key,dict(x=x0,y=y0,rows=rows,names=names))
        print('GATES_GRID',key,len(rows),len(names))
    clean()
else:
    exec((src/'install_drive.py').read_text(),globals())
print("GATES_DONE",mode)
