"""Build the portable registry from Blender inputs, reloaded UE data and package bytes."""
from pathlib import Path
import json,hashlib,sys
from layout import rows,BASE,DEMO
src=Path(__file__).resolve().parent
root=src.parents[1]
out=root/'Saved/StreetProps'
docs=root/'Docs/StreetProps'
content=root/'Content/Environment/StreetProps'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read(name): return json.loads((out/(name+'.json')).read_text())
def write(name,data):
    p=docs/name
    if not p.exists() or p.read_text()!=data: p.write_text(data)

def assemble():
    source,ue,checks=map(read,['source','import','checks'])
    assert set(ue)==set(source)=={r['id'] for r in rows()}
    assert len(rows())==checks['instances']
    packages={str(p.relative_to(root)):sha(p) for p in sorted(content.rglob('*')) if p.suffix in ('.uasset','.umap')}
    result=dict(schema=1,collection='SP17',study=BASE+'/Stages/L_SP17_RailingStudy',base='8c0d955aeca78f53d0d2fee24ffd646d4a445640',
        engine='5.9.0-61469031',month_julian='1917-12',reference='Sources.md',
        system='Nevsky / palace_kit.ue, metres on plan, centimetres in UE, actor scale 1, X along, +Y front',
        placement_target=None,replaces=[],demo=DEMO,instance_actor=BASE+'/BP_SP17_Instances',
        master=BASE+'/Materials/M_SP17_Atlas',textures=[BASE+'/Materials/T_SP17_'+k for k in ['C','N','ORM']],
        states={k:BASE+'/Materials/MI_SP17_'+k for k in ['New','Worn','Dirty','Snow']},
        scripts_sha256={p.name:sha(p) for p in sorted(src.iterdir()) if p.suffix in ['.py','.usf','.in','.command']},
        packages_sha256=packages,assets={},demo_only={},checks=checks)
    result['input_sha256']={name:sha(docs/name) for name in ['Sources.md','sample.json']}
    result['frames_sha256']={k:sha(out/(k+'.png')) for k in checks['cameras']}
    result['texture_inputs']=read('textures')['files']
    for k,item in source.items():
        assert sha(out/(item['mesh']+'.fbx'))==item['fbx']
        a=ue[k]
        assert a['ucx']==len(item['ucx']) and abs(a['lod'][0]-item['triangles'])<max(2,item['triangles']*.005)
        assert a['path'].replace('/Game/','Content/')+'.uasset' in packages
        b=item['bounds']
        sockets=[[round(c*100,4) for c in pt] for pt in item['join']]
        if not sockets: sockets=[[0,0,0]]
        v=dict(title=item['title'],category=item['group'],ref=item['source'],geometry_sha256=item['geometry'],
               bounds_cm=b,size_cm=[round(r-l,3) for r,l in zip(b[1],b[0])],anchors_local_cm=sockets,
               placement=item['policy'],profile='BlockAll' if a['ucx'] else 'NoCollision',**a)
        v['demo_instances']=[dict(position_cm=r['at'],yaw_deg=r['yaw'],state=r['state'],survey_m=r['survey_m'])
                             for r in rows() if r['id']==k]
        result['demo_only' if item['group']=='set' else 'assets'][k]=v
    write('manifest.json',json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    items=result['assets'].values()
    print(len(items),'assets',len(packages),'UE packages',sum(v['ucx'] for v in items),'hulls',
          [sum(v['lod'][i] for v in items) for i in range(3)],'totals',
          sum(len(v['demo_instances']) for v in items),'placed')
    return result

if __name__=='__main__':
    data=assemble()
    if 'catalog' in sys.argv:
        from catalog import render
        render(data,out,docs)
