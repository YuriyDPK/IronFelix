# Оттиск · исходники заставки IronFelix

[Ролик в игре](../../Content/Movies/IronFelix_Intro.mp4) · [Локальное превью](../../Saved/StartupIntro/IronFelix_Preview.mp4) · [Раскадровка](storyboard.md) · [Интеграция](../../Docs/STARTUP_INTRO.md)

## Рендер для игры

Выполнять из корня IronFelix. Для рендера используются Blender 5.2.2, Apple Clang с C++17, pkg-config, Cairo, rsvg-convert, FFmpeg 8 с libx264 и AAC, Python 3.13 с NumPy и SciPy. Для вторичного набора нужны системные шрифты Helvetica Neue и Times New Roman. Основной знак [нарисован в кривых](Assets/Typography/IronFelix.svg). Модули UE от этих инструментов не зависят.

```sh
PY=/opt/anaconda3/bin/python
S=Cinematics/StartupIntro/Scripts
"$PY" "$S/render.py" --game
```

Работать с полученными через Git LFS файлами. Развёрнутый FBX и его Base Color должны быть в `RawAssets/Characters/Dzerzhinsky`. Blender нужен доступ к Metal.

Флаг `--game` создаёт `Saved/StartupIntro/IronFelix_Intro.mp4` в 1920×1080. Для обновления заставки после приёмки заменить этим файлом одноимённый MP4 в `Content/Movies`. Без флага создаётся только превью `IronFelix_Preview.mp4` в 1280×720. Рендер не меняет файлы игры.

## Правки

| Материал | Где менять |
| --- | --- |
| Исходные печатные формы | [Пять PNG и полные запросы ImageGen](Assets/Graphics/prompts.md). В press.png два объекта с разделением около строки 698 |
| Герб, трещины, осколки, кулак | [empire.hpp](Scripts/empire.hpp) |
| Набор газеты, вращение пресса, город, полотнища, броневик | [march.hpp](Scripts/march.hpp) |
| Орбита камеры, контуры и глубина эмблемы | [emblem.hpp](Scripts/emblem.hpp) |
| Экспорт бюста и освещение, перспективная проекция, штрих и маски | [bust.py](Scripts/bust.py) и [portrait.hpp](Scripts/portrait.hpp) |
| Разделение красок, фактура бумаги и экспозиция | [print.hpp](Scripts/print.hpp) |
| Монтаж, выдержка камеры и переходы | [film.cpp](Scripts/film.cpp) и [reel.hpp](Scripts/reel.hpp) |
| Контуры букв и анимация титра | [IronFelix.svg](Assets/Typography/IronFelix.svg) и [title.hpp](Scripts/title.hpp). После изменения ширины букв сверить границы cuts |
| Музыка и эффекты | [score.py](Scripts/score.py) и [заявка Suno](Assets/Audio/Suno.md) |

Программа [render.py](Scripts/render.py) записывает двоичный экспорт, локальную утилиту отрисовки, видеоряд, WAV, MP4 и контрольные JSON только в `Saved/StartupIntro`. Она проверяет SHA-256 входов и результата каждого шага. Кадры подаются в FFmpeg по каналу без последовательности PNG. Для принудительной пересборки отдельного шага после обновления инструментов достаточно переместить его JSON из каталога кеша. Флаг `--picture-only` останавливает сборку после немого видео.

Для замены полного микса положить новую дорожку в Saved и выполнить

```sh
"$PY" "$S/render.py" --game --audio Saved/StartupIntro/replacement.wav
```

При неизменном изображении FFmpeg копирует H.264 без перекодирования. Версия с другой дорожкой получает суффикс `_Alt`. Для рендера одного кадра, например 541, после сборки превью доступен полуоткрытый интервал кадров

```sh
Saved/StartupIntro/film 1280 541 542 | ffmpeg -f rawvideo -pix_fmt bgra -s 1280x720 -i pipe:0 -frames:v 1 Saved/StartupIntro/portrait.png
```
