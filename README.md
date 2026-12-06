# Future Cursors

Четыре темы указателей для Windows, Linux и macOS. В каждом платформенном архиве есть **Future** с янтарным акцентом, **Future Cyan**, **Future Dark** и **Future Black**.

Рисунки созданы [yeyushengfan258](https://github.com/yeyushengfan258/Future-cursors) на основе [Capitaine Cursors](https://github.com/keeferrourke/capitaine-cursors) Кифера Рурка. Снимок авторского коммита [`587c14d`](https://github.com/yeyushengfan258/Future-cursors/commit/587c14d2f5bd2dc34095a4efbb1a729eb72a1d36) лежит в [Upstream](Upstream/README.md). Все платформы собираются из редактируемых SVG в [Source/Artwork](Source/Artwork) с настройками из [theme.toml](Source/theme.toml).

## Установка тем

| Платформа | Архив | Установка |
| --- | --- | --- |
| [Windows](Windows/) | `Future_Windows_X.Y.Z.zip` | Распакуйте архив. В каталоге нужной темы откройте контекстное меню `install.inf` и выберите «Установить». На Windows 11 этот пункт находится в меню «Показать дополнительные параметры». Затем откройте `main.cpl` и выберите схему на вкладке «Указатели» |
| [Linux](Linux/) | `Future_Linux_X.Y.Z.tar.gz` | Распакуйте архив, перенесите нужный каталог темы в `~/.local/share/icons/` и выберите тему в настройках рабочего стола |
| [macOS](macOS/) | `Future_macOS_X.Y.Z.zip` | Распакуйте архив, откройте нужный `.cape` в [Mousecape](https://github.com/alexzielenski/Mousecape) и примените тему |

Windows-пакет содержит кадры для HiDPI. Linux-пакет сохраняет авторские размеры и алиасы Xcursor. Файлы Mousecape содержат кадры `1×` и `2×`. Применение на рабочем столе macOS еще не проверено. На macOS 26 для части указателей могут понадобиться совместимая сборка Mousecape и новые идентификаторы ролей. [Подробнее о совместимости](https://github.com/alexzielenski/Mousecape/issues/287)

## Сборка

Нужны Python 3.11 или новее и Inkscape с CLI. Путь к Inkscape можно передать через `--inkscape`. На Windows используйте `inkscape.com`.

```sh
python -m pip install -r requirements.txt
python build.py --version 0.1.0 --output Builds
```

Передайте `--platform Windows`, `--platform Linux` или `--platform macOS`, чтобы собрать один архив. GitHub Actions проверяет пакеты и для тега `vX.Y.Z` прикрепляет три архива к черновику релиза.

## Лицензия

[GNU GPL v3.0](LICENSE).
