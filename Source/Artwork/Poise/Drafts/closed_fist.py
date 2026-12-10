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
# Center x, lowest y and tip radius of each crease, from little finger to index.
CREASES = ((41.39, 13.4825, .19), (39.16, 13.4225, .19), (36.9, 13.4925, .19))


@dataclass(frozen=True)
class Circle:
    center: complex
    radius: float

    def arc_to(self, point, *, sweep=0, large=False):
        radius = f"{self.radius:.7g}"
        return f"A {radius} {radius} 0 {int(large)} {sweep} {point.real:.6f} {point.imag:.6f}"


def index_cap(top, start, end):
    """Fit a circular crown tangent to the existing sloping side of the index."""
    slope = (end.real - start.real) / (end.imag - start.imag)
    norm = math.hypot(1, slope)
    radius = (top.real - start.real - slope * (top.imag - start.imag)) / (norm + slope)
    cap = Circle(top + radius * 1j, radius)
    return cap, cap.center + radius * complex(-1, slope) / norm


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


def crease_tangent(cap, tip, direction):
    """Contact points on the crown and crease tip for their common internal tangent."""
    delta = tip.center - cap.center
    cosine = (cap.radius + tip.radius) / abs(delta)
    normal = delta / abs(delta) * complex(cosine, direction * math.sqrt(1 - cosine**2))
    return cap.center + cap.radius * normal, tip.center - tip.radius * normal


def knuckles(face, plateau, side, thumb):
    inset = .70 if face else 0.0
    # Keep the little finger's flat top. Middle and ring have concentric strokes.
    little_radius = 1.32 - inset
    little = Circle(plateau + little_radius * 1j, little_radius)
    ring = Circle(40.34 + (10.851 + 1.46) * 1j, 1.46 - inset)
    middle = Circle(38 + (10.365 + 1.46) * 1j, 1.46 - inset)
    top = complex(35.68, 12.112 if face else 11.421)
    index, flank = index_cap(top, side, thumb)
    crowns = [little, ring, middle, index]
    segments = []
    for right, left, (x, bottom, radius) in zip(crowns, crowns[1:], CREASES):
        if face:
            tip = Circle(complex(x, bottom - radius), radius)
            a, b = crease_tangent(right, tip, 1)
            last, c = crease_tangent(left, tip, -1)
            segments.extend((right.arc_to(a), f"L {b.real:.6f} {b.imag:.6f}",
                             tip.arc_to(c, sweep=1), f"L {last.real:.6f} {last.imag:.6f}"))
        else:
            a, web, last = web_between(right, left)
            segments.extend((right.arc_to(a), web.arc_to(last, sweep=1)))

    # The face can cross a half-turn before reaching the thumb-side tangent.
    a, b = last - index.center, flank - index.center
    turn = (math.atan2(a.imag, a.real) - math.atan2(b.imag, b.real)) % math.tau
    return segments + [index.arc_to(flank, large=turn > math.pi), "Z"]


def hand_paths(reference):
    paths = {}
    for name in ("hand-outline", "hand-face"):
        path = reference.find(f".//*[@id='{name}']").attrib["d"]
        face = name == "hand-face"
        # Retain the selected palm up to the horizontal top of the little finger.
        segments = re.findall(r"[MLCAZ][^MLCAZ]*", path)
        segments = [" ".join(segment.split()) for segment in segments]
        if not face:
            # The draft closes on a short vertical stub before the sloping index.
            segments = ["M" + segments[1][1:]] + segments[2:]
        def endpoint(segment):
            return complex(*map(float, segment.split()[-2:]))

        stop, = (i for i, (prev, current) in enumerate(zip(segments, segments[1:]), start=1)
                 if current.startswith("L ") and endpoint(current).imag == endpoint(prev).imag
                 and endpoint(current).real < endpoint(prev).real)
        palm = segments[:stop + 1]
        crown = knuckles(face, endpoint(palm[-1]), endpoint(palm[0]), endpoint(palm[1]))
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
