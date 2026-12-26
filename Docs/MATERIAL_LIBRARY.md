# Библиотека отделки Петрограда

Пилот располагается в `/Game/Environment/PalaceArt`. Один непрозрачный родительский материал `M_PA_Masonry`, 30 базовых экземпляров `MI_PA_*` и 10 локальных вариантов для двух сборных мешей. Шейдер в [finish.usf](../Scripts/PalaceArt/finish.usf) встраивается в Custom node. Набор параметров, палитра и назначения хранятся в [palette.py](../Scripts/PalaceArt/palette.py).

| Группа | Имена экземпляров | Применение |
|---|---|---|
| Окрашенная и старая штукатурка | Winter, WinterFrame, Rossi, Pavilion, Museum, OldLime | Цвет штукатурки и ордера зависит от здания. Внизу фасада лёгкое потемнение. |
| Кирпич и камень | Brick, Limestone, Marble, Granite, Column, Quay | Brick оставлен в библиотеке для оголённой кладки. Известняк имитируется мелкозернистым рельефом. У колонны непрерывный рисунок зерна. |
| Улица | Cobbles, Square, Sets, Deck | Окатанный камень и колотые полосы. У разводного пролёта координаты текстуры ориентированы вдоль оси моста. |
| Дерево и металл | Wood, Rails, Iron, Painted, Copper, Bronze, Roof | Двери и скамьи, деревянные перила, чугун, крашеный металл, патина и фальцевая кровля. |
| Стекло и вода | Glass, River | Тёмная отражающая поверхность перед закрытым проёмом, без симуляции интерьера. Для Невы используется медленный сдвиг нормалей, без физики воды. |
| Сад и декор | Bark, Earth, Grass, Rose, TerraRose | Кора, грунт, сухая трава, запечённый рельеф розетки. |

## Технические параметры

- `Tile` с суффиксом C содержит Base Color в sRGB. `Bump` с суффиксом N содержит нормаль DirectX в линейном пространстве. `Packed` с суффиксом ORM содержит линейные AO, шероховатость и металличность в R, G, B. Для исходных диэлектриков B обнулён. Металлическую основу задаёт Metal. Маски и нормали загружаются без sRGB.
- `Metres` задаёт период проекции на доминирующую плоскость. Декор Rose использует UV0. Проекция в мировых координатах рассчитана только на статические объекты. На криволинейных поверхностях проверять смену оси. `Paint` масштабирует линейный цвет относительно среднего исходной плитки. `Rough` задаёт базовую шероховатость, `Strength` — силу нормали. `Kind` выбирает обработку. `Limit` и `Gray` ограничивают отделку на общих секциях PQuay и PGarden с возвратом к исходному серому за пределами пилота.
- 16 наборов по три карты, разрешение 256–1024. Переиспользовать наборы, сохранять mipmaps и стриминг. Не добавлять индивидуальную карту фасада для коррекции оттенка. Для повторяющейся лепнины использовать рельеф вместо увеличения числа полигонов. При большом числе уникальных мотивов объединять их в атлас с отступами.
- Четыре процедурных набора Cast, Folds, Neva и Rose созданы локально по высотам с фиксированным seed. Пятый, Grain, получен выборкой из гранита. [tiles.py](../Scripts/PalaceArt/tiles.py) воспроизводит обработку.

## Источники текстур

Для следующих одиннадцати комплектов Poly Haven применяется [CC0](https://polyhaven.com/license). Реестр относится к файлам текстур. Исторические фотографии используются только для сверки. Загрузчик сверяет MD5 с манифестом провайдера.

| Комплект | Автор | Сторона в пикселях |
|---|---|---:|
| [cobblestone_02](https://polyhaven.com/a/cobblestone_02) | Amal Kumar | 1024 |
| [cobblestone_floor_08](https://polyhaven.com/a/cobblestone_floor_08) | Rob Tuytel | 1024 |
| [grey_plaster_03](https://polyhaven.com/a/grey_plaster_03) | Rob Tuytel | 1024 |
| [grey_plaster_02](https://polyhaven.com/a/grey_plaster_02) | Rob Tuytel | 1024 |
| [granite_tile_03](https://polyhaven.com/a/granite_tile_03) | Charlotte Baglioni | 1024 |
| [dark_wooden_planks](https://polyhaven.com/a/dark_wooden_planks) | Amal Kumar | 1024 |
| [park_dirt](https://polyhaven.com/a/park_dirt) | Christopher Melani | 512 |
| [sparse_grass](https://polyhaven.com/a/sparse_grass) | Amal Kumar | 512 |
| [brick_wall_001](https://polyhaven.com/a/brick_wall_001) | Rob Tuytel, Dimitrios Savva | 512 |
| [bark_brown_02](https://polyhaven.com/a/bark_brown_02) | Rob Tuytel | 512 |
| [marble_01](https://polyhaven.com/a/marble_01) | Rob Tuytel | 512 |
