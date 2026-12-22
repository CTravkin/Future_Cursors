"""Prepare adjustable Poise outlines as ordinary SVG geometry."""

import math
import re
import xml.etree.ElementTree as ET


SVG = "{http://www.w3.org/2000/svg}"
OUTLINE = "data-poise-outline"
FACE_WIDTH = "data-poise-face-width"
CELL_CENTER = 15.5
AUTHORING_ATTRIBUTES = re.compile(r'''\s+data-poise-(?:outline|face-width)=(?:"[^"]*"|'[^']*')''')


def _style_properties(element):
    return dict(item.split(":", 1) for item in element.get("style", "").split(";") if ":" in item)


def _svg_number(value):
    return format(value, ".12g")


def arrow_path(inset):
    """Parallel edges and concentric fillets in the upright pointer's local frame."""
    sine, cosine = math.sin(math.pi / 8), math.cos(math.pi / 8)
    radius = 2.0625
    span = 19 - 2 * radius
    x, y = span * sine, span * cosine
    notch = 1.625
    # The common internal tangent between a wing and the notch stays
    # fixed in direction because the sum of their radii is constant.
    offset = radius + notch - 2.875
    angle = math.asin((radius + notch) / math.hypot(x, offset)) - math.atan2(offset, x)
    r, q = radius - inset, notch + inset
    a, b = r * cosine, r * sine
    wing_x, wing_y = x - r * math.sin(angle), y + r * math.cos(angle)
    neck_x, neck_y = q * math.sin(angle), y + offset - q * math.cos(angle)
    return (
        f"M {-a:.11f} {-b:.11f} L {-x-a:.11f} {y-b:.11f} "
        f"A {r} {r} 0 0 0 {-wing_x:.11f} {wing_y:.11f} "
        f"L {-neck_x:.11f} {neck_y:.11f} A {q} {q} 0 0 1 {neck_x:.11f} {neck_y:.11f} "
        f"L {wing_x:.11f} {wing_y:.11f} A {r} {r} 0 0 0 {x+a:.11f} {y-b:.11f} "
        f"L {a:.11f} {-b:.11f} A {r} {r} 0 0 0 {-a:.11f} {-b:.11f} Z"
    )


def resize_path(inset, *, upright=False):
    """Inset a T2 head or its 45° upright variant, keeping the same wing and notch arcs."""
    corner, notch = 1.7, 4.75
    r, q = corner - inset, notch + inset
    # The wing and notch circles touch at 30° from the axis for every inset.
    cosine = math.sqrt(3) / 2
    x = (corner + notch) / 2
    sine, flank = (math.sin(math.pi / 8), math.cos(math.pi / 8)) if upright else (.5, cosine)
    y = corner + x * flank / sine
    center = y + 2 * x * cosine

    def arc(radius, sweep, a, b):
        value = _svg_number(radius)
        return f"A {value} {value} 0 0 {sweep} {_svg_number(a)} {_svg_number(b)}"

    dx, dy = r * flank, r * sine
    return " ".join((
        f"M {_svg_number(-dx)} {_svg_number(corner - dy)}",
        arc(r, 1, dx, corner - dy),
        f"L {_svg_number(x + dx)} {_svg_number(y - dy)}",
        arc(r, 1, x, y + r), arc(r, 1, q / 2, center - q * cosine),
        arc(q, 0, 0, center - q), arc(q, 0, -q / 2, center - q * cosine),
        arc(r, 1, -x, y + r), arc(r, 1, -x - dx, y - dy), "Z",
    ))


def crosshair_accent_path(inset):
    """Keep the part of the J disc inside the face, above the inset notch arc."""
    corner, notch, radius = 1.7, 4.75, 2.5
    cosine = math.sqrt(3) / 2
    center = corner + 2 * (corner + notch) * cosine
    # The disc passes through both outer joins at x = ±notch/2.
    distance = notch * cosine + math.sqrt(radius**2 - (notch / 2)**2)
    q = notch + inset
    # Common chord of the disc and the inset notch circle.
    offset = (distance**2 + radius**2 - q**2) / (2 * distance)
    x = _svg_number(math.sqrt(radius**2 - offset**2))
    y = _svg_number(center - distance + offset)
    r = _svg_number(q)
    return (f"M -{x} {y} A {radius} {radius} 0 {int(offset > 0)} 1 {x} {y} "
            f"A {r} {r} 0 0 0 -{x} {y} Z")


def camera_path(inset):
    """Offset the 30 degree shoulder and keep its concave join sharp."""
    r = 2.5 - inset
    run = math.tan(math.radians(15))
    join = 21.5 - 3 * math.sqrt(3) + inset * run
    cap = 21.5 + 2.5 * run
    arc = f"A{r:g} {r:g} 0 0 1"
    return (
        f"M{4 + inset:g} 12.5 {arc} 6.5 {10 + inset:g} "
        f"L{join:.7f} {10 + inset:g} L{cap - r / 2:.7f} {9.5 - r * math.sqrt(3) / 2:.7f} "
        f"{arc} {cap:.7f} {7 + inset:g} L25.5 {7 + inset:g} {arc} {28 - inset:g} 9.5 "
        f"L{28 - inset:g} 19.5 {arc} 25.5 {22 - inset:g} L6.5 {22 - inset:g} "
        f"{arc} {4 + inset:g} 19.5 Z"
    )


def cell_path(inset):
    """Rotate one arm and its inside corner about the center of pixel (15, 15)."""
    center, half = CELL_CENTER, 2.5
    cap, corner, join = 4, 1.25, 0.3125
    # A parallel offset preserves both arc centers and their common tangent.
    dx = half - corner
    dy = math.sqrt((cap - corner) ** 2 - dx ** 2)
    scale = (cap - inset) / (cap - corner)
    x, y = dx * scale, half + dy * scale
    side, elbow = half - inset, half + join

    def point(turn, u, v):
        for _ in range(turn):
            u, v = -v, u
        return f"{_svg_number(center + u)} {_svg_number(center + v)}"

    def arc(radius, sweep, end):
        r = _svg_number(radius)
        return f"A {r} {r} 0 0 {sweep} {end}"

    segments = [f"M {point(0, -x, -y)}"]
    for turn in range(4):
        segments.extend((
            arc(cap - inset, 1, point(turn, x, -y)),
            arc(corner - inset, 1, point(turn, side, -half - dy)),
            f"L {point(turn, side, -elbow)}",
            arc(join + inset, 0, point(turn, elbow, -side)),
            f"L {point(turn, half + dy, -side)}",
            arc(corner - inset, 1, point(turn, y, -x)),
        ))
    return " ".join(segments) + " Z"


def cell_accent_y(inset):
    # The circle touches the vertical axis and the inboard end of the
    # right arm's top edge. Only its height changes with the outline.
    return 13 + inset + math.sqrt(5.5 ** 2 - (21 - 18.3125) ** 2)


class PoiseOutline:
    def __init__(self, width):
        if isinstance(width, bool) or not isinstance(width, (int, float)) or not 0.5 <= width <= 1:
            raise ValueError("Poise outline width must be between 0.5 and 1 px")
        self.width = width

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

    def _hand_face(self, face):
        # The hand paths describe the approved 0.875 px face. The reference
        # stroke insets it for 1 px, using black for a luminance mask.
        delta = self.width - 0.875
        if delta == 0:
            for name in ("stroke", "stroke-width", "stroke-linejoin"):
                del face.attrib[name]
        else:
            if delta < 0:
                face.set("stroke", face.get("fill"))
            face.set("stroke-width", _svg_number(2 * abs(delta)))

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
        tip, shoulder, end = 0.85, 1.7, 25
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

    def _expand_tool(self, group, mode):
        # The outer stroke already contributes half its width inside the
        # silhouette. Clip the adjustable stroke to the same centerline.
        edge = group.find("./*[@id='edge']")
        edge.set("stroke-width", _svg_number(2 * self.width - 0.875))
        accent = group.find("./*[@id='accent']")
        if mode == "pipette":
            # Keep the circle on the inner glass wall at x = 13.75.
            accent.set("cy", _svg_number(float(accent.get("cy")) + 1 - self.width))
            # Move the round cap centers apart to preserve the full 8.2 px span.
            scale = group.find("./*[@id='scale']")
            _, left, _, _, right = scale.get("d").split()
            delta = (1 - self.width) / 2
            scale.set("d", f"M {_svg_number(float(left) - delta)} 0 H {_svg_number(float(right) + delta)}")
            scale.set("stroke-width", _svg_number(self.width))
            return

        # Tangency at (22, 10) fixes the longitudinal coordinate. The
        # circle also passes through the inner shoulder at (12.75, -half).
        half = 5.625 - self.width
        offset = float(accent.get("cx")) - 12.75
        radius = (offset * offset + half * half) / (2 * half)
        accent.set("cy", _svg_number(-radius))
        accent.set("r", _svg_number(radius))

    def apply(self, svg):
        if OUTLINE not in svg:
            return svg
        if self.width == 1:
            return AUTHORING_ATTRIBUTES.sub("", svg)

        tree = ET.fromstring(svg)
        for parent in list(tree.iter()):
            for element in list(parent):
                mode = element.attrib.pop(OUTLINE, None)
                if mode == "arrow":
                    element.set("d", arrow_path(self.width))
                elif mode in ("resize", "upright"):
                    element.set("d", resize_path(self.width, upright=mode == "upright"))
                elif mode == "crosshair-accent":
                    element.set("d", crosshair_accent_path(self.width))
                elif mode == "camera":
                    element.set("d", camera_path(self.width))
                    tree.find(".//*[@id='lens']").set("r", _svg_number(8 - self.width))
                elif mode == "scroll":
                    # Inset both strokes and the hub from the fixed outer silhouette.
                    element.find(f"{SVG}path").set("stroke-width", _svg_number(4 - 2 * self.width))
                    element.find(f"{SVG}circle").set("r", _svg_number(4.875 - self.width))
                elif mode == "cell":
                    element.set("d", cell_path(self.width))
                    tree.find(".//*[@id='accent']").set("cy", _svg_number(cell_accent_y(self.width)))
                elif mode == "face":
                    self._expand_fill(element)
                elif mode == "hand":
                    self._hand_face(element)
                elif mode == "magnifier":
                    self._expand_magnifier(element)
                elif mode == "pencil":
                    self._expand_pencil(parent, element)
                elif mode in ("nib", "pipette"):
                    self._expand_tool(element, mode)
                elif mode == "text-edge":
                    # Each stroke supplies one side of the scaled mark's border.
                    factor = float(element.get("stroke-width"))
                    element.set("stroke-width", _svg_number(factor * self.width))
                elif mode is not None:
                    raise ValueError(f"Unknown Poise outline marker: {mode}")
        return ET.tostring(tree, encoding="unicode")
