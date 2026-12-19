# Future Cursors

[English](README.md) · **Русский**

Набор тем курсоров для Linux, Windows и macOS.

Эта версия основана на [оригинальном репозитории yeyushengfan258](https://github.com/yeyushengfan258/Future-cursors).

<details open>
<summary><strong>Future Original</strong></summary>

![Большое превью Future Original и девять цветовых карточек в три ряда](Assets/Previews/Future%20Original/Future_Cursors.png)

</details>

<details>
<summary><strong>Future Legacy</strong></summary>

![Большое превью Future Legacy с историческими формами указателей и девять цветовых карточек в три ряда](Assets/Previews/Future%20Legacy/Future_Cursors.png)

</details>

## Функции

- **Две серии.** Future Original использует поздние формы автора, включая текстовые указатели с треугольниками. Future Legacy возвращает девять форм, перерисованных в марте 2021 года, и два классических указателя для горизонтального и вертикального текста. Обе серии можно установить одновременно.
- **Анимации загрузки.** В Future Original сегменты используют шесть ступеней светлоты. В Future Legacy все сегменты используют один цвет акцента темы.
- **Десять тем в каждой серии.** Белый указатель доступен с акцентами Amber, Graphite, Cyan, Scarlet и Violet, черный — с серым, Amber, Cyan, Scarlet и Violet.
- **Исходники.** Редактируемые SVG и настройки сборки в [`Source/`](Source/), авторский снимок [`587c14d`](https://github.com/yeyushengfan258/Future-cursors/commit/587c14d2f5bd2dc34095a4efbb1a729eb72a1d36) в [`Upstream/`](Upstream/).
- **Темы.** [Десять палитр](Source/theme.toml) используют [четыре набора SVG](Source/Artwork/). Scarlet и Violet основаны на Light-Amber, все темные палитры используют Dark-Gray. В Legacy хранятся только формы, которые отличаются от Original.
- **Сборщики.** Скрипты для [Linux](Source/Platforms/linux.py), [Windows](Source/Platforms/windows.py) и [macOS](Source/Platforms/macos.py).
- **Превью**
  - **Future Original** · [Полные превью](Assets/Previews/Future%20Original/) · [Миниатюры](Assets/Previews/Future%20Original/Thumbnails/)
  - **Future Legacy** · [Полные превью](Assets/Previews/Future%20Legacy/) · [Миниатюры](Assets/Previews/Future%20Legacy/Thumbnails/)

## Платформы

| Платформа | Формат | В каждой теме | Размеры курсоров |
| --- | --- | --- | --- |
| Linux | Xcursor в `cursors/` и KDE SVG в `cursors_scalable/` | 47 курсоров и 66 имен совместимости в каждом формате | Масштабируемые SVG. Номинальные размеры Xcursor 24, 30, 36 и 48 соответствуют кадрам 32, 40, 48 и 64 px |
| Windows | `.cur`, `.ani` | 17 курсоров (15 статичных, 2 анимированных) | 20 размеров от 32 до 256 px для статичных курсоров<br>12 размеров от 32 до 256 px для указателя фоновой работы Future Original<br>9 размеров от 32 до 144 px для остальных анимаций |
| macOS | Mousecape `.cape` | 44 привязки для 36 курсоров | 32 px (1×) и 64 px (2×) |

Курсор ожидания и указатель с индикатором фоновой работы содержат по 23 кадра. Точные размеры и назначения указаны в [конфигурации тем](Source/theme.toml).

## Эксплуатация

### Установка из Releases

В разделе **Assets** на странице [Releases](https://github.com/CTravkin/Future_Cursors/releases) выберите архив для нужной серии и системы. Внутри находится папка `Future Original` или `Future Legacy`. Установленные темы Original называются `Future`, `Future Cyan` и так далее. У тем Legacy имена начинаются с `Future Legacy`.

#### Linux

1. Скачайте и распакуйте `Future_Original_Linux_X.Y.Z.tar.gz` или `Future_Legacy_Linux_X.Y.Z.tar.gz`.
2. Скопируйте каталог нужной темы из папки серии, например `Future` или `Future-Legacy`, в `~/.local/share/icons/`. При необходимости создайте папку `icons`.
3. Выберите тему указателей в настройках рабочего стола. В GNOME это можно сделать в GNOME Tweaks.

Устанавливайте каталог темы целиком с обоими подкаталогами курсоров. Plasma 6.2 и новее в сеансе Wayland может использовать масштабируемые SVG, а приложения с поддержкой Xcursor могут брать растровые курсоры из той же темы. Распаковывайте архив в Linux, чтобы сохранить символические ссылки.

#### Windows

1. Скачайте и распакуйте `Future_Original_Windows_X.Y.Z.zip` или `Future_Legacy_Windows_X.Y.Z.zip`.
2. Откройте папку нужной темы и запустите `install.cmd`. Скрипт установит и сразу применит тему для текущей учетной записи с обычными правами пользователя.

При ошибке установки скрипт восстанавливает прежнюю регистрацию, активную схему и затронутые файлы курсоров.

Для удаления запустите `uninstall.cmd` из папки темы. Скрипт вернет стандартные указатели Windows, если эта тема активна. При удалении темы из версии 1.0.1 скрипт снимет ее регистрацию для текущей учетной записи и сохранит общие файлы указателей для других аккаунтов.

Future Graphite — тема с белым указателем, которая раньше называлась Future Dark. Установка новой Future Dark заменит схему, зарегистрированную под этим именем.

#### macOS

1. Установите [Mousecape](https://github.com/alexzielenski/Mousecape/releases).
2. Скачайте и распакуйте `Future_Original_macOS_X.Y.Z.zip` или `Future_Legacy_macOS_X.Y.Z.zip`, затем откройте файл `.cape` нужной темы.
3. В Mousecape щелкните по импортированной теме правой кнопкой и выберите **Apply**. Для применения темы при входе в систему выберите **Mousecape → Install Helper Tool**.

На macOS 26 может потребоваться [совместимая сборка Mousecape](https://github.com/alexzielenski/Mousecape/issues/287).

### Сборка

Понадобятся Python 3.11 или новее и Inkscape.

```sh
python -m pip install -r Source/requirements.txt
python -m Source.build --output Builds
```

По умолчанию создаются все шесть архивов. Для одной серии добавьте `--edition original` или `--edition legacy`, для одной системы — `--platform Linux`, `--platform Windows` или `--platform macOS`. При необходимости укажите путь к Inkscape через `--inkscape`. На Windows используйте `inkscape.com`.

## Ветки

| Ветка | Назначение |
| --- | --- |
| `main` | Основная ветка разработки |
| `release` | Сборка релизов и проверки на платформах |

[GitHub Actions](.github/workflows/build.yml) запускает проверки при отправке изменений в `release`. Тег релиза `X.Y.Z` должен указывать на коммит из `release` и совпадать с версией в [`Source/theme.toml`](Source/theme.toml). В том же файле хранится сквозной номер сборки `N`. После проверок Actions прикрепляет шесть архивов к черновику **Future Cursors X.Y.Z (build N)**.
