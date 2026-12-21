# IronFelix

Исторический приключенческий 3D-экшен с элементами RPG. Первая цель проекта — вертикальный срез с персонажем, камерой от третьего лица, небольшой исторической локацией, NPC, взаимодействием, диалогом и одним полноценным квестом.

## Текущее состояние

**Принято · [Промышленные районы и уплотнение](Docs/Historical/Industrial.md).** Литейный мост ведёт на Выборгскую сторону. Из Коломны можно продолжить путь к Нарвской заставе, Путиловскому заводу и торговому порту. [План города](Docs/Historical/Petrograd_plan.md).

**Принято · [Юго-запад Петрограда](Docs/Historical/Southwest.md).** Садовая от Гороховой через Сенную к Покровской площади, Мариинский театр, Юсуповский сад и часть Коломны.

**Принято · [Кварталы Петрограда](Docs/Historical/Density.md).** От Знаменской площади можно проехать к Смольному по Суворовскому и вернуться через Кирочную и Знаменскую. [План Петрограда](Docs/Historical/Petrograd_plan.md) отмечает пять зон уплотнения и семь примыканий.

**Принято · [Васильевский остров](Docs/Historical/Vasilyevsky.md).** Дворцовый мост ведёт к Бирже и Стрелке. Через Биржевой можно попасть на Петроградскую сторону, через Николаевский вернуться к Английской набережной. Для поездки к Андреевскому собору следуйте по Университетской набережной к линиям. [Общий план Петрограда](Docs/Historical/Petrograd_plan.md) показывает застройку, связи и возможные направления дальнейшего роста.

**Принято · [Петроградская сторона и крепость](Docs/Historical/PetrogradSide.md).** С Суворовской площади пересеките Троицкий мост. Справа по набережной находится Домик Петра I, прямо по Каменноостровскому — особняк Кшесинской и мечеть. Слева через Иоанновский мост можно попасть на Заячий остров.

**Принято · [Таврический дворец и Смольный](Docs/Historical/Taurida.md).** От Литейного двигайтесь на восток по Шпалерной. Дворец находится со стороны сада, дальше по ходу движения откроется собор. Для осмотра института сверните к Лафонской площади. На [обеих картах](Docs/MAP_SYSTEM.md) доступны ориентиры нового района.

**Принято · [Литейная часть и Фонтанка](Docs/Historical/Liteiny.md).** Литейный продлён до Невы.

**Принято · Невский до Знаменской площади.** [Застройка и ограничения этапа 1](Docs/Historical/Znamenskaya.md) · [Постройки и допущения](Docs/Historical/Continuous.md) · [Результаты](Docs/PROGRESS.md) · [Пакетная генерация](Docs/WORLD_GENERATION.md). Для проверки актуального города используйте [PlayM4.command](Scripts/Petrograd/PlayM4.command) и начните игру из меню. Сборка PlayCityA и её [план](Saved/Continuous/Review.html) относятся к предыдущему участку.

**Северный участок и первые дворы приняты.** [Застройка кварталов и дворы](Docs/Historical/Infill.md) · [Новые ракурсы и измерения](Saved/Infill/Review.html). [Маршрут через замок, Марсово поле и Летний сад](Docs/Historical/North.md) · [Реестр с источниками](Docs/Historical/North_register.geojson) · [Локальная галерея последней проверки](Saved/Castle/Review.html). Для запуска отдельно от рабочего окна редактора на Mac используйте [PlayM4.command](Scripts/Petrograd/PlayM4.command). Требуется установленный Unreal Engine и собранный модуль.

**Южные кварталы приняты.** [План и снимки](Saved/Infill/Quarters.html) · [Что изменилось](Docs/PROGRESS.md) · [Местные ориентиры](Docs/Historical/Infill.md). На этой машине [PlayQuartersM4.command](Saved/Streaming/PlayQuartersM4.command) открывает основную карту в отдельной игре с проверенным профилем M4. Для входа через стартовое меню доступно [приложение](Saved/Streaming/QuartersM4/Mac/IronFelix.app). Двойной щелчок по приложению не передаёт флаг профиля. Оставьте соседние файлы сборки на месте. Содержимое Saved не входит в Git и не обновляется при изменении исходников.

**Интерфейс и базовый стриминг приняты.** [Запуск, HUD, настройки и пауза](Docs/UI_SYSTEM.md) · [План Петрограда](Docs/MAP_SYSTEM.md) · [Кадры из игры](Saved/Interface/Review.html). Отдельная игра открывает стартовое меню, редактор открывает Petrograd_Blockout. M открывает план, P или Esc ставит игру на паузу, F10 скрывает HUD. В прежних локальных конфигурациях замените только GameDefaultMap на значение из шаблона, сохранив остальные параметры.

**Петроград · конец декабря 1917 года по старому стилю.** [Открыть атлас](Docs/Historical/Expansion_1917.html) локально в браузере или посмотреть [обзор](Docs/Historical/Expansion_A.svg) и [исторические поправки](Docs/Historical/Expansion_1917.md). Этап B принят. Доступны [Исаакиевский сектор](Docs/Historical/Isaac_1917.md) и [галерея на рабочей машине](Saved/Isaac/Review.html).

**Этап C принят.** [Михайловский сектор и два маршрута от Невского](Docs/Historical/Mikhail_1917.md) · [панорамы, улицы и шесть фотосопоставлений](Saved/Mikhail/Review.html) · [реестр](Docs/Historical/Mikhail_register.json). У Руссо-Балта увеличена чувствительность камеры, изменено направление вертикальной оси и усилено торможение. [Параметры и управление](Docs/VEHICLES.md). Для существующей установки проверьте в локальном `Config/DefaultEngine.ini` параметр `DefaultMaxSearchNodes=8192` секции `[/Script/NavigationSystem.RecastNavMesh]` по [шаблону](Config/DefaultEngine.ini.example). Он нужен для длинных маршрутов от старта.

**Итерация №8 принята.** [Сценарий проверки автомобиля](Docs/VEHICLES.md) · [контрольные кадры на рабочей машине](Saved/V8/Review.html). На основной карте наведитесь на Руссо-Балт и нажмите E. После посадки управляйте WASD, вращайте камеру мышью, тормозите пробелом. После полной остановки нажмите E для выхода.

После приёмки участка №2 доступны [Руссо-Балт С24](Docs/VEHICLES.md), [увеличенные скорости персонажа](Docs/LOCOMOTION_CAMERA.md) и [оптимизация архитектуры на M4](Docs/PERFORMANCE.md). Машина стоит правее тестового блока. E у борта — сесть, WASD — ехать, пробел — тормоз, E после остановки — выйти.

**Участок №2 · Адмиралтейство, Дворцовая площадь и Эрмитаж.** Участок принят пользователем. [План](Docs/Historical/Palace_plan.svg) · [источники](Docs/Historical/Palace_sources.md) · [галерея](Saved/Palace/Review.html) · [проверка в редакторе](Docs/PETROGRAD_BLOCKOUT.md).

**Итерация №7 · участок №1 принят.** Откройте /Game/Maps/Petrograd/Main/Petrograd_Blockout. [Маршрут](Docs/PETROGRAD_BLOCKOUT.md) · [план](Docs/Historical/East_plan.svg) · [реестр](Docs/Historical/East_1917.md) · [галерея сравнения](Saved/East/Review.html). Галерея хранится локально в Saved.

Проект основан на Blueprint-шаблоне Third Person. Есть карта, Blueprint-персонаж, Game Mode, Player Controller, входные действия и C++-модуль `IronFelix` с компонентами взаимодействия и передвижения. План Невского согласован как предварительная основа. Для проверки [архитектурной модели](Docs/Historical/Nevsky_CD.md) используйте основную карту и [локальную галерею](Saved/Nevsky/Review.html). Сборка галереи описана в [руководстве](Docs/WORLD_GENERATION.md). Диалоги и квест остаются в планах. Результаты проверок и их ограничения описаны в [прогрессе](Docs/PROGRESS.md).

## Окружение и открытие

- `IronFelix.uproject` указывает `EngineAssociation: 5.9`. На исследованной машине найдена UE **5.9.0**, changelist **61469031** (`++UE5+Release-5.9`).
- Исследованное окружение: macOS 26.6.2, arm64, Xcode 26.4, SDK 26.4. Editor target собран локально для arm64.
- При первом получении проекта и отсутствии `Config/DefaultEngine.ini` скопируйте `Config/DefaultEngine.ini.example` в `Config/DefaultEngine.ini`. Не перезаписывайте существующий локальный файл. UE сгенерирует собственный токен Android File Server при инициализации соответствующих настроек. Локальный файл игнорируется Git; изменения общих настроек вручную переносите в шаблон без токена и проверяйте результат. Не используйте `git add -f` для локального файла.
- Откройте `IronFelix.uproject` через Unreal Engine 5.9 / Epic Games Launcher. Дождитесь подготовки шейдеров и загрузки карты, затем запустите Play in Editor.
- Если Finder показывает выбор редактора без доступной версии, окно можно отменить и запустить проект напрямую установленным редактором:

  ```sh
  '/Users/Shared/Epic Games/UE_5.9/Engine/Binaries/Mac/UnrealEditor' "$(pwd)/IronFelix.uproject"
  ```
- Редактор открывает `/Game/Maps/Petrograd/Main/Petrograd_Blockout`. Стартовое меню игры находится в `/Game/Maps/IronFelix_Menu`. Город использует Game Mode `/Game/ThirdPerson/Blueprints/BP_ThirdPersonGameMode`. Устаревшие карты и резервные копии сохранены.
- Для проверки на Mac дважды щёлкните [PlayM4.command](Scripts/Petrograd/PlayM4.command) в Finder. Скрипт запускает игру с профилем M4 в окне 1280×720 без записи замеров. Требуется собранный IronFelixEditor. Обычный запуск остаётся без принудительного профиля.
- Git и Git LFS установлены. Локальный репозиторий и LFS настроены; `origin` указывает на репозиторий GitHub IronFelix.

На новой машине установите Git LFS и выполните `git lfs install`; проверьте `git lfs version`, `git status` и `git check-attr filter -- Content/Maps/Petrograd/Main/Petrograd_Blockout.umap`. Перед отправкой проверьте квоты LFS и отсутствие секретов в индексируемых файлах.

Команда локальной сборки Editor target для найденной установки UE 5.9:

```sh
'/Users/Shared/Epic Games/UE_5.9/Engine/Build/BatchFiles/Mac/Build.sh' IronFelixEditor Mac Development -Project="$(pwd)/IronFelix.uproject" -architecture=arm64 -NoHotReloadFromIDE
```

Выполняйте её из корня проекта; если движок установлен в другом месте, измените путь к `Build.sh`.

## Документы

- [Производительность и графические профили](Docs/PERFORMANCE.md)
- [Архитектура](Docs/ARCHITECTURE.md)
- [Дорожная карта и первая итерация](Docs/ROADMAP.md)
- [Текущее состояние и аудит](Docs/PROGRESS.md)
- [Архитектурные решения](Docs/DECISIONS.md)
- [Стандарты разработки](Docs/CONVENTIONS.md)
- [Настройка и проверка Interaction System](Docs/INTERACTION.md)
- [Передвижение и камера](Docs/LOCOMOTION_CAMERA.md)
- [Аудит модели Дзержинского](Docs/DZERZHINSKY.md)
- [Инструкции для агентов](AGENTS.md)
