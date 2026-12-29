# Оттиск · музыкальная заявка

Рабочая партитура уже звучит в [превью](../../../../Saved/StartupIntro/IronFelix_Preview.mp4). Её [исходник](../../Scripts/score.py) синтезирует музыку и эффекты. Внешним сервисам ничего не передавалось.

## Запрос для Suno

Режим Instrumental, поле Lyrics пустое. В поле Style вставить следующий текст.

> Original 25-second through-composed tragic orchestral title cue for a historical drama, Petrograd, 1917–1920. 120 BPM in 4/4, twelve bars plus a one-second decay. D minor, D pedal, Phrygian E-flat friction, a stark three-note falling figure F–E–D. Large dark concert hall. Acoustic tuba, bass trombones, French horns, restrained trumpets in octaves, military field snares with loose wires, orchestral bass drum and timpani. Wordless low male choir, open O growing to AH, no lyrics. From 0 to 4 seconds, low bowed rumble, distant single church bell and falling horn elegy. At 4.00 a crushing bass drum, short fractured low brass replies. At 8.00 enter dry snare double strokes and driving brass in minor. At 12.00 wordless basses and baritones enter. At 14.00 sharp orchestral unison accent. At 16.00 push into a dissonant choral crescendo, timpani rising from 18.34. Cut breath at 19.68. At 20.00 one massive D minor chord with brass, choir, bass drum and bell. Release at 22.60, natural hall decay to complete silence by 25.00. Grave, inevitable, austere. No anthem quotations, triumphant fanfare, pop, EDM, synth bass, trailer risers, vocals with lyrics or loop.

## Замена

Сверить монтаж по ударам на 4, 8, 12, 14, 16 и 20 секундах. Сервис может не соблюсти секунды. Перед сведением проверить условия использования выбранной записи. Сохранить готовый стереомикс 48 кГц вместе с нужными шумами, от начала до конца 25 секунд. Параметр `--audio` [скрипта сборки](../../README.md) заменяет всю дорожку. Короткий файл дополняется тишиной, длинный обрезается в 25 секунд.
