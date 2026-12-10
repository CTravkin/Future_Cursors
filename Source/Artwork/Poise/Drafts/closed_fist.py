"""Rebuild the Poise fist knuckles with tangent circular arcs in SVG hand coordinates."""
import math
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path


DRAFTS = Path(__file__).resolve().parent
REFERENCES = {
    "dnd-move.svg": "closed-fist-vertical-125.svg",
    "dnd-no-drop.svg": "closed-fist-vertical-125-no-drop.svg",
}
# Dimensions are in the accepted hand's local SVG coordinates, from index to little finger.
CROWN_TOPS = (11.421, 10.365, 10.851, 11.73113)
CROWN_RADIUS = 1.54
FACE_INSET = .70
MIDDLE_X = 37.75
CREASE_BOTTOMS = (13.4925, 13.4225, 13.4825)
TIP_RADIUS = .22
TAPER = math.radians(4.25)
LITTLE_SHOULDER = math.radians(25)


def point(value):
    return f"{value.real:.6f} {value.imag:.6f}"


@dataclass(frozen=True)
class Circle:
    center: complex
    radius: float

    def arc_to(self, end, *, sweep=0):
        radius = f"{self.radius:.7g}"
        return f"A {radius} {radius} 0 0 {sweep} {point(end)}"


def finger_layout():
    """Fit symmetric tapered gaps to the selected crown heights and crease depths."""
    face_radius = CROWN_RADIUS - FACE_INSET
    heights = [top + CROWN_RADIUS for top in CROWN_TOPS]
    centers = [complex(0, heights[0])]
    tips = []
    for left_y, right_y, bottom in zip(heights, heights[1:], CREASE_BOTTOMS):
        tip_y = bottom - TIP_RADIUS

        # A side tangent leaves both circles at the common taper angle.
        def reach(cap_y):
            return (face_radius + TIP_RADIUS + (tip_y - cap_y) * math.sin(TAPER)) / math.cos(TAPER)

        tip_x = centers[-1].real + reach(left_y)
        tips.append(complex(tip_x, tip_y))
        centers.append(complex(tip_x + reach(right_y), right_y))

    shift = MIDDLE_X - centers[1].real
    return [center + shift for center in centers], [Circle(tip + shift, TIP_RADIUS) for tip in tips]


def web_between(right, left):
    """The center of a .17-radius fillet lies on both expanded crown circles."""
    radius = .17
    delta = left.center - right.center
    distance = abs(delta)
    a, b = right.radius + radius, left.radius + radius
    along = (a**2 - b**2 + distance**2) / (2 * distance)
    offset = complex(along, math.sqrt(a**2 - along**2))
    center = right.center + delta / distance * offset

    def contact(cap):
        return cap.center + (center - cap.center) * cap.radius / (cap.radius + radius)

    return contact(right), Circle(center, radius), contact(left)


def flank(start, start_slope, end, end_slope):
    """Cubic with specified dx/dy at both ends and linear progress in y."""
    step = (end.imag - start.imag) / 3
    a = start + step * complex(start_slope, 1)
    b = end - step * complex(end_slope, 1)
    return f"C {point(a)} {point(b)} {point(end)}"


def little_flank(cap, wall_x):
    """Join the circular shoulder to the straight palm side without reversing the turn."""
    normal = complex(math.cos(LITTLE_SHOULDER), -math.sin(LITTLE_SHOULDER))
    shoulder = cap.center + cap.radius * normal
    tangent = normal * 1j
    width = wall_x - shoulder.real
    handle = width / tangent.real
    first = shoulder + handle * tangent
    # Match circle curvature at the shoulder. Both controls on the wall give
    # zero curvature at the vertical join. Emit in reverse, from palm to crown.
    second_y = shoulder.imag + (tangent.imag * width + 1.5 * handle**2 / cap.radius) / tangent.real
    second = complex(wall_x, second_y)
    return [f"L {point(second + handle * 1j)}",
            f"C {point(second)} {point(first)} {point(shoulder)}"]


def knuckles(face, wall_x, index_side, index_slope):
    centers, tips = finger_layout()
    radius = CROWN_RADIUS - FACE_INSET if face else CROWN_RADIUS
    index, middle, ring, little = [Circle(center, radius) for center in centers]
    left_normal = complex(-math.cos(TAPER), -math.sin(TAPER))
    right_normal = complex(math.cos(TAPER), -math.sin(TAPER))
    slope = math.tan(TAPER)
    segments = little_flank(little, wall_x)

    for right, left, tip in zip((little, ring, middle), (ring, middle, index), reversed(tips)):
        if face:
            segments.extend((
                right.arc_to(right.center + radius * left_normal),
                "L " + point(tip.center - tip.radius * left_normal),
                tip.arc_to(tip.center - tip.radius * right_normal, sweep=1),
                "L " + point(left.center + radius * right_normal),
            ))
        else:
            a, web, end = web_between(right, left)
            segments.extend((right.arc_to(a), web.arc_to(end, sweep=1)))

    end = index.center + radius * left_normal
    segments.extend((index.arc_to(end), flank(end, -slope, index_side, index_slope), "Z"))
    return segments


def hand_paths(reference):
    paths = {}
    for name in ("hand-outline", "hand-face"):
        path = reference.find(f".//*[@id='{name}']").attrib["d"]
        face = name == "hand-face"
        segments = re.findall(r"[MLCAZ][^MLCAZ]*", path)
        segments = [" ".join(segment.split()) for segment in segments]
        if not face:
            # The draft closes on a short vertical stub before the sloping index.
            segments = ["M" + segments[1][1:]] + segments[2:]

        def endpoint(segment):
            return complex(*map(float, segment.split()[-2:]))

        # The ascending vertical side begins where the selected wrist curve ends.
        wall, = (i for i, (prev, current) in enumerate(zip(segments, segments[1:]), start=1)
                 if current.startswith("L ") and endpoint(current).real == endpoint(prev).real
                 and endpoint(current).imag < endpoint(prev).imag)
        palm = segments[:wall]
        index_side, thumb = (endpoint(s) for s in palm[:2])
        wall_x = endpoint(palm[-1]).real
        index_direction = thumb - index_side
        crown = knuckles(face, wall_x, index_side, index_direction.real / index_direction.imag)
        # Closing from the index-side join to the thumb preserves the original straight flank.
        palm = ["M" + palm[1][1:]] + palm[2:]
        paths[name] = "\n       ".join(palm + crown)
    return paths


def main():
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    for role, ref in REFERENCES.items():
        geometry = hand_paths(ET.parse(DRAFTS / ref))
        for base in ("Amber", "Black", "Cyan", "Dark"):
            target = DRAFTS.parent / base / role
            svg = ET.parse(target)
            for name, path in geometry.items():
                svg.find(f".//*[@id='{name}']").set("d", path)
            data = ET.tostring(svg.getroot(), encoding="unicode")
            # Literal newlines keep the editable path commands on individual lines.
            target.write_bytes((data.replace("&#10;", "\n") + "\n").encode("utf-8"))


if __name__ == "__main__":
    main()
