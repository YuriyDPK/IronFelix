"""Portable offline preview book. Static markup with progressively enhanced filtering."""
from io import BytesIO
from PIL import Image
from base64 import b64encode
from html import escape
from pathlib import Path
import shutil,json,hashlib

labels={'light':'Освещение','wall':'Освещение','seat':'Скамьи','fence':'Ограды','press':'Печать',
        'sign':'Вывески и адреса','market':'Торговля','cargo':'Тара','transport':'Экипажи',
        'tram':'Трамвай','pier':'Причал','drain':'Водоотвод','winter':'Зима'}
def render(data,out,docs):
    frames=docs/'Frames'
    frames.mkdir(exist_ok=True)
    for k in data['checks']['cameras']:
        a,b=out/(k+'.png'),frames/(k+'.png')
        assert Image.open(a).size==(1600,900)
        if not b.exists() or a.read_bytes()!=b.read_bytes(): shutil.copyfile(a,b)
    parts=[]
    source=json.loads((out/'source.json').read_text())
    for i,(k,v) in enumerate(data['assets'].items(),1):
        p=out/(k+'.png')
        assert source[k]['thumb_sha']==hashlib.sha256(p.read_bytes()).hexdigest()
        file=BytesIO()
        Image.open(p).save(file,'WEBP',quality=90,method=4)
        img='data:image/webp;base64,'+b64encode(file.getvalue()).decode()
        size=' × '.join(str(round(x,1)).replace('.',',').removesuffix(',0') for x in v['size_cm'])
        label=labels[v['category']]
        lod=' · '.join(map(str,v['lod']))
        coll='UCX × '+str(v['ucx']) if v['ucx'] else 'Без блокировки'
        parts.append(f"""<article data-group="{label}" id="{k}">
        <header><span>{i:02} / {label}</span><small>{v['ref']}</small></header>
        <button class="zoom" aria-label="Увеличить — {escape(v['title'])}"><img width="480" height="480" loading="lazy" src="{img}" alt="{escape(v['title'])}"></button>
        <h2>{escape(v['title'])}</h2><code>SM_SP17_{k}</code><p>{size} см</p>
        <footer><span>LOD 0–2 &nbsp; {lod}</span><span>{coll}</span></footer>
        <details><summary>Путь и привязка</summary><code>{v['path']}</code>
        <p>Локальные точки в см<br>{' · '.join(str(pt) for pt in v['anchors_local_cm'])}</p></details></article>""")
    options=''.join(f'<option>{label}</option>' for label in dict.fromkeys(labels.values()))
    s=(Path(__file__).with_name('catalog.html.in')).read_text().replace('##CARDS##',''.join(parts)).replace('##OPTIONS##',options)
    (docs/'Catalog.html').write_text(s)
