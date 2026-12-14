"""Prepare adjustable Poise outlines as ordinary SVG geometry."""

import math
import os
import re
import subprocess
import xml.etree.ElementTree as ET


SVG = "{http://www.w3.org/2000/svg}"
OUTLINE = "data-poise-outline"
FACE_WIDTH = "data-poise-face-width"
AUTHORING_ATTRIBUTES = re.compile(r'''\s+data-poise-(?:outline|face-width)=(?:"[^"]*"|'[^']*')''')
GEOMETRY_ATTRIBUTES = {"d", "x", "y", "width", "height", "rx", "ry"}


def _style_properties(element):
    return dict(item.split(":", 1) for item in element.get("style", "").split(";") if ":" in item)


def _geometry(element):
    return tuple(sorted((key, value) for key, value in element.attrib.items() if key in GEOMETRY_ATTRIBUTES))


def _svg_number(value):
    return format(value, ".12g")


def _inset_paths(inkscape, work_dir, geometries, width):
    """Use Inkscape's existing path operations once for each shared shape."""
    work_dir.mkdir()
    actions = []
    results = {}
    for index, (tag, geometry, stroke_style) in enumerate(geometries):
        source, result = f"shape-{index}.svg", f"inner-{index}.svg"
        document = ET.Element(SVG + "svg", {"width": "128", "height": "128", "viewBox": "0 0 128 128"})
        ET.SubElement(document, tag, dict(geometry), id="face", fill="#fff", stroke="none")
        ET.SubElement(document, tag, dict(geometry) | stroke_style | {"stroke-width": _svg_number(2 * width - 1)},
                      id="edge", fill="none", stroke="#000")
        ET.ElementTree(document).write(work_dir / source, encoding="utf-8")
        actions.append(";".join((
            f"file-open:{source}", "select-by-id:edge", "object-stroke-to-path", "select-clear",
            "select-by-id:face,edge", "path-difference", "export-type:svg",
            f"export-filename:{result}", "export-do", "file-close",
        )))
        results[tag, geometry] = result

    process = subprocess.run(
        [inkscape, "--shell"], input="\n".join(actions) + "\n", cwd=work_dir,
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60,
        env=os.environ | {name: str(work_dir) for name in ("INKSCAPE_PROFILE_DIR", "XDG_CONFIG_HOME", "XDG_DATA_HOME")},
    )
    if process.returncode:
        raise ValueError(f"Inkscape could not calculate the Poise inner paths: {process.stderr.strip()}")
    for key, result in results.items():
        if not (work_dir / result).is_file():
            raise ValueError(f"Inkscape did not export the Poise inner path: {result}")
        path = ET.parse(work_dir / result).find(".//*[@id='face']")
        if path is None or path.tag != SVG + "path" or not path.get("d"):
            raise ValueError(f"Expected a closed Poise inner path in {result}")
        results[key] = path.attrib["d"]
    return results


class PoiseOutline:
    def __init__(self, width, inkscape, work_dir, reference):
        if isinstance(width, bool) or not isinstance(width, (int, float)) or not 0.5 <= width <= 1:
            raise ValueError("Poise outline width must be between 0.5 and 1 px")
        self.width = width
        self.inset_paths = {}
        if 0.5 < width < 1:
            geometries = []
            for element in ET.parse(reference).iter():
                if element.get(OUTLINE) == "stroke":
                    style = _style_properties(element)
                    stroke_style = {key: style[key] for key in ("fill-rule", "stroke-linejoin", "stroke-miterlimit")
                                    if key in style}
                    geometries.append((element.tag, _geometry(element), stroke_style))
            if not geometries:
                raise ValueError(f"Poise outline reference has no marked geometries: {reference}")
            self.inset_paths = _inset_paths(inkscape, work_dir, geometries, width)

    def _expanded_face(self, element):
        geometry = _geometry(element)
        style = _style_properties(element)
        if style.get("stroke-width") not in {"1", "1px"}:
            raise ValueError(f"Expected a 1 px Poise reference outline: {element.get('id')}")
        attrib = {"fill": style["fill"]}
        if "transform" in element.attrib:
            attrib["transform"] = element.attrib["transform"]
        if self.width > 0.5:
            try:
                attrib["d"] = self.inset_paths[element.tag, geometry]
            except KeyError as error:
                raise ValueError(f"Unrecognized Poise outline geometry: {element.get('id')}") from error
            return ET.Element(SVG + "path", attrib)

        return ET.Element(element.tag, attrib | dict(geometry))

    def _expansion_stroke(self, element):
        style = _style_properties(element)
        fill = style.get("fill", element.get("fill"))
        stroke = style.get("stroke", element.get("stroke", "none"))
        if not fill or fill == "none" or stroke != "none":
            raise ValueError(f"Expected a filled Poise face without stroke: {element.get('id', element.tag)}")
        reference_width = float(element.attrib.pop(FACE_WIDTH, 1))
        if not 0 < reference_width < float("inf"):
            raise ValueError(f"Invalid reference width for Poise face: {element.get('id', element.tag)}")
        return {
            "stroke": fill,
            "stroke-width": _svg_number(2 * (1 - self.width) * reference_width),
            "stroke-linejoin": "round",
            "stroke-opacity": style.get("fill-opacity", element.get("fill-opacity", "1")),
        }

    def _expand_fill(self, element):
        # A centered stroke in the fill color expands the inner edge. The original
        # outer layer still determines the silhouette, including its corner radii.
        style = _style_properties(element) | self._expansion_stroke(element)
        element.set("style", ";".join(f"{key}:{value}" for key, value in style.items()))

    def _expanded_perimeter(self, element):
        # The authored first closed subpath surrounds the face. The remaining
        # subpaths cut holes through it and retain their original widths.
        perimeter = re.match(r"^[^Zz]*[Zz]", element.get("d", ""))
        if element.tag != SVG + "path" or perimeter is None:
            raise ValueError(f"Expected a closed Poise face path: {element.get('id', element.tag)}")
        attrs = self._expansion_stroke(element) | {"d": perimeter[0], "fill": "none"}
        if "transform" in element.attrib:
            attrs["transform"] = element.attrib["transform"]
        return ET.Element(SVG + "path", attrs)

    def _expand_magnifier(self, face):
        # Keep the outer silhouette, end center and insertion depth fixed.
        delta = 1 - self.width
        lens = face.find(f"{SVG}circle[@id='lens']")
        handle = face.find(f"{SVG}rect[@id='handle']")
        accent = face.find(f"{SVG}circle[@id='accent']")
        end = float(handle.get("width")) - float(handle.get("rx"))
        radius = float(handle.get("rx")) + delta
        handle.set("rx", _svg_number(radius))
        handle.set("y", _svg_number(-radius))
        handle.set("height", _svg_number(2 * radius))
        for element, key in ((lens, "r"), (handle, "width")):
            element.set(key, _svg_number(float(element.get(key)) + delta))
        # Move radially from the round end, preserving the accent's angle.
        dx = float(accent.get("cx")) - end
        dy = float(accent.get("cy"))
        scale = 1 + delta / math.hypot(dx, dy)
        accent.set("cx", _svg_number(end + dx * scale))
        accent.set("cy", _svg_number(dy * scale))

    def _expand_pencil(self, group, face):
        # Parallel offsets of the two straight flanks and concentric arcs.
        # The lead cut stays 2.8 px from the apex even for a thinner border.
        sine, cosine = math.sin(math.pi / 8), math.cos(math.pi / 8)
        tip, shoulder, end = 0.85, 1.7, 25.96
        join = tip + ((2.5 - shoulder) * cosine + shoulder - tip) / sine
        height = ((2.8 - tip) * sine + tip - self.width) / cosine
        r, half = shoulder - self.width, 2.5 - self.width
        x, y = join - r * sine, 2.5 - shoulder + r * cosine
        face.set("d", (
            f"M 2.8 {-height:.11f} L {x:.11f} {-y:.11f} A {r} {r} 0 0 1 {join:.11f} {-half} "
            f"L {end} {-half} A {half} {half} 0 0 1 {end} {half} "
            f"L {join:.11f} {half} A {r} {r} 0 0 1 {x:.11f} {y:.11f} L 2.8 {height:.11f} Z"
        ))
        # Preserve the 3.4 px insertion and 0.9 px transverse offset at -75°.
        accent = group.find("./*[@id='accent']")
        angle = math.radians(-75)
        distance = half + float(accent.get("r")) - 3.4
        accent.set("cx", _svg_number(end + distance * math.cos(angle) - 0.9 * math.sin(angle)))
        accent.set("cy", _svg_number(distance * math.sin(angle) + 0.9 * math.cos(angle)))

    def apply(self, svg):
        if OUTLINE not in svg:
            return svg
        if self.width == 1:
            return AUTHORING_ATTRIBUTES.sub("", svg)

        tree = ET.fromstring(svg)
        for parent in list(tree.iter()):
            for element in list(parent):
                mode = element.attrib.pop(OUTLINE, None)
                if mode == "stroke":
                    # Preserve the original silhouette and paint an expanded face inside it.
                    parent.insert(list(parent).index(element) + 1, self._expanded_face(element))
                elif mode == "face":
                    self._expand_fill(element)
                elif mode == "face-outer":
                    parent.insert(list(parent).index(element) + 1, self._expanded_perimeter(element))
                elif mode == "edge":
                    element.set("stroke-width", _svg_number(2 * (1 - self.width)))
                elif mode == "magnifier":
                    self._expand_magnifier(element)
                elif mode == "pencil":
                    self._expand_pencil(parent, element)
                elif mode == "text-edge":
                    # Each stroke supplies one side of the scaled mark's border.
                    factor = float(element.get("stroke-width"))
                    element.set("stroke-width", _svg_number(factor * self.width))
                elif mode is not None:
                    raise ValueError(f"Unknown Poise outline marker: {mode}")
        return ET.tostring(tree, encoding="unicode")
