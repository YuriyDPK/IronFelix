"""An offline viewer for the original game PNGs with traces on the surveyed plan."""

from pf_common import *
from paths import routes

labels = {
    "Panorama": "Завод и рабочий район",
    "Survey": "Вид сверху",
    "Gate": "Заводские ворота",
    "PlayerStart": "Перед проходной",
    "Front": "От конторы к цеху",
    "Siding": "Заводская ветка",
    "Boiler": "Котельная",
    "Canal": "Переправа через канал",
    "Machine": "Механическая мастерская",
    "Turning": "У токарного станка",
    "Steam": "Паровой привод",
    "Smith": "Кузница",
    "Hearth": "Горн и наковальня",
    "Foundry": "Литейный пролёт",
    "Court": "Рабочий двор",
    "Shops": "Торговый ряд",
    "Entry": "Через проходную",
    "LatheAisle": "Вдоль станков",
    "ForgeAisle": "Мимо прессов",
    "Casting": "Между печами и ковшами",
    "CrossRail": "Через ветки",
    "Loading": "Погрузочная площадка",
    "Highway": "Петергофское шоссе",
    "Market": "У лавок",
    "Backyard": "Из двора к шоссе",
    "Boilers": "У котельной",
    "Crossings": "Две переправы",
    "OfficeDoor": "Вход в контору",
    "OfficeDesk": "Стол счетовода",
    "OfficeStairs": "Лестничная клетка",
    "OfficeEntry": "В контору со двора",
    "OfficeHall": "Коридор конторы",
    "StairUp": "Вверх по двум маршам",
    "StairDown": "Обратный спуск",
    "Accounts": "В бухгалтерию",
}


def render(d, doc):
    photos = []
    for name, title in labels.items():
        walk = name in d["movement"]["samples"]
        info = {"name": title, "path": "Views/" + ("Walk_" if walk else "") + name + ".png"}
        assert (doc / info["path"]).exists()
        if walk:
            pts = [q[:2] for q in d["movement"]["samples"][name]]
            info.update(
                kind=3,
                xy=pts,
                caption="Игра  ·  %.1f м  ·  10 замеров MOVE_Walking" % math.dist(pts[0], pts[-1]),
            )
        else:
            pose = d["camera"].get(name, [-19, 82])
            stat = d["metrics"]["samples"][name]
            info.update(
                kind=(
                    1
                    if name in ["Machine", "Turning", "Steam", "Smith", "Hearth", "Foundry"]
                    else 2 if name in ["Court", "Shops"] else 4 if name.startswith("Office") else 0
                ),
                xy=[pose[:2]],
                caption=("Старт игрока" if name == "PlayerStart" else "Архитектура без скелетных мешей")
                + "  ·  %.1f FPS  ·  P95 %.2f мс" % (stat["fps"], stat["FrameTime"][1]),
            )
        photos.append(info)
    (doc / "Tour.html").write_text(template.replace("PF17_PHOTOS", json.dumps(photos, ensure_ascii=False)))


template = """<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Путиловский завод · Петроград</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#181f21;color:#eee8dc;font:15px/1.45 system-ui}main{max-width:1540px;margin:auto;padding:2.6vw}h1,h2{font:normal clamp(27px,3vw,54px) Georgia,serif;margin:0 0 .45em}
h2{font-size:clamp(23px,2.4vw,36px)}header{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}
small{letter-spacing:.18em;color:#d9aa74}a{color:#e5c597;text-decoration-thickness:1px;text-underline-offset:4px}section{display:grid;grid-template-columns: minmax(0,3fr) minmax(270px,1fr);gap:22px}
img{width:100%;display:block}button{border:0;color:#e4e6df;background:transparent;cursor:pointer;font:inherit;padding:.45em .8em;border-radius:3px}
nav{display:flex;gap:.22em;flex-wrap:wrap;border-top:1px solid #49504e;padding:.8em 0}
#list{border:none}button[aria-pressed=true]{background:#e2c29e;color:#172222}button:hover{background:#516060;color:white}
aside{background:#232e30;padding:20px;align-self:start}p{color:#bac5c1}footer{display:flex;align-items:center;justify-content:space-between}
#map{position:relative}svg{width:100%;position:absolute;inset:0;pointer-events:none}
#frame{aspect-ratio:16/9;object-fit:contain;background:#121616}
@media(max-width:850px){section{display:block}aside{margin-top:16px}#map{max-width:450px}}
</style>
<main><header><div><small>ПЕТРОГРАД &nbsp; / &nbsp; ДЕКАБРЬ 1917</small><h1>Путиловский завод</h1></div>
<div><a href="Plan.html">План</a>　<a href="Sources.md">Источники</a>　<a href="measurements.json">Замеры</a></div></header>
<nav id="tabs"></nav>
<section><div><a id="open"><img id="frame" alt=""></a>
<footer><button id="prev" aria-label="Предыдущий кадр">←</button><span id="cap"></span><button id="next" aria-label="Следующий кадр">→</button></footer>
<nav id="list"></nav></div>
<aside><small id="num"></small><h2 id="title"></h2>
<div id="map"><a href="Plan.svg"><img src="Plan.svg" alt="План модели"></a>
<svg viewBox="0 0 1660 1060"><polyline id="track" fill="none" stroke="#fd4c24" stroke-width="16"/><circle id="pin" r="22" fill="#fd4c24" stroke="#fff" stroke-width="7"/></svg></div>
<p id="note"></p>
<p>Размер участка 950 × 495 м. Границы поставки, планировка дворов и расстановка машин приблизительны. Внешний город в проверку не входит.</p>
<small>UNREAL ENGINE 5.9 &nbsp; / &nbsp; METAL</small></aside></section></main>
<script>
const frames=PF17_PHOTOS, get=id=>document.getElementById(id)
let index=0
function button(parent,text,yes,fn){
 const b=document.createElement('button')
 b.textContent=text
 b.setAttribute('aria-pressed',String(yes))
 b.onclick=fn
 get(parent).append(b)
}
function select(i){
 index=(i+frames.length)%frames.length
 const f=frames[index]
 get('open').href=f.path
 get('frame').src=f.path
 get('frame').alt=get('title').textContent=f.name
 get('num').textContent=String(index+1).padStart(2,'0')+' / '+frames.length
 get('cap').textContent=f.caption
 get('note').textContent=f.kind===3?'Линия показывает движение персонажа по замерам капсулы. Фиксированный шаг применялся только для прохода.':'Метка показывает заданную позицию персонажа для съёмки. Время кадра измерено за 120 кадров без фиксированного шага.'
 get('tabs').replaceChildren()
 get('list').replaceChildren()
 ;['Завод','Внутри цехов','Рабочий район','Проходы','Контора'].forEach((t,k)=>button('tabs',t,k===f.kind,()=>select(frames.findIndex(p=>p.kind===k))))
 frames.forEach((v,j)=>{if(v.kind===f.kind)button('list',v.name,j===index,()=>select(j))})
 const pts=f.xy.map(([x,y])=>[44+(732-x)*1.65,147+(454-y)*1.65])
 get('track').setAttribute('points',pts.join(' '))
 get('pin').setAttribute('cx',pts[0][0])
 get('pin').setAttribute('cy',pts[0][1])
}
get('prev').onclick=()=>select(index-1)
get('next').onclick=()=>select(index+1)
document.onkeydown=e=>{if(e.key==='ArrowRight')select(index+1)
if(e.key==='ArrowLeft')select(index-1)}
select(Math.max(0,frames.findIndex(x=>x.path==='Views/'+location.hash.slice(1)+'.png')))
</script></html>"""
