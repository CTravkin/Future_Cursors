"""Generate the shared Poise wait and progress animation artwork."""

import math
import xml.etree.ElementTree as ET


SVG = "{http://www.w3.org/2000/svg}"


def animation_theme(theme, settings, platform):
    macos = platform == "macOS"
    count = settings["mousecape_frames"] if macos else settings["frames"]
    cycle = settings["cycle_ms"]
    if macos:
        delays = [cycle / count] * count
    else:
        times = [round(index * cycle / count) for index in range(count + 1)]
        delays = [end - start for start, end in zip(times[:-1], times[1:])]

    cursors = theme["cursors"].copy()
    for role in settings["roles"]:
        prefix = f"{role}-macos" if macos else role
        cursors[role] = {
            **cursors[role],
            "frames": [f"{prefix}-{index:03}.svg" for index in range(1, count + 1)],
            "delays": delays,
        }
    return {**theme, "cursors": cursors}


def _draw_dots(root, role, color, outline, phase):
    openness = (1 - math.cos(2 * math.tau * phase)) / 2
    diameter = role["diameter"] * (0.84 + 0.16 * openness)
    closed, opened = role["dot_diameters"]
    radius = (closed + (opened - closed) * openness) / 2
    orbit = diameter / 2 - radius
    center_x, center_y = role["center"]
    spinner = ET.SubElement(root, SVG + "g", {"id": "spinner"})
    for dot in range(5):
        angle = math.tau * (phase + dot / 5) - math.pi / 2
        center = {
            "cx": f"{center_x + orbit * math.cos(angle):.8f}",
            "cy": f"{center_y + orbit * math.sin(angle):.8f}",
        }
        for r, fill in ((radius, outline), (0.8 * radius, color)):
            ET.SubElement(spinner, SVG + "circle", {**center, "r": f"{r:.8f}", "fill": fill})
    return spinner


def animation_sources(settings, themes, variant, artwork):
    """Return each required SVG once, sharing authored arrow geometry."""
    color = variant.get("accent") or settings["accents"][variant["artwork"]]
    arrows = {name: ET.parse(artwork / role["arrow"]).getroot()
              for name, role in settings["roles"].items() if "arrow" in role}
    outline = arrows["progress"].find(".//*[@id='accent-outline']").attrib["fill"]
    material = {}
    for name, role in settings["roles"].items():
        root = arrows.get(name)
        if root is None:
            root = ET.Element(SVG + "svg", {"width": "32", "height": "32", "viewBox": "0 0 32 32"})
        sequences = dict.fromkeys(tuple(theme["cursors"][name]["frames"]) for theme in themes)
        for sequence in sequences:
            for index, filename in enumerate(sequence):
                spinner = _draw_dots(root, role, color, outline, 0.25 + index / len(sequence))
                material[filename] = ET.tostring(root, encoding="unicode")
                root.remove(spinner)
    return material
