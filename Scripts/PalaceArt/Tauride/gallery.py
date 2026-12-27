"""Offline tour. Uses the original UE captures next to the file, with no network calls."""

from tp_common import *
from paths import routes

names = {
    "Birdseye": ("Дворец и курдонёр", "Общий вид участка. За краем снежного основания продолжается город, который остаётся в основной карте."),
    "Gate": ("Восточный въезд", "Кольца ограды, металлические створки и тумбы с вазами сверены с фотографиями 1906 года. Рельеф и угол открывания оценочные."),
    "Facade": ("Главный фасад", "Шесть дорических колонн стоят в первом ряду. Пропорции сверены со снимками 1917 года. Колер штукатурки предположительный."),
    "Portico": ("Парадный подъезд", "От Шпалерной ко входу ведёт дуговой проезд. Границы партеров и колея в снегу переданы приближённо."),
    "Garden": ("Со стороны сада", "Ближняя полоса зимнего сада и выступы заднего фасада. Дальние дорожки и пруды относятся к другому пакету."),
    "PlayerStart": ("Начало игры", "Штатный персонаж во дворе после появления на изолированном уровне."),
    "Vestibule": ("Парадный вестибюль", "С порога открывается ось анфилады. Боковые проходы ведут к лестницам и коридорам."),
    "Dome": ("Купольный зал", "Восьмигранный зал расположен между вестибюлем и Екатерининским залом. Рисунок пола и отделка свода условны."),
    "Catherine": ("Екатерининский зал", "Вдоль галереи с полуциркульными концами идут два ряда ионических колонн. Осевой размер принят 74,5 × 14,9 м."),
    "Duma": ("Думский зал", "В бывшем зимнем саду к 1917 году находился зал заседаний. Веер рядов воспроизводит схему плана. Расстановка 788 кресел оценочная."),
    "Tribune": ("От трибуны", "Амфитеатр поднимается к входу. На уровне пола оставлен центральный проход. Верхние галереи закрыты для игрока."),
    "Office": ("Боковые помещения", "Кабинеты оставлены без меблировки и табличек. Назначение каждой комнаты на конкретный день неизвестно."),
    "Walk_WestGate": ("Западные ворота", "Проход с улицы в парадный двор."),
    "Walk_FrontStair": ("От двора в вестибюль", "Парадная лестница, портик и переход между двумя независимыми пакетами."),
    "Walk_Enfilade": ("По оси анфилады", "Из вестибюля через купольный зал к колоннаде."),
    "Walk_Catherine": ("Через галерею", "Поперечный проход вдоль всей оси Екатерининского зала."),
    "Walk_Rake": ("Спуск к трибуне", "Подъём по ступеням и спуск по центральному проходу между секторами амфитеатра."),
    "Walk_WestStairs": ("Западная лестница", "Подъём на первую площадку. Верхние этажи не открыты."),
    "Walk_EastOffice": ("Восточный коридор", "Через боковой проём купольного зала к комнатам восточной стороны."),
    "Walk_StudyRoom": ("В кабинет", "Из западного коридора через открытые створки двери."),
    "Walk_Garden": ("Садовая дорожка", "Вдоль выступа заднего фасада в сторону министерского флигеля."),
}


def tour(d):
    photos = []
    survey = read(DOC / "survey.json")
    for k, (title, caption) in names.items():
        walk = k.startswith("Walk_")
        item = dict(key=k, title=title, caption=caption, group=2 if walk else int(k in list(names)[6:]))
        if walk:
            path = d["movement"]["samples"][k[5:]]
            assert {s[3] for s in path} == {"MOVE_Walking"}
            item["trace"] = [s[:2] for s in path]
            item["indoor"] = min(y for x, y in item["trace"]) > -95 and max(y for x, y in item["trace"]) < 0
            length = sum(math.dist(a, b) for a, b in zip(item["trace"], item["trace"][1:]))
            item["info"] = f"{length:.2f} м   ·   {len(path)} отсчётов   ·   MOVE_Walking"
        else:
            cam = d["camera"].get(k, [0, 50, 1.41, 0, 0, 1.41])
            item["indoor"] = bool(item["group"])
            item["target"] = [cam[3], cam[4]] if k == "Birdseye" else cam[:2]
            item["angle"] = math.degrees(math.atan2(cam[4] - cam[1], cam[3] - cam[0]))
            stat = d["metrics"]["samples"][k]
            item["info"] = f'{stat["fps"]} FPS   ·   p95 {stat["FrameTime"][1]:.1f} мс   ·   120 кадров'
        photos.append(item)

    assert {k[5:] for k in names if k.startswith("Walk_")} == {r[0] for r in routes}
    return dict(photos=photos, outline=survey["palace"], yard=survey["well"], road=survey["shpalernaya"])


html = r"""<!doctype html>
<html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Таврический дворец · Петроград 1917</title>
<style>
*{box-sizing:border-box}body{margin:0 auto;background:#f6f2e9;color:#20373f;max-width:1520px;padding:2.6vw 3.6vw;font:16px/1.48 -apple-system,BlinkMacSystemFont,Arial,sans-serif}
header,nav,.line,footer{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
header{border-bottom:1px solid #aeb7ad;padding-bottom:18px}h1,h2{font:normal clamp(27px,3.8vw,56px)/1.1 Georgia,serif;margin:6px 0}
h2{font-size:clamp(23px,2.4vw,36px)}a{color:inherit;text-underline-offset:4px}small,#no{font:600 12px/1.4 -apple-system,Arial,sans-serif;letter-spacing:1.75px;text-transform:uppercase;color:#964831}
nav{margin:19px 0}button,select{cursor:pointer;color:inherit;font:inherit;border:1px solid #adada3;background:transparent;padding:.54em .94em;border-radius:4px}
button:hover,select:hover{border-color:#954126}button[aria-pressed=true]{color:white;background:#1f444d;border-color:#1f444d}
button:focus-visible,select:focus-visible,a:focus-visible{outline:3px solid #b6634f;outline-offset:3px}
#groups{display:flex;gap:6px}#groups button{font-size:15px}main{display:grid;grid-template-columns: minmax(0,2.45fr) minmax(250px,1fr);gap:2.4vw}
aside{background:#fcf9f2;border:1px solid #dcd7cb;padding:18px 16px;display:flex;flex-direction:column;justify-content:space-between;align-items:center;gap:12px}
#map{display:block;width:100%;height:auto;max-height:53vh}#plan{text-align:center;font-size:14px}
#photo{display:block;width:100%;aspect-ratio:16/9;background:#ddd9cf}p{margin:9px 0}.line{margin:15px 0 0}.line>div{display:flex;align-items:center;gap:12px}
#caption{max-width:68ch;font-size:17px}#info{font-size:14px;font-variant-numeric:tabular-nums;color:#4b6469;white-space:pre-wrap}
footer{align-items:flex-start;font-size:14px;margin-top:24px;padding-top:20px;border-top:1px solid #aeb7ad}
footer>div:first-child{max-width:68ch}footer a{margin-right:15px;display:inline-block}#legend{color:#516164;text-align:center;font-size:13px}
@media(max-width:850px){main{grid-template-columns:1fr}#groups{width:100%}#groups button{flex-grow:1;padding:.55em .25em;font-size:14px}select{width:100%}header{margin-top:14px}#map{max-height:430px}.line{gap:4px}#info{font-size:13px}.line>div{width:100%;justify-content:space-between}}
</style>
<header><div><small>Петроград · декабрь 1917</small><h1>Таврический дворец</h1></div>
<div>IronFelix &nbsp; / &nbsp; TP17 · R3<br><a href="Plan.svg">План первого этажа</a></div></header>
<nav><div id="groups"><button>Ансамбль</button><button>Интерьеры</button><button>Маршруты</button></div><select id="where" aria-label="Ракурс"></select></nav>
<main><article>
<a id="full" title="Открыть исходный кадр" target="_blank" rel="noopener"><img id="photo" width="1600" height="900" alt="" style="height:auto"></a>
<div class="line"><h2 id="title" aria-live="polite"></h2><div><button id="prev" aria-label="Предыдущий кадр">←</button><span id="no"></span><button id="next" aria-label="Следующий кадр">→</button></div></div>
<p id="caption"></p><div id="info"></div>
</article><aside>
<small id="head"></small>
<svg id="map" xmlns="http://www.w3.org/2000/svg" aria-label="Схема положения на участке" role="img"></svg>
<div id="legend"></div>
</aside></main>
<footer><div>Игровая реконструкция по планам 1906–1912 годов и фотографиям. Окраска, отделка и посадочные места приближённые. Кадры из Unreal Engine 5.9, Metal, 1600 × 900. Замеры относятся к изолированному уровню.</div>
<div><a href="../Tauride.md">Отчёт</a><a href="Sources.md">Источники</a><a href="measurements.json">Замеры</a><br><a href="Exterior.json">Фасады</a><a href="Interiors.json">Залы</a><a href="Integration.md">Интеграция</a></div></footer>
<script>
const data=__TOUR__, list=data.photos, el=id=>document.getElementById(id), select=el('where'), tabs=[...el('groups').children];
let idx=0;
function plan(v){
 const room=v.indoor, m=el('map'), r=room?11:3.6, xy=([x,y])=>room?[460+10*x,1060+10*y]:[x,y];
 const pts=a=>a.map(xy).join(' ');
 m.setAttribute("viewBox",room?"5 105 863 1020":"-136 -152 274 252");
 el("head").textContent=room?"Первый этаж":"К саду ↑";
 let svg=room?'<image href="Plan.svg" x="0" y="0" width="1250" height="1240"/>':
 '<path d="M'+pts(data.outline)+'Z M'+pts(data.yard)+'Z" stroke="#284b54" fill-rule="evenodd" fill="#d2c7af" stroke-width="1.25"/>'+
 '<polyline points="'+pts(data.road)+'" stroke="#c3bbb2" stroke-width="5" fill="none"/>'+
 '<path d="M-58.5 62V48 A58.5 36.68 0 0 1 58.5 48V62 M0 50V9 M-58.5 50H58.5" stroke="#b6aea2" stroke-width="3" fill="none"/>'+
 '<g font-size="8" text-anchor="middle" fill="#1e3e49"><text y="89">Шпалерная улица</text><text x="0" y="-138">Таврический сад</text></g>';
 if(v.trace){
  svg+='<polyline points="'+pts(v.trace)+'" fill="none" stroke="#943822" stroke-linecap="round" stroke-width="'+r+'"/>';
  v.trace.forEach((p,i)=>{const [x,y]=xy(p);svg+='<circle cx="'+x+'" cy="'+y+'" r="'+r*(i?0.7:1.22)+'" fill="'+(i?'#963a20':'#1f444d')+'" stroke="white" stroke-width="'+r/4+'"/>'});
 }else{
  const [x,y]=xy(v.target);
  svg+='<g transform="translate('+x+' '+y+') rotate('+v.angle+') scale('+r+')"><path d="M.8 -1.6 L3.7 0 .8 1.6Z" fill="#a3371d"/><circle r="1.3" fill="#a3371d" stroke="#fff" stroke-width=".34"/></g>';
 }
 m.innerHTML=svg;
 el('legend').textContent=(v.trace?"Синий круг отмечает старт. Терракотовые точки получены из журнала движения.":v.key==="Birdseye"?"Отмечена цель обзора с высоты.":"Отмечены заданная точка и направление взгляда.")+(room?" Тонкие линии показывают контрольные проходы.":" Контур по геоданным проекта, © OpenStreetMap contributors.");
}
function show(index){
 idx=(index+list.length)%list.length;const v=list[idx];select.value=idx;
 tabs.forEach((b,n)=>b.setAttribute("aria-pressed",n===v.group));
 el('title').textContent=v.title;el('caption').textContent=v.caption;el('info').textContent=v.info;el('no').textContent=(idx+1)+' / '+list.length;
 el('photo').alt=v.title;el('photo').src=el('full').href="Views/"+v.key+".png";
 plan(v);history.replaceState(null,"","#"+v.key);
}
list.forEach((v,i)=>select.add(new Option((i+1)+" · "+v.title,i)));
select.onchange=()=>show(Number(select.value));el('next').onclick=()=>show(idx+1);el('prev').onclick=()=>show(idx-1);
tabs.forEach((b,n)=>b.onclick=()=>show(list.findIndex(v=>v.group===n)));
document.addEventListener("keydown",e=>{if(e.target===select)return;if(e.key==="ArrowLeft")show(idx-1);if(e.key==="ArrowRight")show(idx+1)});
function openHash(){const i=list.findIndex(v=>v.key===location.hash.slice(1));show(i<0?2:i)}
window.addEventListener('hashchange',openHash);openHash();
</script></html>"""


def render(d, folder):
    data = tour(d)
    folder.mkdir(exist_ok=True, parents=True)
    (folder / "Gallery.html").write_text(
        html.replace("__TOUR__", json.dumps(data, ensure_ascii=False, separators=(",", ":"))) + "\n"
    )


if __name__ == "__main__":
    render(read(DOC / "measurements.json"), DOC)
