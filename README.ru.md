# Future Cursors

[English](README.md) · **Русский**

Набор тем курсоров для Linux, Windows и macOS.

Эта версия основана на [оригинальном репозитории yeyushengfan258](https://github.com/yeyushengfan258/Future-cursors).

![Большое превью Future и три ряда карточек. Сначала Cyan, Scarlet и Violet. Затем Graphite с белым указателем, Dark и Dark Amber. Внизу Dark Cyan, Dark Scarlet и Dark Violet](Assets/Previews/Future_Cursors.png)

## Функции

- **Десять тем.** У Future белый указатель с янтарным акцентом. Другие темы с белым указателем — Graphite, Cyan, Scarlet и Violet. Темы с черным указателем — Future Dark, Dark Amber, Dark Cyan, Dark Scarlet и Dark Violet.
- **Исходники.** Редактируемые SVG и настройки сборки в [`Source/`](Source/), авторский снимок [`587c14d`](https://github.com/yeyushengfan258/Future-cursors/commit/587c14d2f5bd2dc34095a4efbb1a729eb72a1d36) в [`Upstream/`](Upstream/).
- **Сборщики.** Скрипты для [Linux](Linux/), [Windows](Windows/) и [macOS](macOS/).
- **Превью.** Для каждой темы есть [полное превью](Assets/Previews/) и [миниатюра](Assets/Previews/Thumbnails/).

## Платформы

| Платформа | Формат | В каждой теме | Размеры курсоров |
| --- | --- | --- | --- |
| Linux | Xcursor | 47 курсоров, 66 имен совместимости | Номинальные размеры 24, 30, 36, 48 соответствуют кадрам 32, 40, 48, 64 px |
| Windows | `.cur`, `.ani` | 17 курсоров (15 статичных, 2 анимированных) | 20 размеров от 32 до 256 px для статичных и 9 размеров от 32 до 144 px для анимированных |
| macOS | Mousecape `.cape` | 44 привязки для 36 курсоров | 32 px (1×) и 64 px (2×) |

Курсор ожидания и указатель с индикатором фоновой работы содержат по 23 кадра. Точные размеры и назначения указаны в [конфигурации тем](Source/theme.toml).

## Эксплуатация

### Установка из Releases

Откройте [Releases](https://github.com/CTravkin/Future_Cursors/releases) и выберите архив для своей системы в разделе **Assets**.

#### Linux

1. Скачайте и распакуйте `Future_Linux_X.Y.Z.tar.gz`.
2. Скопируйте каталог нужной темы, например `Future`, в `~/.local/share/icons/`. При необходимости создайте папку `icons`.
3. Выберите тему указателей в настройках рабочего стола. В GNOME это можно сделать в GNOME Tweaks.

#### Windows

1. Скачайте и распакуйте `Future_Windows_X.Y.Z.zip`.
2. Откройте папку нужной темы и запустите `install.cmd`. Скрипт установит и сразу применит тему для текущей учетной записи с обычными правами пользователя.

Для удаления запустите `uninstall.cmd` из папки темы. Скрипт вернет стандартные указатели Windows, если эта тема активна. При удалении темы из версии 1.0.1 скрипт снимет ее регистрацию для текущей учетной записи и сохранит общие файлы указателей для других аккаунтов.

Future Graphite — тема с белым указателем, которая раньше называлась Future Dark. Установка новой Future Dark заменит схему, зарегистрированную под этим именем.

#### macOS

1. Установите [Mousecape](https://github.com/alexzielenski/Mousecape/releases).
2. Скачайте и распакуйте `Future_macOS_X.Y.Z.zip`, затем откройте файл `.cape` нужной темы.
3. В Mousecape щелкните по импортированной теме правой кнопкой и выберите **Apply**. Для применения темы при входе в систему выберите **Mousecape → Install Helper Tool**.

На macOS 26 может потребоваться [совместимая сборка Mousecape](https://github.com/alexzielenski/Mousecape/issues/287).

### Сборка

Понадобятся Python 3.11 или новее и Inkscape.

```sh
python -m pip install -r requirements.txt
python build.py --output Builds
```

Чтобы собрать один архив, добавьте `--platform Linux`, `--platform Windows` или `--platform macOS`. Если Inkscape отсутствует в `PATH`, укажите путь через `--inkscape`. На Windows используйте `inkscape.com`.

## Ветки

| Ветка | Назначение |
| --- | --- |
| `main` | Основная ветка разработки |
| `release` | Сборка релизов и проверки на платформах |

[GitHub Actions](.github/workflows/build.yml) запускает проверки при отправке изменений в `release`. Тег релиза `X.Y.Z` должен указывать на коммит из `release` и совпадать с версией в [`Source/theme.toml`](Source/theme.toml). В том же файле хранится сквозной номер сборки `N`. После проверок Actions прикрепляет три архива к черновику **Future Cursors X.Y.Z (build N)**.
