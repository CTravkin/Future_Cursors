# Poise Cursor

[English](README.md) · **Русский**

Poise — набор тем курсоров для Linux, Windows и macOS. Источники вдохновения и лицензии указаны в [NOTICE](Source/Artwork/Poise/NOTICE).

<details open>
<summary><strong>Poise</strong></summary>

![Указатели Poise, счет на пальцах и анимации загрузки в девяти парах светлых и темных тем](Assets/Previews/Poise/Poise_Cursors.png)

</details>

<details>
<summary><strong>Future Original</strong></summary>

![Большое превью Future Original и девять цветовых карточек в три ряда](Assets/Previews/Future%20Original/Future_Cursors.png)

</details>

<details>
<summary><strong>Future Legacy</strong></summary>

![Большое превью Future Legacy с историческими формами указателей и девять цветовых карточек в три ряда](Assets/Previews/Future%20Legacy/Future_Cursors.png)

</details>

## Функции

- **Три серии.** В Poise у указателей нет теней. В Future Original направление отмечено треугольником с точкой. Future Legacy возвращает 23 более ранние формы, включая классические стрелки и текстовые указатели. Серии можно установить одновременно.
- **Анимации загрузки.** В Poise пять однотонных точек вращаются и плавно пульсируют. В цветных темах Future Original используются шесть оттенков акцента.
- **18 тем Poise.** У каждого акцента есть светлая и темная версии, например `Poise Amber` и `Poise Amber Dark`. В обеих версиях цвет вставок и точек загрузки одинаковый. В Future Original и Future Legacy по-прежнему по десять тем.
- **Исходники.** Редактируемые SVG и настройки сборки в [`Source/`](Source/), авторский снимок [`587c14d`](https://github.com/yeyushengfan258/Future-cursors/commit/587c14d2f5bd2dc34095a4efbb1a729eb72a1d36) в [`Upstream/`](Upstream/).
- **Темы.** В каждой серии [палитры](Source/palettes.toml) используют [общие формы SVG](Source/Artwork/). В Legacy хранятся только формы, которые отличаются от Original.
- **Сборщики.** Скрипты для [Linux](Source/Platforms/linux.py), [Windows](Source/Platforms/windows.py) и [macOS](Source/Platforms/macos.py).
- **Превью**
  - **Poise** · [Полные превью](Assets/Previews/Poise/) · [Миниатюры](Assets/Previews/Poise/Thumbnails/)
  - **Future Original** · [Полные превью](Assets/Previews/Future%20Original/) · [Миниатюры](Assets/Previews/Future%20Original/Thumbnails/)
  - **Future Legacy** · [Полные превью](Assets/Previews/Future%20Legacy/) · [Миниатюры](Assets/Previews/Future%20Legacy/Thumbnails/)

## Палитра Poise

| Акцент | HEX | Светлая тема | Темная тема |
| --- | --- | --- | --- |
| Crimson | `#D90813` | [Poise Crimson](Assets/Previews/Poise/Poise_Crimson.png) | [Poise Crimson Dark](Assets/Previews/Poise/Poise_Crimson_Dark.png) |
| Copper | `#DC6C25` | [Poise Copper](Assets/Previews/Poise/Poise_Copper.png) | [Poise Copper Dark](Assets/Previews/Poise/Poise_Copper_Dark.png) |
| Amber | `#F09C00` | [Poise Amber](Assets/Previews/Poise/Poise_Amber.png) | [Poise Amber Dark](Assets/Previews/Poise/Poise_Amber_Dark.png) |
| Peridot | `#819548` | [Poise Peridot](Assets/Previews/Poise/Poise_Peridot.png) | [Poise Peridot Dark](Assets/Previews/Poise/Poise_Peridot_Dark.png) |
| Emerald | `#009473` | [Poise Emerald](Assets/Previews/Poise/Poise_Emerald.png) | [Poise Emerald Dark](Assets/Previews/Poise/Poise_Emerald_Dark.png) |
| Viridian | `#009499` | [Poise Viridian](Assets/Previews/Poise/Poise_Viridian.png) | [Poise Viridian Dark](Assets/Previews/Poise/Poise_Viridian_Dark.png) |
| Azure | `#0077CF` | [Poise Azure](Assets/Previews/Poise/Poise_Azure.png) | [Poise Azure Dark](Assets/Previews/Poise/Poise_Azure_Dark.png) |
| Amethyst | `#6E5AAE` | [Poise Amethyst](Assets/Previews/Poise/Poise_Amethyst.png) | [Poise Amethyst Dark](Assets/Previews/Poise/Poise_Amethyst_Dark.png) |
| Slate | `#646673` | [Poise Slate](Assets/Previews/Poise/Poise_Slate.png) | [Poise Slate Dark](Assets/Previews/Poise/Poise_Slate_Dark.png) |

Во всех темах кольцо и диагональ знака запрета окрашены в Signal `#E6322F`. Подложка остается белой `#F8F7F4`. В указателе с черепом используются те же два цвета.

Три названия отсылают к цветам Pantone [Peridot](https://www.pantone.com/na/en-us/color-finder/17-0336-tcx), [Emerald](https://www.pantone.com/color-finder/17-5641-tcx) и [Viridian Green](https://www.pantone.com/na/en-us/color-finder/17-5126-tcx). В Poise последнее сокращено до Viridian. В таблице указаны экранные значения HEX, используемые в курсорах.

## Платформы

| Платформа | Формат | В каждой теме | Размеры курсоров |
| --- | --- | --- | --- |
| Linux | Xcursor и KDE SVG | В каждом формате у Poise 47 курсоров и 87 имен совместимости, у Original и Legacy по 47 курсоров и 66 имен | Масштабируемые SVG. У Poise 61 размер Xcursor (12, все целые от 16 до 72, 80, 88 и 96). У Original и Legacy — 24, 30, 36 и 48 |
| Windows | `.cur`, `.ani` | 17 курсоров (15 статичных, 2 анимированных) | 20 размеров от 32 до 256 px для статичных курсоров<br>13 размеров от 32 до 256 px для указателя фоновой работы Poise<br>9 размеров от 32 до 144 px для остальных анимаций |
| macOS | Mousecape `.cape` | В Poise 41 курсор и 51 привязка. В Original и Legacy по 36 курсоров и 44 привязки | В Poise 32, 64, 160 и 320 px (1×, 2×, 5× и 10×). В Original и Legacy 32 и 64 px |

В Poise одна вертикальная стрелка служит для специального выделения в Windows и для имен `center_ptr`, `up-arrow` и `up_arrow` в Linux. У граней и углов в Linux есть собственные индикаторы. При обновлении темы в Linux замените ее каталог целиком, чтобы в нем не остались устаревшие файлы стрелок.

В macOS точка обозначает изменение размера окна, а полоса — перемещение разделителя между панелями, столбцами или строками. Если доступно только одно направление, остается одна стрелка. Индикатор и точка срабатывания сохраняют свое положение.

Для снимков окна с сохранением в файл или копированием в буфер обмена Poise использует один фотоаппарат. Точка срабатывания находится в центре объектива. При удалении объекта перетаскиванием (Poof) рядом со стрелкой появляется белый крестик на красном круге. Точка срабатывания остается на кончике стрелки.

В macOS три анимированных курсора Poise показывают счет на пальцах от нуля до пяти, от пяти до нуля или поочередно в обе стороны. Каждые полсекунды рука разгибает или сгибает один палец. Точка срабатывания остается в центре ладони.

В Windows у Poise есть отдельные указатели выбора местоположения и человека. Если после входа в систему или смены схемы Windows вернет стандартные указатели для этих ролей, запустите `install.cmd` нужной темы Poise, чтобы применить их в текущем сеансе.

В Poise один цикл загрузки длится 2,15 секунды на всех трех платформах и содержит 129 кадров в Windows и Linux и 24 в Mousecape. В Future Original и Future Legacy каждая анимация загрузки содержит 23 кадра. Точные размеры и назначения указаны в [конфигурации тем](Source/theme.toml).

## Эксплуатация

### Установка

Соберите Poise по [инструкции ниже](#сборка). Опубликованные архивы доступны в разделе **Assets** на странице [Releases](https://github.com/CTravkin/Future_Cursors/releases). Внутри архива находится папка `Poise`, `Future Original` или `Future Legacy`. Имена установленных тем начинаются с `Poise`, `Future` или `Future Legacy`.

#### Linux

1. Распакуйте `Poise_Linux_X.Y.Z.tar.gz`, `Future_Original_Linux_X.Y.Z.tar.gz` или `Future_Legacy_Linux_X.Y.Z.tar.gz`.
2. Скопируйте каталог нужной темы из папки серии, например `Poise-Amber-Dark`, `Future` или `Future-Legacy`, в `~/.local/share/icons/`. При необходимости создайте папку `icons`.
3. Выберите тему указателей в настройках рабочего стола. В GNOME это можно сделать в GNOME Tweaks.

Каждая тема включает масштабируемые SVG-курсоры для Plasma 6.2 и новее в сеансе Wayland и файлы Xcursor для приложений и рабочих столов, которые используют этот формат. Распаковывайте архив в Linux, чтобы сохранить символические ссылки.

Размеры Xcursor номинальные. Размеру 24 соответствует кадр 32 × 32 px. Для остальных размеров действует та же пропорция с округлением до ближайшего пикселя. Автор и версия каждой темы Poise указаны в `index.theme`. В каждом файле Xcursor также указаны правообладатель, лицензия и версия.

#### Windows

1. Распакуйте `Poise_Windows_X.Y.Z.zip`, `Future_Original_Windows_X.Y.Z.zip` или `Future_Legacy_Windows_X.Y.Z.zip`.
2. Откройте папку нужной темы и запустите `install.cmd`. Скрипт установит и сразу применит тему для текущей учетной записи с обычными правами пользователя.

Файлы курсоров Poise хранятся в `%LOCALAPPDATA%\Poise`.

При ошибке установки скрипт восстанавливает прежнюю регистрацию, активную схему и затронутые файлы курсоров.

Для удаления запустите `uninstall.cmd` из папки темы. Скрипт вернет стандартные указатели Windows, если эта тема активна. При удалении темы из версии 1.0.1 скрипт снимет ее регистрацию для текущей учетной записи и сохранит общие файлы указателей для других аккаунтов.

Future Graphite — тема с белым указателем, которая раньше называлась Future Dark. Установка новой Future Dark заменит схему, зарегистрированную под этим именем.

#### macOS

1. Установите [Mousecape](https://github.com/alexzielenski/Mousecape/releases).
2. Распакуйте `Poise_macOS_X.Y.Z.zip`, `Future_Original_macOS_X.Y.Z.zip` или `Future_Legacy_macOS_X.Y.Z.zip`, затем откройте файл `.cape` нужной темы.
3. В Mousecape щелкните по импортированной теме правой кнопкой и выберите **Apply**. Для применения темы при входе в систему выберите **Mousecape → Install Helper Tool**.

При обновлении Mousecape может сохранить обе копии темы под одним именем. Версия темы в Mousecape соответствует номеру сборки в `Credits.txt`. Перед удалением старой копии примените новую и проверьте результат. Во всех масштабах размер холста составляет 32 пункта, точка срабатывания остается на месте. Система выбирает подходящее изображение.

На macOS 26 может потребоваться [совместимая сборка Mousecape](https://github.com/alexzielenski/Mousecape/issues/287).

### Сборка

Понадобятся Python 3.11 или новее и Inkscape.

```sh
python -m pip install -r Source/requirements.txt
python -m Source.build --edition poise --output Builds
```

Чтобы собрать другую серию, укажите `--edition original` или `--edition legacy`. Без `--edition` сборка создаст шесть архивов Original и Legacy. Для одной системы укажите `--platform Linux`, `--platform Windows` или `--platform macOS`. При необходимости укажите путь к Inkscape через `--inkscape`. На Windows используйте `inkscape.com`.

Для компактной сборки Poise добавьте `--poise-linux-sizes 24 30 32 36 42 48 64 96`, чтобы включить только выбранные размеры Xcursor. Параметр принимает целые числа от 12 до 240. Масштабируемые SVG и частота кадров остаются прежними.

## Ветки

| Ветка | Назначение |
| --- | --- |
| `main` | Основная ветка разработки |
| `release` | Сборка релизов и проверки на платформах |

[GitHub Actions](.github/workflows/build.yml) запускает проверки при отправке изменений в `release`. Тег релиза `X.Y.Z` должен указывать на коммит из `release` и совпадать с версией в [`Source/theme.toml`](Source/theme.toml). В том же файле хранится сквозной номер сборки `N`. После проверок Actions прикрепляет шесть архивов Original и Legacy к черновику **Future Cursors X.Y.Z (build N)**.
