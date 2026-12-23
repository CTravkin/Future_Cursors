"""Verify what the release archives actually contain, without installing them."""

import argparse
import json
import plistlib
import struct
import tarfile
import xml.etree.ElementTree as ET
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from PIL import Image

from Source import build
from Source.Platforms import windows
from Tests.check_windows import ROLE_ORDER
from Tests.test_windows import read_chunks, read_cur


def require(condition, context):
    if not condition:
        raise ValueError(context)


def documents(theme, edition):
    release = theme["release"]
    label = f"{release['version']} (build {release['build']})"
    notice = build.ARTWORK / "Poise" if edition == "poise" else build.ROOT
    if edition == "poise":
        credits = [f"Poise Cursor {label}", "by Constantine Travkin"]
    else:
        updates = f"Updates: {release['repository']}/releases"
        require(updates in (notice / "NOTICE").read_text(encoding="utf-8").splitlines(), updates)
        credits = [f"{theme['editions'][edition]['name']} {label}", "cursors by yeyushengfan258",
                   "Source: https://github.com/yeyushengfan258/Future-cursors",
                   "fork by Constantine Travkin", updates]
    return {
        "LICENSE": (build.ROOT / "LICENSE").read_bytes(),
        "NOTICE": (notice / "NOTICE").read_bytes(),
        "Credits.txt": credits,
    }


def check_document(name, data, docs):
    actual = data.decode().splitlines() if name == "Credits.txt" else data
    require(actual == docs[name], name)


def check_windows(archive, config, variants, docs, poise):
    prefix = "poise" if poise else "future"
    files = {f"{prefix}_{r}.{'ani' if r in ('working', 'busy') else 'cur'}": r for r in ROLE_ORDER}
    names = set(files) | set(docs) | {"install.cmd", "uninstall.cmd"}
    with ZipFile(archive) as z:
        expected = {v["name"] + "/" + n for v in variants for n in names}
        require(sorted(z.namelist()) == sorted(expected), f"{archive}: unexpected Windows files")
        for path in z.namelist():
            folder, name = path.split("/")
            data = z.read(path)
            if name in docs:
                check_document(name, data, docs)
            elif name.endswith(".cmd"):
                text = data.decode("ascii")
                require(f"$scheme = '{folder}'" in text and all(f"'{f}'" in text for f in files), path)
                if poise:
                    require("future" not in text.lower() and "'Poise', $scheme" in text, path)
            else:
                source = config["windows"]["roles"][files[name]]
                sizes = windows.cursor_sizes(config, source)
                hotspots = windows.cursor_hotspots(config, source, sizes)
                frames = [data]
                if name.endswith(".ani"):
                    (kind, body), = read_chunks(data)
                    require(kind == b"RIFF" and body[:4] == b"ACON", path)
                    chunks = dict(read_chunks(body[4:]))
                    frames = [b for tag, b in read_chunks(chunks[b"LIST"][4:]) if tag == b"icon"]
                    count = len(frames)
                    require(chunks[b"LIST"][:4] == b"fram", path)
                    header = struct.unpack("<9I", chunks[b"anih"])
                    rates = struct.unpack(f"<{count}I", chunks[b"rate"])
                    require(header == (36, count, count, 0, 0, 0, 0, rates[0], 1), path)
                    require(min(rates) > 0 and sum(rates) == round(sum(config["cursors"][source]["delays"]) * .06), path)
                require(len(frames) == len(config["cursors"][source]["frames"]), path)
                for frame in frames:
                    images = read_cur(frame)
                    require(len(images) == len(sizes), path)
                    for n, point in zip(sizes, hotspots, strict=True):
                        actual, image = images[n, n]
                        require(actual == point and image.getbbox(), f"{path} at {n} px")


def check_macos(archive, config, variants, docs, poise):
    mac = config["macos"]
    with ZipFile(archive) as z:
        expected = {v["name"] + ".cape" for v in variants} | set(docs)
        require(sorted(z.namelist()) == sorted(expected), f"{archive}: unexpected Mousecape files")
        for name in docs:
            check_document(name, z.read(name), docs)
        for variant in variants:
            name = variant["name"]
            cape = plistlib.loads(z.read(name + ".cape"))
            identifier = name.lower().replace(" ", "_") if poise else "com.github.ctravkin.future-cursors." + variant["id"]
            require(cape["Identifier"] == identifier and cape["CapeName"] == name, name)
            require(cape["Author"] == ("Constantine Travkin" if poise else "yeyushengfan258"), name)
            require(cape["Version"] == cape["MinimumVersion"] == 2 and cape["HiDPI"] and not cape["Cloud"], name)
            require(cape["CapeVersion"] == float(config["release"]["version"].rsplit(".", 1)[0]), name)
            require(cape["Cursors"].keys() == mac["roles"].keys(), name)
            for key, role in mac["roles"].items():
                item = cape["Cursors"][key]
                cursor = config["cursors"][role]
                count = len(cursor["frames"])
                require(item["FrameCount"] == count and item["PointsWide"] == item["PointsHigh"] == 32, key)
                require(item["FrameDuration"] == (cursor["delays"][0] / 1000 if count > 1 else 1), key)
                point = cursor.get("hotspot_32", cursor["hotspots"][0])
                require([item["HotSpotX"], item["HotSpotY"]] == point, key)
                require(all(0 <= axis < 32 for axis in point), key)
                for n, data in zip(mac["pixel_sizes"], item["Representations"], strict=True):
                    with Image.open(BytesIO(data)) as strip:
                        require(strip.size == (n, n * count), key)
                        for i in range(count):
                            require(strip.crop((0, n * i, n, n * (i + 1))).getbbox(), f"{name}/{key}/{i}")


def check_xcursor(data, config, cursor, path, poise, credits):
    magic, header, version, count = struct.unpack_from("<4s3I", data)
    require((magic, header, version) == (b"Xcur", 16, 65536), path)
    sizes = list(zip(config["nominal_sizes"], config["pixel_sizes"], strict=True))
    require(count == len(sizes) * len(cursor["frames"]) + 3, path)
    offset = 16 + count * 12
    preview_frame = None
    for i in range(count):
        kind, subtype, pos = struct.unpack_from("<3I", data, 16 + i * 12)
        require(pos == offset, path)
        index, frame = divmod(i, len(cursor["frames"]))
        if index < len(sizes):
            nominal, size = sizes[index]
            require((kind, subtype) == (0xfffd0002, nominal), path)
            fields = struct.unpack_from("<9I", data, pos)
            require(fields[:6] == (36, kind, nominal, 1, size, size), path)
            x, y, delay = fields[6:]
            require(max(x, y) < size and delay == (cursor["delays"][frame] or 50), path)
            anchor = tuple(cursor["hotspots"][index])
            step = cursor.get("tip_step") or {
                "n": (0, 1), "s": (0, -1), "w": (1, 0), "e": (-1, 0),
            }.get(cursor.get("direction"))
            if "raster_hotspots" in cursor:
                step = (0, 1)
            if step and data[pos + 39 + 4 * (size * anchor[1] + anchor[0])] < 128:
                anchor = (anchor[0] + step[0], anchor[1] + step[1])
            require((x, y) == anchor, f"{path}: contact at {nominal}")
            if step:
                require(data[pos + 39 + 4 * (size * y + x)] >= 128, f"{path}: tip at {nominal}")
            offset += 36 + size * size * 4
            if size == 128 and frame == 0 and path.endswith("/cursors/default"):
                preview_frame = Image.frombytes("RGBa", (size, size), data[pos + 36:offset], "raw", "BGRa")
        else:
            require((kind, subtype) == (0xfffe0001, i - count + 4), path)
            require(struct.unpack_from("<4I", data, pos) == (20, kind, subtype, 1), path)
            length, = struct.unpack_from("<I", data, pos + 16)
            offset += 20 + length
            comment = data[pos + 20:offset].decode()
            expected = ("Constantine Travkin", "General Public License", config["release"]["repository"])
            require(expected[subtype - 1] in comment, path)
            if poise:
                require("future" not in comment.lower(), path)
            elif subtype == 3:
                require(comment == "\n".join(credits), f"{path}: unexpected Future credits")
    require(offset == len(data), path)
    return preview_frame


def check_linux(archive, config, variants, docs, poise):
    folders = {v["name"].replace(" ", "-"): v for v in variants}
    expected = {}
    arrows, thumbnails = {}, {}
    for folder in folders:
        expected[f"{folder}/cursors/thumbnail.png"] = None
        for name in (*docs, "index.theme"):
            expected[f"{folder}/{name}"] = None
        for alias, target in config["aliases"].items():
            for section in ("cursors", "cursors_scalable"):
                expected[f"{folder}/{section}/{alias}"] = target
        for role, cursor in config["cursors"].items():
            expected[f"{folder}/cursors/{role}"] = None
            for name in ("metadata.json", *cursor["frames"]):
                if cursor.get("direction") and name.endswith(".svg"):
                    name = role + ".svg"
                expected[f"{folder}/cursors_scalable/{role}/{name}"] = None
    with tarfile.open(archive, mode="r|gz", bufsize=256 * 1024) as tar:
        for member in tar:
            path = member.name
            target = expected.pop(path)
            if target:
                require(member.issym() and member.linkname == target, path)
                continue
            require(member.isfile(), path)
            data = tar.extractfile(member).read()
            folder, section, *tail = path.split("/")
            variant = folders[folder]
            if section in docs:
                check_document(section, data, docs)
            elif section == "index.theme":
                version = config["release"]["version"]
                description = (f"Poise Cursor {version} by Constantine Travkin" if poise else
                               f"Future Cursors {version} by yeyushengfan258, fork by Constantine Travkin")
                require(data.decode().splitlines() == [
                    "[Icon Theme]", f"Name={variant['name']}", f"Comment={description}", "Example=left_ptr", "Hidden=false",
                ], path)
            elif section == "cursors" and tail[0] == "thumbnail.png":
                with Image.open(BytesIO(data)) as image:
                    require((image.format, image.mode, image.size) == ("PNG", "RGBA", (96, 96)), path)
                    require(image.getchannel("A").getextrema() == (0, 255), path)
                    left, top, right, bottom = image.getchannel("A").point(lambda a: 255 if a >= 128 else 0).getbbox()
                    require(abs(left + right - 96) <= 1 and abs(top + bottom - 96) <= 1, path)
                    thumbnails[folder] = image.convert("RGBa")
            elif section == "cursors":
                release = config["release"]
                title = f"{variant['name']} {release['version']} (build {release['build']})"
                credits = [title, *docs["Credits.txt"][1:]]
                frame = check_xcursor(data, config, config["cursors"][tail[0]], path, poise, credits)
                if tail[0] == "default":
                    arrows[folder] = frame
            elif tail[1] == "metadata.json":
                cursor = config["cursors"][tail[0]]
                point = cursor.get("hotspot_32", cursor["hotspots"][0])
                for row, filename, delay in zip(json.loads(data), cursor["frames"], cursor["delays"], strict=True):
                    require(row["filename"] == (tail[0] + ".svg" if cursor.get("direction") else filename), path)
                    require(row["nominal_size"] == 24 and row.get("delay", 0) == delay, path)
                    require([row["hotspot_x"], row["hotspot_y"]] == point, path)
            else:
                root = ET.fromstring(data)
                require(root.tag == "{http://www.w3.org/2000/svg}svg", path)
                item = root.find("./{*}metadata/{*}RDF/{*}Description")
                author = "Constantine Travkin" if poise else "yeyushengfan258"
                require(item is not None and item.findtext("{*}creator") == author, path)
                require(item.findtext("{*}identifier") == "/".join([variant["id"], *tail]), path)
                release = config["release"]
                label = f"{release['version']} (build {release['build']})"
                require(item.findtext("{*}versionInfo") == label, path)
                if poise:
                    require(b"future" not in data.lower(), path)
                    require(item.findtext("{*}source") == release["repository"], path)
                else:
                    require(item.findtext("{*}source") == "https://github.com/yeyushengfan258/Future-cursors", path)
                    require(item.findtext("{*}contributor") == "Constantine Travkin", path)
                    require(item.findtext("{*}relation") == release["repository"] + "/releases", path)
                require(item.findtext("{*}format") == "image/svg+xml", path)
                rights = item.findtext("{*}rights")
                require(author in rights and "Constantine Travkin" in rights, path)
                require(item.findtext("{*}title") == f"{variant['name']} / {Path(tail[1]).stem}", path)
                license_url = item.find("{*}license").get("{http://www.w3.org/1999/02/22-rdf-syntax-ns#}resource")
                require(license_url == "https://www.gnu.org/licenses/gpl-3.0.html", path)
    require(not expected, f"{archive}: missing {list(expected)[:3]}")
    for folder in folders:
        preview, arrow = thumbnails[folder], arrows[folder]
        require(arrow is not None, f"{folder}: missing 128 px pointer")
        require(preview.crop(preview.getbbox()) == arrow.crop(arrow.getbbox()),
                f"{folder}: Cinnamon thumbnail differs from default")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    theme = build.load_theme()
    parser.add_argument("--edition", choices=tuple(theme["editions"]), action="append")
    args = parser.parse_args()
    for edition in args.edition or theme["editions"]:
        name = theme["editions"][edition]["name"]
        archives = build.archive_names(theme["release"]["version"], name)
        folder = args.root / name
        require({p.name for p in folder.iterdir()} == set(archives.values()), f"{folder}: unexpected archive set")
        for platform, check in (("Windows", check_windows), ("Linux", check_linux), ("macOS", check_macos)):
            path = folder / archives[platform]
            config = build.edition_theme(theme, edition, platform=platform)
            check(path, config, build.edition_variants(theme, edition), documents(theme, edition), edition == "poise")
            print(f"{path.name} verified", flush=True)


if __name__ == "__main__":
    main()
