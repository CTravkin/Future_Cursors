# Poise Cursor

[English](README.md) · **Русский**

Poise — набор тем курсоров для Linux, Windows и macOS, созданный на основе [Future Cursors от yeyushengfan258](https://github.com/yeyushengfan258/Future-cursors).

<details open>
<summary><strong>Poise</strong></summary>

![Указатели Poise и состояния загрузки из пяти точек в десяти темах](Assets/Previews/Poise/Poise_Cursors.png)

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
- **Десять тем в каждой серии.** Белый указатель доступен с акцентами Amber, Graphite, Cyan, Scarlet и Violet, черный — с серым, Amber, Cyan, Scarlet и Violet.
- **Исходники.** Редактируемые SVG и настройки сборки в [`Source/`](Source/), авторский снимок [`587c14d`](https://github.com/yeyushengfan258/Future-cursors/commit/587c14d2f5bd2dc34095a4efbb1a729eb72a1d36) в [`Upstream/`](Upstream/).
- **Темы.** В каждой серии [десять палитр](Source/palettes.toml) используют [общие формы SVG](Source/Artwork/). В Legacy хранятся только формы, которые отличаются от Original.
- **Сборщики.** Скрипты для [Linux](Source/Platforms/linux.py), [Windows](Source/Platforms/windows.py) и [macOS](Source/Platforms/macos.py).
- **Превью**
  - **Poise** · [Полные превью](Assets/Previews/Poise/) · [Миниатюры](Assets/Previews/Poise/Thumbnails/)
  - **Future Original** · [Полные превью](Assets/Previews/Future%20Original/) · [Миниатюры](Assets/Previews/Future%20Original/Thumbnails/)
  - **Future Legacy** · [Полные превью](Assets/Previews/Future%20Legacy/) · [Миниатюры](Assets/Previews/Future%20Legacy/Thumbnails/)

## Платформы

| Платформа | Формат | В каждой теме | Размеры курсоров |
| --- | --- | --- | --- |
| Linux | Xcursor и KDE SVG | В каждом формате у Poise 43 курсора и 83 имени совместимости, у Original и Legacy по 47 курсоров и 66 имен | Масштабируемые SVG. Номинальные размеры Xcursor 24, 30, 36 и 48 соответствуют кадрам 32, 40, 48 и 64 px |
| Windows | `.cur`, `.ani` | 17 курсоров (15 статичных, 2 анимированных) | 20 размеров от 32 до 256 px для статичных курсоров<br>13 размеров от 32 до 256 px для указателя фоновой работы Poise<br>9 размеров от 32 до 144 px для остальных анимаций |
| macOS | Mousecape `.cape` | 36 курсоров, 45 привязок в Poise и по 44 в Original и Legacy | 32 px (1×) и 64 px (2×) |

В Poise одна вертикальная стрелка служит для специального выделения в Windows и для имен `center_ptr`, `up-arrow` и `up_arrow` в Linux. У граней и углов в Linux есть собственные индикаторы. При обновлении темы в Linux замените ее каталог целиком, чтобы в нем не остались устаревшие файлы стрелок.

В macOS точка обозначает изменение размера окна, а полоса — перемещение разделителя между панелями, столбцами или строками. Если доступно только одно направление, остается одна стрелка. Индикатор и точка срабатывания сохраняют свое положение.

В Windows у Poise есть отдельные указатели выбора местоположения и человека. Если после входа в систему или смены схемы Windows вернет стандартные указатели для этих ролей, запустите `install.cmd` нужной темы Poise, чтобы применить их в текущем сеансе.

В Poise один цикл загрузки длится 2,15 секунды на всех трех платформах и содержит 129 кадров в Windows и Linux и 24 в Mousecape. В Future Original и Future Legacy каждая анимация загрузки содержит 23 кадра. Точные размеры и назначения указаны в [конфигурации тем](Source/theme.toml).

## Эксплуатация

### Установка

Соберите Poise по [инструкции ниже](#сборка). Опубликованные архивы доступны в разделе **Assets** на странице [Releases](https://github.com/CTravkin/Future_Cursors/releases). Внутри архива находится папка `Poise`, `Future Original` или `Future Legacy`. Имена установленных тем начинаются с `Poise`, `Future` или `Future Legacy`.

#### Linux

1. Распакуйте `Poise_Linux_X.Y.Z.tar.gz`, `Future_Original_Linux_X.Y.Z.tar.gz` или `Future_Legacy_Linux_X.Y.Z.tar.gz`.
2. Скопируйте каталог нужной темы из папки серии, например `Poise`, `Future` или `Future-Legacy`, в `~/.local/share/icons/`. При необходимости создайте папку `icons`.
3. Выберите тему указателей в настройках рабочего стола. В GNOME это можно сделать в GNOME Tweaks.

Каждая тема включает масштабируемые SVG-курсоры для Plasma 6.2 и новее в сеансе Wayland и файлы Xcursor для приложений и рабочих столов, которые используют этот формат. Распаковывайте архив в Linux, чтобы сохранить символические ссылки.

#### Windows

1. Распакуйте `Poise_Windows_X.Y.Z.zip`, `Future_Original_Windows_X.Y.Z.zip` или `Future_Legacy_Windows_X.Y.Z.zip`.
2. Откройте папку нужной темы и запустите `install.cmd`. Скрипт установит и сразу применит тему для текущей учетной записи с обычными правами пользователя.

При ошибке установки скрипт восстанавливает прежнюю регистрацию, активную схему и затронутые файлы курсоров.

Для удаления запустите `uninstall.cmd` из папки темы. Скрипт вернет стандартные указатели Windows, если эта тема активна. При удалении темы из версии 1.0.1 скрипт снимет ее регистрацию для текущей учетной записи и сохранит общие файлы указателей для других аккаунтов.

Future Graphite — тема с белым указателем, которая раньше называлась Future Dark. Установка новой Future Dark заменит схему, зарегистрированную под этим именем.

#### macOS

1. Установите [Mousecape](https://github.com/alexzielenski/Mousecape/releases).
2. Распакуйте `Poise_macOS_X.Y.Z.zip`, `Future_Original_macOS_X.Y.Z.zip` или `Future_Legacy_macOS_X.Y.Z.zip`, затем откройте файл `.cape` нужной темы.
3. В Mousecape щелкните по импортированной теме правой кнопкой и выберите **Apply**. Для применения темы при входе в систему выберите **Mousecape → Install Helper Tool**.

На macOS 26 может потребоваться [совместимая сборка Mousecape](https://github.com/alexzielenski/Mousecape/issues/287).

### Сборка

Понадобятся Python 3.11 или новее и Inkscape.

```sh
python -m pip install -r Source/requirements.txt
python -m Source.build --edition poise --output Builds
```

Чтобы собрать другую серию, укажите `--edition original` или `--edition legacy`. Без `--edition` сборка создаст шесть архивов Original и Legacy. Для одной системы укажите `--platform Linux`, `--platform Windows` или `--platform macOS`. При необходимости укажите путь к Inkscape через `--inkscape`. На Windows используйте `inkscape.com`.

## Ветки

| Ветка | Назначение |
| --- | --- |
| `main` | Основная ветка разработки |
| `release` | Сборка релизов и проверки на платформах |

[GitHub Actions](.github/workflows/build.yml) запускает проверки при отправке изменений в `release`. Тег релиза `X.Y.Z` должен указывать на коммит из `release` и совпадать с версией в [`Source/theme.toml`](Source/theme.toml). В том же файле хранится сквозной номер сборки `N`. После проверок Actions прикрепляет шесть архивов Original и Legacy к черновику **Future Cursors X.Y.Z (build N)**.
