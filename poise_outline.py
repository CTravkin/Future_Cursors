"""Prepare adjustable Poise outlines as ordinary SVG geometry."""

import os
import re
import subprocess
import xml.etree.ElementTree as ET


SVG = "{http://www.w3.org/2000/svg}"
OUTLINE = "data-poise-outline"
CROSS = "data-poise-cross"
FACE_WIDTH = "data-poise-face-width"
STEM = "data-poise-stem"
MARKERS = re.compile(r'''\s+data-poise-(?:outline|cross|face-width|stem)=(?:"[^"]*"|'[^']*')''')
PATH_NUMBER = re.compile(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?")
SHAPE_ATTRS = {"d", "x", "y", "width", "height", "rx", "ry"}


def _style(element):
    return dict(item.split(":", 1) for item in element.get("style", "").split(";") if ":" in item)


def _shape(element):
    return tuple(sorted((key, value) for key, value in element.attrib.items() if key in SHAPE_ATTRS))


def _number(value):
    return format(value, ".12g")


def _inside_paths(renderer, working, shapes, width):
    """Use Inkscape's existing path operations once for each shared shape."""
    working.mkdir()
    actions = []
    results = {}
    for index, (tag, shape, painting) in enumerate(shapes):
        source, result = f"shape-{index}.svg", f"inner-{index}.svg"
        document = ET.Element(SVG + "svg", {"width": "128", "height": "128", "viewBox": "0 0 128 128"})
        ET.SubElement(document, tag, dict(shape), id="face", fill="#fff", stroke="none")
        ET.SubElement(document, tag, dict(shape) | painting | {"stroke-width": _number(2 * width - 1)},
                      id="edge", fill="none", stroke="#000")
        ET.ElementTree(document).write(working / source, encoding="utf-8")
        actions.append(";".join((
            f"file-open:{source}", "select-by-id:edge", "object-stroke-to-path", "select-clear",
            "select-by-id:face,edge", "path-difference", "export-type:svg",
            f"export-filename:{result}", "export-do", "file-close",
        )))
        results[tag, shape] = result

    process = subprocess.run(
        [renderer, "--shell"], input="\n".join(actions) + "\n", cwd=working,
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60,
        env=os.environ | {name: str(working) for name in ("INKSCAPE_PROFILE_DIR", "XDG_CONFIG_HOME", "XDG_DATA_HOME")},
    )
    if process.returncode:
        raise ValueError(f"Inkscape could not calculate the Poise inner paths: {process.stderr.strip()}")
    for key, result in results.items():
        if not (working / result).is_file():
            raise ValueError(f"Inkscape did not export the Poise inner path: {result}")
        path = ET.parse(working / result).find(".//*[@id='face']")
        if path is None or path.tag != SVG + "path" or not path.get("d"):
            raise ValueError(f"Expected a closed Poise inner path in {result}")
        results[key] = path.attrib["d"]
    return results


class PoiseOutline:
    def __init__(self, width, renderer, working, reference):
        if isinstance(width, bool) or not isinstance(width, (int, float)) or not 0.5 <= width <= 1:
            raise ValueError("Poise outline width must be between 0.5 and 1 px")
        self.width = width
        self.inset = {}
        if 0.5 < width < 1:
            shapes = []
            for element in ET.parse(reference).iter():
                if element.get(OUTLINE) == "stroke":
                    props = _style(element)
                    paint = {key: props[key] for key in ("fill-rule", "stroke-linejoin", "stroke-miterlimit") if key in props}
                    shapes.append((element.tag, _shape(element), paint))
            if not shapes:
                raise ValueError(f"Poise outline reference has no marked shapes: {reference}")
            self.inset = _inside_paths(renderer, working, shapes, width)

    def _face(self, element):
        shape = _shape(element)
        props = _style(element)
        if props.get("stroke-width") not in {"1", "1px"}:
            raise ValueError(f"Expected a 1 px Poise reference outline: {element.get('id')}")
        attrib = {"fill": props["fill"]}
        if "transform" in element.attrib:
            attrib["transform"] = element.attrib["transform"]
        if self.width > 0.5:
            try:
                attrib["d"] = self.inset[element.tag, shape]
            except KeyError as error:
                raise ValueError(f"Unrecognized Poise outline geometry: {element.get('id')}") from error
            return ET.Element(SVG + "path", attrib)

        return ET.Element(element.tag, attrib | dict(shape))

    def _fill_stroke(self, element):
        props = _style(element)
        fill = props.get("fill", element.get("fill"))
        stroke = props.get("stroke", element.get("stroke", "none"))
        if not fill or fill == "none" or stroke != "none":
            raise ValueError(f"Expected a filled Poise face without stroke: {element.get('id', element.tag)}")
        reference_width = float(element.attrib.pop(FACE_WIDTH, 1))
        if not 0 < reference_width < float("inf"):
            raise ValueError(f"Invalid reference width for Poise face: {element.get('id', element.tag)}")
        return {
            "stroke": fill,
            "stroke-width": _number(2 * (1 - self.width) * reference_width),
            "stroke-linejoin": "round",
            "stroke-opacity": props.get("fill-opacity", element.get("fill-opacity", "1")),
        }

    def _expand_fill(self, element):
        # A centered stroke in the fill color expands the inner edge. The original
        # outer layer still determines the silhouette, including its corner radii.
        props = _style(element) | self._fill_stroke(element)
        element.set("style", ";".join(f"{key}:{value}" for key, value in props.items()))

    def _outer_edge(self, element):
        # The authored first closed subpath surrounds the face. The remaining
        # subpaths cut holes through it and retain their original widths.
        perimeter = re.match(r"^[^Zz]*[Zz]", element.get("d", ""))
        if element.tag != SVG + "path" or perimeter is None:
            raise ValueError(f"Expected a closed Poise face path: {element.get('id', element.tag)}")
        attrs = self._fill_stroke(element) | {"d": perimeter[0], "fill": "none"}
        if "transform" in element.attrib:
            attrs["transform"] = element.attrib["transform"]
        return ET.Element(SVG + "path", attrs)

    def _cross(self, element):
        cx, cy, span = map(float, element.attrib.pop(CROSS).split())
        left, right = cx - span / 2, cx + span / 2
        top, bottom = cy - span / 2, cy + span / 2
        lx, rx = cx - self.width / 2, cx + self.width / 2
        ty, by = cy - self.width / 2, cy + self.width / 2
        points = ((lx, top), (rx, top), (rx, ty), (right, ty), (right, by), (rx, by),
                  (rx, bottom), (lx, bottom), (lx, by), (left, by), (left, ty), (lx, ty))
        element.set("d", "M " + " L ".join(f"{_number(x)} {_number(y)}" for x, y in points) + " Z")

    def _stem(self, element):
        axis, pivot, *bounds = element.attrib.pop(STEM).split()
        if axis not in {"x", "y"}:
            raise ValueError(f"Unknown Poise stem axis: {axis}")
        center = float(pivot)
        if bounds:
            # The I-beam endcaps share a path with the stem. Move only the
            # explicitly marked absolute coordinates of the stem's sides.
            path = element.attrib["d"]
            if not set(bounds) <= set(PATH_NUMBER.findall(path)):
                raise ValueError(f"Poise stem bounds are missing from {element.get('id', element.tag)}")
            positions = {bound: _number(center + (float(bound) - center) * self.width) for bound in bounds}
            element.set("d", PATH_NUMBER.sub(lambda match: positions.get(match[0], match[0]), path))
            return

        # The dark stem has its own paths, so the endcaps stay outside this transform.
        before = f"{_number(center)} 0" if axis == "x" else f"0 {_number(center)}"
        after = f"{_number(-center)} 0" if axis == "x" else f"0 {_number(-center)}"
        scale = f"{_number(self.width)} 1" if axis == "x" else f"1 {_number(self.width)}"
        transform = f"translate({before}) scale({scale}) translate({after})"
        element.set("transform", f"{element.get('transform', '')} {transform}".strip())

    def apply(self, svg):
        if OUTLINE not in svg:
            return svg
        if self.width == 1:
            return MARKERS.sub("", svg)

        tree = ET.fromstring(svg)
        for parent in list(tree.iter()):
            for element in list(parent):
                kind = element.attrib.pop(OUTLINE, None)
                if kind == "stroke":
                    # Preserve the original silhouette and paint an expanded face inside it.
                    parent.insert(list(parent).index(element) + 1, self._face(element))
                elif kind == "face":
                    self._expand_fill(element)
                elif kind == "face-outer":
                    parent.insert(list(parent).index(element) + 1, self._outer_edge(element))
                elif kind == "edge":
                    element.set("stroke-width", _number(2 * (1 - self.width)))
                elif kind == "ring":
                    element.set("r", _number(float(element.attrib["r"]) + 1 - self.width))
                elif kind == "bar":
                    element.set("y", _number(float(element.attrib["y"]) + (1 - self.width) / 2))
                    element.set("height", _number(self.width))
                elif kind == "cross":
                    self._cross(element)
                elif kind == "stem":
                    self._stem(element)
                elif kind is not None:
                    raise ValueError(f"Unknown Poise outline marker: {kind}")
        return ET.tostring(tree, encoding="unicode")
