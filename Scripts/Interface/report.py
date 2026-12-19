"""Rebuild the local, offline review from the standalone Metal run."""
from pathlib import Path
import struct
from html import escape

dest = Path(__file__).resolve().parents[2] / 'Saved/Interface'
pages = (
    ('Title', 'Главное меню', 'Статичный вид Спаса на Крови'),
    ('About', 'Об игре', 'Исторический срез и данные плана'),
    ('HUD', 'Невский проспект', 'Мини-карта, дата и название места'),
    ('Interact', 'Взаимодействие', 'Название объекта и действие по E'),
    ('Drive', 'Руссо-Балт С24', 'Масштаб при вождении и скорость'),
    ('Hidden', 'Режим без HUD', 'Скрытие игровых элементов по F10'),
    ('Plan', 'План Петрограда', 'Ориентиры и исторические названия'),
    ('Landmark', 'Банк Вавельберга', 'Выбор на карте и расстояние до метки'),
    ('Pause', 'Пауза', 'Остановка мира пешком'),
    ('CarPause', 'Пауза в машине', 'Проверка за рулём'),
    ('Keys', 'Управление', 'Клавиши персонажа и автомобиля'),
    ('Video', 'Графика', 'Настройки Unreal Engine'),
    ('Confirm', 'Подтверждение режима', 'Обратный отсчёт'),
    ('Restored', 'Возврат режима', 'Окно после истечения времени'),
    ('Input', 'Камера', 'Чувствительность и инверсия'),
    ('Audio', 'Звук', 'Недоступные группы'),
    ('Options', 'Интерфейс', 'Масштаб и видимость'),
    ('Quit', 'Выход', 'Подтверждение закрытия игры'),
)
html = """<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>IronFelix · Проверка интерфейса</title>
<style>body{background:#1e2120;color:#ece2c7;font:17px system-ui;margin:4vw auto;max-width:1260px;padding:0 3vw}
h1{font-size:clamp(34px,6vw,88px);border-left:12px solid #b72d21;padding-left:22px;margin:18px 0}
main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(445px,100%),1fr));gap:36px 22px}
figure{margin:0}img{width:100%;display:block}b{display:block;font-size:23px;margin-top:12px}
p,small{color:#c3b699}p{margin-bottom:40px}small{float:right}</style>
<header>ПЕТРОГРАД &nbsp; / &nbsp; XII 1917</header><h1>IRONFELIX</h1>
<p>Интерфейс и навигация &nbsp; / &nbsp; Unreal Engine 5.9 · Metal · Apple M4<br>
Кадры отдельной игры. Нажмите на изображение, чтобы открыть его в исходном размере.</p><main>"""
for index, (stem, title, caption) in enumerate(pages, 1):
    path = dest / (stem + '.png')
    width, height = struct.unpack('>II', path.read_bytes()[16:24])
    html += f'<figure><a href="{path.name}"><img src="{path.name}" alt="{escape(title)}"></a><figcaption><b><small>{width} × {height}</small>{index:02} &nbsp; {title}</b>{caption}</figcaption></figure>'
(dest / 'Review.html').write_text(html + '</main></html>', encoding='utf-8')
