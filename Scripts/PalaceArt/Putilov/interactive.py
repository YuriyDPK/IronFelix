"""Generate a self-contained offline interface over the same metre plan used in Blender."""

from pf_common import *
from paths import shops, sites, homes, routes, office_routes
from gallery import labels
from xml.sax.saxutils import escape


def xy(x, y):
    return [round(44 + (732 - x) * 1.65, 2), round(147 + (454 - y) * 1.65, 2)]


def render():
    points = []
    markup = []

    def add(cat, title, x, y, dx, dy, pic, note, key="", path=None):
        i = len(points)
        px, py = xy(x, y)
        geom = (
            f'<rect x="{px-0.825*dx}" y="{py-0.825*dy}" width="{dx*1.65}" height="{dy*1.65}" rx="2"/>'
            if not path
            else '<polyline points="' + " ".join("%s,%s" % tuple(xy(*v[:2])) for v in path) + '"/>'
        )
        markup.append(
            f'<g tabindex="0" role="button" class="spot kind{cat}" data-id="{i}" aria-label="{escape(title)}"><title>{escape(title)}</title>{geom}</g>'
        )
        points.append(
            dict(
                title=title,
                cat=cat,
                xy=[round(x, 2), round(y, 2)],
                size=[dx, dy] if not path else None,
                ue=world(x, y)[:2],
                pic=pic,
                note=note,
                key=key,
            )
        )

    for k, x, y, n, w, _ in shops:
        title, note = {
            "Machine": (
                "Механическая мастерская",
                "17 токарных и 9 сверлильных станков, линия ременного привода и три паровые машины.",
            ),
            "Smith": (
                "Кузнечная мастерская",
                "Семь постов с горнами, наковальнями и механическими прессами. Ползуны и кривошипы двигаются отдельно.",
            ),
            "Foundry": (
                "Литейная мастерская",
                "Ряд вагранок, разливочные ковши и высокий световой фонарь. Проход вдоль всей оси.",
            ),
        }[k]
        add(0, title, x + n * 3, y, n * 6, w, k, note, "Deck" + k)
    add(
        0,
        "Заводская контора",
        49,
        33,
        70,
        21,
        "OfficeDesk",
        "Три этажа. Вход со двора у x=49 м. Два лестничных марша. Планировка кабинетов условна.",
        "Office",
    )
    add(
        0,
        "Проходная",
        14,
        82,
        12,
        16,
        "Gate",
        "Открытые ворота и деревянный забор. См. свидетельство 1905 года.",
        "Entrance",
    )
    add(
        0,
        "Служебный въезд",
        14,
        205,
        12,
        14,
        "Walk_CrossRail",
        "Второй путь на территорию. Положение оценочное.",
    )
    titles = [
        "Прокатный корпус",
        "Вагонная мастерская",
        "Ремонтный корпус",
        "Котельная",
        "Модельная",
        "Склад материалов",
        "Пакгауз",
        "Товарный склад",
        "Металлургический корпус",
        "Лесной склад",
        "Угольный склад",
        "Запасные части",
        "Экспедиция",
        "Инструментальная",
        "Сборочная",
        "Западная ремонтная",
        "Сушильная",
        "Западная котельная",
        "Прирельсовый склад",
        "Склад отливок",
    ]
    for title, (k, x, y, n, w) in zip(titles, sites):
        add(
            1,
            title,
            x + n * 3,
            y,
            n * 6,
            w,
            "Boiler" if "Boiler" in k else "Survey",
            "Внешний объём. Осмотр со двора. Назначение именно этого корпуса и его габариты оценочные.",
            "Range" + k,
        )
    for i, (x, y, kind) in enumerate(homes):
        a, b = [(23, 11), (19, 12), (30, 14), (32, 13)][kind]
        if x == -50:
            a, b = b, a
        add(
            2,
            ("Деревянный дом" if kind < 2 else "Жилой корпус") + " · " + str(i + 1),
            x,
            y,
            a,
            b,
            "Court",
            "Условная застройка на противоположной стороне шоссе. Адрес не установлен.",
            "W_House" + str(kind),
        )
    add(
        2,
        "Трактир",
        -46,
        148,
        12,
        24,
        "Shops",
        "Фасад, вывеска и дворовая зона. Тип заведения и его положение оценочные.",
        "W_Tavern",
    )
    add(
        2,
        "Прилавки",
        -28,
        100,
        4,
        14,
        "Shops",
        "Уличная торговля возле лавок. Покупатель и продавец имеют отдельные точки.",
        "W_Counter",
    )
    add(
        2,
        "Ряд прилавков у трактира",
        -28,
        155,
        4,
        14,
        "Shops",
        "Три торговых места вдоль ограды.",
        "W_Counter",
    )
    add(
        2,
        "Лавка у шоссе",
        -28,
        126,
        4,
        4,
        "Walk_Market",
        "Отдельный прилавок. Положение и тип товара условны.",
        "W_Counter",
    )
    roles = {
        "watchman": "Сторож",
        "clerk": "Служащий",
        "porter": "Грузчик",
        "foreman": "Мастер",
        "turner": "Токарь",
        "operator": "Станочник",
        "smith": "Кузнец",
        "moulder": "Формовщик",
        "seller": "Продавец",
        "buyer": "Покупатель",
        "worker": "Рабочий",
    }
    shots = {
        "Entrance": "Gate",
        "Office": "OfficeDoor",
        "Cart": "Walk_Entry",
        "Machine": "Machine",
        "Lathe": "Turning",
        "Drill": "Walk_LatheAisle",
        "Hearth": "Hearth",
        "Press": "Smith",
        "Smith": "Walk_ForgeAisle",
        "Ladle": "Foundry",
        "Cupola": "Walk_Casting",
        "Loading": "Walk_Loading",
        "Store": "Survey",
        "Dispatch": "Survey",
        "Counter": "Shops",
        "Court": "Court",
        "Station": "Survey",
    }
    for i, rec in enumerate(read(DOC / "Stations.json")):
        path = [local(*v[:2]) for v in rec["pavement"]]
        x, y = path[0]
        note = (
            "Рабочая позиция. "
            if len(path) == 1
            else "Длина патруля %.1f м в одну сторону. " % math.dist(*path)
        )
        note += rec["label"] + " · " + rec["target"] + ". Кадр показывает район точки."
        add(
            4,
            roles[rec["role"]] + " · %02d" % (i + 1),
            x,
            y,
            5,
            5,
            shots[rec["target"]],
            note,
            path=path if len(path) > 1 else None,
        )
        points[-1]["size"] = None
    d = read(DOC / "measurements.json")
    for k, x, y, a, b in routes + office_routes:
        p = d["movement"]["samples"][k]
        add(
            3,
            labels[k],
            x,
            y,
            0,
            0,
            "Walk_" + k,
            "Старт маршрута. Пройдено %.2f м. Все %d отсчётов в режиме ходьбы."
            % (math.dist(p[0][:2], p[-1][:2]), len(p)),
            path=p,
        )
    assert all((DOC / "Views" / (v["pic"] + ".png")).exists() for v in points)
    pic = (DOC / "Plan.svg").read_text().split(">", 1)[1].split("</svg>")[0]
    content = page.replace("PF17_SVG", pic + "".join(markup)).replace(
        "PF17_DATA", json.dumps(points, ensure_ascii=False)
    )
    (DOC / "Plan.html").write_text(content)
    print("PF17_PLAN", len(points))


page = """<!doctype html><html lang="ru"><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Путиловский завод · карта участка</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f3efe3;color:#233936;font:15px/1.48 system-ui}
main{display:grid;grid-template-columns: minmax(0,1fr) clamp(305px,25vw,445px);min-height:100vh}
aside{padding:24px;color:#f6f0df;background:#213431}h1{font:normal 30px Georgia,serif}nav{background:#e2dac7;display:flex;flex-wrap:wrap;gap:8px;align-items:center;padding:13px 20px}
button,select{font:inherit;background:transparent;color:inherit;border:1px solid #a99f89;padding:.43em .75em;cursor:pointer;border-radius:4px}
button.on,button:hover{background:#214f48;color:white}select{width:100%;margin-bottom:20px;background:#213431}
#map{display:block;width:100%;max-height:86vh;touch-action:none;cursor:grab}img{width:100%}a{color:#fad099}small{color:#e1be8a;letter-spacing:.085em}
.spot{fill:transparent;stroke:none;cursor:pointer;outline:none}.spot:hover,.spot:focus,.chosen{fill:#fff6a656;stroke:#c64423;stroke-width:3}
.kind4{fill:#176f59;stroke:#f7ecdb;stroke-width:1.7}.kind4 polyline{fill:none;stroke:#176f59;stroke-width:5}.kind4 rect{rx:4px}
.kind4.chosen rect,.kind4:hover rect{fill:#db4923;stroke:#fcf8df}
.kind4.chosen polyline,.kind4:hover polyline,.kind4:focus polyline{stroke:#db4923}
.kind3{fill:none;stroke:transparent;stroke-width:10;pointer-events:stroke}
.kind3.chosen,.kind3:hover,.kind3:focus{fill:none;stroke-width:6;stroke:#db4923}
footer{padding:0 20px 14px;color:#6d6652}p{margin:.92em 0}#note{min-height:4.7em}#geo{font:13px/1.7 ui-monospace,monospace;white-space:pre-line}
@media(max-width:850px){main{display:block}#map{max-height:58vh}aside{min-height:42vh}}
</style>
<main><section><nav id="categories"><button id="minus" aria-label="Уменьшить">−</button><button id="plus" aria-label="Увеличить">+</button><button id="fit">Весь план</button></nav>
<svg id="map" viewBox="0 0 1660 1060" xmlns="http://www.w3.org/2000/svg">PF17_SVG</svg>
<footer>Выберите здание на плане или маршрут в меню. Используйте колесо мыши для масштаба и перетаскивание для перемещения.</footer></section>
<aside><small>ПЕТРОГРАД　/　1917</small><h1 id="label"></h1><select id="items" aria-label="Объект"></select>
<a id="go"><img id="photo" alt="Кадр из игры"></a>
<p id="note"></p><p id="geo"></p><a id="open">Открыть в галерее ↗</a>
<p><a href="Suvorin.svg">Историческая схема</a>　<a href="Sources.md">Источники</a></p>
<p>Координаты относятся к модели. Архивный план задаёт общие ориентиры. Точное положение цехов внутри ограды остаётся оценочным.</p></aside></main>
<script>
const data=PF17_DATA,$=id=>document.getElementById(id),map=$('map'),spots=[...document.querySelectorAll('.spot')],groups=['Доступные','Корпуса','Дворы','Проходы','Люди']
let cat=0,v=[0,0,1660,1060],drag
function paint(){
 v[0]=Math.max(0,Math.min(1660-v[2],v[0]))
 v[1]=Math.max(0,Math.min(1060-v[3],v[1]))
 map.setAttribute('viewBox',v.join(' '))
}
function select(i,focus=true){
 const p=data[i]
 cat=p.cat
 for(let j=0;j<groups.length;j++)$('g'+j).classList.toggle('on',j===cat)
 $('items').replaceChildren()
 data.forEach((q,j)=>{
   if(q.cat===cat)$('items').add(new Option(q.title,j,false,j===i))
   spots[j].classList.toggle('chosen',i===j)
   spots[j].style.display=(cat>=3||q.cat>=3)&&cat!==q.cat?'none':''
 })
 $('label').textContent=p.title
 $('photo').src='Views/'+p.pic+'.png'
 $('note').textContent=p.note
 $('photo').alt=p.title+' · вид участка в игре'
 $('go').href=$('open').href='Tour.html#'+p.pic
 $('geo').textContent=(p.size?'Габарит '+p.size.join(' × ')+' м · центр':p.cat===4?'Опорная точка':'Начало')+'\\nПлан  '+p.xy.join(' / ')+' м\\nUE XY  '+p.ue.map(n=>n.toFixed(1)).join(' / ')+' см'
 if(focus && v[2]<1600){
   v[0]=44+(732-p.xy[0])*1.65-v[2]*.5
   v[1]=147+(454-p.xy[1])*1.65-v[3]*.5
   paint()
 }
}
groups.forEach((name,i)=>{
 const b=document.createElement('button')
 b.textContent=name
 b.id='g'+i
 b.onclick=()=>select(data.findIndex(p=>p.cat===i))
 $('categories').append(b)
})
$('items').onchange=e=>select(Number(e.target.value))
spots.forEach((s,i)=>{s.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault()
select(i)}}})
function zoom(f,x=.5,y=.5){
 const w=Math.min(1660,Math.max(115,v[2]*f)),h=w*1060/1660
 v=[v[0]+x*(v[2]-w),v[1]+y*(v[3]-h),w,h]
 paint()
}
$('plus').onclick=()=>zoom(.68)
$('minus').onclick=()=>zoom(1.47)
$('fit').onclick=()=>zoom(30)
map.onwheel=e=>{e.preventDefault()
 const p=new DOMPoint(e.clientX,e.clientY).matrixTransform(map.getScreenCTM().inverse())
 zoom(e.deltaY>0?1.18:.82,(p.x-v[0])/v[2],(p.y-v[1])/v[3])}
map.onpointerdown=e=>{
 drag=[e.clientX,e.clientY,v[0],v[1],e.target.closest('.spot')]
 map.setPointerCapture(e.pointerId)
}
map.onpointermove=e=>{if(!drag)return
 const d=map.getScreenCTM().a
 v[0]=drag[2]+(drag[0]-e.clientX)/d
 v[1]=drag[3]+(drag[1]-e.clientY)/d
 paint()}
map.onpointerup=e=>{
 if(drag && drag[4] && Math.hypot(e.clientX-drag[0],e.clientY-drag[1])<6)select(Number(drag[4].dataset.id),false)
 drag=null
}
map.onpointercancel=()=>drag=null
select(0)
</script></html>
"""
if __name__ == "__main__":
    render()
